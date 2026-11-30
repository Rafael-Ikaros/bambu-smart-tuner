"""打印/耗材预设名对机型是否兼容 —— 换机型时把预设名一起换掉。

为什么需要它
------------
把机器页改成「Bambu Lab P1S」之后，工程里的 `print_settings_id` 还是
`0.20mm Standard @BBL P2S`。Bambu Studio 切片的第一个动作就是校验
「工艺预设 / 耗材预设 的 compatible_printers 里有没有这台机器」，
不匹配就直接报：

    Slic3r::CLI::run 2746: process not compatible with printer.

命令行里一张图都不出 —— 用户看到的就是「换了机型，文件打不开/切不了」。

本模块做的事
------------
读本机 Studio 安装目录里的预设清单（`resources/profiles/BBL/process|filament/*.json`），
拿到每个预设的 `compatible_printers`（里面是 `Bambu Lab P1S 0.4 nozzle` 这种
机器预设名），于是可以回答两个问题：

    这个预设认不认这台机器？        → compatible()
    这台机器上「同层高/同耗材」的
    预设叫什么名字？                → remap()

注意 `compatible_printers` 匹配的是**机器预设名**（型号 + 喷嘴），不是型号本身，
所以调用方要传 `"Bambu Lab P1S 0.4 nozzle"`。这份清单不靠猜：读不到就直接返回
None，让上层的「机型同步」保持原样并给出提示。
"""

from __future__ import annotations

import json
import os
from typing import Any

__all__ = ["index", "compatible", "compat_of", "remap", "nozzle_of", "machine_settings_id",
           "is_user_preset", "user_presets", "user_preset_dirs", "preset_values",
           "user_preset_values", "compat_problem",
           "maker_code", "preset_machine_code", "rename_for_machine", "machine_known"]

_CACHE_NAME = "preset_names.json"

#: 产品代号和 Studio 预设后缀写法不一致的那几台（后缀形如 `0.20mm Standard @BBL ???`）
_CODE_FIX = {"A1mini": "A1M", "A1 mini": "A1M", "A1Mini": "A1M",
             "X1Carbon": "X1C", "X1 Carbon": "X1C"}


def _root(extra: str = "") -> str:
    if extra:
        return extra
    try:
        from . import studio_env
        return studio_env.find_root()
    except Exception:
        return ""


def _cache_path() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "BambuSmartTuner")
    return os.path.join(folder, _CACHE_NAME)


def _stamp(root: str) -> float:
    newest = 0.0
    for kind in ("process", "filament"):
        folder = os.path.join(root, "resources", "profiles", "BBL", kind)
        if not os.path.isdir(folder):
            continue
        try:
            newest = max(newest, os.path.getmtime(folder))
        except OSError:
            pass
    # 用户自己加完机型/预设后缓存要失效，否则一直按老清单挑名字
    for kind in ("process", "filament"):
        for folder in user_preset_dirs(kind):
            try:
                newest = max(newest, os.path.getmtime(folder))
            except OSError:
                pass
    return newest


def _scan(root: str, kind: str) -> list:
    folder = os.path.join(root, "resources", "profiles", "BBL", kind)
    out = []
    if not os.path.isdir(folder):
        return out
    for fname in os.listdir(folder):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(folder, fname)
        try:
            with open(path, "r", encoding="utf-8") as fh:
                cfg = json.load(fh)
        except Exception:
            continue
        name = str(cfg.get("name") or fname[:-5]).strip()
        compat = cfg.get("compatible_printers") or []
        if isinstance(compat, str):
            compat = [compat]
        out.append({
            "name": name,
            "compat": [str(c).strip() for c in compat if str(c).strip()],
            "nozzle": str(cfg.get("nozzle_diameter") or ""),
        })
    return out


def _scan_user(kind: str, base: list) -> list:
    """用户自建/自己加的预设（`%APPDATA%/BambuStudio/user/*/<kind>`）。

    为什么要并进索引：新版机型（P3C / H3C / X2D 等）在旧版 Studio 的**系统**目录里
    没有，用户可能自己从别处装了机器配置、或者基于某台机器另存了一支工艺预设。
    只看系统目录的话，这些机器会被判成「本机没有」，工艺预设名只能改后缀兜底。
    """
    parents = {str(i.get("name") or ""): i for i in (base or [])}
    out = []
    for folder in user_preset_dirs(kind):
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            continue
        for fname in names:
            if not fname.endswith(".json"):
                continue
            try:
                with open(os.path.join(folder, fname), "r", encoding="utf-8") as fh:
                    cfg = json.load(fh)
            except Exception:
                continue
            if not isinstance(cfg, dict):
                continue
            name = str(cfg.get("name") or fname[:-5]).strip()
            if not name:
                continue
            compat = cfg.get("compatible_printers") or []
            if isinstance(compat, str):
                compat = [compat]
            compat = [str(c).strip() for c in compat if str(c).strip()]
            if not compat:
                parent = parents.get(str(cfg.get("inherits") or "").strip())
                if parent:
                    compat = list(parent.get("compat") or [])
            out.append({
                "name": name,
                "compat": compat,
                "nozzle": str(cfg.get("nozzle_diameter") or ""),
                "user": True,
            })
    return out


def user_preset_dirs(kind: str = "filament") -> list[str]:
    """本机 Studio 的**用户自建**预设目录（`%APPDATA%\\BambuStudio\\user\\*\\filament`）。"""
    base = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"),
                        "BambuStudio", "user")
    if not os.path.isdir(base):
        return []
    out = []
    try:
        for user in os.listdir(base):
            folder = os.path.join(base, user, kind)
            if os.path.isdir(folder):
                out.append(folder)
    except OSError:
        return []
    return out


def user_presets(kind: str = "filament") -> dict[str, dict]:
    """{名字: {inherits, flow}}，来自用户自建目录。（不做磁盘缓存，量很小）"""
    out: dict[str, dict] = {}
    for folder in user_preset_dirs(kind):
        try:
            names = os.listdir(folder)
        except OSError:
            continue
        for fname in names:
            if not fname.endswith(".json"):
                continue
            path = os.path.join(folder, fname)
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    cfg = json.load(fh)
            except Exception:
                continue
            if not isinstance(cfg, dict):
                continue
            name = str(cfg.get("name") or fname[:-5]).strip()
            if not name:
                continue
            out[name] = {
                "inherits": str(cfg.get("inherits") or ""),
                "flow": cfg.get("filament_flow_ratio"),
                "type": str(cfg.get("filament_type") or ""),
            }
    return out


def is_user_preset(name: str, kind: str = "filament") -> bool:
    """这个名字是不是用户自己在 Studio 里建的那条预设。

    v1.3 的用处：机型同步原本会把工程里的耗材名 remap 成「这台机器认的系统预设名」，
    但用户自建料（如「多彩屋petg」，流量比 0.95）一旦被改名，Studio 就按系统预设
    取值 —— 用户看到的正是「保存后自己选的是通用耗材，流量比也不对了」。
    所以自建料一律不 remap、不改名。
    """
    key = str(name or "").strip()
    if not key:
        return False
    return key in user_presets(kind)


def preset_values(name: str, kind: str = "filament") -> dict:
    """把用户自建预设沿 `inherits` 合并成完整键值表（读不到就返回 {}）。

    为什么需要它
    ------------
    工程文件里的耗材页值是「当时那支预设的缓存」。用户换过机器、或者工程是很久
    以前存的，缓存就可能还是通用料的值（流量比 1.0），而他自己那支预设是 0.95。
    这种「工程里一个值、预设里另一个值」正是 Studio 打开时弹出
    「保存 / 丢弃」的原因，也是反馈里「导出后流量比例是默认的」的来源：
    用户在弹窗里点了「丢弃」，Studio 就用本地预设的值盖掉工程里的值。

    拿到预设的真值之后，保存时可以把它对齐进工程，两边一致，弹窗基本不再出现。
    """
    key = str(name or "").strip()
    if not key:
        return {}
    try:
        from . import bambu_profiles
        from pathlib import Path
        index_ = bambu_profiles.build_index()
        # build_index 只收系统预设；用户预设得自己塞进去，否则沿 inherits 解析不到它
        for folder in user_preset_dirs(kind):
            for fname in os.listdir(folder):
                if not fname.endswith(".json"):
                    continue
                path = os.path.join(folder, fname)
                try:
                    with open(path, "r", encoding="utf-8-sig") as fh:
                        cfg = json.load(fh)
                except Exception:
                    continue
                if not isinstance(cfg, dict):
                    continue
                nm = str(cfg.get("name") or fname[:-5]).strip()
                if nm and nm not in index_:
                    index_[nm] = {"path": Path(path), "data": cfg}
        merged, chain = bambu_profiles.resolve(key, index_)
    except Exception:
        return {}
    return dict(merged) if chain else {}


def user_preset_values(name: str, kind: str = "filament") -> dict:
    """同上，但只认「用户自己在 Studio 里建的」预设（自建料才需要对齐身份键）。"""
    key = str(name or "").strip()
    if not key or not is_user_preset(key, kind):
        return {}
    return preset_values(key, kind)


def index(root: str = "") -> dict:
    """{'process': [...], 'filament': [...]}，带磁盘缓存（目录 mtime 变才重扫）。"""
    inst = _root(root)
    if not inst:
        return {"process": [], "filament": []}
    stamp = _stamp(inst)
    cache = _cache_path()
    if cache:
        try:
            with open(cache, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            if raw.get("root") == inst and abs(float(raw.get("stamp", 0)) - stamp) < 1e-6:
                return raw.get("data") or {"process": [], "filament": []}
        except Exception:
            pass

    data = {}
    for kind in ("process", "filament"):
        sys_items = _scan(inst, kind)
        user_items = _scan_user(kind, sys_items)
        merged = {i["name"]: i for i in sys_items}
        merged.update({i["name"]: i for i in user_items})   # 同名以用户的为准
        data[kind] = list(merged.values())
    if cache:
        try:
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            with open(cache, "w", encoding="utf-8") as fh:
                json.dump({"root": inst, "stamp": stamp, "data": data},
                          fh, ensure_ascii=False)
        except OSError:
            pass
    return data


def nozzle_of(printer_settings_id: str) -> str:
    """从 `Bambu Lab P1S 0.6 nozzle` 里取回 `0.6`。"""
    text = str(printer_settings_id or "").strip()
    if not text:
        return ""
    words = text.split()
    if len(words) >= 2 and words[-1] == "nozzle":
        return words[-2]
    return ""


def _mm(text: str) -> float | None:
    """`0.20mm` → 0.20。"""
    raw = str(text or "").strip().lower()
    if raw.endswith("mm"):
        raw = raw[:-2]
    try:
        return float(raw)
    except ValueError:
        return None


def _quality(name: str) -> str:
    """`0.20mm Standard @BBL P2S` → `Standard`。"""
    parts = _base_prefix(name).split()
    return parts[1] if len(parts) > 1 else ""


def _base_prefix(name: str) -> str:
    """`0.20mm Standard @BBL P2S` → `0.20mm Standard`；`多彩屋petg` → 原样。"""
    text = str(name or "").strip()
    if "@" in text:
        return text.split("@", 1)[0].strip()
    return text


def maker_code(label: str) -> str:
    """`Bambu Lab P3C` → `P3C`；`Bambu Lab A1 mini` → `A1M`。"""
    text = str(label or "").strip()
    if text.lower().startswith("bambu lab "):
        text = text[len("bambu lab "):]
    text = text.strip()
    if not text:
        return ""
    compact = text.replace(" ", "")
    return _CODE_FIX.get(text) or _CODE_FIX.get(compact) or compact


def preset_machine_code(name: str) -> str:
    """`0.20mm Standard @BBL A1` → `A1`；没有 `@` 后缀返回空串。"""
    text = str(name or "").strip()
    if "@" not in text:
        return ""
    tail = text.split("@", 1)[1].strip()
    if tail.upper().startswith("BBL "):
        tail = tail[4:].strip()
    return tail


def rename_for_machine(name: str, label: str) -> str | None:
    """把预设名里的机型后缀换成目标机型；换不了（没有 `@` 后缀）返回 None。

    为什么需要：工程里的 `print_settings_id` 可能是上一台机器留下来的
    （`0.20mm Standard @BBL A1`）。机型换成 P3C 之后，如果本机恰好没有
    「P3C 认的、同层高」的预设可 remap，旧名字就会被原样留在文件里 ——
    Studio 打开后工艺页显示的是 A1 的预设名，用户看到的就是
    「我选的是 P3C，怎么变成 A1 了」。
    """
    code = maker_code(label)
    text = str(name or "").strip()
    # 没有 `@BBL xxx` 后缀的名字（用户自建、第三方自定义）不猜后缀，原样不动
    if not code or "@" not in text:
        return None
    base = _base_prefix(text)
    if not base:
        return None
    return f"{base} @BBL {code}"


def machine_known(printer_settings_id: str, root: str = "") -> bool:
    """本机 Studio 有没有这台机器的预设（没有的话 Studio 打开会退回别的机器）。"""
    want = str(printer_settings_id or "").strip()
    if not want:
        return False
    dirs = []
    inst = _root(root)
    if inst:
        dirs.append(os.path.join(inst, "resources", "profiles", "BBL", "machine"))
    dirs.extend(user_preset_dirs("machine"))
    for folder in dirs:
        if not os.path.isdir(folder):
            continue
        try:
            if f"{want}.json" in os.listdir(folder):
                return True
        except OSError:
            continue
    return False


def compatible(name: str, printer_settings_id: str, kind: str = "process",
               root: str = "") -> bool:
    """这个预设认不认这台机器。读不到清单时返回 True（不拦）。"""
    data = index(root)
    items = data.get(kind) or []
    if not items:
        return True
    want = str(printer_settings_id or "").strip()
    for item in items:
        if item["name"] == str(name or "").strip():
            if not item["compat"]:
                return False
            return any(c == want for c in item["compat"])
    return False


def compat_of(name: str, kind: str = "process", root: str = "") -> list:
    """这个预设自己声明的 compatible_printers（机器预设名列表）。"""
    want = str(name or "").strip()
    for item in (index(root).get(kind) or []):
        if item["name"] == want:
            return list(item["compat"])
    return []


def compat_problem(name: str, printer_settings_id: str, kind: str = "filament",
                   root: str = "") -> str:
    """这个预设在这台机器上「Studio 会不会列出来」；列不出来就返回原因（人话）。

    为什么要有它：Studio 的耗材下拉只列 `compatible_printers` 认当前机器的预设，
    而我们把用户目录扫出来的预设全列了 —— 于是用户看到「咱软件里有、Studio 里没有」，
    以为是预设丢了。这里按 Studio 的规矩判一遍，界面把不可用的标出来。
    """
    key = str(name or "").strip()
    want = str(printer_settings_id or "").strip()
    if not key or not want:
        return ""
    if is_user_preset(key, kind):
        parent = str((user_presets(kind).get(key) or {}).get("inherits") or "").strip()
        if not parent:
            return ""           # 没有父预设：Studio 按当前机器直接算，不判
        own = compat_of(parent, kind, root)
        if not own:
            return ""
        if want in own:
            return ""
        return (f"继承自「{parent}」，那支预设只认 {'、'.join(own[:3])}"
                f"{' 等' if len(own) > 3 else ''}；在 {want} 上 Studio 不会把它列出来")
    own = compat_of(key, kind, root)
    if not own or want in own:
        return ""
    return f"这支预设只认 {'、'.join(own[:3])}，在 {want} 上 Studio 不会列出来"


def remap(name: str, printer_settings_id: str, kind: str = "process",
          root: str = "", strict: bool = False) -> str | None:
    """在目标机器上给「同一个预设」找一个能用的名字。

    先按「同前缀」（同层高/同质量/同耗材）找，找不到再退到同层高的 Standard，
    最后退到这台机器上任意一个兼容预设。都不行返回 None。
    """
    # 工程里没写预设名（有些第三方/手工拼出来的 3mf 就没有 print_settings_id）：
    # 不能「挑一个」，那是凭空改工艺档 —— 实测会挑到 0.08mm Extra Fine，
    # 层高却是 0.24，Studio 里一打开就自相矛盾。这种情况一律不动。
    if not str(name or "").strip():
        return None
    data = index(root)
    items = [i for i in (data.get(kind) or []) if i["compat"]]
    if not items:
        return None
    want = str(printer_settings_id or "").strip()
    usable = [i for i in items if any(c == want for c in i["compat"])]
    if not usable:
        return None
    prefix = _base_prefix(name)
    same = [i for i in usable if _base_prefix(i["name"]) == prefix]
    if same:
        return same[0]["name"]
    # 退一步：只保留层高段（`0.20mm`）相同
    head = prefix.split(" ", 1)[0]
    same_head = [i for i in usable if i["name"].startswith(head + " ")]
    if same_head:
        return same_head[0]["name"]
    # 再退一步：层高最接近的那个（换喷嘴时层的可选值会变，0.20mm 在 0.6 喷嘴上没有）
    target = _mm(head)
    if target is not None:
        scored = []
        for item in usable:
            val = _mm(item["name"].split(" ", 1)[0])
            if val is None:
                continue
            # 同一个质量档优先（Standard 找 Standard），再比层高差
            quality = 0 if _quality(prefix) and _quality(item["name"]) == _quality(prefix) else 1
            scored.append((quality, abs(val - target), item["name"]))
        if scored:
            scored.sort()
            return scored[0][2]
    # strict：宁可不错，也不要把 PLA 换成 ABS —— 型号不一致就交回调用方处理
    return None if strict else usable[0]["name"]


def machine_settings_id(label: str, nozzle: float | str = "0.4") -> str:
    """`Bambu Lab P1S` + 0.4 → `Bambu Lab P1S 0.4 nozzle`。"""
    text = f"{float(nozzle):g}" if str(nozzle).replace(".", "", 1).isdigit() else str(nozzle)
    return f"{label} {text} nozzle"


def names_by_model(kind: str = "process", root: str = "") -> dict:
    """给排错用：{机器预设名: [预设名...]}。"""
    out: dict[str, list] = {}
    for item in (index(root).get(kind) or []):
        for c in item["compat"]:
            out.setdefault(c, []).append(item["name"])
    return out
