"""Main application window."""
import json
import os
import sys

import cv2
from PySide6.QtCore import Qt, QTimer, QSize, QUrl
from PySide6.QtGui import QKeySequence, QShortcut, QDesktopServices, QAction, QColor, QIcon, QPixmap, QPainter
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QToolButton,
                               QSplitter, QListWidget, QListWidgetItem, QTabWidget, QScrollArea, QComboBox,
                               QFileDialog, QMessageBox, QFormLayout, QSpinBox, QCheckBox, QLineEdit, QSlider,
                               QProgressBar, QPlainTextEdit, QButtonGroup, QInputDialog, QStatusBar, QAbstractItemView,
                               QGridLayout, QSizePolicy, QMenu, QApplication)

from .. import APP_NAME, APP_VERSION, APP_TAGLINE
from . import theme
from .viewer import Viewer
from .timeline import Timeline
from .params import ParamPanel
from .workers import PreviewWorker, ThumbWorker, RenderQueue
from ..engine.filters import chain_from_dicts, chain_to_dicts, CATEGORY_COLORS, FILTERS_BY_ID
from ..engine.presets import builtin_presets, load_user_presets, save_user_preset, DEFAULT_PRESET
from ..engine.video_io import (VideoSource, probe_media, guess_standard, timecode, VIDEO_EXTENSIONS,
                               VIDEO_FORMAT_GROUPS, ffmpeg_exe)
from ..engine.export import CODECS, SPEEDS, auto_workers, RESOLUTIONS, SOURCE_ASPECTS, FIT_MODES


def panel(title=None):
    w = QWidget()
    w.setObjectName("Panel")
    lay = QVBoxLayout(w)
    lay.setContentsMargins(12, 10, 12, 12)
    lay.setSpacing(8)
    if title:
        t = QLabel(title)
        t.setObjectName("PanelTitle")
        lay.addWidget(t)
    return w, lay


def section(title):
    t = QLabel(title)
    t.setObjectName("PanelTitle")
    t.setContentsMargins(0, 8, 0, 0)
    return t


def dot_icon(color):
    pm = QPixmap(16, 16)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(color))
    p.setPen(Qt.NoPen)
    p.drawEllipse(4, 4, 8, 8)
    p.end()
    return QIcon(pm)


class Clip:
    def __init__(self, path, chain_dicts):
        self.path = path
        self.name = os.path.basename(path)
        src = VideoSource(path, cache_size=2)
        self.width, self.height, self.fps, self.frames = src.width, src.height, src.fps, src.frame_count
        self.backend = src.backend
        src.close()
        info = probe_media(path)
        self.codec = info.get("codec") or "?"
        self.audio = info.get("audio")
        self.interlaced = info.get("interlaced")
        self.standard = guess_standard(self.fps, self.height)
        self.chain = chain_from_dicts(chain_dicts)
        self.inp, self.outp, self.pos = 0, self.frames - 1, 0
        self.thumbs = {}
        self.icon = None

    def to_dict(self):
        return {"path": self.path, "chain": chain_to_dicts(self.chain), "in": self.inp, "out": self.outp,
                "pos": self.pos}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("%s %s" % (APP_NAME, APP_VERSION))
        self.setWindowIcon(QIcon(theme.app_logo(256)))
        self.resize(1560, 940)
        self.setMinimumSize(1180, 720)
        self.setAcceptDrops(True)
        self.clips = []
        self.clip = None
        self.chain_ver = 0
        self.playing = False
        self.loop = False
        self.project_path = None
        self.presets = {}
        self._pending_show = None
        self._last_ms = 0

        self.preview = PreviewWorker()
        self.preview.frameReady.connect(self._on_frame)
        self.preview.failed.connect(self._on_preview_error)
        self.preview.busy.connect(lambda b: self.viewer.set_busy(b))
        self.thumbs = ThumbWorker()
        self.thumbs.thumb.connect(self._on_thumb)
        self.queue = RenderQueue()
        self.queue.progress.connect(self._on_render_progress)
        self.queue.log.connect(self._log)
        self.queue.jobFinished.connect(self._on_job_finished)
        self.queue.jobStarted.connect(lambda jid: self._refresh_queue())

        self.play_timer = QTimer(self)
        self.play_timer.timeout.connect(self._play_tick)

        self._build_ui()
        self._load_presets()
        self._shortcuts()
        self._update_enabled()
        self.queue_timer = QTimer(self)
        self.queue_timer.timeout.connect(self._refresh_queue)
        self.queue_timer.start(700)
        if not ffmpeg_exe():
            QTimer.singleShot(800, lambda: QMessageBox.warning(
                self, APP_NAME, "FFmpeg was not found. Preview works, but exporting is disabled."))

    # ================================================================== UI
    def _build_ui(self):
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(self._build_header())
        body = QSplitter(Qt.Horizontal)
        body.setChildrenCollapsible(False)
        body.addWidget(self._build_left())
        body.addWidget(self._build_center())
        body.addWidget(self._build_right())
        body.setStretchFactor(0, 0)
        body.setStretchFactor(1, 1)
        body.setStretchFactor(2, 0)
        body.setSizes([270, 900, 380])
        wrap = QWidget()
        wl = QVBoxLayout(wrap)
        wl.setContentsMargins(10, 10, 10, 10)
        wl.addWidget(body)
        v.addWidget(wrap, 1)
        sb = QStatusBar()
        self.setStatusBar(sb)
        self.st_msg = QLabel("Ready")
        self.st_perf = QLabel("")
        self.st_clip = QLabel("")
        sb.addWidget(self.st_msg, 1)
        sb.addPermanentWidget(self.st_clip)
        sb.addPermanentWidget(self.st_perf)

    def _build_header(self):
        h = QWidget()
        h.setObjectName("HeaderBar")
        h.setFixedHeight(62)
        lay = QHBoxLayout(h)
        lay.setContentsMargins(16, 6, 16, 6)
        lay.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(theme.app_logo(44))
        lay.addWidget(logo)
        tbox = QVBoxLayout()
        tbox.setSpacing(0)
        t = QLabel("VHS REVIVE")
        t.setObjectName("AppTitle")
        s = QLabel(APP_TAGLINE.upper() + "   ·   v" + APP_VERSION)
        s.setObjectName("AppSub")
        tbox.addStretch(1)
        tbox.addWidget(t)
        tbox.addWidget(s)
        tbox.addStretch(1)
        lay.addLayout(tbox)
        lay.addSpacing(24)

        def hbtn(text, ic, slot, tip, primary=False):
            b = QPushButton("  " + text)
            b.setIcon(theme.icon(ic, "#1a1007" if primary else theme.TEXT))
            b.setIconSize(QSize(16, 16))
            b.setToolTip(tip)
            b.setCursor(Qt.PointingHandCursor)
            if primary:
                b.setObjectName("Primary")
            b.clicked.connect(slot)
            lay.addWidget(b)
            return b

        hbtn("Import", "open", self.import_dialog, "Import video captures (Ctrl+I)")
        self.btn_open_proj = hbtn("Open Project", "film", self.open_project, "Open a .vhsr project (Ctrl+O)")
        self.btn_save_proj = hbtn("Save Project", "save", self.save_project, "Save the project (Ctrl+S)")
        self.btn_snap = hbtn("Snapshot", "snapshot", self.snapshot, "Save the current restored frame as PNG")
        lay.addStretch(1)
        self.std_badge = QLabel("NO CLIP")
        self.std_badge.setObjectName("Badge")
        lay.addWidget(self.std_badge)
        lay.addSpacing(10)
        self.btn_export_hdr = hbtn("Export", "export", self.go_export, "Render the restored video (Ctrl+E)", True)
        about = QToolButton()
        about.setText("?")
        about.setToolTip("About")
        about.setStyleSheet("font-weight:800; font-size: 11pt; padding: 4px 10px;")
        about.clicked.connect(self.about)
        lay.addWidget(about)
        return h

    # ---------------------------------------------------------------- left
    def _build_left(self):
        w, lay = panel("MEDIA BIN")
        w.setMinimumWidth(240)
        w.setMaximumWidth(380)
        self.clip_list = QListWidget()
        self.clip_list.setIconSize(QSize(96, 54))
        self.clip_list.setSpacing(2)
        self.clip_list.setWordWrap(True)
        self.clip_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.clip_list.currentRowChanged.connect(self._select_clip)
        self.clip_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.clip_list.customContextMenuRequested.connect(self._clip_menu)
        lay.addWidget(self.clip_list, 1)
        row = QHBoxLayout()
        b1 = QPushButton("  Import")
        b1.setIcon(theme.icon("plus"))
        b1.clicked.connect(self.import_dialog)
        self.btn_remove = QPushButton("  Remove")
        self.btn_remove.setIcon(theme.icon("trash", theme.DANGER))
        self.btn_remove.setObjectName("Danger")
        self.btn_remove.clicked.connect(self.remove_clip)
        row.addWidget(b1)
        row.addWidget(self.btn_remove)
        lay.addLayout(row)
        lay.addWidget(section("CLIP INFORMATION"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(5)
        self.info = {}
        for r, (k, lbl) in enumerate([("res", "Resolution"), ("fps", "Frame rate"), ("dur", "Duration"),
                                      ("frames", "Frames"), ("std", "Standard"), ("codec", "Codec"),
                                      ("scan", "Scan"), ("audio", "Audio"), ("decoder", "Decoder")]):
            a = QLabel(lbl)
            a.setObjectName("Dim")
            b = QLabel("—")
            b.setWordWrap(True)
            b.setTextInteractionFlags(Qt.TextSelectableByMouse)
            grid.addWidget(a, r, 0, Qt.AlignTop)
            grid.addWidget(b, r, 1)
            self.info[k] = b
        grid.setColumnStretch(1, 1)
        lay.addLayout(grid)
        return w

    # ---------------------------------------------------------------- center
    def _build_center(self):
        w, lay = panel()
        lay.setSpacing(8)
        bar = QHBoxLayout()
        bar.setSpacing(2)
        t = QLabel("VIEWER")
        t.setObjectName("PanelTitle")
        bar.addWidget(t)
        bar.addSpacing(12)
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        for i, (m, label, key) in enumerate([("restored", "Restored", "1"), ("original", "Original", "2"),
                                             ("split", "Split", "3"), ("side", "Side by Side", "4"),
                                             ("diff", "Difference", "5")]):
            b = QToolButton()
            b.setObjectName("Seg")
            b.setText(label)
            b.setCheckable(True)
            b.setToolTip("%s view  (%s)" % (label, key))
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, m=m: self.set_view_mode(m))
            self.mode_group.addButton(b, i)
            bar.addWidget(b)
            if m == "split":
                b.setChecked(True)
        bar.addStretch(1)
        self.zoom_combo = QComboBox()
        self.zoom_combo.addItems(["Fit", "50%", "100%", "200%", "400%"])
        self.zoom_combo.setFixedWidth(84)
        self.zoom_combo.setToolTip("Zoom (mouse wheel / double-click)")
        self.zoom_combo.currentTextChanged.connect(self._zoom_combo)
        bar.addWidget(QLabel("Zoom "))
        bar.addWidget(self.zoom_combo)
        lay.addLayout(bar)

        self.viewer = Viewer()
        self.viewer.zoomChanged.connect(self._zoom_changed)
        lay.addWidget(self.viewer, 1)

        tr = QHBoxLayout()
        tr.setSpacing(4)

        def tbtn(ic, tip, slot, name="Transport", checkable=False):
            b = QToolButton()
            b.setObjectName(name)
            b.setIcon(theme.icon(ic, "#1a1007" if name == "Play" else theme.TEXT))
            b.setIconSize(QSize(20, 20) if name == "Play" else QSize(18, 18))
            b.setToolTip(tip)
            b.setCheckable(checkable)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(slot)
            tr.addWidget(b)
            return b

        self.tc = QLabel("00:00:00:00")
        self.tc.setObjectName("Timecode")
        tr.addWidget(self.tc)
        tr.addSpacing(8)
        tbtn("start", "Go to start (Home)", lambda: self.seek(self.clip.inp if self.clip else 0))
        tbtn("prev", "Previous frame (Left)", lambda: self.step(-1))
        self.btn_play = tbtn("play", "Play / Pause (Space)", self.toggle_play, "Play")
        tbtn("next", "Next frame (Right)", lambda: self.step(1))
        tbtn("end", "Go to end (End)", lambda: self.seek(self.clip.outp if self.clip else 0))
        tr.addSpacing(10)
        self.btn_loop = tbtn("loop", "Loop playback within In/Out", self._toggle_loop, checkable=True)
        tr.addSpacing(10)
        tbtn("in", "Set In point (I)", self.set_in)
        tbtn("out", "Set Out point (O)", self.set_out)
        self.range_lbl = QLabel("IN —   OUT —")
        self.range_lbl.setObjectName("Dim")
        self.range_lbl.setStyleSheet("font-family: %s; font-size: 8.5pt;" % theme.FONT_MONO)
        tr.addWidget(self.range_lbl)
        tr.addStretch(1)
        fl = QLabel("Frame")
        fl.setObjectName("Dim")
        tr.addWidget(fl)
        self.frame_spin = QSpinBox()
        self.frame_spin.setRange(0, 0)
        self.frame_spin.setFixedWidth(90)
        self.frame_spin.setAlignment(Qt.AlignRight)
        self.frame_spin.editingFinished.connect(lambda: self.seek(self.frame_spin.value()))
        tr.addWidget(self.frame_spin)
        lay.addLayout(tr)

        self.timeline = Timeline()
        self.timeline.seek.connect(self.seek)
        lay.addWidget(self.timeline)
        return w

    # ---------------------------------------------------------------- right
    def _build_right(self):
        w, lay = panel()
        w.setMinimumWidth(350)
        w.setMaximumWidth(520)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_restore_tab(), "RESTORE")
        self.tabs.addTab(self._build_export_tab(), "EXPORT")
        self.tabs.addTab(self._build_queue_tab(), "QUEUE")
        lay.addWidget(self.tabs)
        return w

    def _build_restore_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(6)
        lay.addWidget(section("PRESET"))
        prow = QHBoxLayout()
        self.preset_combo = QComboBox()
        self.preset_combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.preset_combo.setMinimumContentsLength(14)
        self.preset_combo.setToolTip("Load a restoration preset for the current clip")
        self.preset_combo.activated.connect(self._apply_preset_from_combo)
        prow.addWidget(self.preset_combo, 1)
        b = QToolButton()
        b.setIcon(theme.icon("save"))
        b.setToolTip("Save current chain as a user preset")
        b.clicked.connect(self.save_preset)
        prow.addWidget(b)
        b2 = QToolButton()
        b2.setIcon(theme.icon("copy"))
        b2.setToolTip("Apply current settings to all clips")
        b2.clicked.connect(self.apply_to_all)
        prow.addWidget(b2)
        lay.addLayout(prow)

        split = QSplitter(Qt.Vertical)
        split.setChildrenCollapsible(False)
        top = QWidget()
        tl = QVBoxLayout(top)
        tl.setContentsMargins(0, 0, 0, 0)
        tl.setSpacing(4)
        hrow = QHBoxLayout()
        hrow.addWidget(section("RESTORATION CHAIN"))
        hrow.addStretch(1)
        self.chain_count = QLabel("")
        self.chain_count.setObjectName("Dim")
        self.chain_count.setStyleSheet("font-size: 8pt; padding-top: 8px;")
        hrow.addWidget(self.chain_count)
        for ic, tip, d in (("up", "Move filter up", -1), ("down", "Move filter down", 1)):
            bb = QToolButton()
            bb.setIcon(theme.icon(ic, theme.DIM))
            bb.setToolTip(tip)
            bb.clicked.connect(lambda _=False, d=d: self.move_filter(d))
            hrow.addWidget(bb)
        tl.addLayout(hrow)
        self.chain_list = QListWidget()
        self.chain_list.setDragDropMode(QAbstractItemView.InternalMove)
        self.chain_list.setDefaultDropAction(Qt.MoveAction)
        self.chain_list.setIconSize(QSize(14, 14))
        self.chain_list.currentRowChanged.connect(self._select_filter)
        self.chain_list.itemChanged.connect(self._chain_item_changed)
        self.chain_list.model().rowsMoved.connect(self._chain_reordered)
        tl.addWidget(self.chain_list, 1)
        split.addWidget(top)

        self.params = ParamPanel()
        self.params.paramChanged.connect(self._chain_changed)
        self.params.enabledChanged.connect(lambda on: self._sync_chain_checks())
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sc.setWidget(self.params)
        split.addWidget(sc)
        split.setSizes([330, 420])
        lay.addWidget(split, 1)
        return tab

    def _build_export_tab(self):
        tab = QWidget()
        outer = QVBoxLayout(tab)
        outer.setContentsMargins(0, 8, 0, 0)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(0, 0, 6, 0)
        lay.setSpacing(6)
        sc.setWidget(inner)
        outer.addWidget(sc)

        lay.addWidget(section("DESTINATION"))
        drow = QHBoxLayout()
        self.out_dir = QLineEdit()
        self.out_dir.setPlaceholderText("Same folder as source")
        drow.addWidget(self.out_dir, 1)
        bd = QToolButton()
        bd.setIcon(theme.icon("open"))
        bd.setToolTip("Choose output folder")
        bd.clicked.connect(self._pick_out_dir)
        drow.addWidget(bd)
        lay.addLayout(drow)
        self.out_suffix = QLineEdit("_restored")
        f0 = QFormLayout()
        f0.setLabelAlignment(Qt.AlignLeft)
        f0.addRow("File suffix", self.out_suffix)
        lay.addLayout(f0)

        lay.addWidget(section("VIDEO"))
        f = QFormLayout()
        f.setVerticalSpacing(8)
        self.codec_combo = QComboBox()
        self.codec_combo.addItems(list(CODECS.keys()))
        self.codec_combo.currentTextChanged.connect(self._codec_changed)
        f.addRow("Format", self.codec_combo)
        self.variant_combo = QComboBox()
        self.variant_combo.setToolTip("Codec variant / profile of the selected format")
        self.variant_lbl = QLabel("Codec")
        f.addRow(self.variant_lbl, self.variant_combo)
        self.pred_combo = QComboBox()
        self.pred_combo.setToolTip("Prediction method of the lossless codec: median gives the smallest files")
        self.pred_lbl = QLabel("Prediction")
        f.addRow(self.pred_lbl, self.pred_combo)
        self.res_combo = QComboBox()
        self.res_combo.addItems(list(RESOLUTIONS.keys()))
        self.res_combo.setToolTip("Resolution of the exported video. The restored picture is scaled with "
                                  "Lanczos resampling.")
        self.res_combo.currentTextChanged.connect(self._res_changed)
        f.addRow("Resolution", self.res_combo)
        self.aspect_combo = QComboBox()
        self.aspect_combo.addItems(list(SOURCE_ASPECTS.keys()))
        self.aspect_combo.setToolTip("Shape of the picture on the tape. Almost all VHS recordings are 4:3.")
        self.aspect_combo.currentTextChanged.connect(self._res_changed)
        f.addRow("Picture aspect", self.aspect_combo)
        self.fit_combo = QComboBox()
        self.fit_combo.addItems(FIT_MODES)
        self.fit_combo.setToolTip("Fit: keeps the whole picture and adds black bars (pillarbox).\n"
                                  "Crop to fill: fills the frame and cuts the top and bottom.\n"
                                  "Stretch: fills the frame and distorts the picture.")
        self.fit_combo.currentTextChanged.connect(self._res_changed)
        f.addRow("Scaling", self.fit_combo)
        self.res_info = QLabel("")
        self.res_info.setObjectName("Dim")
        self.res_info.setWordWrap(True)
        self.res_info.setStyleSheet("font-size: 8pt;")
        f.addRow("", self.res_info)
        qrow = QHBoxLayout()
        self.crf = QSlider(Qt.Horizontal)
        self.crf.setRange(10, 30)
        self.crf.setValue(17)
        self.crf.setInvertedAppearance(True)
        self.crf_lbl = QLabel()
        self.crf_lbl.setFixedWidth(92)
        self.crf.valueChanged.connect(self._crf_label)
        qrow.addWidget(self.crf, 1)
        qrow.addWidget(self.crf_lbl)
        f.addRow("Quality", qrow)
        self.speed = QComboBox()
        self.speed.addItems(SPEEDS)
        self.speed.setCurrentText("medium")
        f.addRow("Encoder speed", self.speed)
        self.range_combo = QComboBox()
        self.range_combo.addItems(["In / Out range", "Whole clip"])
        f.addRow("Range", self.range_combo)
        self.workers = QSpinBox()
        self.workers.setRange(0, 32)
        self.workers.setSpecialValueText("Auto (%d)" % auto_workers(10 ** 6))
        f.addRow("Parallel renders", self.workers)
        lay.addLayout(f)
        self._crf_label(self.crf.value())
        self._res_changed()
        self._codec_changed(self.codec_combo.currentText())

        lay.addWidget(section("AUDIO"))
        fa = QFormLayout()
        fa.setVerticalSpacing(8)
        self.keep_audio = QCheckBox()
        self.keep_audio.setChecked(True)
        fa.addRow("Keep audio track", self.keep_audio)
        self.hiss = QCheckBox()
        self.hiss.setChecked(True)
        fa.addRow("Tape hiss reduction", self.hiss)
        self.hiss_amt = QSlider(Qt.Horizontal)
        self.hiss_amt.setRange(4, 30)
        self.hiss_amt.setValue(12)
        fa.addRow("Hiss reduction (dB)", self.hiss_amt)
        self.hum = QComboBox()
        self.hum.addItems(["Off", "50 Hz", "60 Hz"])
        fa.addRow("Mains hum removal", self.hum)
        self.normalize = QCheckBox()
        fa.addRow("Normalize loudness", self.normalize)
        lay.addLayout(fa)

        for cb in inner.findChildren(QComboBox):
            cb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            cb.setMinimumContentsLength(12)
            cb.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        lay.addSpacing(8)
        self.btn_render = QPushButton("  Render Now")
        self.btn_render.setObjectName("Primary")
        self.btn_render.setIcon(theme.icon("export", "#1a1007"))
        self.btn_render.setMinimumHeight(40)
        self.btn_render.clicked.connect(lambda: self.queue_current(start_tab=True))
        lay.addWidget(self.btn_render)
        brow = QHBoxLayout()
        self.btn_q_all = QPushButton("  Queue All Clips")
        self.btn_q_all.setIcon(theme.icon("queue"))
        self.btn_q_all.clicked.connect(self.queue_all)
        brow.addWidget(self.btn_q_all)
        lay.addLayout(brow)
        lay.addWidget(section("PROGRESS"))
        self.prog = QProgressBar()
        self.prog.setRange(0, 1000)
        self.prog.setValue(0)
        self.prog.setFormat("Idle")
        lay.addWidget(self.prog)
        self.prog_lbl = QLabel("")
        self.prog_lbl.setObjectName("Dim")
        lay.addWidget(self.prog_lbl)
        self.btn_cancel = QPushButton("  Cancel Render")
        self.btn_cancel.setIcon(theme.icon("stop", theme.DANGER))
        self.btn_cancel.setObjectName("Danger")
        self.btn_cancel.clicked.connect(self.queue.cancel_current)
        lay.addWidget(self.btn_cancel)
        lay.addStretch(1)
        return tab

    def _build_queue_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.addWidget(section("RENDER QUEUE"))
        self.queue_list = QListWidget()
        self.queue_list.setWordWrap(True)
        lay.addWidget(self.queue_list, 1)
        row = QHBoxLayout()
        b1 = QPushButton("Cancel All")
        b1.clicked.connect(self.queue.cancel_all)
        b2 = QPushButton("Clear Finished")
        b2.clicked.connect(self._clear_finished)
        b3 = QPushButton("Open Folder")
        b3.clicked.connect(self._open_out_folder)
        row.addWidget(b1)
        row.addWidget(b2)
        row.addWidget(b3)
        lay.addLayout(row)
        lay.addWidget(section("LOG"))
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumBlockCount(500)
        self.log_box.setMinimumHeight(140)
        lay.addWidget(self.log_box)
        return tab

    def _shortcuts(self):
        def sc(key, fn):
            s = QShortcut(QKeySequence(key), self)
            s.setContext(Qt.WindowShortcut)
            s.activated.connect(fn)
        sc("Space", self.toggle_play)
        sc("Left", lambda: self.step(-1))
        sc("Right", lambda: self.step(1))
        sc("Shift+Left", lambda: self.step(-10))
        sc("Shift+Right", lambda: self.step(10))
        sc("Home", lambda: self.seek(self.clip.inp if self.clip else 0))
        sc("End", lambda: self.seek(self.clip.outp if self.clip else 0))
        sc("I", self.set_in)
        sc("O", self.set_out)
        sc("Ctrl+I", self.import_dialog)
        sc("Ctrl+O", self.open_project)
        sc("Ctrl+S", self.save_project)
        sc("Ctrl+E", self.go_export)
        for i, m in enumerate(Viewer.MODES):
            sc(str(i + 1), lambda m=m: self.set_view_mode(m))

    # ================================================================== presets
    def _load_presets(self):
        self.presets = builtin_presets()
        n_builtin = len(self.presets)
        user = load_user_presets()
        self.preset_combo.clear()
        for name in self.presets:
            self.preset_combo.addItem(name)
        if user:
            self.preset_combo.insertSeparator(self.preset_combo.count())
            for name, chain in user.items():
                self.presets["★ " + name] = chain
                self.preset_combo.addItem("★ " + name)
        self.preset_combo.setCurrentText(DEFAULT_PRESET)

    def _apply_preset_from_combo(self, _idx=None):
        name = self.preset_combo.currentText()
        if self.clip is None or name not in self.presets:
            return
        self.clip.chain = chain_from_dicts(self.presets[name])
        self._populate_chain()
        self._chain_changed()
        self._status("Preset applied: %s" % name)

    def save_preset(self):
        if self.clip is None:
            return
        name, ok = QInputDialog.getText(self, "Save Preset", "Preset name:")
        if ok and name.strip():
            save_user_preset(name.strip(), chain_to_dicts(self.clip.chain))
            self._load_presets()
            self.preset_combo.setCurrentText("★ " + name.strip())
            self._status("Preset saved.")

    def apply_to_all(self):
        if self.clip is None:
            return
        d = chain_to_dicts(self.clip.chain)
        for c in self.clips:
            c.chain = chain_from_dicts(d)
        self._status("Settings applied to %d clip(s)." % len(self.clips))

    # ================================================================== clips
    def import_dialog(self):
        filters = ["All video formats (%s)" % " ".join("*" + e for e in VIDEO_EXTENSIONS)]
        for name, exts in VIDEO_FORMAT_GROUPS.items():
            filters.append("%s (%s)" % (name, " ".join("*" + e for e in exts)))
        filters.append("All files (*.*)")
        files, _ = QFileDialog.getOpenFileNames(self, "Import videos", "", ";;".join(filters))
        if files:
            self.add_files(files)

    def add_files(self, files):
        name = self.preset_combo.currentText()
        chain = self.presets.get(name) or self.presets[DEFAULT_PRESET]
        added = 0
        QApplication.setOverrideCursor(Qt.WaitCursor)
        failed = []
        for f in files:
            self._status("Opening %s ..." % os.path.basename(f))
            QApplication.processEvents()
            try:
                c = Clip(f, chain)
            except Exception as e:
                failed.append("%s\n    %s" % (os.path.basename(f), str(e).splitlines()[0] if str(e) else "unknown error"))
                continue
            self.clips.append(c)
            it = QListWidgetItem(self._clip_label(c))
            it.setIcon(theme.icon("film", theme.DIM))
            it.setToolTip(c.path)
            self.clip_list.addItem(it)
            added += 1
        QApplication.restoreOverrideCursor()
        if failed:
            QMessageBox.warning(self, APP_NAME, "These files could not be opened as video:\n\n" + "\n".join(failed))
        if added:
            self.clip_list.setCurrentRow(self.clip_list.count() - 1)
            self._status("Imported %d clip(s)." % added)
        self._update_enabled()

    def _clip_label(self, c):
        return "%s\n%dx%d · %.2f fps · %s" % (c.name, c.width, c.height, c.fps, timecode(c.frames, c.fps)[:8])

    def remove_clip(self):
        row = self.clip_list.currentRow()
        if row < 0:
            return
        self.pause()
        self.clips.pop(row)
        self.clip_list.takeItem(row)
        if not self.clips:
            self.clip = None
            self.viewer.clear()
            self.timeline.set_clip(0, 25)
            self._populate_chain()
            self._show_info(None)
        self._update_enabled()

    def _clip_menu(self, pos):
        it = self.clip_list.itemAt(pos)
        if not it:
            return
        m = QMenu(self)
        a1 = m.addAction("Open containing folder")
        a2 = m.addAction("Remove from project")
        act = m.exec(self.clip_list.mapToGlobal(pos))
        if act == a1:
            c = self.clips[self.clip_list.row(it)]
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(c.path)))
        elif act == a2:
            self.clip_list.setCurrentItem(it)
            self.remove_clip()

    def _select_clip(self, row):
        self.pause()
        if row < 0 or row >= len(self.clips):
            return
        if self.clip is not None:
            self.clip.pos = self.timeline.pos
        self.clip = self.clips[row]
        c = self.clip
        self._show_info(c)
        self.timeline.set_clip(c.frames, c.fps)
        self.timeline.set_range(c.inp, c.outp)
        for idx, q in c.thumbs.items():
            self.timeline.add_thumb(idx, q)
        if not c.thumbs:
            self.thumbs.start(c.path, c.frames)
        self.frame_spin.setRange(0, c.frames - 1)
        self._populate_chain()
        self.chain_ver += 1
        self._update_range_label()
        self.seek(c.pos)
        self._update_enabled()

    def _show_info(self, c):
        if c is None:
            for b in self.info.values():
                b.setText("—")
            self.std_badge.setText("NO CLIP")
            self.st_clip.setText("")
            return
        self.info["res"].setText("%d × %d" % (c.width, c.height))
        self.info["fps"].setText("%.3f fps" % c.fps)
        self.info["dur"].setText(timecode(c.frames, c.fps))
        self.info["frames"].setText(str(c.frames))
        self.info["std"].setText(c.standard)
        self.info["codec"].setText(c.codec)
        self.info["scan"].setText({True: "Interlaced", False: "Progressive"}.get(c.interlaced, "Unknown (assume interlaced)"))
        self.info["audio"].setText(c.audio or "None")
        self.info["decoder"].setText(c.backend)
        self.std_badge.setText(c.standard.split(" (")[0].upper())
        self.st_clip.setText("%s  ·  %dx%d" % (c.name, c.width, c.height))

    def _on_thumb(self, path, idx, qimg):
        for c in self.clips:
            if c.path == path:
                c.thumbs[idx] = qimg
                if c.icon is None:
                    c.icon = QIcon(QPixmap.fromImage(qimg))
                    row = self.clips.index(c)
                    self.clip_list.item(row).setIcon(c.icon)
                if c is self.clip:
                    self.timeline.add_thumb(idx, qimg)

    # ================================================================== chain
    def _populate_chain(self):
        self.chain_list.blockSignals(True)
        self.chain_list.clear()
        if self.clip is not None:
            for i, f in enumerate(self.clip.chain):
                it = QListWidgetItem("%s" % f.name)
                it.setData(Qt.UserRole, f.fid)
                it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled)
                it.setCheckState(Qt.Checked if f.enabled else Qt.Unchecked)
                it.setIcon(dot_icon(CATEGORY_COLORS.get(f.category, theme.DIM)))
                it.setToolTip(f.description)
                self.chain_list.addItem(it)
        self.chain_list.blockSignals(False)
        if self.clip is not None and self.clip.chain:
            self.chain_list.setCurrentRow(0)
        else:
            self.params.set_filter(None)
        self._update_chain_count()

    def _update_chain_count(self):
        if self.clip is None:
            self.chain_count.setText("")
            return
        n = sum(1 for f in self.clip.chain if f.enabled)
        self.chain_count.setText("%d / %d active" % (n, len(self.clip.chain)))

    def _select_filter(self, row):
        if self.clip is None or row < 0 or row >= len(self.clip.chain):
            self.params.set_filter(None)
            return
        self.params.set_filter(self.clip.chain[row])

    def _chain_item_changed(self, it):
        if self.clip is None:
            return
        fid = it.data(Qt.UserRole)
        for f in self.clip.chain:
            if f.fid == fid:
                f.enabled = it.checkState() == Qt.Checked
        self.params.sync_enabled()
        self._chain_changed()

    def _sync_chain_checks(self):
        if self.clip is None:
            return
        self.chain_list.blockSignals(True)
        for i in range(self.chain_list.count()):
            it = self.chain_list.item(i)
            f = next(x for x in self.clip.chain if x.fid == it.data(Qt.UserRole))
            it.setCheckState(Qt.Checked if f.enabled else Qt.Unchecked)
        self.chain_list.blockSignals(False)
        self._update_chain_count()

    def _chain_reordered(self, *args):
        if self.clip is None:
            return
        order = [self.chain_list.item(i).data(Qt.UserRole) for i in range(self.chain_list.count())]
        by = {f.fid: f for f in self.clip.chain}
        self.clip.chain = [by[o] for o in order if o in by]
        self._chain_changed()

    def move_filter(self, d):
        row = self.chain_list.currentRow()
        if self.clip is None or row < 0:
            return
        nr = row + d
        if nr < 0 or nr >= len(self.clip.chain):
            return
        ch = self.clip.chain
        ch[row], ch[nr] = ch[nr], ch[row]
        self._populate_chain()
        self.chain_list.setCurrentRow(nr)
        self._chain_changed()

    def _chain_changed(self):
        self.chain_ver += 1
        self._update_chain_count()
        self._request_frame(self.timeline.pos)

    # ================================================================== playback
    def _request_frame(self, idx):
        if self.clip is None:
            return
        processed = self.viewer.mode != "original" or not self.playing
        self.preview.request(self.clip.path, chain_to_dicts(self.clip.chain), self.chain_ver, idx, processed)

    def seek(self, idx):
        if self.clip is None:
            return
        idx = max(0, min(int(idx), self.clip.frames - 1))
        self.timeline.set_position(idx)
        self.clip.pos = idx
        self.tc.setText(timecode(idx, self.clip.fps))
        self.frame_spin.blockSignals(True)
        self.frame_spin.setValue(idx)
        self.frame_spin.blockSignals(False)
        self._request_frame(idx)

    def step(self, d):
        if self.clip is not None:
            self.pause()
            self.seek(self.timeline.pos + d)

    def _on_frame(self, idx, orig, proc, ms):
        if self.clip is None:
            return
        if proc is None and self.viewer.proc is not None and self.viewer.mode != "original":
            proc = None
        self.viewer.set_frames(orig, proc)
        self.viewer.overlay_text = "%s   #%d" % (timecode(idx, self.clip.fps), idx)
        if ms:
            self._last_ms = ms
            self.st_perf.setText("Render %.0f ms/frame  (%.1f fps)" % (ms, 1000.0 / max(ms, 1)))

    def _on_preview_error(self, msg):
        self._status("Preview error: " + msg.splitlines()[0])
        self._log("Preview error: " + msg)

    def toggle_play(self):
        if self.clip is None:
            return
        if self.playing:
            self.pause()
        else:
            self.playing = True
            self.btn_play.setIcon(theme.icon("pause", "#1a1007"))
            if self.timeline.pos >= self.clip.outp:
                self.seek(self.clip.inp)
            self.play_timer.start(int(1000 / self.clip.fps))

    def pause(self):
        if self.playing:
            self.playing = False
            self.play_timer.stop()
            self.btn_play.setIcon(theme.icon("play", "#1a1007"))
            self._request_frame(self.timeline.pos)

    def _play_tick(self):
        if self.clip is None or not self.playing:
            return
        if not self.preview.idle():
            return
        nxt = self.timeline.pos + 1
        if nxt > self.clip.outp:
            if self.loop:
                nxt = self.clip.inp
            else:
                self.pause()
                return
        self.seek(nxt)

    def _toggle_loop(self):
        self.loop = self.btn_loop.isChecked()

    def set_in(self):
        if self.clip is None:
            return
        self.clip.inp = min(self.timeline.pos, self.clip.outp)
        self.timeline.set_range(self.clip.inp, self.clip.outp)
        self._update_range_label()

    def set_out(self):
        if self.clip is None:
            return
        self.clip.outp = max(self.timeline.pos, self.clip.inp)
        self.timeline.set_range(self.clip.inp, self.clip.outp)
        self._update_range_label()

    def _update_range_label(self):
        c = self.clip
        if c is None:
            self.range_lbl.setText("IN —   OUT —")
            return
        self.range_lbl.setText("IN %s   OUT %s   (%s)" % (timecode(c.inp, c.fps), timecode(c.outp, c.fps),
                                                       timecode(c.outp - c.inp + 1, c.fps)))

    def set_view_mode(self, m):
        self.viewer.set_mode(m)
        self.mode_group.button(Viewer.MODES.index(m)).setChecked(True)
        self._request_frame(self.timeline.pos)

    def _zoom_combo(self, t):
        self.viewer.set_zoom(None if t == "Fit" else float(t.rstrip("%")) / 100.0)

    def _zoom_changed(self, z):
        pass

    # ================================================================== export
    def go_export(self):
        self.tabs.setCurrentIndex(1)

    def _pick_out_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Output folder", self.out_dir.text() or "")
        if d:
            self.out_dir.setText(d)

    def _codec_changed(self, c):
        spec = CODECS.get(c, {})
        lossy = spec.get("lossy", False)
        self.crf.setEnabled(lossy)
        self.speed.setEnabled(lossy)
        variants = list(spec.get("variants", {}).keys())
        self.variant_combo.clear()
        self.variant_combo.addItems(variants)
        if variants:
            self.variant_combo.setCurrentText(spec.get("default", variants[0]))
        self.variant_combo.setVisible(bool(variants))
        self.variant_lbl.setVisible(bool(variants))
        preds = list(spec.get("predictions", {}).keys())
        self.pred_combo.clear()
        self.pred_combo.addItems(preds)
        self.pred_combo.setVisible(bool(preds))
        self.pred_lbl.setVisible(bool(preds))

    def _res_changed(self, *_):
        size = RESOLUTIONS.get(self.res_combo.currentText())
        scaled = size is not None
        self.aspect_combo.setEnabled(scaled)
        self.fit_combo.setEnabled(scaled)
        if not scaled:
            self.res_info.setText("Exports at the size produced by the restoration chain "
                                  "(see Crop & Resize).")
            return
        tw, th = size
        tda = 4 / 3 if (tw, th) == (720, 576) else tw / th
        sa = SOURCE_ASPECTS.get(self.aspect_combo.currentText())
        mode = self.fit_combo.currentText()
        if sa is None:
            txt = "Picture scaled from its pixel size."
        elif mode == "Stretch" or abs(sa - tda) < 0.01:
            txt = "Picture fills the whole %dx%d frame." % (tw, th)
        elif mode.startswith("Fit"):
            if sa < tda:
                txt = "Picture %dx%d centred with black side bars (pillarbox)." % (round(tw * sa / tda), th)
            else:
                txt = "Picture %dx%d centred with black bars top and bottom (letterbox)." % (tw, round(th * tda / sa))
        else:
            txt = "Picture enlarged to fill the frame; %d%% of the height is cropped." % round(100 * (1 - min(sa, tda) / max(sa, tda)))
        if tw * th >= 3840 * 2160:
            txt += " 4K renders are much slower and produce large files."
        self.res_info.setText(txt)

    def _crf_label(self, v):
        q = "Archival" if v <= 13 else "Very high" if v <= 16 else "High" if v <= 19 else "Good" if v <= 23 else "Small file"
        self.crf_lbl.setText("CRF %d · %s" % (v, q))

    def _make_job(self, clip):
        codec = self.codec_combo.currentText()
        ext = CODECS[codec]["ext"]
        out_dir = self.out_dir.text().strip() or os.path.dirname(clip.path)
        base = os.path.splitext(clip.name)[0] + (self.out_suffix.text() or "_restored")
        out = os.path.join(out_dir, base + ext)
        k = 2
        while os.path.exists(out):
            out = os.path.join(out_dir, "%s_%d%s" % (base, k, ext))
            k += 1
        whole = self.range_combo.currentText() == "Whole clip"
        return {
            "source": clip.path, "output": out, "chain": chain_to_dicts(clip.chain),
            "start": 0 if whole else clip.inp, "end": clip.frames - 1 if whole else clip.outp,
            "fps": clip.fps, "codec": codec, "crf": self.crf.value(), "speed": self.speed.currentText(),
            "variant": self.variant_combo.currentText() or None,
            "prediction": self.pred_combo.currentText() or None,
            "audio": self.keep_audio.isChecked(), "hiss": self.hiss.isChecked(),
            "hiss_amount": self.hiss_amt.value(),
            "hum": None if self.hum.currentText() == "Off" else self.hum.currentText(),
            "normalize": self.normalize.isChecked(), "workers": self.workers.value() or None,
            "resolution": self.res_combo.currentText(), "src_aspect": self.aspect_combo.currentText(),
            "fit_mode": self.fit_combo.currentText(),
        }

    def queue_current(self, start_tab=False):
        if self.clip is None:
            return
        if not ffmpeg_exe():
            QMessageBox.critical(self, APP_NAME, "FFmpeg not found - cannot export.")
            return
        self.pause()
        job = self._make_job(self.clip)
        self.queue.add(job)
        self._log("Queued: %s" % job["output"])
        self._refresh_queue()

    def queue_all(self):
        for c in self.clips:
            self.queue.add(self._make_job(c))
        self._refresh_queue()
        self.tabs.setCurrentIndex(2)

    def _on_render_progress(self, jid, done, total, fps, eta):
        self.prog.setValue(int(1000 * done / max(1, total)))
        self.prog.setFormat("%d%%  ·  %d / %d frames" % (100 * done // max(1, total), done, total))
        m, s = divmod(int(eta), 60)
        h, m = divmod(m, 60)
        self.prog_lbl.setText("Speed %.1f fps   ·   Remaining %02d:%02d:%02d" % (fps, h, m, s))

    def _on_job_finished(self, jid, ok, msg):
        self._refresh_queue()
        if ok:
            self.prog.setFormat("Done")
            self.prog.setValue(1000)
            self._status("Render finished: %s" % msg)
        else:
            self.prog.setFormat("Stopped")
            self._status("Render stopped: %s" % msg.splitlines()[0] if msg else "Render stopped")

    def _refresh_queue(self):
        jobs = list(self.queue.jobs)
        if self.queue_list.count() != len(jobs):
            self.queue_list.clear()
            for _ in jobs:
                self.queue_list.addItem(QListWidgetItem())
        colors = {"Queued": theme.DIM, "Rendering": theme.ACCENT, "Done": "#8be37a",
                  "Failed": theme.DANGER, "Cancelled": theme.DIM}
        for i, j in enumerate(jobs):
            it = self.queue_list.item(i)
            name = os.path.basename(j["job"]["output"])
            st = j["status"]
            if st == "Rendering":
                st += " %d%%" % int(j["progress"] * 100)
            res = (j["job"].get("resolution") or "Source").split(" (")[0]
            fmt = j["job"].get("variant") or j["job"]["codec"].split(" (")[0]
            it.setText("%s\n%s  ·  %s  ·  %s" % (name, st, fmt, res))
            it.setIcon(dot_icon(colors.get(j["status"], theme.DIM)))
            it.setData(Qt.UserRole, j["id"])
        busy = self.queue.running()
        self.btn_cancel.setEnabled(busy)

    def _clear_finished(self):
        self.queue.jobs = [j for j in self.queue.jobs if j["status"] in ("Queued", "Rendering")]
        self._refresh_queue()

    def _open_out_folder(self):
        d = self.out_dir.text().strip()
        if not d and self.queue.jobs:
            d = os.path.dirname(self.queue.jobs[-1]["job"]["output"])
        if not d and self.clip:
            d = os.path.dirname(self.clip.path)
        if d:
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    # ================================================================== project / misc
    def save_project(self):
        if not self.clips:
            return
        path = self.project_path
        if not path:
            path, _ = QFileDialog.getSaveFileName(self, "Save Project", "", "VHS Revive project (*.vhsr)")
            if not path:
                return
            if not path.lower().endswith(".vhsr"):
                path += ".vhsr"
        data = {"app": APP_NAME, "version": APP_VERSION,
                "clips": [c.to_dict() for c in self.clips],
                "current": self.clips.index(self.clip) if self.clip in self.clips else 0}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        self.project_path = path
        self._status("Project saved: %s" % path)

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Project", "", "VHS Revive project (*.vhsr)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception as e:
            QMessageBox.warning(self, APP_NAME, "Cannot read project:\n%s" % e)
            return
        self.pause()
        self.clips.clear()
        self.clip_list.clear()
        self.clip = None
        missing = []
        for d in data.get("clips", []):
            if not os.path.exists(d["path"]):
                missing.append(d["path"])
                continue
            c = Clip(d["path"], d.get("chain", []))
            c.inp, c.outp, c.pos = d.get("in", 0), min(d.get("out", c.frames - 1), c.frames - 1), d.get("pos", 0)
            self.clips.append(c)
            it = QListWidgetItem(self._clip_label(c))
            it.setIcon(theme.icon("film", theme.DIM))
            self.clip_list.addItem(it)
        self.project_path = path
        if self.clips:
            self.clip_list.setCurrentRow(min(data.get("current", 0), len(self.clips) - 1))
        if missing:
            QMessageBox.warning(self, APP_NAME, "Missing source files:\n" + "\n".join(missing))
        self._update_enabled()

    def snapshot(self):
        if self.clip is None or self.viewer.proc is None:
            return
        base = os.path.splitext(self.clip.path)[0] + "_frame%06d.png" % self.timeline.pos
        path, _ = QFileDialog.getSaveFileName(self, "Save Snapshot", base, "PNG image (*.png)")
        if path:
            ok, buf = cv2.imencode(".png", self.viewer.proc)
            if ok:
                with open(path, "wb") as fh:
                    fh.write(buf.tobytes())
                self._status("Snapshot saved: %s" % path)

    def about(self):
        QMessageBox.about(self, "About " + APP_NAME,
                          "<h3>%s %s</h3><p>%s</p>"
                          "<p>Restoration of analog video tapes: VHS, S-VHS, Video8 — SECAM, PAL and NTSC.</p>"
                          "<p><b>Filters:</b> line TBC, head-switching repair, dropout removal, motion-adaptive "
                          "deinterlacing, SECAM fire &amp; chroma restoration, chroma cleanup, stabilizer, "
                          "flicker removal, temporal &amp; spatial denoise, colour restoration, levels, detail "
                          "enhance, crop &amp; resize.</p>"
                          "<p><b>Shortcuts:</b> Space play · ←/→ step · I/O in/out · 1-5 view modes · "
                          "Ctrl+I import · Ctrl+S save · Ctrl+E export</p>"
                          "<p style='color:#8a93a6'>Built with Python, Qt (PySide6), OpenCV, NumPy and FFmpeg.</p>"
                          % (APP_NAME, APP_VERSION, APP_TAGLINE))

    def _update_enabled(self):
        has = self.clip is not None
        for w in (self.btn_save_proj, self.btn_snap, self.btn_export_hdr, self.btn_render, self.btn_q_all,
                  self.btn_remove):
            w.setEnabled(has)

    def _status(self, msg):
        self.st_msg.setText(msg)

    def _log(self, msg):
        self.log_box.appendPlainText(msg)

    # ---------------------------------------------------------------- drag & drop
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        files = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        projs = [f for f in files if f.lower().endswith(".vhsr")]
        vids = [f for f in files if os.path.isfile(f) and not f.lower().endswith(".vhsr")]
        if vids:
            self.add_files(vids)
        elif projs:
            QMessageBox.information(self, APP_NAME, "Use Open Project to load project files.")

    def closeEvent(self, e):
        if self.queue.running():
            r = QMessageBox.question(self, APP_NAME, "A render is in progress. Cancel it and quit?")
            if r != QMessageBox.Yes:
                e.ignore()
                return
            self.queue.cancel_all()
        self.preview.stop()
        e.accept()
