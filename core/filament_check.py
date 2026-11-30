"""耗材页自检：保存前把「工程里写的」和「本机预设里的」摆在一起，直接下结论。

为什么要有这一层
----------------
粉丝的原话是「我把鼠标放这，他其实也显示我设置的流量比例，但是导出不同步」。
这种情况有三种完全不同的成因，光看工程文件分不出来：

1. **本机找不到这支预设** —— 名字是你以前起的，但 Studio 的 user 目录里已经没有
   同名预设了（Studio 升级、换机器、导出时只带了名字）。Studio 打开后按通用预设
   显示，流量比自然就是 1.0 / 0.98，而且**不会弹「保存 / 丢弃」**（因为它认为
   没有任何差异要合并）。
2. **工程里是通用料的缓存值** —— 预设是 0.93，工程里还是 0.98。Studio 会弹窗，
   点「丢弃」就用回 0.98。
3. **两边一致** —— 那就该正常显示 0.93，若显示不对就是看错了位置（预设页 vs 工程页）。

`diagnose()` 把这三条判出来，返回人话，直接打进日志。判据只有「读」：
`preset_names.is_user_preset()` 看本机有没有这支预设，`preset_values()` 沿
`inherits` 合并出真值，再和工程里的值逐项比。
"""

from __future__ import annotations

import json

from . import preset_names

#: 只看这几个键：耗材页上用户最容易被「回填」的
KEYS = (
    "filament_flow_ratio",
    "filament_max_volumetric_speed",
    "filament_type",
    "nozzle_temperature",
    "textured_plate_temp",
    "filament_cost",
)

#: 中文件名，日志里好读
LABELS = {
    "filament_flow_ratio": "流量比例",
    "filament_max_volumetric_speed": "最大体积流量",
    "filament_type": "耗材类型",
    "nozzle_temperature": "喷嘴温度",
    "textured_plate_temp": "纹理板温度",
    "filament_cost": "耗材单价",
}


def _first(value) -> str:
    """数组型键取第一个槽；字符串原样返回。"""
    if value is None:
        return ""
    if isinstance(value, (list, tuple)):
        return str(value[0]).strip() if value else ""
    text = str(value).strip()
    if text.startswith("["):
        try:
            arr = json.loads(text)
        except ValueError:
            return text.strip('[]" ')
        if isinstance(arr, list) and arr:
            return str(arr[0]).strip()
        return ""
    return text


def _num(text: str) -> float | None:
    try:
        return float(str(text).strip())
    except (TypeError, ValueError):
        return None


def _same(a: str, b: str) -> bool:
    na, nb = _num(a), _num(b)
    if na is not None and nb is not None:
        return abs(na - nb) < 1e-9
    return a.strip().lower() == b.strip().lower()


def diagnose(settings: dict, *, kind: str = "filament") -> list[str]:
    """返回几行结论；读不到任何预设信息时返回空列表（不乱下判断）。"""
    if not settings:
        return []
    raw = settings.get("filament_settings_id")
    name = _first(raw)
    if not name:
        return ["耗材页自检：工程里没写耗材预设名（filament_settings_id 为空），跳过。"]

    is_user = False
    values: dict = {}
    try:
        is_user = preset_names.is_user_preset(name, kind)
        if is_user:
            values = preset_names.user_preset_values(name, kind) or {}
        else:
            values = preset_names.preset_values(name, kind) or {}
    except Exception:                                  # noqa: BLE001 - 读不到就只报事实
        values = {}

    lines: list[str] = []
    if not values:
        lines.append(
            f"耗材页自检：工程里写的是「{name}」，但**本机找不到这支预设**。"
        )
        lines.append(
            "  → Studio 打开后会按「通用耗材」显示，流量比等数值会变回默认值，"
            "而且**不会弹「保存 / 丢弃」**（它认为没有差异可合并）。"
        )
        lines.append(
            "  → 在 Studio 里重建一支同名预设，或保存时选「新建一份耗材」让工具把值写进新预设。"
        )
        return lines

    lines.append(
        f"耗材页自检：「{name}」在本机{'是你自建的预设' if is_user else '是系统预设'}，已读出真值。"
    )
    diff: list[str] = []
    for key in KEYS:
        if key not in values:
            continue
        mine = _first(settings.get(key))
        theirs = _first(values.get(key))
        if not mine or not theirs:
            continue
        if not _same(mine, theirs):
            diff.append(f"{LABELS.get(key, key)} 工程 {mine} / 预设 {theirs}")

    if not diff:
        lines.append("  → 工程里的值和预设一致，Studio 打开不会弹窗，显示的应是预设里的值。")
        return lines

    lines.append("  → 工程里的值和预设**不一致**，Studio 会弹「保存 / 丢弃」：")
    for one in diff:
        lines.append(f"    · {one}")
    lines.append("    点「保存」= 用工程的值覆盖预设；点「丢弃」= 用回预设的值（我们的改动不生效）。")
    return lines


def applied_note(settings: dict) -> str:
    """把自检结论压成一行，给「写入核对」页用。"""
    lines = diagnose(settings)
    if not lines:
        return ""
    first = lines[0].replace("耗材页自检：", "")
    if len(lines) >= 3 and "找不到这支预设" in lines[0]:
        return first + "（Studio 打开会按通用耗材显示）"
    if any("不一致" in x for x in lines):
        return first + "（打开会弹保存/丢弃）"
    return first
