"""VHS Revive Studio - entry point."""
import multiprocessing
import os
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def _crash_log(exc_type, exc, tb):
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        d = os.path.join(os.path.dirname(HERE), "user")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "error.log"), "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    except Exception:
        pass
    try:
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.critical(None, "VHS Revive Studio - Error", text[-2000:])
    except Exception:
        pass


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("VHSRevive.Studio.1")
        except Exception:
            pass
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QIcon, QFont
    from vhsrevive import APP_NAME
    from vhsrevive.gui import theme
    from vhsrevive.gui.main_window import MainWindow

    sys.excepthook = _crash_log
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setPalette(theme.palette())
    # switch indicator images used by the stylesheet
    ui_dir = os.path.join(tempfile.gettempdir(), "vhsrevive_ui")
    os.makedirs(ui_dir, exist_ok=True)
    app.setStyleSheet(theme.stylesheet(ui_dir))
    app.setWindowIcon(QIcon(theme.app_logo(256)))
    w = MainWindow()
    w.show()
    files = [a for a in sys.argv[1:] if os.path.isfile(a)]
    if files:
        w.add_files(files)
    sys.exit(app.exec())


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
