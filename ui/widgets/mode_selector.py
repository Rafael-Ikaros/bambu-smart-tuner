"""Two rows of checkable buttons for the optimisation modes."""

from PySide6.QtWidgets import QButtonGroup, QGridLayout, QPushButton, QSizePolicy, QWidget

from core import modes


_COMPACT_LABELS = {
    "strength": "强度",
    "quality": "表面质量",
    "balanced": "均衡",
    "speed": "速度",
    "draft": "草稿",
    "fine": "精细",
    "ultrafine": "超精细",
}


class _ModeButton(QPushButton):
    def __init__(self, label: str, display: str, parent=None):
        super().__init__(display, parent)
        self._label = label
        self.setAccessibleName(label)
        self.setObjectName("modePill")
        self.setCheckable(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def text(self) -> str:
        return self._label


class ModeSelector(QWidget):
    def __init__(self, engine, parent=None):
        super().__init__(parent)
        self.group = QButtonGroup(self)
        self.radios = {}
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(5)
        for i, key in enumerate(modes.MODE_UI_ORDER):
            node = engine.mode(key)
            label = node.get("label", key)
            button = _ModeButton(label, _COMPACT_LABELS.get(key, label), self)
            hint = node.get("desc") or modes.hint(key)
            button.setToolTip(f"{label}\n{hint}")
            self.group.addButton(button, i)
            self.radios[key] = button
            grid.addWidget(button, i // 4, i % 4)
        for column in range(4):
            grid.setColumnStretch(column, 1)
        self.radios["balanced"].setChecked(True)
