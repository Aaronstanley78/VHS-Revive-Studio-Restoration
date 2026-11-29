"""Display canvas with Restored / Original / Split / Side-by-side / Difference modes."""
import cv2
import numpy as np
from PySide6.QtCore import Qt, QRectF, QPointF, Signal
from PySide6.QtGui import QImage, QPainter, QColor, QPen, QFont, QPainterPath, QBrush
from PySide6.QtWidgets import QWidget

from . import theme


def to_qimage(arr):
    if arr is None:
        return None
    arr = np.ascontiguousarray(arr)
    h, w = arr.shape[:2]
    return QImage(arr.data, w, h, 3 * w, QImage.Format_BGR888).copy()


class Viewer(QWidget):
    zoomChanged = Signal(float)

    MODES = ("restored", "original", "split", "side", "diff")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(480, 300)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.ClickFocus)
        self.mode = "split"
        self.orig = None
        self.proc = None
        self.qo = None
        self.qp = None
        self.qd = None
        self.split = 0.5
        self.zoom = None          # None = fit
        self.pan = QPointF(0, 0)
        self._drag = None
        self.busy = False
        self.message = "Drop a VHS capture here or click  Import  to begin"
        self.overlay_text = ""

    # ---------------------------------------------------------------- data
    def set_frames(self, orig, proc):
        self.orig, self.proc = orig, proc
        self.qo = to_qimage(orig)
        self.qp = to_qimage(proc) if proc is not None else None
        self.qd = None
        if orig is not None and proc is not None:
            o = orig
            if o.shape[:2] != proc.shape[:2]:
                o = cv2.resize(o, (proc.shape[1], proc.shape[0]), interpolation=cv2.INTER_AREA)
            d = cv2.absdiff(o, proc)
            d = cv2.convertScaleAbs(d, alpha=4.0)
            d = cv2.applyColorMap(cv2.cvtColor(d, cv2.COLOR_BGR2GRAY), cv2.COLORMAP_INFERNO)
            self.qd = to_qimage(d)
        self.update()

    def clear(self, message=None):
        self.orig = self.proc = None
        self.qo = self.qp = self.qd = None
        if message:
            self.message = message
        self.update()

    def set_mode(self, mode):
        self.mode = mode
        self.update()

    def set_zoom(self, z):
        self.zoom = z
        if z is None:
            self.pan = QPointF(0, 0)
        self.zoomChanged.emit(self._effective_zoom())
        self.update()

    def set_busy(self, b):
        if b != self.busy:
            self.busy = b
            self.update()

    # ---------------------------------------------------------------- geometry
    def _base_image(self):
        return self.qp or self.qo

    def _effective_zoom(self):
        img = self._base_image()
        if img is None:
            return 1.0
        if self.zoom is not None:
            return self.zoom
        area_w = self.width() - 24
        if self.mode == "side":
            area_w = area_w / 2 - 6
        return max(0.05, min(area_w / img.width(), (self.height() - 24) / img.height()))

    def _image_rect(self, slot=None):
        img = self._base_image()
        z = self._effective_zoom()
        w, h = img.width() * z, img.height() * z
        if self.mode == "side":
            half = self.width() / 2
            cx = half / 2 if slot == 0 else half + half / 2
            return QRectF(cx - w / 2 + self.pan.x(), self.height() / 2 - h / 2 + self.pan.y(), w, h)
        return QRectF(self.width() / 2 - w / 2 + self.pan.x(), self.height() / 2 - h / 2 + self.pan.y(), w, h)

    # ---------------------------------------------------------------- painting
    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.fillRect(self.rect(), QColor("#0a0b0e"))
        # subtle checker / grid
        p.setPen(QPen(QColor(255, 255, 255, 8), 1))
        for x in range(0, self.width(), 32):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), 32):
            p.drawLine(0, y, self.width(), y)
        base = self._base_image()
        if base is None:
            self._draw_empty(p)
            return
        mode = self.mode
        if mode == "side":
            r0, r1 = self._image_rect(0), self._image_rect(1)
            p.drawImage(r0, self.qo)
            p.drawImage(r1, self.qp or self.qo)
            self._frame(p, r0)
            self._frame(p, r1)
            self._badge(p, r0, "ORIGINAL", theme.DIM)
            self._badge(p, r1, "RESTORED", theme.ACCENT)
        else:
            r = self._image_rect()
            if mode == "original" or self.qp is None:
                p.drawImage(r, self.qo)
                self._frame(p, r)
                self._badge(p, r, "ORIGINAL", theme.DIM)
            elif mode == "restored":
                p.drawImage(r, self.qp)
                self._frame(p, r)
                self._badge(p, r, "RESTORED", theme.ACCENT)
            elif mode == "diff":
                p.drawImage(r, self.qd or self.qp)
                self._frame(p, r)
                self._badge(p, r, "DIFFERENCE ×4", theme.ACCENT2)
            else:  # split
                sx = r.left() + r.width() * self.split
                p.save()
                p.setClipRect(QRectF(r.left(), r.top(), sx - r.left(), r.height()))
                p.drawImage(r, self.qo)
                p.restore()
                p.save()
                p.setClipRect(QRectF(sx, r.top(), r.right() - sx, r.height()))
                p.drawImage(r, self.qp)
                p.restore()
                self._frame(p, r)
                p.setPen(QPen(QColor(theme.ACCENT), 2))
                p.drawLine(QPointF(sx, r.top()), QPointF(sx, r.bottom()))
                # handle
                p.setBrush(QColor(theme.ACCENT))
                p.setPen(Qt.NoPen)
                cy = r.center().y()
                p.drawEllipse(QPointF(sx, cy), 13, 13)
                p.setPen(QPen(QColor("#1a1007"), 2))
                for d in (-1, 1):
                    path = QPainterPath(QPointF(sx + d * 3, cy - 5))
                    path.lineTo(sx + d * 8, cy)
                    path.lineTo(sx + d * 3, cy + 5)
                    p.setBrush(Qt.NoBrush)
                    p.drawPath(path)
                self._badge(p, r, "ORIGINAL", theme.DIM, left=True)
                self._badge(p, r, "RESTORED", theme.ACCENT)
        if self.overlay_text:
            f = QFont(theme.FONT_MONO, 10)
            f.setBold(True)
            p.setFont(f)
            p.setPen(QColor(255, 255, 255, 170))
            p.drawText(QRectF(12, self.height() - 28, 400, 20), Qt.AlignLeft | Qt.AlignVCenter, self.overlay_text)
        if self.busy:
            self._draw_busy(p)

    def _frame(self, p, r):
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(r.adjusted(-0.5, -0.5, 0.5, 0.5))

    def _badge(self, p, r, text, color, left=False):
        f = QFont(theme.FONT_UI, 8)
        f.setBold(True)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
        p.setFont(f)
        tw = p.fontMetrics().horizontalAdvance(text) + 18
        top = max(r.top(), 0) + 10
        if left:
            x = max(r.left(), 0) + 10
        else:
            x = min(r.right(), self.width()) - tw - 10
        br = QRectF(x, top, tw, 20)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(10, 11, 14, 190))
        p.drawRoundedRect(br, 10, 10)
        c = QColor(color)
        p.setPen(QPen(c, 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(br.adjusted(0.5, 0.5, -0.5, -0.5), 10, 10)
        p.drawText(br, Qt.AlignCenter, text)

    def _draw_empty(self, p):
        cx, cy = self.width() / 2, self.height() / 2
        p.setPen(QPen(QColor(255, 138, 61, 90), 2, Qt.DashLine))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(cx - 220, cy - 110, 440, 220), 18, 18)
        logo = theme.app_logo(96)
        p.drawPixmap(int(cx - 48), int(cy - 92), logo)
        f = QFont(theme.FONT_UI, 11)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(theme.TEXT))
        p.drawText(QRectF(cx - 210, cy + 14, 420, 26), Qt.AlignCenter, self.message)
        f2 = QFont(theme.FONT_UI, 8)
        p.setFont(f2)
        p.setPen(QColor(theme.DIM))
        p.drawText(QRectF(cx - 210, cy + 42, 420, 40), Qt.AlignCenter | Qt.TextWordWrap,
                   "AVI · MP4 · MKV · MOV · VOB · MPG · TS · DV · SAN · BIK · SMK · FLI and 100+ formats")

    def _draw_busy(self, p):
        r = QRectF(self.width() - 118, self.height() - 34, 106, 22)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(10, 11, 14, 200))
        p.drawRoundedRect(r, 11, 11)
        p.setBrush(QColor(theme.ACCENT))
        p.drawEllipse(QPointF(r.left() + 13, r.center().y()), 4, 4)
        f = QFont(theme.FONT_UI, 8)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(theme.TEXT))
        p.drawText(r.adjusted(22, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, "PROCESSING")

    # ---------------------------------------------------------------- interaction
    def _near_split(self, pos):
        if self.mode != "split" or self.qp is None:
            return False
        r = self._image_rect()
        sx = r.left() + r.width() * self.split
        return abs(pos.x() - sx) < 14 and r.top() <= pos.y() <= r.bottom()

    def mousePressEvent(self, e):
        if self._base_image() is None:
            return
        if e.button() == Qt.LeftButton and self._near_split(e.position()):
            self._drag = ("split", None)
        elif e.button() in (Qt.LeftButton, Qt.MiddleButton):
            if e.button() == Qt.LeftButton and self.mode == "split" and self.zoom is None:
                self._drag = ("split", None)
                self._set_split_from(e.position())
            else:
                self._drag = ("pan", (e.position(), QPointF(self.pan)))
                self.setCursor(Qt.ClosedHandCursor)

    def _set_split_from(self, pos):
        r = self._image_rect()
        if r.width() > 0:
            self.split = min(1.0, max(0.0, (pos.x() - r.left()) / r.width()))
            self.update()

    def mouseMoveEvent(self, e):
        if self._drag:
            kind, data = self._drag
            if kind == "split":
                self._set_split_from(e.position())
            else:
                start, pan0 = data
                self.pan = pan0 + (e.position() - start)
                self.update()
        else:
            self.setCursor(Qt.SplitHCursor if self._near_split(e.position()) else Qt.ArrowCursor)

    def mouseReleaseEvent(self, e):
        self._drag = None
        self.setCursor(Qt.ArrowCursor)

    def mouseDoubleClickEvent(self, e):
        self.set_zoom(None if self.zoom is not None else 1.0)

    def wheelEvent(self, e):
        if self._base_image() is None:
            return
        z = self._effective_zoom()
        factor = 1.15 if e.angleDelta().y() > 0 else 1 / 1.15
        nz = max(0.1, min(8.0, z * factor))
        # zoom around cursor
        pos = e.position()
        c = QPointF(self.width() / 2, self.height() / 2) + self.pan
        self.pan = self.pan + (pos - c) * (1 - nz / z)
        self.zoom = nz
        self.zoomChanged.emit(nz)
        self.update()
