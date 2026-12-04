# -*- coding: utf-8 -*-
"""横屏口播视频（1920x1080）：文字卡 + AI 配音 + 明暗动效。

配音优先 edge-tts（云希/云健，接近「曼波」那种年轻男声的节奏），失败回落 Windows SAPI。
每段：一张 1080p 卡 → 按配音时长做缓慢推近 → 与下段硬切；底部常驻一行字幕条。

用法：
    python tools/make_video_h.py            # 生成 _video/out/BST-v1.3-横屏.mp4
    python tools/make_video_h.py --voice yunjian
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import wave

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_video", "out")
WORK = os.path.join(ROOT, "_video", "h")
W, H = 1920, 1080

FONT_BD = "C:/Windows/Fonts/msyhbd.ttc"
FONT_RG = "C:/Windows/Fonts/msyh.ttc"
BG = (9, 12, 18)
INK = (240, 244, 251)
DIM = (150, 160, 178)
ACC = (43, 110, 246)
WARN = (242, 104, 60)
OK = (53, 193, 122)

SHOTS = [
    dict(v="title", kicker="BAMBU SMART TUNER  v1.3",
         title=["你们说的，", "我改了"],
         sub="上一版评论区骂得最狠的三个问题，这版全修",
         say="上一版评论区骂得最狠的三个问题，这一版全修了。"),
    dict(v="quote", kicker="反馈 01",
         title=["模型不用支撑", "它非给我加"],
         sub="评论区原话 · 后来自己手动关的",
         say="第一个：模型明明不用支撑，它非给我加，最后还得自己手动去关。"),
    dict(v="stats", kicker="现在怎么判",
         title=["按面积和桥接算"],
         sub="上部悬垂不到 300 mm²、最长桥接不到 30 mm —— 就不加",
         say="现在不看一个笼统的比例，而是量两块：上部悬垂面积不到三百平方毫米，最长桥接不到三十毫米，就不加支撑。"),
    dict(v="zero", kicker="还有一条",
         title=["你关着", "它就绝不动"],
         sub="工程里本来关着支撑 → 一个支撑参数都不写",
         say="还有一条：你工程里本来是关着的，它一个参数都不写，不会偷偷替你打开。"),
    dict(v="filament", kicker="反馈 02",
         title=["你的耗材", "还是你的"],
         sub="料名不改 · 流量比跟着写进文件 · 保存后自动验一遍",
         say="第二个：保存完耗材变成通用料，流量比也回默认。现在料名不改，流量比一起写进文件，存完还自己验一遍。"),
    dict(v="preset", kicker="反馈 03",
         title=["选 P3C", "不会变成 A1"],
         sub="每次保存都核对工艺预设属于哪台机器",
         say="第三个：选 P3C 打开却显示成 A1。现在每次保存都核对工艺预设属于哪台机器，不属于就换成这台机器认识的。"),
    dict(v="plate", kicker="顺手修的",
         title=["打印板用", "Studio 的叫法"],
         sub="增稳低温打印板 · 纹理PEI · 光面PEI（高温）· 工程材料 · 低温",
         say="打印板名字也改成跟 Studio 一模一样，增稳低温打印板就是增稳低温打印板，不用再猜是哪个。"),
    dict(v="speed", kicker="新功能",
         title=["速度优先", "59 分 → 53 分"],
         sub="同一个件：耗材 18.11 g → 14.92 g（真机切出来量的）",
         say="另外加了一档速度优先：同一个件，五十九分钟变五十三分钟，料从十八克降到十五克。"),
    dict(v="ui", kicker="界面",
         title=["重做", "三步走"],
         sub="打开 3mf → 核对机器与耗材 → 保存新文件（原文件不动）",
         say="界面也重做了，字更大按钮更少，顶部就三步：打开文件、核对机器和耗材、保存。"),
    dict(v="cta", kicker="开源免费",
         title=["GitHub 搜", "bambu-smart-tuner"],
         sub="v1.3 · 396 项测试通过 · 有问题直接留言",
         say="开源免费，GitHub 搜 bambu smart tuner。有问题直接留言，我一条条改。"),
]

COLORS = {"warn": WARN, "acc": ACC, "ok": OK}


# ---------- 画面 ----------
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BD if bold else FONT_RG, size)


def backdrop() -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # 左上角光晕
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-700, -700, 900, 700], fill=(16, 40, 92))
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    img = Image.blend(img, Image.blend(img, glow, 0.55), 0.9)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 48):
        for y in range(0, H, 48):
            d.point((x, y), fill=(19, 24, 34))
    return img


def wrap(d: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines, cur = [], ""
    for ch in text:
        if cur and d.textlength(cur + ch, font=f) > width:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def card(shot: dict) -> Image.Image:
    """版式按「流」排：kicker → 大标 → 强调线 → 副标 → 图形区，图形区永远在副标下面。"""
    img = backdrop()
    d = ImageDraw.Draw(img)
    x = 140

    d.text((x, 96), shot["kicker"], font=font(30, True), fill=(110, 124, 146))

    y = 268
    for line in shot["title"]:
        d.text((x, y), line, font=font(132, True), fill=INK)
        y += 168

    d.rounded_rectangle([x, y + 18, x + 220, y + 28], 5, fill=ACC)

    sub_f = font(40)
    sub_lines = wrap(d, shot["sub"], sub_f, W - x - 180)
    sy = y + 74
    for ln in sub_lines:
        d.text((x, sy), ln, font=sub_f, fill=DIM)
        sy += 58

    top = sy + 56          # 图形区上沿
    v = shot["v"]

    if v == "quote":
        d.rounded_rectangle([x - 30, 258, x - 16, y - 6], 7, fill=WARN)
        d.rounded_rectangle([x, top, W - 140, top + 210], 22, fill=(14, 18, 27),
                            outline=(32, 42, 60), width=2)
        d.text((x + 44, top + 52), "「模型明明不用支撑，它非给我加。」", font=font(48), fill=INK)
        d.text((x + 44, top + 132), "—— 评论区，后来自己手动关的", font=font(32), fill=(120, 132, 152))

    elif v == "stats":
        boxes = [("300 mm²", "上部悬垂面积", "不到就不加"),
                 ("30 mm", "最长桥接跨度", "不到就不加")]
        for i, (num, c1, c2) in enumerate(boxes):
            ox = x + i * 470
            d.rounded_rectangle([ox, top, ox + 430, top + 226], 24,
                                fill=(14, 18, 27), outline=(32, 42, 60), width=2)
            d.text((ox + 36, top + 30), num, font=font(70, True), fill=INK)
            d.text((ox + 36, top + 126), c1, font=font(30), fill=DIM)
            d.text((ox + 36, top + 170), c2, font=font(30), fill=ACC)

    elif v == "zero":
        d.text((x, top - 60), "0", font=font(400, True), fill=ACC)
        d.text((x + 280, top + 210), "个支撑参数被写入", font=font(40), fill=(200, 210, 226))

    elif v == "filament":
        d.rounded_rectangle([x, top, x + 880, top + 116], 999, fill=(18, 32, 62),
                            outline=(43, 110, 246), width=2)
        d.text((x + 44, top + 26), "多彩屋petg", font=font(50, True), fill=INK)
        d.text((x + 520, top + 40), "flow 0.95", font=font(34), fill=(143, 180, 255))
        d.text((x, top + 150), "保存后还是这支，不会被换成通用 PLA", font=font(34), fill=DIM)

    elif v == "preset":
        d.text((x, top + 10), "打印机    Bambu Lab P3C", font=font(40), fill=(200, 210, 226))
        d.text((x, top + 78), "工艺预设  0.20mm Standard @BBL P3C",
               font=font(40, True), fill=(143, 180, 255))
        d.text((x, top + 156), "以前这里会显示成 @BBL A1", font=font(32), fill=(242, 104, 60))

    elif v == "plate":
        names = ["增稳低温打印板", "纹理PEI打印板", "光面PEI（高温）打印板", "工程材料打印板"]
        px, py = x, top
        for i, n in enumerate(names):
            f = font(34)
            wpx = d.textlength(n, font=f) + 64
            if px + wpx > W - 140:
                px, py = x, py + 96
            col = (18, 32, 62) if i == 0 else (14, 18, 27)
            edge = (43, 110, 246) if i == 0 else (32, 42, 60)
            d.rounded_rectangle([px, py, px + wpx, py + 74], 16, fill=col, outline=edge, width=2)
            d.text((px + 32, py + 18), n, font=f, fill=INK if i == 0 else (185, 196, 214))
            px += wpx + 20

    elif v == "speed":
        for i, (label, ratio, col) in enumerate([("平衡档   59 分 25 秒 / 18.11 g", 1.0, (44, 52, 70)),
                                                 ("速度档   53 分 11 秒 / 14.92 g", 0.89, ACC)]):
            yy = top + i * 132
            d.text((x, yy), label, font=font(34), fill=DIM if i == 0 else INK)
            d.rounded_rectangle([x, yy + 52, x + int(880 * ratio), yy + 94], 10, fill=col)
        d.text((x, top + 268), "真机切的，同一个件", font=font(30), fill=(110, 124, 146))

    elif v == "ui":
        steps = ["打开 3mf", "核对机器与耗材", "保存新 3mf（原文件不动）"]
        for i, s2 in enumerate(steps):
            yy = top + i * 96
            d.ellipse([x, yy, x + 56, yy + 56], fill=ACC)
            d.text((x + 19, yy + 11), str(i + 1), font=font(28, True), fill=(255, 255, 255))
            d.text((x + 86, yy + 6), s2, font=font(38), fill=INK)

    elif v == "cta":
        d.rounded_rectangle([x, top, x + 1180, top + 104], 18, fill=(14, 18, 27),
                            outline=(32, 42, 60), width=2)
        d.text((x + 40, top + 30), "github.com/kcn771105/bambu-smart-tuner",
               font=font(36, True), fill=(143, 180, 255))
        d.text((x, top + 132), "主页自取 · 有问题直接留言", font=font(32), fill=DIM)

    d.text((140, H - 64), "Bambu Smart Tuner  v1.3", font=font(26), fill=(78, 90, 108))
    return img


def subtitle(img: Image.Image, text: str) -> Image.Image:
    img = img.copy()
    d = ImageDraw.Draw(img)
    f = font(38)
    lines = wrap(d, text, f, W - 420)
    band_h = 40 + len(lines) * 54
    d.rounded_rectangle([150, H - 110 - band_h, W - 150, H - 96], 18,
                        fill=(6, 8, 13))
    yy = H - 110 - band_h + 18
    for ln in lines:
        wpx = d.textlength(ln, font=f)
        d.text(((W - wpx) / 2, yy), ln, font=f, fill=(228, 234, 244))
        yy += 54
    return img


# ---------- 配音 ----------
def tts_edge(text: str, voice: str, dst: str) -> bool:
    try:
        import edge_tts  # type: ignore
    except Exception:
        return False
    async def go() -> None:
        await edge_tts.Communicate(text, voice, rate="+8%", pitch="-2Hz").save(dst)
    try:
        asyncio.run(go())
        return os.path.exists(dst) and os.path.getsize(dst) > 2000
    except Exception as exc:  # 无网络/服务不可用
        print("edge-tts 失败：%s" % exc)
        return False


def tts_sapi(text: str, dst: str) -> bool:
    txt = dst + ".txt"
    with open(txt, "w", encoding="utf-8-sig") as fh:
        fh.write(text)
    ps = ("Add-Type -AssemblyName System.Speech;"
          "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
          "$s.SelectVoice('Microsoft Huihui Desktop');$s.Rate=1;"
          "$s.SetOutputToWaveFile('%s');$s.Speak([IO.File]::ReadAllText('%s',"
          "[Text.Encoding]::UTF8));$s.Dispose()" % (dst.replace("'", "''"), txt.replace("'", "''")))
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                       capture_output=True, text=True)
    return r.returncode == 0 and os.path.exists(dst)


def duration(path: str) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        with wave.open(path) as fh:
            return fh.getnframes() / float(fh.getframerate())


# ---------- 合成 ----------
def segment(png: str, audio: str, dur: float, dst: str) -> None:
    """静帧 + 缓慢推近（1.0 → 1.045），配音铺满该段。"""
    frames = max(2, int(round(dur * 30)))
    vf = ("scale=%d:-1,zoompan=z='min(1.045,1+0.045*on/%d)':x='iw/2-(iw/zoom/2)':"
          "y='ih/2-(ih/zoom/2)':d=%d:s=%dx%d:fps=30,format=yuv420p"
          % (W * 1.12, frames, frames, W, H))
    cmd = ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", png,
           "-i", audio, "-t", "%.3f" % dur, "-vf", vf,
           "-af", "afade=t=in:st=0:d=0.12,afade=t=out:st=%.2f:d=0.18,"
                  "loudnorm=I=-16:TP=-1.5:LRA=11" % max(0.2, dur - 0.2),
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
           "-shortest", dst]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-800:])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="yunjian")
    ap.add_argument("--gap", type=float, default=0.28)
    args = ap.parse_args()

    voices = {"yunjian": "zh-CN-YunjianNeural",      # 体育解说腔，最接近「曼波」那种冲
              "yunxi": "zh-CN-YunxiNeural",          # 年轻男声，稳
              "yunyang": "zh-CN-YunyangNeural"}      # 新闻播报
    voice = voices.get(args.voice, args.voice)

    for p in (OUT, WORK):
        os.makedirs(p, exist_ok=True)

    segs, total = [], 0.0
    for i, shot in enumerate(SHOTS, 1):
        key = "%02d_%s" % (i, shot["v"])
        wav = os.path.join(WORK, key + ".wav")
        mp3 = os.path.join(WORK, key + ".mp3")
        if tts_edge(shot["say"], voice, mp3):
            raw = mp3
        elif tts_sapi(shot["say"], wav):
            raw = wav
        else:
            raise RuntimeError("配音合成失败：%s" % shot["say"])

        speech = duration(raw)
        dur = round(speech + args.gap, 3)

        png = os.path.join(WORK, key + ".png")
        subtitle(card(shot), shot["say"]).save(png)

        seg = os.path.join(WORK, key + ".mp4")
        segment(png, raw, dur, seg)
        segs.append(seg)
        total += dur
        print("  %-12s 配音 %5.2fs  成片 %5.2fs" % (key, speech, dur))

    lst = os.path.join(WORK, "list.txt")
    with open(lst, "w", encoding="utf-8", newline="\n") as fh:
        for s in segs:
            fh.write("file '%s'\n" % s.replace("\\", "/"))
    final = os.path.join(OUT, "BST-v1.3-横屏.mp4")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
                        "-i", lst, "-c", "copy", "-movflags", "+faststart", final],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-800:])

    meta = dict(voice=voice, total=round(total, 2), shots=[s["v"] for s in SHOTS])
    with open(os.path.join(OUT, "info.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(meta, ensure_ascii=False, indent=2))
    print("成片：%s  %.2f 秒" % (final, total))
    return 0


if __name__ == "__main__":
    sys.exit(main())
