# -*- coding: utf-8 -*-
"""真实字体 + 逐页签：哪些表还有列装不下、有没有横向滚动兜底。"""
import os
import sys
import time

os.environ["QT_QPA_PLATFORM"] = "windows"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RULES = os.path.join(ROOT, "rules", "BambuRules.json")

from PySide6.QtWidgets import QApplication, QTreeWidget, QTableWidget

from core import rules_engine
from ui.main_window import MainWindow


def label(w):
    chain = []
    o = w
    while o is not None and len(chain) < 5:
        chain.append(o.objectName() or type(o).__name__)
        o = o.parentWidget()
    return " < ".join(chain)


def cells(w, c, rows):
    out = []
    for r in range(rows):
        if isinstance(w, QTableWidget):
            it = w.item(r, c)
            out.append(it.text() if it is not None else "")
        else:
            top = w.topLevelItem(r)
            if top is None:
                continue
            target = top.child(0) if top.childCount() else top
            out.append(target.text(c))
    return out


def audit(win, tag):
    bad = 0
    print(f"--- {tag} ---")
    widgets = win.findChildren(QTreeWidget) + win.findChildren(QTableWidget)
    for w in widgets:
        if not w.isVisible():
            continue
        wrap = w.wordWrap()
        ncol = w.columnCount()
        vp = w.viewport().width()
        widths = [w.columnWidth(c) for c in range(ncol)]
        total = sum(widths)
        rows = min(w.rowCount() if isinstance(w, QTableWidget) else w.topLevelItemCount(), 40)
        over = []
        for c in range(ncol):
            need = max([w.fontMetrics().horizontalAdvance(t) for t in cells(w, c, rows)] or [0])
            if widths[c] < need:
                over.append((c, widths[c], need))
        if not over:
            continue
        hmax = w.horizontalScrollBar().maximum()
        hscroll = hmax > 0 or total > vp
        tagname = "ok" if (wrap or hscroll) else "!!"
        print(f"[{tagname}] {label(w)}  vp={vp} total={total} 横滚max={hmax} 列宽={widths}")
        for c, cw, need in over:
            print(f"      列{c} {cw} < {need}px   折行={wrap} 横滚={hscroll}")
        if not (wrap or hscroll):
            bad += 1
    print(f"   无兜底截断表：{bad}")
    return bad


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "samples", "shape_tower_overhang.3mf")
    qapp = QApplication.instance() or QApplication(sys.argv)
    eng = rules_engine.build_engine(RULES)
    win = MainWindow(eng, rules_path=RULES)
    win.show()
    win.resize(1440, 960)
    qapp.processEvents()
    win.load_file(target)
    win.run_optimize(silent=True)
    qapp.processEvents()

    t0 = time.time()
    win._col_timer.stop()
    win._autosize_columns()
    win._fit_rp_columns()
    qapp.processEvents()
    print(f"列宽重算耗时 {1000 * (time.time() - t0):.0f} ms")
    print(f"窗口 {win.width()}x{win.height()}  最小 {win.minimumSizeHint().width()}x{win.minimumSizeHint().height()}")

    total_bad = audit(win, "参数对比表页")
    tabs = getattr(win, "detail_tabs", None)
    if tabs is not None:
        for i in range(tabs.count()):
            tabs.setCurrentIndex(i)
            qapp.processEvents()
            total_bad += audit(win, f"页签 {i} {tabs.tabText(i)}")
    print(f"== 合计无兜底截断：{total_bad}")


if __name__ == "__main__":
    main()
