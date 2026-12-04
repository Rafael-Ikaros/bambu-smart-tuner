"""界面外观：一份 QSS + 少量字体设置。

v1.3 起不再走「工程师控制台」风格：底色调成偏暖的浅灰蓝，卡片圆角放大、
标题降成小字标签、主要动作只有一个蓝色按钮，其余按键是浅色次级按钮，
输入框加高到 34px 左右，一屏里能看清「先干什么、再干什么」。
"""

from __future__ import annotations

import re

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

ACCENT = "#2b6ef6"
ACCENT_DARK = "#1c56d4"
ACCENT_SOFT = "#eaf1ff"
SURFACE = "#ffffff"
BG = "#f4f6fb"
BORDER = "#e3e8f0"
TEXT = "#1b2333"
SUBTLE = "#6b7688"

QSS = f"""
QWidget {{
    background: {BG};
    color: {TEXT};
    font-size: 14px;
}}
QMainWindow, QDialog {{ background: {BG}; }}

/* ---------- 页签：像浏览器标签，选中项压在白底上 ---------- */
QTabWidget::pane {{
    border: 1px solid {BORDER};
    border-radius: 14px;
    background: {SURFACE};
    top: -1px;
}}
QTabBar {{ background: transparent; }}
QTabBar::tab {{
    background: transparent;
    padding: 10px 22px;
    margin-right: 4px;
    margin-bottom: 1px;
    border: 1px solid transparent;
    border-top-left-radius: 12px;
    border-top-right-radius: 12px;
    color: {SUBTLE};
    font-size: 14px;
}}
QTabBar::tab:selected {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-bottom-color: {SURFACE};
    color: {ACCENT};
    font-weight: 700;
}}
QTabBar::tab:hover:!selected {{ color: {TEXT}; background: #eef1f7; }}

/* ---------- 卡片（QGroupBox）：标题当小标签用 ---------- */
QGroupBox {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 14px;
    margin-top: 20px;
    padding: 18px 14px 14px 14px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 14px;
    padding: 2px 10px;
    color: {SUBTLE};
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 9px;
    font-size: 12px;
    font-weight: 700;
}}

/* ---------- 文字层级 ---------- */
QLabel {{ background: transparent; }}
QLabel#h1 {{ font-size: 22px; font-weight: 800; color: {TEXT}; }}
QLabel#h2 {{ font-size: 16px; font-weight: 700; color: {TEXT}; }}
QLabel#sub {{ font-size: 13px; color: {SUBTLE}; }}
QLabel#muted {{ color: {SUBTLE}; }}
QLabel#step {{
    background: {ACCENT_SOFT};
    border: 1px solid #cfdcff;
    border-radius: 11px;
    color: {ACCENT_DARK};
    font-size: 13px;
    font-weight: 600;
    padding: 4px 12px;
}}
QLabel#warn {{
    background: #fff7e8;
    border: 1px solid #ffdca8;
    border-radius: 10px;
    color: #9a5b00;
    padding: 8px 10px;
}}
QLabel#ok {{
    background: #e9fbf1;
    border: 1px solid #a9ebc8;
    border-radius: 10px;
    color: #0a7a4a;
    padding: 8px 10px;
}}
QLabel#pill {{
    background: {ACCENT_SOFT};
    border: 1px solid #cfdcff;
    border-radius: 12px;
    color: {ACCENT_DARK};
    font-weight: 600;
    padding: 4px 12px;
}}

/* ---------- 输入控件：统一高度，聚焦时蓝框 ---------- */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background: {SURFACE};
    border: 1px solid #d7deea;
    border-radius: 10px;
    padding: 7px 10px;
    min-height: 20px;
    selection-background-color: #cbdcff;
    selection-color: {TEXT};
}}
QLineEdit:hover, QComboBox:hover {{ border-color: #c2cde0; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 1px solid {ACCENT};
    background: #fdfdff;
}}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled {{
    background: #f3f5f9; color: #9aa4b2; border-color: {BORDER};
}}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 4px;
    selection-background-color: {ACCENT_SOFT};
    selection-color: {ACCENT_DARK};
    outline: none;
}}

/* ---------- 按钮：只有 primary 是实心蓝 ---------- */
QPushButton {{
    background: {SURFACE};
    border: 1px solid #d7deea;
    border-radius: 10px;
    padding: 8px 16px;
    color: {TEXT};
}}
QPushButton:hover {{ background: #f4f7ff; border-color: #c2cde0; }}
QPushButton:pressed {{ background: #e9eefb; }}
QPushButton:disabled {{ color: #a4adbd; background: #f7f8fb; border-color: {BORDER}; }}
QPushButton#primary {{
    background: {ACCENT};
    border: 1px solid {ACCENT};
    color: #ffffff;
    font-size: 15px;
    font-weight: 700;
    padding: 10px 26px;
}}
QPushButton#primary:hover {{ background: {ACCENT_DARK}; border-color: {ACCENT_DARK}; }}
QPushButton#primary:disabled {{ background: #bfd2f8; border-color: #bfd2f8; color: #ffffff; }}
QPushButton#soft {{
    background: {ACCENT_SOFT};
    border: 1px solid #cfdcff;
    color: {ACCENT_DARK};
}}
QPushButton#soft:hover {{ background: #dfe9ff; }}
QPushButton#link {{
    border: none;
    background: transparent;
    color: {ACCENT};
    padding: 2px 4px;
}}

QRadioButton {{ padding: 5px 4px; background: transparent; spacing: 8px; }}
QCheckBox {{ background: transparent; spacing: 8px; }}

/* ---------- 表格 / 文本 ---------- */
QTreeWidget, QTableWidget, QListWidget {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 12px;
    gridline-color: #f1f4f9;
    alternate-background-color: #fbfcfe;
    selection-background-color: {ACCENT_SOFT};
    selection-color: {TEXT};
    outline: none;
}}
QTreeWidget::item, QTableWidget::item {{ padding: 5px 3px; }}
QHeaderView::section {{
    background: #f7f9fd;
    border: none;
    border-bottom: 1px solid {BORDER};
    border-right: 1px solid #f1f4f9;
    padding: 8px 10px;
    color: #55617a;
    font-weight: 700;
}}
QTableCornerButton::section {{ background: #f7f9fd; border: none; }}

QTextEdit, QPlainTextEdit, QTextBrowser {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 12px;
    padding: 8px;
}}
/* 参数表下方的详情条：比正文小一号、浅底色，不抢表格的高度 */
QPlainTextEdit#rowdetail {{
    background: #f8fafd;
    border: 1px solid {BORDER};
    border-radius: 10px;
    padding: 6px 9px;
    color: #37425a;
}}

/* ---------- 滚动条：细、无箭头 ---------- */
QScrollBar:vertical {{ background: transparent; width: 11px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #cfd7e4; border-radius: 5px; min-height: 32px; }}
QScrollBar::handle:vertical:hover {{ background: #b4bfd0; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 11px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #cfd7e4; border-radius: 5px; min-width: 32px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

QSplitter::handle {{ background: transparent; }}
QSplitter::handle:horizontal {{ width: 10px; }}
QSplitter::handle:vertical {{ height: 10px; }}

QStatusBar {{ background: {BG}; color: {SUBTLE}; }}
QStatusBar::item {{ border: none; }}

QToolButton {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 10px;
    padding: 5px 12px;
    color: {SUBTLE};
}}
QToolButton:hover {{ color: {ACCENT}; border-color: #cfdcff; background: {ACCENT_SOFT}; }}

QToolTip {{
    background: #1b2333; color: #ffffff; border: none;
    padding: 6px 8px; border-radius: 8px; font-size: 13px;
}}
"""


def scaled_qss(qss: str, zoom: float) -> str:
    """按 zoom 缩放 QSS 里所有 px 数值（字号、内边距、圆角、边框）。

    v1.3.1：界面缩放只做这一件事 —— 把 QSS 里的 px 等比放大，
    布局本身交给 Qt 的 layout 去适配，所以文字和控件会一起变大，
    不会出现「字大了但按钮没变、被截一半」。
    """
    if abs(zoom - 1.0) < 1e-6:
        return qss

    def _sub(m):
        value = float(m.group(1))
        scaled = value * zoom
        if abs(scaled - round(scaled)) < 0.05:
            return f"{int(round(scaled))}px"
        return f"{scaled:.1f}px"

    return re.sub(r"(-?\d+(?:\.\d+)?)px", _sub, qss)


def apply_theme(app: QApplication, zoom: float = 1.0) -> None:
    """统一字体 + 配色。字体按 Windows 常见顺序回退。

    zoom：界面缩放（0.8~1.6）。QSS 里的 px 与基础字号一起放大。
    """
    zoom = max(0.8, min(1.6, float(zoom or 1.0)))
    for family in ("Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", "Noto Sans CJK SC"):
        f = QFont(family, 10)
        if QFont(f).exactMatch() or family == "Microsoft YaHei UI":
            app.setFont(QFont(family, max(7.0, 10.0 * zoom)))
            break
    app.setStyleSheet(scaled_qss(QSS, zoom))
