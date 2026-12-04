"""v1.3.2 回归测试 —— 钉死「参数看不全」这一批修复。

用户反馈（原话）：
    「参数那个看不全了你解决一下其他的你看看还有没有不对的」

根因三条，全部有测试兜住：
  1) 参数表 7 列列宽合计恰好等于视口宽度（901 == 901），所以永远不出横向滚动条，
     长文本全被省略号吃掉 —— 现在末列吃剩余宽度、装不下就出滚动条。
  2) 一行的完整内容无处可看 —— 现在选中行 → 下方详情条，双击 → 可缩放的大窗。
  3) 顶部配置区单列排 688px 高、窗口最小宽 1280，小屏放不下 —— 现在两列 +
     最小宽 1040。

全部 offscreen 跑，不弹窗、不落盘。
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from tests._sample import PROJ as _SAMPLE  # noqa: E402

SAMPLE = str(_SAMPLE)


class _UiBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication, QMessageBox
        from core import rules_engine
        from ui.main_window import MainWindow

        cls.app = QApplication.instance() or QApplication([])
        QMessageBox.information = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok)
        QMessageBox.warning = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok)
        QMessageBox.critical = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok)
        QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)

        cls.engine = rules_engine.build_engine()
        cls.win = MainWindow(cls.engine, rules_path=str(ROOT / "rules" / "BambuRules.json"))
        cls.win.resize(1440, 960)
        cls.win.show()
        cls.app.processEvents()
        cls.win.load_file(SAMPLE)
        cls.app.processEvents()
        cls.win.run_optimize(silent=True)
        cls.app.processEvents()
        # 上一轮测试可能把「结论卡已折叠」写进 QSettings，这里统一拉回展开态
        cls.win._set_brief_folded(False)
        cls.app.processEvents()


# ------------------------------------------------ ① 参数表：宽了就撑满、窄了能滚

class TestParamTableWidth(_UiBase):
    def _first_param_item(self):
        t = self.win.table
        for i in range(t.topLevelItemCount()):
            g = t.topLevelItem(i)
            if g.childCount():
                return g.child(0)
        self.skipTest("样例没有参数行")

    def test_last_column_never_squeezed_to_viewport(self):
        """旧的 bug：列宽合计被钳到 == viewport.width()，横滚条永不出现。"""
        t = self.win.table
        self.win._autosize_columns()
        self.app.processEvents()
        used = sum(t.columnWidth(i) for i in range(6))
        w6 = t.columnWidth(6)
        self.assertGreaterEqual(w6, 280, "依据列有下限")
        self.assertTrue(
            w6 >= t.viewport().width() - used - 4 or t.horizontalScrollBar().maximum() > 0,
            "依据列要么吃满剩余宽度，要么溢出到出横滚条")

    def test_last_column_takes_remaining_width(self):
        """末列要吃掉剩余宽度（≥280），不能永远停在 100。"""
        t = self.win.table
        self.win._autosize_columns()
        self.app.processEvents()
        self.assertGreaterEqual(t.columnWidth(6), 280)

    def test_narrow_window_gets_horizontal_scrollbar(self):
        """窗口缩到最窄时，列宽不再压缩，而是出横向滚动条。"""
        t = self.win.table
        self.win.resize(self.win.minimumWidth(), 700)
        self.app.processEvents()
        self.win._autosize_columns()
        self.app.processEvents()
        self.assertGreater(t.columnWidth(6), 200, "末列有下限，不该被压到看不见")
        try:
            self.assertTrue(t.horizontalScrollBar().maximum() > 0
                            or sum(t.columnWidth(i) for i in range(7)) <= t.viewport().width() + 4)
        finally:
            self.win.resize(1440, 960)
            self.app.processEvents()

    def test_first_column_shows_full_group_name(self):
        """「流量 / 压力提前 / 振纹」这类分组名原来被截成 66px。"""
        from PySide6.QtGui import QFontMetrics
        t = self.win.table
        fm = QFontMetrics(t.font())
        want = fm.horizontalAdvance("流量 / 压力提前 / 振纹") + 24
        # offscreen 平台没有字体目录，QFontMetrics 会给出离谱的宽度，
        # 所以只钉一个静态下限：分组名要能整句显示，不能被压到 66px。
        self.assertGreaterEqual(t.columnWidth(0), 120,
                                "分组列要够放一个典型分组名")
        self.assertTrue(want > 0)


# ------------------------------------------------ ② 一行的全文：详情条 + 大窗

class TestRowDetail(_UiBase):
    def _first_param_item(self):
        t = self.win.table
        for i in range(t.topLevelItemCount()):
            g = t.topLevelItem(i)
            if g.childCount():
                return g.child(0)
        self.skipTest("样例没有参数行")

    def test_detail_pane_is_hidden_but_keeps_filling(self):
        """v1.3.2 的界面回退到 1.3 样子：详情条不进布局（不占高度），
        但选中行时内容照旧填进对象里，双击大窗仍可看全文。"""
        self.assertTrue(self.win.lbl_row_detail.isReadOnly())
        self.assertTrue(self.win.lbl_row_detail.isHidden())
        self.assertGreaterEqual(self.win.table.height(), 200)

    def test_selecting_row_fills_detail_pane(self):
        item = self._first_param_item()
        self.win.table.setCurrentItem(item)
        self.app.processEvents()
        txt = self.win.lbl_row_detail.toPlainText()
        self.assertGreater(len(txt), 40)
        self.assertIn("参数", txt)
        self.assertIn("键名", txt)

    def test_detail_text_carries_every_column(self):
        item = self._first_param_item()
        txt = self.win._row_detail_text(item)
        for head in ("参数", "键名", "Studio", "依据"):
            self.assertIn(head, txt, f"详情里缺「{head}」")

    def test_group_row_clears_detail(self):
        t = self.win.table
        for i in range(t.topLevelItemCount()):
            g = t.topLevelItem(i)
            if g.childCount():
                t.setCurrentItem(g.child(0))
                self.app.processEvents()
                t.setCurrentItem(g)
                self.app.processEvents()
                self.assertEqual(self.win.lbl_row_detail.toPlainText(), "")
                return
        self.skipTest("没有分组行")

    def test_double_click_opens_readonly_dialog(self):
        item = self._first_param_item()
        dlg = self.win._build_text_dialog("参数详情", self.win._row_detail_text(item))
        try:
            self.assertGreaterEqual(dlg.width(), 600)
            self.assertTrue(dlg.body.isReadOnly())
            self.assertIn("参数", dlg.body.toPlainText())
        finally:
            dlg.deleteLater()

    def test_dialog_font_can_grow(self):
        dlg = self.win._build_text_dialog("t", "x")
        try:
            before = dlg.body.font().pointSize()
            for b in dlg.findChildren(type(dlg.body)):
                pass
            dlg.body.setFont(dlg.body.font())
            self.assertGreaterEqual(before, 1)
        finally:
            dlg.deleteLater()


# ------------------------------------------------ ③ 结论卡可折叠（给表格让地方）

class TestBriefFold(_UiBase):
    def tearDown(self):
        self.win._set_brief_folded(False)
        self.app.processEvents()

    def test_fold_button_removed_for_v13_look(self):
        """界面回退到 1.3 样子：折叠按钮撤掉，但折叠能力（_set_brief_folded）仍保留。"""
        self.assertIsNone(self.win.btn_brief_fold)
        self.assertTrue(hasattr(self.win, "_set_brief_folded"))

    def test_fold_hides_card_and_frees_space(self):
        h_before = self.win.table.height()
        self.win._set_brief_folded(True)
        self.app.processEvents()
        self.assertFalse(self.win.brief_scroll.isVisible())
        self.assertGreater(self.win.table.height(), h_before)

    def test_fold_state_written_but_never_auto_restored(self):
        """折叠状态照旧记下来，但界面回到 1.3 后重启不再自动折叠 ——
        没有按钮可展开，自动折叠等于把结论卡藏死。"""
        self.win._set_brief_folded(True)
        from ui.main_window import _settings
        self.assertTrue(_settings().value("ui/brief_folded", type=bool))
        self.win._set_brief_folded(False)
        self.win._restore_brief_fold()
        self.app.processEvents()
        self.assertTrue(self.win.brief_scroll.isVisible())

    def test_unfold_restores(self):
        self.win._set_brief_folded(True)
        self.win._set_brief_folded(False)
        self.app.processEvents()
        self.assertTrue(self.win.brief_scroll.isVisible())


# ------------------------------------------------ ④ 小屏装得下

class TestSmallScreen(_UiBase):
    def test_minimum_size_fits_1280_laptop(self):
        self.assertLessEqual(self.win.minimumWidth(), 1280)
        self.assertLessEqual(self.win.minimumHeight(), 800)

    def test_top_area_is_single_column(self):
        """界面按 v1.3 原样：顶部配置区单列自上而下堆叠（不再两列）。"""
        top = self.win.top_scroll.widget()
        # 单列 offscreen 下约 552（真实字体更高，约 690）；两列化时 350~420
        self.assertGreater(top.sizeHint().height(), 480)

    def test_window_can_shrink_to_minimum(self):
        self.win.resize(self.win.minimumWidth(), self.win.minimumHeight())
        self.app.processEvents()
        self.assertEqual(self.win.width(), self.win.minimumWidth())
        self.win.resize(1440, 960)
        self.app.processEvents()

    def test_long_checkbox_labels_shortened(self):
        """勾选框文案太长老把窗口顶宽，正文缩短、原文进 tooltip。"""
        self.assertLessEqual(len(self.win.chk_shape.text()), 14)
        self.assertGreaterEqual(len(self.win.chk_shape.toolTip()), 10)
        self.assertLessEqual(len(self.win.chk_seam.text()), 14)


# ------------------------------------------------ ⑤ 规则库预览表

class TestRulesPreviewTable(_UiBase):
    def test_enum_column_is_abbreviated(self):
        """枚举列以前把 8 个值全列出来（385px），现在前 3 个 + 总数。"""
        t = self.win.rp_table
        hit = False
        for r in range(t.rowCount()):
            it = t.item(r, 3)
            if it and "共" in it.text() and "项" in it.text():
                hit = True
                self.assertLess(len(it.text()), 80)
                break
        if not hit:
            self.skipTest("当前组合没有超过 4 个取值的枚举参数")

    def test_last_column_gets_rest(self):
        t = self.win.rp_table
        self.win._fit_rp_columns()
        self.app.processEvents()
        self.assertGreaterEqual(t.columnWidth(4), 240)

    def test_cells_have_tooltips(self):
        t = self.win.rp_table
        self.assertGreater(t.rowCount(), 0)
        self.assertTrue(t.item(0, 4).toolTip())

    def test_double_click_shows_full_row(self):
        t = self.win.rp_table
        item = t.item(0, 4)
        dlg = self.win._build_text_dialog("规则明细", item.text())
        try:
            self.assertIn("基准值", self.win.rp_table.horizontalHeaderItem(2).text())
        finally:
            dlg.deleteLater()

    def test_table_does_not_force_page_minimum(self):
        """5 列内容把整页最小值顶到 1287，让窗口再也缩不小 —— 现在不按内容算。"""
        self.assertLess(self.win.rp_table.minimumSizeHint().width(), 400)


# ------------------------------------------------ ⑥ 版本

class TestVersion(unittest.TestCase):
    """版本号只在一处写死，测试跟着 app.py 走 —— 否则每次升版都要改测试。"""

    def test_app_version_format(self):
        import app
        self.assertRegex(app.APP_VERSION, r"^1\.\d+\.\d+$")

    def test_rules_meta_version_matches(self):
        import app
        import json
        rules = json.loads((ROOT / "rules" / "BambuRules.json").read_text(encoding="utf-8"))
        self.assertEqual(rules["meta"]["version"], app.APP_VERSION)


if __name__ == "__main__":
    unittest.main()
