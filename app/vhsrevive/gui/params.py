"""Auto-generated parameter editor for a filter."""
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, QDoubleSpinBox,
                               QSpinBox, QCheckBox, QComboBox, QToolButton, QGridLayout, QFrame, QSizePolicy)

from . import theme
from ..engine.filters import CATEGORY_COLORS


class ParamRow(QWidget):
    changed = Signal(str, object)

    def __init__(self, param, value, parent=None):
        super().__init__(parent)
        self.p = param
        self._block = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 4)
        lay.setSpacing(3)
        top = QHBoxLayout()
        top.setSpacing(6)
        self.label = QLabel(param.label)
        if param.tip:
            self.label.setToolTip(param.tip)
            self.setToolTip(param.tip)
        top.addWidget(self.label, 1)
        self.editor = None
        self.slider = None
        k = param.kind
        if k in ("float", "int"):
            self.slider = QSlider(Qt.Horizontal)
            self.slider.setCursor(Qt.PointingHandCursor)
            if k == "float":
                self.scale = 1.0 / param.step
                self.spin = QDoubleSpinBox()
                dec = max(0, len(("%g" % param.step).split(".")[-1]) if "." in ("%g" % param.step) else 0)
                self.spin.setDecimals(min(dec, 3))
                self.spin.setSingleStep(param.step)
            else:
                self.scale = 1.0
                self.spin = QSpinBox()
                self.spin.setSingleStep(int(param.step) or 1)
            self.spin.setRange(param.min, param.max)
            self.spin.setFixedWidth(72)
            self.spin.setAlignment(Qt.AlignRight)
            self.slider.setRange(int(round(param.min * self.scale)), int(round(param.max * self.scale)))
            top.addWidget(self.spin)
            lay.addLayout(top)
            lay.addWidget(self.slider)
            self.slider.valueChanged.connect(self._from_slider)
            self.spin.valueChanged.connect(self._from_spin)
        elif k == "bool":
            self.editor = QCheckBox()
            self.editor.setCursor(Qt.PointingHandCursor)
            top.addWidget(self.editor)
            lay.addLayout(top)
            self.editor.toggled.connect(lambda v: self._emit(bool(v)))
        else:
            lay.addLayout(top)
            self.editor = QComboBox()
            self.editor.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            self.editor.setMinimumContentsLength(12)
            self.editor.addItems(param.choices)
            lay.addWidget(self.editor)
            self.editor.currentTextChanged.connect(lambda v: self._emit(v))
        self.set_value(value)

    def set_value(self, v):
        self._block = True
        k = self.p.kind
        if k in ("float", "int"):
            self.spin.setValue(v)
            self.slider.setValue(int(round(v * self.scale)))
        elif k == "bool":
            self.editor.setChecked(bool(v))
        else:
            self.editor.setCurrentText(v)
        self._block = False

    def _from_slider(self, iv):
        if self._block:
            return
        v = iv / self.scale
        if self.p.kind == "int":
            v = int(v)
        self._block = True
        self.spin.setValue(v)
        self._block = False
        self._emit(v)

    def _from_spin(self, v):
        if self._block:
            return
        self._block = True
        self.slider.setValue(int(round(v * self.scale)))
        self._block = False
        self._emit(int(v) if self.p.kind == "int" else float(v))

    def _emit(self, v):
        if not self._block:
            self.changed.emit(self.p.key, v)

    def mouseDoubleClickEvent(self, e):
        self.set_value(self.p.default)
        self.changed.emit(self.p.key, self.p.default)


class ParamPanel(QWidget):
    """Shows name, description and parameters of the selected filter."""
    paramChanged = Signal()       # debounced
    enabledChanged = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.filter = None
        self.rows = {}
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(4, 4, 4, 4)
        self.lay.setSpacing(2)
        head = QHBoxLayout()
        self.dot = QLabel()
        self.dot.setFixedSize(10, 10)
        self.name = QLabel("No filter selected")
        self.name.setObjectName("FilterName")
        self.name.setMinimumWidth(10)
        self.name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.cat = QLabel("")
        self.cat.setObjectName("Badge")
        self.enable = QCheckBox()
        self.enable.setToolTip("Enable / bypass this filter")
        self.enable.setCursor(Qt.PointingHandCursor)
        self.enable.toggled.connect(self._toggle)
        self.reset = QToolButton()
        self.reset.setIcon(theme.icon("reset", theme.DIM))
        self.reset.setToolTip("Reset parameters to defaults")
        self.reset.clicked.connect(self._reset)
        head.addWidget(self.dot)
        head.addWidget(self.name, 1)
        head.addWidget(self.cat)
        head.addWidget(self.reset)
        head.addWidget(self.enable)
        self.lay.addLayout(head)
        self.desc = QLabel("")
        self.desc.setObjectName("FilterDesc")
        self.desc.setWordWrap(True)
        self.lay.addWidget(self.desc)
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: %s;" % theme.BORDER)
        self.lay.addWidget(line)
        self.body = QWidget()
        self.body_lay = QVBoxLayout(self.body)
        self.body_lay.setContentsMargins(0, 4, 0, 0)
        self.body_lay.setSpacing(4)
        self.lay.addWidget(self.body)
        hint = QLabel("Tip: double-click a parameter to reset it.")
        hint.setObjectName("Dim")
        hint.setStyleSheet("font-size: 8pt;")
        self.lay.addWidget(hint)
        self.lay.addStretch(1)
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(160)
        self._debounce.timeout.connect(self.paramChanged.emit)

    def set_filter(self, f):
        self.filter = f
        for i in reversed(range(self.body_lay.count())):
            w = self.body_lay.itemAt(i).widget()
            if w:
                w.setParent(None)
                w.deleteLater()
        self.rows = {}
        if f is None:
            self.name.setText("No filter selected")
            self.desc.setText("")
            self.cat.setText("")
            return
        color = CATEGORY_COLORS.get(f.category, theme.DIM)
        self.dot.setStyleSheet("background:%s; border-radius:5px;" % color)
        self.name.setText(f.name)
        self.cat.setText(f.category.upper())
        self.cat.setStyleSheet("background: transparent; color:%s; border:1px solid %s; border-radius:9px; "
                               "padding:1px 8px; font-size:7.5pt; font-weight:700;" % (color, color))
        self.desc.setText(f.description)
        self.enable.blockSignals(True)
        self.enable.setChecked(f.enabled)
        self.enable.blockSignals(False)
        for p in f.params:
            row = ParamRow(p, f.values[p.key])
            row.changed.connect(self._changed)
            self.body_lay.addWidget(row)
            self.rows[p.key] = row
        self.body.setEnabled(True)

    def sync_enabled(self):
        if self.filter is not None:
            self.enable.blockSignals(True)
            self.enable.setChecked(self.filter.enabled)
            self.enable.blockSignals(False)

    def _changed(self, key, value):
        if self.filter is None:
            return
        self.filter.values[key] = value
        if not self.filter.enabled:
            self.filter.enabled = True
            self.sync_enabled()
            self.enabledChanged.emit(True)
        self._debounce.start()

    def _toggle(self, on):
        if self.filter is not None:
            self.filter.enabled = on
            self.enabledChanged.emit(on)
            self.paramChanged.emit()

    def _reset(self):
        if self.filter is not None:
            self.filter.reset()
            for k, row in self.rows.items():
                row.set_value(self.filter.values[k])
            self.paramChanged.emit()
