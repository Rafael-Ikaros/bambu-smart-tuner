"""Compact summary of the latest optimization."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from core import thermal


def _setting(values: dict, key: str) -> str:
    value = values.get(key)
    if isinstance(value, (list, tuple)):
        value = value[0] if value else None
    if value is None or value == "":
        return "—"
    return f"{value:g}" if isinstance(value, float) else str(value)


class KpiBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(6)
        self.cards = []
        self.titles = []
        self.values = []
        self._columns = 0
        for title in ("模式与预计时长", "写入项数", "热床与风速", "风险提示"):
            card = QFrame()
            card.setObjectName("kpiCard")
            layout = QVBoxLayout(card)
            layout.setContentsMargins(10, 6, 10, 6)
            layout.setSpacing(2)
            caption = QLabel(title)
            caption.setObjectName("kpiTitle")
            caption.setWordWrap(True)
            value = QLabel("—")
            value.setObjectName("kpiValue")
            value.setTextFormat(Qt.TextFormat.PlainText)
            value.setWordWrap(True)
            value.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            layout.addWidget(caption)
            layout.addWidget(value, 1)
            self.cards.append(card)
            self.titles.append(caption)
            self.values.append(value)
        self.summary, self.writes, self.thermal, self.risks = self.values
        self.summary.setObjectName("kpiSummary")
        self.summary.setAccessibleName("模式与预计时长")
        self.set_result(None)
        self._reflow(4)

    def set_result(self, result, warnings=()) -> None:
        if result is None:
            self.summary.setText("改动 — 项 · 时长 —")
            self.summary.setToolTip("")
            self.writes.setText("—")
            self.thermal.setText("—")
            self.thermal.setToolTip("")
        else:
            changed = result.changed_count
            duration = f"{result.time.delta_pct:+.1f}%" if result.time else "—"
            self.summary.setText(f"{result.mode_label} · {duration}\n改动 {changed} 项")
            self.summary.setToolTip(result.time.text if result.time else "")
            self.writes.setText(f"{len(result.write_values)} 项")
            values = result.values
            plate = thermal.bed_type_of(values)
            bed = _setting(values, thermal.plate_temp_key(plate))
            fan_min = _setting(values, "fan_min_speed")
            fan_max = _setting(values, "fan_max_speed")
            bed_text = "—" if bed == "—" else f"{bed} °C"
            fan_text = "—" if fan_min == fan_max == "—" else f"{fan_min}–{fan_max}%"
            self.thermal.setText(f"{bed_text}\n{fan_text}")
            self.thermal.setToolTip(f"{thermal.plate_label(plate)}：{bed_text}\n风扇下限–上限：{fan_text}")
        alerts = list(dict.fromkeys([*warnings, *(result.warnings if result else [])]))
        self.risks.setText(f"{len(alerts)} 项" if result is not None or alerts else "—")
        self.risks.setToolTip("\n".join(alerts))
        name = "kpiRisk" if alerts else "kpiValue"
        if self.risks.objectName() != name:
            self.risks.setObjectName(name)
            self.risks.style().unpolish(self.risks)
            self.risks.style().polish(self.risks)

    def resizeEvent(self, event) -> None:       # noqa: N802 - Qt API
        super().resizeEvent(event)
        minimum_cards = sum(label.fontMetrics().horizontalAdvance(label.text()) + 22
                            for label in self.titles)
        fits = self.width() >= minimum_cards + 3 * self.grid.spacing()
        self._reflow(4 if fits else 2)

    def _reflow(self, columns: int) -> None:
        if self._columns == columns:
            return
        self._columns = columns
        for card in self.cards:
            self.grid.removeWidget(card)
        for column in range(len(self.cards)):
            stretch = (3 if column == 0 and columns == 4 else 2) if column < columns else 0
            self.grid.setColumnStretch(column, stretch)
        for i, card in enumerate(self.cards):
            self.grid.addWidget(card, i // columns, i % columns)
