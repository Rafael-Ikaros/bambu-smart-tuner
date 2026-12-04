# -*- coding: utf-8 -*-
"""列宽/横滚条收敛性 + 窄窗口体检。"""
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "windows"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
RULES = os.path.join(ROOT, "rules", "BambuRules.json")

from PySide6.QtWidgets import QApplication

from core import rules_engine
from ui.main_window import MainWindow


def state(win):
    t = win.table
    return (tuple(t.columnWidth(i) for i in range(7)),
            t.horizontalScrollBar().maximum(),
            t.viewport().width(),
            t.height())


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "samples", "shape_tower_overhang.3mf")
    qapp = QApplication.instance() or QApplication(sys.argv)
    eng = rules_engine.build_engine(RULES)
    win = MainWindow(eng, rules_path=RULES)
    win.show()
    qapp.processEvents()
    win.load_file(target)
    win.run_optimize(silent=True)
    qapp.processEvents()

    for w, h in ((1440, 960), (1200, 800), (1114, 703), (1040, 680), (1440, 960)):
        win.resize(w, h)
        for _ in range(12):
            qapp.processEvents()
            import time
            time.sleep(0.05)
        a = state(win)
        for _ in range(12):
            qapp.processEvents()
            import time
            time.sleep(0.05)
        b = state(win)
        stable = a == b
        print(f"{w}x{h} 列宽={a[0]} 横滚max={a[1]} 视口={a[2]} 表高={a[3]} 收敛={'yes' if stable else 'NO ' + str(b)}")
        ts = win.top_scroll
        print(f"        顶部视口高={ts.viewport().height()} 内容高={ts.widget().sizeHint().height()} 竖滚={ts.verticalScrollBar().isVisible()}"
              f"  结论卡高={win.brief_scroll.height() if win.brief_scroll.isVisible() else 'folded'}"
              f"  表格可见行≈{(win.table.height() - win.table.header().height()) // 18}")


if __name__ == "__main__":
    main()
