"""Timeline with thumbnail strip, ruler, in/out range and playhead."""
from PySide6.QtCore import Qt, QRectF, QPointF, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QFont, QPainterPath, QLinearGradient
from PySide6.QtWidgets import QWidget

from . import theme
from ..engine.video_io import timecode


class Timeline(QWidget):
    seek = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(96)
        self.setMaximumHeight(110)
        self.setMouseTracking(True)
        self.n = 0
        self.fps = 25.0
        self.pos = 0
        self.inp = 0
        self.outp = 0
        self.thumbs = {}       # index -> QImage
        self.hover = None
        self._drag = False

    def set_clip(self, n, fps):
        self.n, self.fps = max(1, n), fps
        self.pos = 0
        self.inp, self.outp = 0, self.n - 1
        self.thumbs = {}
        self.update()

    def set_position(self, i):
        self.pos = i
        self.update()

    def set_range(self, a, b):
        self.inp, self.outp = a, b
        self.update()

    def add_thumb(self, idx, qimg):
        self.thumbs[idx] = qimg
        self.update()

    # --------------------------------------------------------------- geometry
    M = 12

    def _x(self, i):
        w = self.width() - 2 * self.M
        return self.M + (i / max(1, self.n - 1)) * w

    def _frame_at(self, x):
        w = self.width() - 2 * self.M
        t = (x - self.M) / max(1, w)
        return int(round(min(1, max(0, t)) * (self.n - 1)))

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(theme.PANEL))
        if self.n <= 1 and not self.thumbs:
            p.setPen(QColor(theme.DIM))
            p.drawText(self.rect(), Qt.AlignCenter, "Timeline")
            return
        W, H = self.width(), self.height()
        ruler_h = 22
        strip = QRectF(self.M, ruler_h + 4, W - 2 * self.M, H - ruler_h - 14)
        # ruler
        f = QFont(theme.FONT_MONO, 7)
        p.setFont(f)
        dur = self.n / self.fps
        steps = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600]
        target = dur / max(1, (W / 110))
        step = next((s for s in steps if s >= target), steps[-1])
        t = 0.0
        while t <= dur + 1e-6:
            x = self._x(t * self.fps)
            p.setPen(QPen(QColor(theme.BORDER), 1))
            p.drawLine(QPointF(x, ruler_h - 7), QPointF(x, ruler_h))
            p.setPen(QColor(theme.DIM))
            p.drawText(QPointF(x + 3, ruler_h - 9), timecode(int(t * self.fps), self.fps)[:8])
            for k in range(1, 5):
                xs = self._x((t + step * k / 5) * self.fps)
                if xs < W - self.M:
                    p.setPen(QPen(QColor(theme.BORDER), 1))
                    p.drawLine(QPointF(xs, ruler_h - 3), QPointF(xs, ruler_h))
            t += step
        # strip background
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#0c0e12"))
        p.drawRoundedRect(strip, 6, 6)
        # thumbnails
        if self.thumbs:
            p.save()
            path = QPainterPath()
            path.addRoundedRect(strip, 6, 6)
            p.setClipPath(path)
            idxs = sorted(self.thumbs)
            th_h = strip.height()
            sample = self.thumbs[idxs[0]]
            th_w = th_h * sample.width() / max(1, sample.height())
            x = strip.left()
            while x < strip.right():
                fi = self._frame_at(x + th_w / 2)
                best = min(idxs, key=lambda k: abs(k - fi))
                p.drawImage(QRectF(x, strip.top(), th_w, th_h), self.thumbs[best])
                x += th_w
            p.restore()
        # out-of-range shading
        a, b = self._x(self.inp), self._x(self.outp)
        p.setBrush(QColor(0, 0, 0, 150))
        p.drawRect(QRectF(strip.left(), strip.top(), a - strip.left(), strip.height()))
        p.drawRect(QRectF(b, strip.top(), strip.right() - b, strip.height()))
        # range bar
        p.setPen(QPen(QColor(theme.ACCENT2), 2))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(a, strip.top() + 1, max(1, b - a), strip.height() - 2))
        p.setBrush(QColor(theme.ACCENT2))
        p.setPen(Qt.NoPen)
        p.drawRect(QRectF(a, strip.bottom() + 3, max(2, b - a), 3))
        # hover
        if self.hover is not None:
            hx = self._x(self.hover)
            p.setPen(QPen(QColor(255, 255, 255, 70), 1))
            p.drawLine(QPointF(hx, strip.top()), QPointF(hx, strip.bottom()))
        # playhead
        x = self._x(self.pos)
        p.setPen(QPen(QColor(theme.ACCENT), 2))
        p.drawLine(QPointF(x, 6), QPointF(x, H - 6))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(theme.ACCENT))
        head = QPainterPath(QPointF(x - 7, 2))
        head.lineTo(x + 7, 2)
        head.lineTo(x + 7, 10)
        head.lineTo(x, 16)
        head.lineTo(x - 7, 10)
        head.closeSubpath()
        p.drawPath(head)

    # --------------------------------------------------------------- mouse
    def mousePressEvent(self, e):
        if self.n > 1 and e.button() == Qt.LeftButton:
            self._drag = True
            self.seek.emit(self._frame_at(e.position().x()))

    def mouseMoveEvent(self, e):
        if self.n <= 1:
            return
        self.hover = self._frame_at(e.position().x())
        if self._drag:
            self.seek.emit(self.hover)
        self.setToolTip(timecode(self.hover, self.fps) + "   frame %d" % self.hover)
        self.update()

    def leaveEvent(self, e):
        self.hover = None
        self.update()

    def mouseReleaseEvent(self, e):
        self._drag = False
