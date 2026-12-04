# -*- coding: utf-8 -*-
"""为 v1.3 宣传视频自动生成素材：

1. 分镜卡片（1080x1920 竖屏 / 1920x1080 横屏）——纯 PIL 渲染，不依赖浏览器
2. 中文配音（Windows SAPI Huihui）——每句一轨，方便对齐
3. 剪映草稿工程——用 pyJianYingDraft 直接写进本机剪映草稿目录

用法：
    python tools/make_video_assets.py            # 生成卡片 + 配音 + 两份草稿
    python tools/make_video_assets.py --cards    # 只出卡片

生成的草稿在剪映「本地草稿」里，名字形如 `BST-v1.3-竖屏` / `BST-v1.3-横屏`。
"""
from __future__ import annotations

import argparse
import hashlib
import math
import os
import struct
import subprocess
import sys
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_video")
CARDS = os.path.join(OUT, "cards")
VOICE = os.path.join(OUT, "voice")
DRAFT_DIR = os.path.join(os.environ.get("LOCALAPPDATA", ""), "JianyingPro", "User Data", "Projects", "com.lveditor.draft")

W, H = 1080, 1920          # 竖屏
W_L, H_L = 1920, 1080      # 横屏

# 画面配色：与软件界面同一套（深蓝底 + 亮蓝强调）
BG = (14, 20, 34)
BG2 = (23, 33, 54)
ACCENT = (66, 138, 255)
WHITE = (245, 248, 255)
GREY = (150, 162, 184)
WARN = (255, 176, 64)

# 每个镜头：key, 大字, 小字, 口播, 时长(秒), 卡片底色强调
SHOTS = [
    ("s01", "模型不用支撑\n它非给我加", "评论区原话", "模型明明不用支撑，它非给我加。", 4.0, WARN),
    ("s02", "300 mm² / 30 mm", "上部悬垂面积 · 最长桥接", "现在按面积和桥接算：上部悬垂不到三百平方毫米、最长桥接不到三十毫米，就不加。", 7.0, ACCENT),
    ("s03", "你关着\n它就绝不动", "工程里本来关着支撑 → 一个参数都不写", "而且你工程里本来是关着的，它一个参数都不会动。", 6.0, ACCENT),
    ("s04", "你的耗材\n还是你的", "料名不改 · 流量比一起写进文件", "第二个：你自己选的耗材，保存后不会再变成通用料，流量比也不会被改回默认值。", 7.5, ACCENT),
    ("s05", "保存后\n自己先验一遍", "本机有没有这支预设 · 差多少，直接写在日志里", "保存完还会自己验一遍：本机有没有这支预设、值和预设差多少，直接写在日志里。", 7.0, ACCENT),
    ("s06", "选 P3C\n不会变成 A1", "每次保存都核对工艺预设属于哪台机器", "第三个：选 P3C 不会莫名其妙显示成 A1，每次保存都会核对工艺名属于哪台机器。", 7.0, ACCENT),
    ("s07", "打印板\n用 Studio 的叫法", "增稳低温打印板 · 纹理PEI · 光面PEI（高温）", "打印板名字也改成跟 Studio 一模一样：增稳低温打印板就是增稳低温打印板。", 6.5, ACCENT),
    ("s08", "速度优先\n59 分 → 53 分", "耗材 18.11 g → 14.92 g", "另外加了一档速度优先：同一个件，五十九分钟变五十三分钟，料从十八克降到十五克。", 7.0, ACCENT),
    ("s09", "界面重做\n三步走", "打开文件 → 核对机器和耗材 → 保存", "界面也重做了，字更大、按钮更少，顶部就三步：打开文件、核对机器和耗材、保存。", 6.5, ACCENT),
    ("s10", "开源免费\nGitHub 搜 bambu-smart-tuner", "v1.3 · 396 项测试通过", "开源免费，GitHub 搜 bambu smart tuner，主页自取。", 6.0, ACCENT),
]


def _font(size: int, bold: bool = True):
    from PIL import ImageFont
    cands = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
        r"C:\Windows\Fonts\simhei.ttf",
    ]
    for path in cands:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _wrap(draw, text: str, font, max_w: int) -> list[str]:
    """按像素宽度折行（中文按字断，英文按词断）。"""
    lines: list[str] = []
    for raw in text.split("\n"):
        cur = ""
        for ch in raw:
            trial = cur + ch
            if draw.textlength(trial, font=font) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = ch
        lines.append(cur)
    return lines


def make_card(key: str, big: str, small: str, color, w: int, h: int, idx: int, total: int) -> str:
    from PIL import Image, ImageDraw
    os.makedirs(CARDS, exist_ok=True)
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    # 背景渐变
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(BG[i] + (BG2[i] - BG[i]) * t) for i in range(3))
        d.line([(0, y), (w, y)], fill=c)
    # 左侧强调条
    d.rectangle([0, 0, max(8, w // 90), h], fill=color)

    f_big = _font(int(h * 0.085) if w < h else int(h * 0.115))
    f_small = _font(int(h * 0.032) if w < h else int(h * 0.042), bold=False)
    f_idx = _font(int(h * 0.026), bold=False)

    margin = int(w * 0.09)
    max_w = w - margin * 2
    big_lines = _wrap(d, big, f_big, max_w)
    small_lines = _wrap(d, small, f_small, max_w)

    line_h = int(f_big.size * 1.32)
    block_h = line_h * len(big_lines) + int(h * 0.05) + int(f_small.size * 1.5) * len(small_lines)
    y = (h - block_h) // 2
    for line in big_lines:
        d.text((margin, y), line, font=f_big, fill=WHITE)
        y += line_h
    y += int(h * 0.03)
    for line in small_lines:
        d.text((margin, y), line, font=f_small, fill=GREY)
        y += int(f_small.size * 1.5)

    # 右下角进度
    label = f"{idx:02d}/{total:02d}"
    tw = d.textlength(label, font=f_idx)
    d.text((w - margin - tw, h - int(h * 0.06)), label, font=f_idx, fill=GREY)
    # 底部品牌条
    d.rectangle([margin, h - int(h * 0.105), margin + int(w * 0.12), h - int(h * 0.10)], fill=color)

    path = os.path.join(CARDS, f"{key}_{'v' if w < h else 'h'}.png")
    img.save(path, "PNG")
    return path


def _write_wav(path: str, pcm: bytes, rate: int = 22050) -> None:
    with wave.open(path, "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(rate)
        fh.writeframes(pcm)


def make_voice(key: str, text: str) -> tuple[str, float]:
    """用 Windows 自带的 Huihui 中文音色合成一句，返回 (wav 路径, 秒数)。"""
    os.makedirs(VOICE, exist_ok=True)
    wav = os.path.join(VOICE, f"{key}.wav")
    if os.path.exists(wav) and os.path.getsize(wav) > 1000:
        with wave.open(wav) as fh:
            return wav, fh.getnframes() / float(fh.getframerate())
    txt = os.path.join(VOICE, f"{key}.txt")
    with open(txt, "w", encoding="utf-8") as fh:
        fh.write(text)
    ps = os.path.join(VOICE, f"{key}.ps1")
    with open(ps, "w", encoding="utf-8-sig") as fh:
        fh.write(
            "Add-Type -AssemblyName System.Speech\n"
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer\n"
            "$s.SelectVoice('Microsoft Huihui Desktop')\n"
            "$s.Rate = 1\n"
            f"$t = Get-Content -Raw -Encoding UTF8 '{txt}'\n"
            f"$s.SetOutputToWaveFile('{wav}')\n"
            "$s.Speak($t)\n"
            "$s.Dispose()\n"
        )
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps],
                   check=True, capture_output=True)
    with wave.open(wav) as fh:
        return wav, fh.getnframes() / float(fh.getframerate())


def build_draft(name: str, w: int, h: int, portrait: bool) -> str:
    import pyJianYingDraft as draft
    from pyJianYingDraft import trange

    folder = draft.DraftFolder(DRAFT_DIR)
    script = folder.create_draft(name, w, h, fps=30, allow_replace=True)

    video_track = script.append_track(draft.TrackSpec(draft.TrackType.video))
    audio_track = script.append_track(draft.TrackSpec(draft.TrackType.audio))
    text_track = script.append_track(draft.TrackSpec(draft.TrackType.text))

    cursor = 0  # 微秒
    total = len(SHOTS)
    for i, (key, big, small, voice_text, dur, color) in enumerate(SHOTS, start=1):
        png = make_card(key, big, small, color, w, h, i, total)
        try:
            wav, sec = make_voice(key, voice_text)
        except Exception as exc:                     # 配音失败也要出草稿
            print(f"  配音失败 {key}: {exc}")
            wav, sec = "", dur
        span = int(round(max(dur, sec + 0.5) * 1_000_000))

        seg = draft.VideoSegment(png, trange(cursor, span))
        script.add_segment(seg, video_track)
        if wav:
            # 配音按素材真实时长放，不能超过 wav 本身（否则剪映报「截取超出素材时长」）
            from pyJianYingDraft import local_materials as lm
            mat = lm.AudioMaterial(wav)
            au = min(int(mat.duration), span)
            script.add_segment(draft.AudioSegment(mat, trange(cursor, au),
                                                 source_timerange=trange(0, au), volume=1.0),
                               audio_track)
        # 字幕：口播原句，压在画面下三分之一
        style = draft.TextStyle(size=9.0 if portrait else 7.0,
                                color=(1.0, 1.0, 1.0),
                                align=1,
                                auto_wrapping=True,
                                max_line_width=0.86)
        border = draft.TextBorder(color=(0.0, 0.0, 0.0), width=20.0)
        clip = draft.ClipSettings(transform_y=-0.34 if portrait else -0.36)
        script.add_segment(draft.TextSegment(voice_text, trange(cursor, span),
                                             style=style, border=border, clip_settings=clip),
                           text_track)
        cursor += span

    script.save()
    return os.path.join(DRAFT_DIR, name)


def _ffmpeg() -> str:
    """本地 ffmpeg：优先 imageio-ffmpeg 自带的，其次 PATH。"""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def render_mp4(name: str, w: int, h: int) -> str:
    """把卡片 + 配音直接拼成 mp4（剪映里还能再改，这条只是先给你能看的成片）。"""
    ff = _ffmpeg()
    work = os.path.join(OUT, "render", name)
    os.makedirs(work, exist_ok=True)
    parts = []
    for key, big, small, voice_text, dur, color in SHOTS:
        png = os.path.join(CARDS, f"{key}_{'v' if w < h else 'h'}.png")
        wav = os.path.join(VOICE, f"{key}.wav")
        spk = max(dur, (os.path.getsize(wav) and 0) or 0)
        if os.path.exists(wav):
            with wave.open(wav) as fh:
                sec = fh.getnframes() / float(fh.getframerate())
            spk = max(dur, sec + 0.5)
        out = os.path.join(work, f"{key}.mp4")
        cmd = [ff, "-y", "-loop", "1", "-i", png]
        if os.path.exists(wav):
            cmd += ["-i", wav, "-af", f"apad=pad_dur={spk:.2f}"]
        cmd += ["-t", f"{spk:.2f}", "-r", "30",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "20"]
        if os.path.exists(wav):
            cmd += ["-c:a", "aac", "-b:a", "128k", "-shortest"]
        cmd += [out]
        subprocess.run(cmd, check=True, capture_output=True)
        parts.append(out)
    lst = os.path.join(work, "list.txt")
    with open(lst, "w", encoding="utf-8") as fh:
        for p in parts:
            fh.write("file " + chr(39) + p.replace(chr(92), chr(47)) + chr(39) + chr(10))
    subprocess.run([ff, "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", final], check=True, capture_output=True)
    return final


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cards", action="store_true", help="只生成卡片，不写草稿")
    ap.add_argument("--voice", action="store_true", help="只生成配音")
    ap.add_argument("--render", action="store_true", help="顺便用 ffmpeg 渲染 mp4 成片")
    args = ap.parse_args(argv)

    os.makedirs(CARDS, exist_ok=True)
    total = len(SHOTS)
    for i, (key, big, small, _t, _d, color) in enumerate(SHOTS, start=1):
        make_card(key, big, small, color, W, H, i, total)
        make_card(key, big, small, color, W_L, H_L, i, total)
    print(f"卡片已生成：{CARDS}")

    if not args.cards:
        for key, _b, _s, text, _d, _c in SHOTS:
            try:
                _wav, sec = make_voice(key, text)
                print(f"  配音 {key}: {sec:.1f}s")
            except Exception as exc:
                print(f"  配音失败 {key}: {exc}")

    if args.cards:
        return 0

    if args.render:
        for name, w, h in (("BST-v1.3-竖屏", W, H), ("BST-v1.3-横屏", W_L, H_L)):
            try:
                print("成片：", render_mp4(name, w, h))
            except Exception as exc:
                print("渲染失败", name, exc)

    try:
        p1 = build_draft("BST-v1.3-竖屏", W, H, True)
        print("草稿（竖屏）：", p1)
    except Exception as exc:
        print("竖屏草稿失败：", exc)
    try:
        p2 = build_draft("BST-v1.3-横屏", W_L, H_L, False)
        print("草稿（横屏）：", p2)
    except Exception as exc:
        print("横屏草稿失败：", exc)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
