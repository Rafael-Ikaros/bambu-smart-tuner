"""方案 A 工作台集成测试，使用仓库样例与真实 Qt 控件。"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QPoint, QPointF, QRect, QSettings, Qt
from PySide6.QtGui import QColor, QPalette, QTextDocument, QWheelEvent
from PySide6.QtWidgets import QApplication, QComboBox, QMessageBox, QPushButton, QStyle, QStyleOptionButton

from core import rules_engine, safety
from tests._qt import dispose_window
from tests._sample import BUNDLED
from ui import main_window, preferences, style
from ui.widgets.no_wheel_combo import NoWheelComboBox


RULES = Path(__file__).resolve().parents[1] / "rules" / "BambuRules.json"


@pytest.fixture
def workbench(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    previous_qss = app.styleSheet()
    previous_palette = app.palette()
    previous_font = app.font()
    previous_theme = app.property("uiTheme") or "light"
    settings_path = tmp_path / "ui.ini"

    def temporary_settings():
        return QSettings(str(settings_path), QSettings.Format.IniFormat)

    monkeypatch.setattr(main_window, "_settings", temporary_settings)
    monkeypatch.setattr(preferences, "settings", temporary_settings)
    windows = []

    def create(*, load=False):
        window = main_window.MainWindow(rules_engine.build_engine(RULES), rules_path=RULES)
        windows.append(window)
        window.resize(1440, 960)
        window.show()
        app.processEvents()
        if load:
            window.load_file(BUNDLED)
            window.run_optimize(silent=True)
            app.processEvents()
            assert window.project is not None and window.result is not None
        return window

    yield app, create, temporary_settings
    for window in windows:
        dispose_window(window)
    style.apply_theme(app, theme=previous_theme)
    app.setStyleSheet(previous_qss)
    app.setPalette(previous_palette)
    app.setFont(previous_font)


def _window_rect(window, widget):
    return QRect(widget.mapTo(window, QPoint()), widget.size())


def _as_plain_text(html):
    document = QTextDocument()
    document.setHtml(html)
    return document.toPlainText()


def test_checkbox_renders_a_tick_and_an_unchecked_outline_in_both_themes(workbench):
    app, create, _ = workbench
    window = create()
    check = window.chk_writable
    for theme in ("light", "dark"):
        window._set_theme(theme)
        colors = style.tokens(theme)
        for checked in (True, False):
            check.setChecked(checked)
            app.processEvents()
            option = QStyleOptionButton()
            check.initStyleOption(option)
            rect = check.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, option, check)
            image = check.grab(rect).toImage()
            pixels = {image.pixelColor(x, y).name().upper()
                      for y in range(image.height()) for x in range(image.width())}
            if checked:
                inner = {image.pixelColor(x, y).name().upper()
                         for y in range(image.height() // 4, 3 * image.height() // 4)
                         for x in range(image.width() // 4, 3 * image.width() // 4)}
                assert colors["accent"] in inner and colors["on_accent"] in inner
            else:
                assert colors["border_strong"] in pixels and colors["surface"] in pixels


def test_saved_values_and_verification_belong_to_the_loaded_project(workbench, tmp_path, monkeypatch):
    _, create, _ = workbench
    window = create(load=True)
    monkeypatch.setattr(QMessageBox, "information", lambda *args: QMessageBox.StandardButton.Ok)
    window.radios["speed"].click()
    expected = window.result.write_values.copy()
    output = tmp_path / "speed.3mf"
    window.ed_out.setText(str(output))
    window.btn_save.click()
    assert window.last_output == output
    assert safety.self_check(output, expected) == []
    assert window.detail_tabs.currentWidget() is window.verify_page
    assert window.verify_tree.topLevelItemCount() >= len(expected)

    window.load_file(BUNDLED.with_name("shape_tower_overhang.3mf"))
    assert window.last_output is None and window.result is not None
    assert window.detail_tabs.currentIndex() == 0
    assert window.verify_tree.topLevelItemCount() == 0
    assert not window.btn_slice.isEnabled()


def test_conclusion_height_stabilizes_after_layout(workbench):
    app, create, _ = workbench
    window = create(load=True)
    window._set_brief_folded(False)
    app.processEvents()
    heights = []
    for _ in range(4):
        window._fit_brief()
        app.processEvents()
        heights.append(window.lbl_brief.height())
    assert len(set(heights)) == 1


def test_theme_zoom_and_state_persist(workbench):
    app, create, settings = workbench
    window = create(load=True)
    assert window._ui_theme == "light"
    assert window.result.write_values
    original_write_values = dict(window.result.write_values)
    original_project = window.project
    original_brief = _as_plain_text(window.lbl_brief.text())
    original_rule_count = window.rp_table.rowCount()
    assert original_rule_count > 0
    window.on_audit_current()
    original_coverage = window.lbl_cov_top.text()
    base_size = window.btn_save.sizeHint()

    window.btn_theme.click()
    assert window._ui_theme == "dark"
    window._set_ui_zoom(1.4)
    app.processEvents()
    light = style.tokens("light")
    dark = style.tokens("dark")
    assert light["text"] != dark["text"]
    assert app.palette().color(QPalette.ColorRole.WindowText) == QColor(dark["text"])
    assert window.btn_save.sizeHint().height() > base_size.height()
    assert dark["surface_alt"].lower() in window.help_browser.toHtml().lower()
    assert dark["surface_alt"].lower() in window.cov_note.toHtml().lower()
    assert window.project is original_project
    assert window.result.write_values == original_write_values
    assert _as_plain_text(window.lbl_brief.text()) == original_brief
    assert window.rp_table.rowCount() == original_rule_count
    assert window.lbl_cov_top.text() == original_coverage
    assert settings().value("ui/theme") == "dark"
    assert settings().value("ui/zoom", type=float) == pytest.approx(1.4)

    window.close()
    restored = create()
    assert restored._ui_theme == "dark"
    assert restored._ui_zoom == pytest.approx(1.4)
    restored.btn_theme.click()
    assert app.palette().color(QPalette.ColorRole.WindowText) == QColor(light["text"])
    assert light["surface_alt"].lower() in restored.help_browser.toHtml().lower()
    assert restored.btn_save.sizeHint().height() > base_size.height()


def test_navigation_switches_all_four_pages(workbench):
    app, create, _ = workbench
    window = create(load=True)
    window.resize(1040, 680)
    app.processEvents()
    pages = (window.work_splitter, window.rp_table, window.cov_tree, window.help_browser)
    assert window.pages.count() == len(pages)
    for index in (1, 2, 3, 0):
        button = window.nav_rail.buttons[index]
        button.click()
        app.processEvents()
        assert window.pages.currentIndex() == index
        assert [nav.isChecked() for nav in window.nav_rail.buttons] == [
            i == index for i in range(len(pages))
        ]
        assert pages[index].isVisible()
        assert window.rect().contains(_window_rect(window, pages[index]))
        assert not any(pane.isVisible() for i, pane in enumerate(pages) if i != index)


def test_advanced_counts_and_wheel_protection(workbench):
    app, create, _ = workbench
    window = create()
    section = window.advanced_sections["environment"]
    assert section.content.isHidden() and section.badge.isHidden()
    section.toggle.click()
    app.processEvents()
    assert section.content.isVisible()
    assert all(isinstance(combo, NoWheelComboBox)
               for combo in window.config_scroll.findChildren(QComboBox))

    window.ed_room.setText("23")
    window.cmb_fan.setCurrentIndex(window.cmb_fan.findData(0))
    assert section.badge.text() == "已改 2 项"
    window.cmb_fan.setFocus()
    position = QPointF(window.cmb_fan.rect().center())
    event = QWheelEvent(position, QPointF(window.cmb_fan.mapToGlobal(position.toPoint())),
                        QPoint(), QPoint(0, 120), Qt.MouseButton.NoButton,
                        Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.ScrollUpdate, False)
    QApplication.sendEvent(window.cmb_fan, event)
    assert window.cmb_fan.currentData() == 0
    assert not event.isAccepted()

    section.toggle.click()
    assert section.content.isHidden() and section.badge.isVisible()
    window.ed_room.clear()
    window.cmb_fan.setCurrentIndex(0)
    assert section.badge.isHidden()


def test_log_drawer_folds_counts_copies_and_clears(workbench):
    app, create, _ = workbench
    window = create()
    drawer = window.log_drawer
    drawer.clear()
    assert drawer.body.isHidden()
    window._log("一条提示")
    window._log("一条警告\n后续说明", "warn")
    window._log("最后一条是错误", "err")
    app.processEvents()
    assert "1" in drawer.warning_badge.text()
    assert "1" in drawer.error_badge.text()
    assert "最后一条是错误" in drawer.preview.text()
    assert drawer.body.isHidden()
    drawer.toggle_button.click()
    assert drawer.log_view.isVisible() and drawer.log_view.isReadOnly()
    clipboard = app.clipboard()
    previous_text = clipboard.text()
    try:
        next(button for button in drawer.findChildren(QPushButton)
             if button.text() == "复制日志").click()
        assert clipboard.text() == drawer.log_view.toPlainText()
        assert all(text in clipboard.text() for text in
                   ("一条提示", "一条警告", "后续说明", "最后一条是错误"))
    finally:
        clipboard.setText(previous_text)
    next(button for button in drawer.findChildren(QPushButton)
         if button.text() == "清空日志").click()
    assert not drawer.log_view.toPlainText()
    assert "0" in drawer.warning_badge.text() and "0" in drawer.error_badge.text()
    drawer.toggle_button.click()
    assert drawer.body.isHidden()


@pytest.mark.parametrize(("width", "height"), [(1440, 960), (1280, 800), (1040, 680)])
def test_workbench_fits_window_and_actions_stay_visible(workbench, width, height):
    app, create, _ = workbench
    window = create(load=True)
    window.resize(width, height)
    app.processEvents()
    assert (window.width(), window.height()) == (width, height)
    assert 340 <= window.config_panel.width() <= 460
    assert window.result_panel.width() > window.config_panel.width()
    assert window.table.viewport().height() > 0
    scroll = window.config_scroll.verticalScrollBar()
    for section in window.advanced_sections.values():
        section.set_expanded(True)
    app.processEvents()
    assert scroll.maximum() > 0
    for position in (0, scroll.maximum()):
        scroll.setValue(position)
        app.processEvents()
        for button in (window.btn_save, window.btn_run, window.btn_report, window.btn_open_dir):
            assert button.isVisible()
            assert window.rect().contains(_window_rect(window, button))
            assert button.fontMetrics().horizontalAdvance(button.text()) <= button.contentsRect().width()
