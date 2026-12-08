import sys, os, time
sys.path.insert(0, "/home/claude/vhsrevive/app")
os.environ["QT_QPA_PLATFORM"]="offscreen"
import main as M
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from vhsrevive.gui import theme
from vhsrevive.gui.main_window import MainWindow
import tempfile
app=QApplication(sys.argv); app.setStyle("Fusion"); app.setPalette(theme.palette())
d=tempfile.gettempdir()
app.setStyleSheet(theme.stylesheet(d))
w=MainWindow(); w.resize(1600,960); w.show()
mode=sys.argv[2] if len(sys.argv)>2 else "split"
def go():
    if sys.argv[1]!="none":
        w.add_files([sys.argv[1]])
        w.seek(30); w.set_view_mode(mode)
        if len(sys.argv)>3: w.chain_list.setCurrentRow(int(sys.argv[3]))
        if len(sys.argv)>4: w.tabs.setCurrentIndex(int(sys.argv[4]))
    QTimer.singleShot(int(os.environ.get("SHOT_WAIT","9000")), shot)
def shot():
    w.grab().save(sys.argv[-1] if sys.argv[-1].endswith('.png') else "/home/claude/work/shot.png"); app.quit()
QTimer.singleShot(300, go)
app.exec()
