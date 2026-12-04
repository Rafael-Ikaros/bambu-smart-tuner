# -*- coding: utf-8 -*-
"""生成 OpenFilm 工程（film.html + pages/sNN.html），画面来自 v1.3 的十条反馈。

用法：
    python tools/make_film.py "F:/deep seek/bambu_v13_film"

配音用 _video/voice/sNN.wav（Windows SAPI 合成的 Huihui），已复制到工程 assets/vo/。
每条页面只依赖 t 画图，不自己跑动画。
"""
from __future__ import annotations

import io
import json
import os
import sys
import wave

W, H = 1080, 1920
GAP = 0.4  # 每段留白

SHOTS = [
    dict(key="s01", lines=["模型不用支撑", "它非给我加"], sub="评论区原话", color="#f2683c",
         art="""<div class="quote">「模型明明不用支撑，<br>它非给我加。」</div>
                <div class="quote-by">—— 粉丝反馈</div>"""),
    dict(key="s02", lines=["300 mm²", "30 mm"], sub="上部悬垂面积 · 最长桥接跨度", color="#2b6ef6",
         art="""<div class="stats">
                  <div class="stat"><div class="num">300<span>mm²</span></div><div class="cap">上部悬垂面积<br>不到就不加</div></div>
                  <div class="stat"><div class="num">30<span>mm</span></div><div class="cap">最长桥接跨度<br>不到就不加</div></div>
                </div>"""),
    dict(key="s03", lines=["你关着", "它就绝不动"], sub="工程里本来关着支撑 → 一个参数都不写", color="#2b6ef6",
         art="""<div class="bigzero">0</div><div class="zerocap">个支撑参数被写入</div>"""),
    dict(key="s04", lines=["你的耗材", "还是你的"], sub="料名不改 · 流量比一起写进文件", color="#2b6ef6",
         art="""<div class="chip">多彩屋petg<span>flow 0.95</span></div>
                <div class="chip-note">保存后还是这支，不会被换成通用 PLA</div>"""),
    dict(key="s05", lines=["保存后", "自己先验一遍"], sub="本机有没有这支预设 · 差多少，直接写在日志里", color="#2b6ef6",
         art="""<div class="log">
                  <div class="ln"><i>✓</i>预设「多彩屋petg」在本机找到</div>
                  <div class="ln"><i>✓</i>流量比 0.95 · 与预设一致</div>
                  <div class="ln warn"><i>!</i>不一致会逐项列出差在哪</div>
                </div>"""),
    dict(key="s06", lines=["选 P3C", "不会变成 A1"], sub="每次保存都核对工艺预设属于哪台机器", color="#2b6ef6",
         art="""<div class="pair">
                  <div class="pcard"><div class="pk">打印机</div><div class="pv">Bambu Lab P3C</div></div>
                  <div class="parrow">→</div>
                  <div class="pcard"><div class="pk">工艺预设</div><div class="pv ok">0.20mm Standard @BBL P3C</div></div>
                </div>"""),
    dict(key="s07", lines=["打印板", "用 Studio 的叫法"], sub="增稳低温打印板 · 纹理PEI · 光面PEI（高温）", color="#2b6ef6",
         art="""<div class="plates">
                  <div class="plate sel">增稳低温打印板</div>
                  <div class="plate">纹理PEI打印板</div>
                  <div class="plate">光面PEI（高温）打印板</div>
                  <div class="plate">工程材料打印板</div>
                </div>"""),
    dict(key="s08", lines=["速度优先", "59 分 → 53 分"], sub="同一个件：耗材 18.11 g → 14.92 g", color="#2b6ef6",
         art="""<div class="bars">
                  <div class="bar"><span>平衡档 59 分</span><b style="width:100%"></b></div>
                  <div class="bar"><span>速度档 53 分</span><b style="width:89%;background:#2b6ef6"></b></div>
                </div>"""),
    dict(key="s09", lines=["界面重做", "三步走"], sub="打开文件 → 核对机器和耗材 → 保存", color="#2b6ef6",
         art="""<div class="steps">
                  <div class="step"><b>1</b>打开 3mf</div>
                  <div class="step"><b>2</b>核对机器与耗材</div>
                  <div class="step"><b>3</b>保存新 3mf</div>
                </div>"""),
    dict(key="s10", lines=["开源免费", "GitHub 搜 bambu-smart-tuner"], sub="v1.3 · 396 项测试通过 · 原文件不动", color="#2b6ef6",
         art="""<div class="cta">github.com/kcn771105/bambu-smart-tuner</div>
                <div class="cta-note">主页自取 · 有问题直接留言</div>"""),
]

CSS = """
* { box-sizing: border-box }
html, body { margin: 0; padding: 0; width: __W__px; height: __H__px; overflow: hidden;
  background: #0b0e14; color: #ffffff;
  font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif; }
.bg { position: absolute; inset: 0;
  background: radial-gradient(1200px 900px at 12% 6%, rgba(43,110,246,.20), transparent 62%),
              radial-gradient(900px 700px at 92% 96%, rgba(43,110,246,.10), transparent 66%); }
.dots { position: absolute; inset: 0;
  background-image: radial-gradient(rgba(255,255,255,.05) 1px, transparent 1px);
  background-size: 46px 46px; }
.top { position: absolute; left: 80px; top: 96px; font-size: 26px; letter-spacing: .22em;
  color: #6f7c92; font-weight: 700; }
.head { position: absolute; left: 80px; top: 352px; right: 80px; }
.head .ln { display: block; font-size: 104px; line-height: 1.16; font-weight: 800;
  letter-spacing: -.02em; }
.rule { position: absolute; left: 80px; top: 690px; height: 8px; width: 0; border-radius: 4px;
  background: __COLOR__; }
.sub { position: absolute; left: 80px; top: 742px; right: 120px; font-size: 40px;
  line-height: 1.5; color: #97a3b6; }
.art { position: absolute; left: 80px; top: 940px; right: 80px; }
.foot { position: absolute; left: 80px; bottom: 96px; font-size: 28px; color: #59657a;
  letter-spacing: .06em; }
.pbar { position: absolute; left: 0; bottom: 0; height: 6px; width: 0; background: __COLOR__; opacity: .8; }

.quote { font-size: 52px; line-height: 1.55; color: #e8eef9; border-left: 8px solid #f2683c;
  padding-left: 36px; }
.quote-by { margin-top: 28px; font-size: 32px; color: #7b879b; }

.stats { display: flex; gap: 40px; }
.stat { flex: 1; background: #121724; border: 1px solid #1e2738; border-radius: 22px;
  padding: 44px 36px; }
.stat .num { font-size: 92px; font-weight: 800; letter-spacing: -.03em; }
.stat .num span { font-size: 40px; font-weight: 700; color: #7f8da0; margin-left: 8px; }
.stat .cap { margin-top: 18px; font-size: 30px; line-height: 1.5; color: #97a3b6; }

.bigzero { font-size: 300px; font-weight: 800; line-height: 1; color: #2b6ef6; }
.zerocap { margin-top: 12px; font-size: 40px; color: #c6d0e0; }

.chip { display: inline-block; font-size: 64px; font-weight: 800; padding: 26px 44px;
  border-radius: 999px; background: rgba(43,110,246,.16); border: 1px solid rgba(43,110,246,.5); }
.chip span { font-size: 32px; font-weight: 600; color: #8fb4ff; margin-left: 20px; }
.chip-note { margin-top: 30px; font-size: 34px; color: #97a3b6; }

.log { background: #0f1420; border: 1px solid #1e2738; border-radius: 20px; padding: 36px; }
.log .ln { font-size: 34px; line-height: 1.9; color: #dbe4f2; }
.log .ln i { font-style: normal; color: #35c17a; margin-right: 16px; }
.log .ln.warn i { color: #f2b33c; }

.pair { display: flex; align-items: center; gap: 28px; }
.pcard { flex: 1; background: #121724; border: 1px solid #1e2738; border-radius: 20px; padding: 34px 30px; }
.pcard .pk { font-size: 26px; color: #6f7c92; letter-spacing: .1em; }
.pcard .pv { margin-top: 14px; font-size: 36px; font-weight: 700; }
.pcard .pv.ok { color: #4d8bff; }
.parrow { font-size: 46px; color: #4a5568; }

.plates { display: flex; flex-wrap: wrap; gap: 18px; }
.plate { font-size: 36px; padding: 22px 32px; border-radius: 16px;
  background: #121724; border: 1px solid #1e2738; color: #b9c4d6; }
.plate.sel { background: rgba(43,110,246,.18); border-color: rgba(43,110,246,.55); color: #ffffff; }

.bars { display: flex; flex-direction: column; gap: 34px; }
.bar span { font-size: 32px; color: #97a3b6; }
.bar b { display: block; height: 30px; margin-top: 14px; border-radius: 8px; background: #2c3648; }

.steps { display: flex; flex-direction: column; gap: 22px; }
.step { font-size: 40px; color: #dbe4f2; background: #121724; border: 1px solid #1e2738;
  border-radius: 18px; padding: 28px 32px; }
.step b { display: inline-block; width: 54px; height: 54px; line-height: 54px; text-align: center;
  border-radius: 50%; background: #2b6ef6; font-size: 30px; margin-right: 22px; }

.cta { font-size: 44px; font-weight: 700; color: #8fb4ff; word-break: break-all; }
.cta-note { margin-top: 26px; font-size: 34px; color: #97a3b6; }
"""

JS = """
export const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const ease = (x) => { x = clamp(x); return 1 - Math.pow(1 - x, 3); };
export const at = (t, start, dur = 0.6) => ease((t - start) / dur);
export function apply(el, p, dy = 26) {
  if (!el) return;
  el.style.opacity = String(clamp(p));
  el.style.translate = '0 ' + ((1 - p) * dy).toFixed(1) + 'px';
}
export function stagger(host, t, start, step = 0.16, dur = 0.5) {
  if (!host) return;
  Array.from(host.children).forEach((el, i) => apply(el, at(t, start + i * step, dur), 20));
}
"""

PAGE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=__W__, height=__H__">
<title>__KEY__</title>
<style>__CSS__</style>
</head>
<body>
<div class="bg"></div>
<div class="dots"></div>
<div class="top">BAMBU SMART TUNER  v1.3</div>
<div class="head">__LINES__</div>
<div class="rule" id="rule"></div>
<div class="sub" id="sub">__SUB__</div>
<div class="art" id="art">__ART__</div>
<div class="foot">__KEY__ / 10</div>
<div class="pbar" id="pbar"></div>
<script type="module">
import { at, apply, stagger, clamp } from './shot.js';
const DUR = __DUR__;
window.film = {
  duration: DUR,
  frame(t) {
    const lines = document.querySelectorAll('.head .ln');
    lines.forEach((el, i) => apply(el, at(t, 0.08 + i * 0.22, 0.62), 34));
    apply(document.getElementById('sub'), at(t, 0.62, 0.6), 18);
    stagger(document.getElementById('art'), t, 0.92);
    document.getElementById('rule').style.width =
      (at(t, 0.42, 0.7) * ((DUR > 6) ? 240 : 160)).toFixed(0) + 'px';
    document.getElementById('pbar').style.width =
      (clamp(t / DUR) * __W__).toFixed(0) + 'px';
  }
};
</script>
</body>
</html>
"""


def voice_seconds(path: str) -> float:
    with wave.open(path) as fh:
        return fh.getnframes() / float(fh.getframerate())


def main() -> int:
    proj = sys.argv[1] if len(sys.argv) > 1 else "F:/deep seek/bambu_v13_film"
    pages = os.path.join(proj, "pages")
    os.makedirs(pages, exist_ok=True)
    os.makedirs(os.path.join(proj, "assets", "vo"), exist_ok=True)

    with io.open(os.path.join(pages, "shot.js"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(JS.lstrip("\n"))

    cursor, clips = 0.0, []
    for shot in SHOTS:
        wav = os.path.join(proj, "assets", "vo", shot["key"] + ".wav")
        dur = round(voice_seconds(wav) + GAP, 2)
        css = CSS.replace("__W__", str(W)).replace("__H__", str(H)).replace("__COLOR__", shot["color"])
        lines = "".join('<span class="ln">%s</span>' % ln for ln in shot["lines"])
        html = (PAGE.replace("__W__", str(W)).replace("__H__", str(H))
                .replace("__CSS__", css)
                .replace("__KEY__", shot["key"])
                .replace("__LINES__", lines)
                .replace("__SUB__", shot["sub"])
                .replace("__ART__", shot["art"])
                .replace("__DUR__", repr(dur)))
        with io.open(os.path.join(pages, shot["key"] + ".html"), "w",
                     encoding="utf-8", newline="\n") as fh:
            fh.write(html)
        clips.append(dict(key=shot["key"], at=round(cursor, 2), dur=dur))
        cursor = round(cursor + dur, 2)

    rows_pic, rows_snd = [], []
    for c in clips:
        rows_pic.append(
            '    <iframe id="%s" src="pages/%s.html" at="%s" '
            'style="left:0; top:0; width:%dpx; height:%dpx"></iframe>'
            % (c["key"], c["key"], c["at"], W, H))
        rows_snd.append(
            '    <audio id="vo_%s" src="assets/vo/%s.wav" at="%s" volume="1"></audio>'
            % (c["key"], c["key"], c["at"]))

    film = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=%d, height=%d">
<title>Bambu Smart Tuner v1.3「你们说的，我改了」</title>
<style>
  body { margin: 0; background: #0b0e14; }
</style>
</head>
<body>
  <section>
%s
  </section>
  <section>
%s
  </section>
</body>
</html>
""" % (W, H, "\n".join(rows_pic), "\n".join(rows_snd))

    with io.open(os.path.join(proj, "film.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(film)

    meta = dict(frame=[W, H], total=cursor, clips=clips)
    with io.open(os.path.join(proj, "shots.json"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(meta, ensure_ascii=False, indent=2))

    print("film.html 写好：%d 段，总长 %.2f 秒" % (len(clips), cursor))
    for c in clips:
        print("  %s  at=%6.2f  dur=%.2f" % (c["key"], c["at"], c["dur"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
