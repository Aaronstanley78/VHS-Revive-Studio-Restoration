"""Colours, stylesheet and vector icons (drawn with QPainter, no image files needed)."""
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import (QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QBrush,
                           QLinearGradient, QFont, QPalette)

BG = "#0f1115"
PANEL = "#161920"
PANEL2 = "#1c2029"
RAISED = "#232835"
BORDER = "#2b3140"
TEXT = "#d9dde6"
DIM = "#8a93a6"
ACCENT = "#ff8a3d"      # tape amber
ACCENT2 = "#3dd6c6"     # teal
DANGER = "#ff5f7e"

FONT_UI = "Segoe UI"
FONT_MONO = "Consolas"

QSS = f"""
* {{ font-family: "{FONT_UI}", "Inter", "Noto Sans", sans-serif; font-size: 9.5pt; color: {TEXT}; }}
QMainWindow, QWidget#Root {{ background: {BG}; }}
QWidget#Panel {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 10px; }}
QWidget#HeaderBar {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #141821, stop:1 #191d27);
                     border-bottom: 1px solid {BORDER}; }}
QLabel#PanelTitle {{ color: {DIM}; font-size: 8pt; font-weight: 700; letter-spacing: 1.5px; padding: 2px 2px; }}
QLabel#AppTitle {{ font-size: 13pt; font-weight: 800; letter-spacing: 2px; color: #f3f4f7; }}
QLabel#AppSub {{ color: {DIM}; font-size: 8pt; letter-spacing: 1px; }}
QLabel#Dim {{ color: {DIM}; }}
QLabel#Timecode {{ font-family: "{FONT_MONO}", monospace; font-size: 15pt; font-weight: 700; color: {ACCENT};
                   background: #0b0d11; border: 1px solid {BORDER}; border-radius: 6px; padding: 2px 10px; }}
QLabel#Badge {{ background: rgba(255,138,61,0.14); color: {ACCENT}; border: 1px solid rgba(255,138,61,0.45);
                border-radius: 9px; padding: 1px 9px; font-size: 8pt; font-weight: 700; }}
QLabel#FilterDesc {{ color: {DIM}; font-size: 8.5pt; padding: 4px 2px 8px 2px; }}
QLabel#FilterName {{ font-size: 11pt; font-weight: 700; }}

QPushButton {{ background: {RAISED}; border: 1px solid {BORDER}; border-radius: 7px; padding: 6px 12px; }}
QPushButton:hover {{ background: #2b3242; border-color: #3a4256; }}
QPushButton:pressed {{ background: #1b2030; }}
QPushButton:disabled {{ color: #5b6375; background: #1a1e27; }}
QPushButton:checked {{ background: rgba(255,138,61,0.18); border-color: {ACCENT}; color: #ffd2b3; }}
QPushButton#Primary {{ background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #ff9a52, stop:1 #f2762a);
                       color: #1a1007; font-weight: 800; border: 1px solid #ffa86a; }}
QPushButton#Primary:hover {{ background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #ffab6e, stop:1 #ff8640); }}
QPushButton#Primary:disabled {{ background: #4a3a2e; color: #8a7a6e; border-color:#5a4a3e; }}
QPushButton#Danger {{ color: {DANGER}; }}
QToolButton {{ background: transparent; border: 1px solid transparent; border-radius: 7px; padding: 5px; }}
QToolButton:hover {{ background: {RAISED}; border-color: {BORDER}; }}
QToolButton:checked {{ background: rgba(255,138,61,0.16); border-color: rgba(255,138,61,0.6); }}
QToolButton#Seg {{ padding: 5px 11px; font-weight: 600; color: {DIM}; }}
QToolButton#Seg:checked {{ color: #ffd2b3; }}
QToolButton#Transport {{ padding: 6px; }}
QToolButton#Play {{ background: {ACCENT}; border-radius: 18px; padding: 8px; }}
QToolButton#Play:hover {{ background: #ffa060; }}

QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{ background: #11141a; border: 1px solid {BORDER};
    border-radius: 6px; padding: 4px 8px; selection-background-color: {ACCENT}; selection-color: #000; }}
QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover, QLineEdit:hover {{ border-color: #3d4659; }}
QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QLineEdit:focus {{ border-color: {ACCENT}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox::down-arrow {{ image: url(:/arrow); width: 10px; height: 6px; margin-right: 8px; }}
QComboBox QAbstractItemView {{ background: {PANEL2}; border: 1px solid {BORDER}; selection-background-color: #3a2a1f;
    selection-color: #ffd2b3; outline: 0; padding: 4px; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0px; border: none; }}

QSlider::groove:horizontal {{ height: 4px; background: #2a303d; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #c8642a, stop:1 {ACCENT}); border-radius: 2px; }}
QSlider::handle:horizontal {{ background: #f4f5f8; width: 14px; height: 14px; margin: -6px 0; border-radius: 7px;
    border: 2px solid {ACCENT}; }}
QSlider::handle:horizontal:hover {{ background: #ffffff; border-color: #ffb27a; }}
QSlider:disabled::sub-page:horizontal {{ background: #444; }}

QListWidget {{ background: transparent; border: none; outline: 0; }}
QListWidget::item {{ background: {PANEL2}; border: 1px solid {BORDER}; border-radius: 7px; margin: 2px 0px; padding: 6px; }}
QListWidget::item:hover {{ background: #232836; }}
QListWidget::item:selected {{ background: #2a2219; border-color: {ACCENT}; color: #fff; }}
QListWidget::indicator {{ width: 30px; height: 16px; }}
QListWidget::indicator:unchecked {{ image: url(:/sw_off); }}
QListWidget::indicator:checked {{ image: url(:/sw_on); }}

QTabWidget::pane {{ border: none; top: -1px; }}
QTabBar::tab {{ background: transparent; color: {DIM}; padding: 8px 14px; margin-right: 2px; font-weight: 700;
    border-bottom: 2px solid transparent; letter-spacing: 1px; font-size: 8.5pt; }}
QTabBar::tab:selected {{ color: {TEXT}; border-bottom: 2px solid {ACCENT}; }}
QTabBar::tab:hover {{ color: {TEXT}; }}

QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #2e3545; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #3b4458; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #2e3545; border-radius: 4px; min-width: 30px; }}

QProgressBar {{ background: #11141a; border: 1px solid {BORDER}; border-radius: 6px; height: 16px; text-align: center;
    font-size: 8pt; font-weight: 700; }}
QProgressBar::chunk {{ border-radius: 5px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #c8642a, stop:1 {ACCENT}); }}

QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{ width: 30px; height: 16px; }}
QCheckBox::indicator:unchecked {{ image: url(:/sw_off); }}
QCheckBox::indicator:checked {{ image: url(:/sw_on); }}

QSplitter::handle {{ background: transparent; }}
QSplitter::handle:horizontal {{ width: 6px; }}
QSplitter::handle:vertical {{ height: 6px; }}
QStatusBar {{ background: #0c0e12; border-top: 1px solid {BORDER}; color: {DIM}; }}
QStatusBar QLabel {{ color: {DIM}; padding: 0 8px; }}
QToolTip {{ background: {PANEL2}; color: {TEXT}; border: 1px solid {BORDER}; padding: 5px; border-radius: 4px; }}
QMenu {{ background: {PANEL2}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 6px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background: #3a2a1f; color: #ffd2b3; }}
QPlainTextEdit {{ background: #0b0d11; border: 1px solid {BORDER}; border-radius: 6px;
    font-family: "{FONT_MONO}", monospace; font-size: 8.5pt; color: #aeb6c6; }}
QMessageBox {{ background: {PANEL}; }}
"""


def palette():
    p = QPalette()
    p.setColor(QPalette.Window, QColor(BG))
    p.setColor(QPalette.WindowText, QColor(TEXT))
    p.setColor(QPalette.Base, QColor("#11141a"))
    p.setColor(QPalette.AlternateBase, QColor(PANEL2))
    p.setColor(QPalette.Text, QColor(TEXT))
    p.setColor(QPalette.Button, QColor(RAISED))
    p.setColor(QPalette.ButtonText, QColor(TEXT))
    p.setColor(QPalette.Highlight, QColor(ACCENT))
    p.setColor(QPalette.HighlightedText, QColor("#000"))
    p.setColor(QPalette.ToolTipBase, QColor(PANEL2))
    p.setColor(QPalette.ToolTipText, QColor(TEXT))
    p.setColor(QPalette.PlaceholderText, QColor(DIM))
    return p


# ------------------------------------------------------------------------- icons
def _pm(size=64):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 24.0, size / 24.0)
    return pm, p


def _stroke(color, w=2.0):
    pen = QPen(QColor(color), w)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def icon(name, color=TEXT):
    pm, p = _pm()
    c = QColor(color)
    p.setPen(_stroke(c))
    p.setBrush(Qt.NoBrush)
    if name == "play":
        path = QPainterPath(QPointF(8, 5)); path.lineTo(19, 12); path.lineTo(8, 19); path.closeSubpath()
        p.setBrush(c); p.drawPath(path)
    elif name == "pause":
        p.setBrush(c); p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(6.5, 5, 4, 14), 1, 1); p.drawRoundedRect(QRectF(13.5, 5, 4, 14), 1, 1)
    elif name in ("prev", "next"):
        if name == "next":
            p.translate(24, 0); p.scale(-1, 1)
        path = QPainterPath(QPointF(17, 6)); path.lineTo(9, 12); path.lineTo(17, 18); path.closeSubpath()
        p.setBrush(c); p.drawPath(path); p.drawLine(QPointF(7, 6), QPointF(7, 18))
    elif name in ("start", "end"):
        if name == "end":
            p.translate(24, 0); p.scale(-1, 1)
        p.setBrush(c)
        for x in (11, 18):
            path = QPainterPath(QPointF(x, 6)); path.lineTo(x - 6, 12); path.lineTo(x, 18); path.closeSubpath()
            p.drawPath(path)
        p.drawLine(QPointF(4, 6), QPointF(4, 18))
    elif name == "in":
        p.drawLine(QPointF(8, 4), QPointF(8, 20)); p.drawLine(QPointF(8, 4), QPointF(14, 4)); p.drawLine(QPointF(8, 20), QPointF(14, 20))
        p.drawLine(QPointF(12, 12), QPointF(19, 12))
    elif name == "out":
        p.drawLine(QPointF(16, 4), QPointF(16, 20)); p.drawLine(QPointF(16, 4), QPointF(10, 4)); p.drawLine(QPointF(16, 20), QPointF(10, 20))
        p.drawLine(QPointF(5, 12), QPointF(12, 12))
    elif name == "loop":
        p.drawArc(QRectF(4, 6, 16, 12), 30 * 16, 300 * 16)
        path = QPainterPath(QPointF(17, 4)); path.lineTo(20.5, 7.5); path.lineTo(16, 9)
        p.drawPath(path)
    elif name == "open":
        path = QPainterPath(QPointF(3, 7)); path.lineTo(3, 19); path.lineTo(19, 19); path.lineTo(21, 11)
        path.lineTo(7, 11); path.lineTo(3, 19)
        p.drawPath(path)
        path2 = QPainterPath(QPointF(3, 11)); path2.lineTo(3, 5); path2.lineTo(9, 5); path2.lineTo(11, 7); path2.lineTo(17, 7); path2.lineTo(17, 11)
        p.drawPath(path2)
    elif name == "film":
        p.drawRoundedRect(QRectF(3, 5, 18, 14), 2, 2)
        for x in (6, 10, 14, 18):
            p.drawPoint(QPointF(x, 7.5)); p.drawPoint(QPointF(x, 16.5))
    elif name == "save":
        p.drawRoundedRect(QRectF(4, 4, 16, 16), 2, 2); p.drawRect(QRectF(8, 4, 8, 5)); p.drawRect(QRectF(7, 13, 10, 7))
    elif name == "export":
        p.drawLine(QPointF(12, 15), QPointF(12, 3)); p.drawLine(QPointF(7, 8), QPointF(12, 3)); p.drawLine(QPointF(17, 8), QPointF(12, 3))
        path = QPainterPath(QPointF(4, 13)); path.lineTo(4, 20); path.lineTo(20, 20); path.lineTo(20, 13); p.drawPath(path)
    elif name == "plus":
        p.drawLine(QPointF(12, 5), QPointF(12, 19)); p.drawLine(QPointF(5, 12), QPointF(19, 12))
    elif name == "trash":
        p.drawLine(QPointF(4, 7), QPointF(20, 7)); p.drawLine(QPointF(9, 7), QPointF(10, 4)); p.drawLine(QPointF(15, 7), QPointF(14, 4))
        p.drawLine(QPointF(10, 4), QPointF(14, 4))
        path = QPainterPath(QPointF(6, 7)); path.lineTo(7, 20); path.lineTo(17, 20); path.lineTo(18, 7); p.drawPath(path)
    elif name == "up":
        p.drawLine(QPointF(6, 15), QPointF(12, 9)); p.drawLine(QPointF(12, 9), QPointF(18, 15))
    elif name == "down":
        p.drawLine(QPointF(6, 9), QPointF(12, 15)); p.drawLine(QPointF(12, 15), QPointF(18, 9))
    elif name == "reset":
        p.drawArc(QRectF(5, 5, 14, 14), 90 * 16, 270 * 16)
        path = QPainterPath(QPointF(12, 2)); path.lineTo(15, 5); path.lineTo(12, 8); p.drawPath(path)
    elif name == "split":
        p.drawRoundedRect(QRectF(3, 5, 18, 14), 2, 2); p.drawLine(QPointF(12, 3), QPointF(12, 21))
    elif name == "fit":
        for (x, y, dx, dy) in ((4, 4, 1, 1), (20, 4, -1, 1), (4, 20, 1, -1), (20, 20, -1, -1)):
            p.drawLine(QPointF(x, y), QPointF(x + 5 * dx, y)); p.drawLine(QPointF(x, y), QPointF(x, y + 5 * dy))
    elif name == "queue":
        for y in (6, 12, 18):
            p.drawLine(QPointF(9, y), QPointF(20, y)); p.drawPoint(QPointF(5, y))
    elif name == "stop":
        p.setBrush(c); p.drawRoundedRect(QRectF(6, 6, 12, 12), 2, 2)
    elif name == "copy":
        p.drawRoundedRect(QRectF(8, 8, 12, 12), 2, 2); p.drawRoundedRect(QRectF(4, 4, 12, 12), 2, 2)
    elif name == "wand":
        p.drawLine(QPointF(4, 20), QPointF(15, 9))
        for (x, y) in ((17, 4), (20, 7), (14, 3), (20, 11)):
            p.drawPoint(QPointF(x, y))
    elif name == "snapshot":
        p.drawRoundedRect(QRectF(3, 7, 18, 13), 2, 2); p.drawEllipse(QPointF(12, 13.5), 3.5, 3.5); p.drawLine(QPointF(8, 7), QPointF(10, 4)); p.drawLine(QPointF(10, 4), QPointF(14, 4)); p.drawLine(QPointF(14, 4), QPointF(16, 7))
    p.end()
    return QIcon(pm)


def switch_pixmap(on):
    w, h = 60, 32
    pm = QPixmap(w, h)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(ACCENT if on else "#343b4b"))
    p.drawRoundedRect(QRectF(1, 3, w - 2, h - 6), (h - 6) / 2, (h - 6) / 2)
    p.setBrush(QColor("#ffffff" if on else "#9aa3b5"))
    r = (h - 10) / 2
    cx = w - 5 - r if on else 5 + r
    p.drawEllipse(QPointF(cx, h / 2), r, r)
    p.end()
    return pm


def arrow_pixmap():
    pm = QPixmap(20, 12)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(_stroke(DIM, 2.4))
    p.drawLine(QPointF(3, 3), QPointF(10, 9))
    p.drawLine(QPointF(10, 9), QPointF(17, 3))
    p.end()
    return pm


def stylesheet(tmpdir):
    import os
    paths = {}
    for name, pm in (("sw_on", switch_pixmap(True)), ("sw_off", switch_pixmap(False)), ("arrow", arrow_pixmap())):
        fp = os.path.join(tmpdir, name + ".png")
        pm.save(fp)
        paths[name] = fp.replace("\\", "/")
    qss = QSS
    for name, fp in paths.items():
        qss = qss.replace(":/" + name, fp)
    return qss


def app_logo(size=256):
    """VHS cassette logo with a restoration 'spark'."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 256.0
    p.scale(s, s)
    g = QLinearGradient(0, 30, 0, 230)
    g.setColorAt(0, QColor("#2c3240"))
    g.setColorAt(1, QColor("#151821"))
    p.setPen(QPen(QColor("#3d4456"), 6))
    p.setBrush(QBrush(g))
    p.drawRoundedRect(QRectF(14, 46, 228, 164), 22, 22)
    lab = QLinearGradient(0, 64, 256, 64)
    lab.setColorAt(0, QColor("#ff7a2e"))
    lab.setColorAt(0.5, QColor("#ffb04d"))
    lab.setColorAt(1, QColor("#3dd6c6"))
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(lab))
    p.drawRoundedRect(QRectF(34, 62, 188, 34), 8, 8)
    p.setBrush(QColor("#0c0e13"))
    p.drawRoundedRect(QRectF(58, 110, 140, 60), 26, 26)
    for cx in (92, 164):
        p.setBrush(QColor("#e9ecf2"))
        p.drawEllipse(QPointF(cx, 140), 21, 21)
        p.setBrush(QColor("#0c0e13"))
        p.drawEllipse(QPointF(cx, 140), 9, 9)
        p.setPen(QPen(QColor("#0c0e13"), 4))
        for a in range(0, 360, 60):
            import math
            r = math.radians(a)
            p.drawLine(QPointF(cx + 9 * math.cos(r), 140 + 9 * math.sin(r)),
                       QPointF(cx + 17 * math.cos(r), 140 + 17 * math.sin(r)))
        p.setPen(Qt.NoPen)
    p.setBrush(QColor("#2c3240"))
    path = QPainterPath(QPointF(70, 210)); path.lineTo(84, 186); path.lineTo(172, 186); path.lineTo(186, 210)
    path.closeSubpath()
    p.drawPath(path)
    # spark
    p.setPen(QPen(QColor("#0f1115"), 6))
    p.setBrush(QColor("#ffe2a8"))
    star = QPainterPath(QPointF(214, 14))
    for (x, y) in ((222, 34), (242, 42), (222, 50), (214, 70), (206, 50), (186, 42), (206, 34)):
        star.lineTo(x, y)
    star.closeSubpath()
    p.drawPath(star)
    p.end()
    return pm
