"""左侧导航与常用工具。图标随系统缩放和当前主题重新绘制。"""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QButtonGroup, QFrame, QLabel, QMenu, QToolButton, QVBoxLayout

from ui import style


PAGES = (
    ("sliders", "工作台", "调参工作台"),
    ("book", "规则库", "规则库预览"),
    ("list", "覆盖", "参数覆盖清单"),
    ("help", "说明", "使用说明"),
)
ZOOM_LEVELS = (80, 90, 100, 110, 125, 140, 160)


def _icon(name: str, color: str, size: int) -> QIcon:
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(pixmap.width() / 24, pixmap.height() / 24)
    pen = QPen(QColor(color), 1.65, Qt.PenStyle.SolidLine,
               Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    path = QPainterPath()

    def line(x1, y1, x2, y2):
        path.moveTo(x1, y1)
        path.lineTo(x2, y2)

    if name == "sliders":
        for y, x in ((5, 8), (12, 15), (19, 10)):
            line(3, y, x - 2, y)
            line(x + 2, y, 21, y)
            path.addEllipse(QPointF(x, y), 2, 2)
    elif name == "book":
        for direction in (-1, 1):
            path.moveTo(12, 6)
            path.quadTo(12 + direction * 3, 3, 12 + direction * 9, 4)
            path.lineTo(12 + direction * 9, 18)
            path.quadTo(12 + direction * 4, 17, 12, 20)
            path.closeSubpath()
    elif name == "list":
        for y in (5, 12, 19):
            path.moveTo(3, y)
            path.lineTo(5, y + 2)
            path.lineTo(8, y - 2)
            line(11, y, 21, y)
    elif name == "help":
        path.addEllipse(QRectF(3, 3, 18, 18))
        path.moveTo(9, 9)
        path.cubicTo(9.5, 5.5, 15.5, 6, 15.2, 9.5)
        path.cubicTo(15, 12, 12, 11.5, 12, 14)
        line(12, 17, 12, 17.15)
    elif name == "moon":
        path.moveTo(18.7, 15.3)
        path.cubicTo(12, 17.7, 6.7, 11.7, 9.3, 5.1)
        path.cubicTo(5, 6.6, 2.9, 11, 4.6, 15.6)
        path.cubicTo(7, 21.7, 15.6, 22.2, 18.7, 15.3)
    elif name == "sun":
        path.addEllipse(QPointF(12, 12), 4, 4)
        for x, y in ((0, 1), (1, 0), (0.71, 0.71), (-0.71, 0.71)):
            for sign in (-1, 1):
                line(12 + sign * x * 7, 12 + sign * y * 7,
                     12 + sign * x * 9.5, 12 + sign * y * 9.5)
    elif name == "cup":
        path.moveTo(3, 7)
        path.lineTo(16, 7)
        path.lineTo(16, 13)
        path.cubicTo(16, 19, 3, 19, 3, 13)
        path.closeSubpath()
        path.moveTo(16, 8)
        path.cubicTo(23, 6, 23, 15, 16, 14)
        line(3, 20, 18, 20)
    painter.drawPath(path)
    painter.end()
    pixmap.setDevicePixelRatio(2.0)
    return QIcon(pixmap)


class NavRail(QFrame):
    page_requested = Signal(int)
    theme_requested = Signal()
    zoom_requested = Signal(float)
    donate_requested = Signal()

    def __init__(self, logo_path, parent=None):
        super().__init__(parent)
        self.setObjectName("navRail")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 12, 5, 8)
        layout.setSpacing(5)
        self.logo = QLabel()
        self.logo.setAccessibleName("Bambu Smart Tuner")
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._logo = QPixmap(str(logo_path)) if logo_path else QPixmap()
        layout.addWidget(self.logo)
        layout.addSpacing(9)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons = []
        for i, (_, short, title) in enumerate(PAGES):
            btn = self._button("railPage", title)
            btn.setText(short)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setCheckable(True)
            self.group.addButton(btn, i)
            self.buttons.append(btn)
            layout.addWidget(btn)
        self.group.idClicked.connect(self.page_requested)
        self.buttons[0].setChecked(True)
        layout.addStretch()
        self.btn_theme = self._button("railTool", "切换主题")
        self.btn_theme.clicked.connect(self.theme_requested)
        layout.addWidget(self.btn_theme)
        self.btn_zoom = self._button("railTool", "界面缩放（Ctrl+= / Ctrl+- / Ctrl+0）")
        self.btn_zoom.setText("A±")
        self.btn_zoom.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.btn_zoom)
        for pct in ZOOM_LEVELS:
            action = menu.addAction(f"{pct}%")
            action.triggered.connect(lambda _, value=pct: self.zoom_requested.emit(value / 100))
        menu.addSeparator()
        menu.addAction("复位 100%").triggered.connect(lambda: self.zoom_requested.emit(1.0))
        self.btn_zoom.setMenu(menu)
        layout.addWidget(self.btn_zoom)
        self.btn_donate = self._button("railTool", "投喂作者")
        self.btn_donate.clicked.connect(self.donate_requested)
        layout.addWidget(self.btn_donate)
        self.refresh("light", 1.0)

    def _button(self, role, title):
        btn = QToolButton(self)
        btn.setObjectName(role)
        btn.setToolTip(title)
        btn.setAccessibleName(title)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        return btn

    def refresh(self, theme: str, zoom: float) -> None:
        colors = style.tokens(theme)
        self.setFixedWidth(round(66 * zoom))
        side = round(23 * zoom)
        for btn, (name, _, _) in zip(self.buttons, PAGES):
            color = colors["accent_text" if btn.isChecked() else "subtle"]
            btn.setIcon(_icon(name, color, side))
            btn.setIconSize(QSize(side, side))
            btn.setFixedHeight(round(52 * zoom))
        self.btn_theme.setIcon(_icon("sun" if theme == "dark" else "moon", colors["text_secondary"], side))
        title = "切换至浅色主题" if theme == "dark" else "切换至深色主题"
        self.btn_theme.setToolTip(title)
        self.btn_theme.setAccessibleName(title)
        self.btn_donate.setIcon(_icon("cup", colors["text_secondary"], side))
        for tool in (self.btn_theme, self.btn_zoom, self.btn_donate):
            tool.setFixedHeight(round(32 * zoom))
            tool.setIconSize(QSize(side, side))
        if not self._logo.isNull():
            size = round(34 * zoom)
            pix = self._logo.scaled(size * 2, size * 2, Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation)
            pix.setDevicePixelRatio(2)
            self.logo.setPixmap(pix)
