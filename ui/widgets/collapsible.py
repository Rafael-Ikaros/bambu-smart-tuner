"""Compact accordion section with a live change count."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QToolButton, QVBoxLayout, QWidget


class CollapsibleSection(QFrame):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("collapsibleSection")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.toggle = QToolButton()
        self.toggle.setObjectName("accordionToggle")
        self.toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.toggle.setText(title)
        self.toggle.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.toggle.setCheckable(True)
        row.addWidget(self.toggle)
        self.badge = QLabel()
        self.badge.setObjectName("changeBadge")
        self.badge.hide()
        row.addWidget(self.badge)
        layout.addLayout(row)

        self.content = QWidget()
        self.body = QVBoxLayout(self.content)
        self.body.setContentsMargins(2, 2, 2, 8)
        self.body.setSpacing(7)
        layout.addWidget(self.content)
        self.toggle.toggled.connect(self._show_content)
        self._show_content(False)

    def set_expanded(self, expanded: bool) -> None:
        self.toggle.setChecked(expanded)

    def _show_content(self, expanded: bool) -> None:
        self.content.setVisible(expanded)
        self.toggle.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)

    def set_change_count(self, count: int) -> None:
        text = f"已改 {count} 项" if count else ""
        self.badge.setText(text)
        self.badge.setVisible(bool(count))
        self.toggle.setAccessibleDescription(text)
