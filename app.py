"""
Aliwanchi Vocal Isolator — AI destekli vokal / enstrümantal ayırıcı.
Demucs + UVR/Roformer (audio-separator) motorları, GPU hızlandırmalı.

made by uritchan
"""
import sys
import os
import re
import math
import shutil
import ctypes
import subprocess
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QPointF, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPainter, QColor, QRadialGradient, QIcon
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QPushButton,
    QLabel, QFileDialog, QProgressBar, QComboBox, QListWidget, QListWidgetItem,
    QMessageBox, QFrame, QPlainTextEdit, QSizePolicy
)

APP_NAME = "Aliwanchi Vocal Isolator"
APP_VERSION = "1.0"
APP_AUTHOR = "uritchan"

APP_DIR = Path(__file__).parent
OUTPUT_DIR = APP_DIR / "output"
ULTRA_MODEL_DIR = APP_DIR / "models_ultra"


def _resolve_audio_separator():
    """audio-separator.exe'yi bul — venv adı/konumu ne olursa olsun.
    Uygulama venv'in python'uyla çalıştığı için exe, sys.executable ile
    aynı Scripts klasöründedir; bulunamazsa PATH'e ve sabit yola bakılır."""
    candidates = [
        Path(sys.executable).parent / "audio-separator.exe",
        Path(sys.executable).parent / "audio-separator",  # olası uzantısız
        APP_DIR / "venv" / "Scripts" / "audio-separator.exe",
    ]
    for c in candidates:
        if c.exists():
            return c
    found = shutil.which("audio-separator")
    return Path(found) if found else candidates[0]


AUDIO_SEPARATOR_EXE = _resolve_audio_separator()

AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac", ".opus", ".wma", ".aiff", ".aif"}

ENGINES = {
    "Demucs (hızlı, çok modlu)": "demucs",
    "Ultra Kalite (UVR/Roformer, en temiz vokal)": "ultra",
    "Ensemble (çoklu model, en yüksek SDR)": "ensemble",
}

DEMUCS_MODELS = {
    "htdemucs (hızlı, dengeli)": "htdemucs",
    "htdemucs_ft (ince ayarlı, daha yavaş, daha kaliteli)": "htdemucs_ft",
    "mdx_extra (yüksek kalite)": "mdx_extra",
}

ULTRA_MODELS = {
    "Mel-Band Roformer (önerilen — en yüksek vokal SDR: 12.6)": "vocals_mel_band_roformer.ckpt",
    "BS-Roformer (dengeli — vokal 11.8 / enstrümantal 16.5, en iyi enstrümantal)": "model_bs_roformer_ep_317_sdr_12.9755.ckpt",
    "MDX-Net Main (hızlı/ONNX — vokal 10.2 / enstrümantal 15.4)": "UVR_MDXNET_Main.onnx",
    "Kim Vocal 2 (hızlı/ONNX — MDX-Net Main ile SDR'de eşit: 10.2/15.4)": "Kim_Vocal_2.onnx",
    "VR Arch (eski nesil — en düşük skor: vokal 8.3 / enstrümantal 13.6)": "4_HP-Vocal-UVR.pth",
}

ENSEMBLE_PRESETS = {
    "Vokal Dengeli (önerilen)": "vocal_balanced",
    "Vokal Temiz (min. sızıntı)": "vocal_clean",
    "Vokal Tam (armoni dahil)": "vocal_full",
    "Karaoke (lead vokali sil)": "karaoke",
}

DEMUCS_MODE_LABELS = [
    "Sadece Vokal / Enstrümantal (hızlı, 2 parça)",
    "Tüm Kaynaklar (vokal, davul, bas, diğer)",
]

STEM_MODE_LABELS = [
    "Vokal + Enstrümantal (ikisi de)",
    "Sadece Vokal",
    "Sadece Enstrümantal",
]
STEM_MODE_MAP = {
    "Vokal + Enstrümantal (ikisi de)": None,
    "Sadece Vokal": "Vocals",
    "Sadece Enstrümantal": "Instrumental",
}

QUALITY_LABELS = ["Hızlı (varsayılan)", "Yüksek Kalite", "Maksimum (yavaş)"]

DEMUCS_QUALITY = {
    "Hızlı (varsayılan)": {"shifts": "1", "overlap": "0.25"},
    "Yüksek Kalite": {"shifts": "2", "overlap": "0.5"},
    "Maksimum (yavaş)": {"shifts": "5", "overlap": "0.75"},
}

ULTRA_QUALITY = {
    "Hızlı (varsayılan)": {},
    "Yüksek Kalite": {"--mdxc_overlap": "16", "--mdx_overlap": "0.5"},
    "Maksimum (yavaş)": {"--mdxc_overlap": "25", "--mdx_overlap": "0.75"},
}

FORMAT_LABELS = [
    "16-bit WAV (standart)", "24-bit WAV (yüksek)", "32-bit WAV (stüdyo)",
    "FLAC (kayıpsız)", "MP3 320kbps (küçük dosya)",
]

FORMAT_OPTIONS = {
    "16-bit WAV (standart)": {"demucs_flags": [], "ultra_fmt": "WAV"},
    "24-bit WAV (yüksek)": {"demucs_flags": ["--int24"], "ultra_fmt": "WAV"},
    "32-bit WAV (stüdyo)": {"demucs_flags": ["--float32"], "ultra_fmt": "WAV"},
    "FLAC (kayıpsız)": {"demucs_flags": ["--flac"], "ultra_fmt": "FLAC"},
    "MP3 320kbps (küçük dosya)": {"demucs_flags": ["--mp3", "--mp3-bitrate", "320"], "ultra_fmt": "MP3"},
}

PERCENT_RE = re.compile(r"(\d{1,3})%\|")
DEMUCS_TRACK_RE = re.compile(r"^Separating track (.+)$")


class SeparationWorker(QThread):
    file_progress = Signal(int, int, str)
    percent_progress = Signal(int)
    log_line = Signal(str)
    finished_ok = Signal(str)
    finished_err = Signal(str)
    cancelled = Signal()

    def __init__(self, files, engine, model_name, stem_mode, quality_label, format_label):
        super().__init__()
        self.files = files
        self.engine = engine
        self.model_name = model_name
        self.stem_mode = stem_mode
        self.quality_label = quality_label
        self.format_label = format_label
        self.current_proc = None
        self._cancel_requested = False

    def cancel(self):
        self._cancel_requested = True
        if self.current_proc and self.current_proc.poll() is None:
            try:
                self.current_proc.terminate()
            except Exception:
                pass

    def run(self):
        try:
            if self.engine == "demucs":
                self._run_demucs()
            elif self.engine == "ultra":
                self._run_ultra()
            else:
                self._run_ensemble()
        except Exception as e:
            if not self._cancel_requested:
                self.finished_err.emit(str(e))
            return
        if self._cancel_requested:
            self.cancelled.emit()

    def _popen_stream(self, args):
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        # encoding=utf-8 + errors=replace: locale (Türkçe cp1254) çözümlemesi
        # dosya adı/yolda Türkçe/emoji karakteri olunca UnicodeDecodeError ile
        # worker thread'i çökertiyordu; utf-8 + replace bunu güvenli hale getirir.
        proc = subprocess.Popen(
            args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
            bufsize=1, creationflags=creationflags,
        )
        self.current_proc = proc
        return proc

    def _stream_lines(self, proc):
        for raw in proc.stdout:
            line = raw.rstrip()
            if not line:
                continue
            self.log_line.emit(line)
            yield line

    def _run_demucs(self):
        python_exe = sys.executable
        runner = str(APP_DIR / "run_demucs.py")
        q = DEMUCS_QUALITY[self.quality_label]
        fmt = FORMAT_OPTIONS[self.format_label]
        args = [
            python_exe, runner,
            "-n", self.model_name,
            "-o", str(OUTPUT_DIR),
            "--shifts", q["shifts"],
            "--overlap", q["overlap"],
        ]
        args += fmt["demucs_flags"]
        if self.stem_mode:
            args += ["--two-stems", "vocals"]
        args += self.files

        proc = self._popen_stream(args)
        idx = 0
        for line in self._stream_lines(proc):
            m = DEMUCS_TRACK_RE.match(line)
            if m:
                idx += 1
                self.file_progress.emit(idx, len(self.files), Path(m.group(1)).name)
                self.percent_progress.emit(0)
                continue
            m2 = PERCENT_RE.search(line)
            if m2:
                self.percent_progress.emit(int(m2.group(1)))
        proc.wait()

        if proc.returncode != 0:
            if not self._cancel_requested:
                self.finished_err.emit(f"Demucs çıkış kodu: {proc.returncode}")
            return
        self.finished_ok.emit(str(OUTPUT_DIR / self.model_name))

    def _run_ultra_like(self, base_args_fn, out_dir):
        total = len(self.files)
        for idx, f in enumerate(self.files, start=1):
            if self._cancel_requested:
                return
            self.file_progress.emit(idx, total, Path(f).name)
            self.percent_progress.emit(0)

            args = base_args_fn() + [f]
            proc = self._popen_stream(args)
            for line in self._stream_lines(proc):
                m2 = PERCENT_RE.search(line)
                if m2:
                    self.percent_progress.emit(int(m2.group(1)))
            proc.wait()

            if proc.returncode != 0:
                if not self._cancel_requested:
                    self.finished_err.emit(
                        f"Çıkış kodu: {proc.returncode} (dosya: {Path(f).name})")
                return
        if not self._cancel_requested:
            self.finished_ok.emit(str(out_dir))

    def _run_ultra(self):
        exe = str(AUDIO_SEPARATOR_EXE)
        q = ULTRA_QUALITY[self.quality_label]
        fmt = FORMAT_OPTIONS[self.format_label]
        out_dir = OUTPUT_DIR / "ultra"

        def base_args():
            args = [
                exe, "-m", self.model_name,
                "--output_dir", str(out_dir),
                "--output_format", fmt["ultra_fmt"],
                "--use_soundfile",
                "--model_file_dir", str(ULTRA_MODEL_DIR),
            ]
            for flag, val in q.items():
                args += [flag, val]
            if self.stem_mode:
                args += ["--single_stem", self.stem_mode]
            return args

        self._run_ultra_like(base_args, out_dir)

    def _run_ensemble(self):
        exe = str(AUDIO_SEPARATOR_EXE)
        fmt = FORMAT_OPTIONS[self.format_label]
        out_dir = OUTPUT_DIR / "ensemble"

        def base_args():
            args = [
                exe, "--ensemble_preset", self.model_name,
                "--output_dir", str(out_dir),
                "--output_format", fmt["ultra_fmt"],
                "--use_soundfile",
                "--model_file_dir", str(ULTRA_MODEL_DIR),
            ]
            if self.stem_mode:
                args += ["--single_stem", self.stem_mode]
            return args

        self._run_ultra_like(base_args, out_dir)


# ---------------------------------------------------------------------------
# Visual layer: glass background, glass cards, animated controls
# ---------------------------------------------------------------------------

def apply_dark_titlebar(hwnd):
    try:
        dwmapi = ctypes.windll.dwmapi
        value = ctypes.c_int(1)
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
    except Exception:
        pass


class GlassBackground(QWidget):
    """Self-painted soft blurred aurora background (no OS compositor needed)."""

    BLOBS = [
        (QColor(74, 125, 252), 0.22, 0.18, 0.60, 0.35, 380),
        (QColor(168, 85, 247), 0.82, 0.78, -0.45, 0.50, 340),
        (QColor(34, 211, 238), 0.78, 0.14, 0.40, -0.60, 300),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._t = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(40)

    def _tick(self):
        self._t += 0.015
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = max(self.width(), 1), max(self.height(), 1)
        painter.fillRect(self.rect(), QColor(11, 14, 20))

        for color, fx, fy, ax, ay, radius in self.BLOBS:
            cx = w * fx + math.sin(self._t * ax) * w * 0.05
            cy = h * fy + math.cos(self._t * ay) * h * 0.05
            grad = QRadialGradient(QPointF(cx, cy), radius)
            c1 = QColor(color)
            c1.setAlpha(85)
            c2 = QColor(color)
            c2.setAlpha(0)
            grad.setColorAt(0.0, c1)
            grad.setColorAt(1.0, c2)
            painter.setBrush(grad)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(cx, cy), radius, radius)
        painter.end()


class AnimatedButton(QPushButton):
    """QPushButton; basış/hover geri bildirimi QSS :pressed/:hover ile verilir.

    Not: Önceki sürüm QGraphicsOpacityEffect + opaklık animasyonu kullanıyordu;
    ama buton bir tıklamayla işlem başlatıp hemen setVisible(False) ile
    gizlenince "bırakma" animasyonu tamamlanamıyor, opaklık 0.6'da takılı
    kalıyor ve buton tekrar gösterildiğinde metin soluk/bozuk görünüyordu.
    Ayrıca QGraphicsOpacityEffect yüksek-DPI'da metni offscreen pixmap'e
    çizerken bozabiliyor. Bu yüzden efekt tamamen kaldırıldı."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setCursor(Qt.PointingHandCursor)


CARD_QSS = """
QFrame#glassCard {
    background: rgba(255, 255, 255, 22);
    border: 1px solid rgba(255, 255, 255, 45);
    border-radius: 18px;
}
QLabel { color: #e8ebf5; background: transparent; }
QLabel#subtitle { color: rgba(232, 235, 245, 160); }
QLabel#fileLabel { color: #bfe3ff; font-weight: 600; }
QLabel#signature { color: rgba(232, 235, 245, 110); font-size: 11px; font-style: italic; background: transparent; }
QComboBox {
    background: rgba(0, 0, 0, 90);
    color: #f0f2fa;
    border: 1px solid rgba(255, 255, 255, 55);
    border-radius: 10px;
    padding: 7px 12px;
    min-height: 22px;
}
QComboBox:disabled { color: rgba(240, 242, 250, 90); }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView {
    background: #171a22;
    color: #f0f2fa;
    selection-background-color: #4a7dfc;
    border-radius: 8px;
    outline: none;
}
QListWidget {
    background: rgba(0, 0, 0, 70);
    color: #e8ebf5;
    border: 1px solid rgba(255, 255, 255, 40);
    border-radius: 14px;
    padding: 6px;
}
QPlainTextEdit {
    background: rgba(0, 0, 0, 80);
    color: rgba(210, 215, 230, 200);
    border: 1px solid rgba(255, 255, 255, 30);
    border-radius: 12px;
    font-family: Consolas, monospace;
    font-size: 10px;
    padding: 6px;
}
QProgressBar {
    background: rgba(0, 0, 0, 70);
    border: 1px solid rgba(255, 255, 255, 40);
    border-radius: 10px;
    text-align: center;
    color: white;
    min-height: 18px;
}
QProgressBar::chunk {
    border-radius: 9px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #4a7dfc, stop:1 #22d3ee);
}
QPushButton#secondary {
    background: rgba(255, 255, 255, 30);
    color: #f0f2fa;
    border: 1px solid rgba(255, 255, 255, 55);
    border-radius: 12px;
    padding: 9px;
    font-weight: 600;
}
QPushButton#secondary:hover { background: rgba(255, 255, 255, 48); }
QPushButton#secondary:pressed { background: rgba(255, 255, 255, 78); }
QPushButton#secondary:disabled { color: rgba(240, 242, 250, 90); }
QPushButton#primary {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #3b53e0, stop:1 #6d2fd6);
    color: white;
    font-weight: 700;
    font-size: 14px;
    border: none;
    border-radius: 14px;
    padding: 12px;
}
QPushButton#primary:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #4a63f0, stop:1 #7d3fe6); }
QPushButton#primary:pressed { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #2f45c8, stop:1 #5a26b8); }
QPushButton#primary:disabled { background: rgba(255, 255, 255, 40); color: rgba(255,255,255,140); }
QPushButton#danger {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #ff5f6d, stop:1 #cc4444);
    color: white;
    font-weight: 700;
    font-size: 14px;
    border: none;
    border-radius: 14px;
    padding: 12px;
}
QPushButton#danger:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #ff6f7d, stop:1 #d85454); }
QPushButton#danger:pressed { background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #e04f5d, stop:1 #b83a3a); }
QPushButton#danger:disabled { background: rgba(255,255,255,40); color: rgba(255,255,255,140); }
"""


class DropListWidget(QListWidget):
    files_dropped = Signal(list)
    remove_requested = Signal(list)  # seçili satırların metinleri

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setSelectionMode(QListWidget.ExtendedSelection)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [u.toLocalFile() for u in event.mimeData().urls()]
        self.files_dropped.emit(paths)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            texts = [item.text() for item in self.selectedItems()]
            if texts:
                self.remove_requested.emit(texts)
                return
        super().keyPressEvent(event)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(900, 940)
        self.setMinimumSize(760, 860)
        self.worker = None
        self.selected_files = []
        self.last_output_dir = None
        self._faded_in = False

        self.setStyleSheet(CARD_QSS)

        self.bg = GlassBackground(self)
        self.bg.lower()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 20, 22, 16)
        outer.setSpacing(14)

        title = QLabel(f"🎤  {APP_NAME}")
        title.setStyleSheet("font-size: 24px; font-weight: 800; background: transparent;")
        outer.addWidget(title)

        subtitle = QLabel("Şarkı dosyalarını sürükleyip bırak veya seç, vokal ve enstrümantal olarak ayır.")
        subtitle.setObjectName("subtitle")
        outer.addWidget(subtitle)

        # --- Card 1: files ---
        files_card = QFrame()
        files_card.setObjectName("glassCard")
        files_layout = QVBoxLayout(files_card)
        files_layout.setContentsMargins(16, 16, 16, 16)
        files_layout.setSpacing(10)

        self.list_widget = DropListWidget()
        self.list_widget.files_dropped.connect(self.add_files)
        self.list_widget.remove_requested.connect(self.remove_files)
        self.list_widget.setMinimumHeight(100)
        files_layout.addWidget(self.list_widget)

        self.count_label = QLabel("Henüz dosya eklenmedi · sürükle-bırak veya “Dosya Ekle”. (Sil tuşu: seçili dosyayı çıkarır)")
        self.count_label.setObjectName("subtitle")
        self.count_label.setStyleSheet("font-size: 11px; background: transparent;")
        files_layout.addWidget(self.count_label)

        btn_row = QHBoxLayout()
        self.btn_add = AnimatedButton("Dosya Ekle")
        self.btn_add.setObjectName("secondary")
        self.btn_add.clicked.connect(self.browse_files)
        self.btn_clear = AnimatedButton("Listeyi Temizle")
        self.btn_clear.setObjectName("secondary")
        self.btn_clear.clicked.connect(self.clear_files)
        btn_row.addWidget(self.btn_add)
        btn_row.addWidget(self.btn_clear)
        files_layout.addLayout(btn_row)
        outer.addWidget(files_card)

        # --- Card 2: options ---
        options_card = QFrame()
        options_card.setObjectName("glassCard")
        options_grid = QGridLayout(options_card)
        options_grid.setContentsMargins(18, 18, 18, 18)
        options_grid.setHorizontalSpacing(14)
        options_grid.setVerticalSpacing(12)
        options_grid.setColumnStretch(0, 0)
        options_grid.setColumnStretch(1, 1)

        self.engine_combo = QComboBox()
        self.engine_combo.addItems(ENGINES.keys())
        self.engine_combo.currentTextChanged.connect(self.on_engine_changed)

        self.model_combo = QComboBox()
        self.mode_combo = QComboBox()

        self.quality_combo = QComboBox()
        self.quality_combo.addItems(QUALITY_LABELS)

        self.format_combo = QComboBox()
        self.format_combo.addItems(FORMAT_LABELS)

        # Combo'lar sütun 1'de eşit genişlikte esner, sabit yükseklikte (hizalı + aralıklı)
        option_rows = [
            ("Motor:", self.engine_combo),
            ("Model:", self.model_combo),
            ("Mod:", self.mode_combo),
            ("Kalite:", self.quality_combo),
            ("Çıktı Formatı:", self.format_combo),
        ]
        for r, (text, combo) in enumerate(option_rows):
            combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            combo.setMinimumHeight(38)
            lbl = QLabel(text)
            lbl.setMinimumWidth(104)
            options_grid.addWidget(lbl, r, 0, Qt.AlignLeft | Qt.AlignVCenter)
            options_grid.addWidget(combo, r, 1)

        outer.addWidget(options_card)

        # --- Card 3: run / progress / log ---
        run_card = QFrame()
        run_card.setObjectName("glassCard")
        run_layout = QVBoxLayout(run_card)
        run_layout.setContentsMargins(16, 16, 16, 16)
        run_layout.setSpacing(10)

        self.btn_run = AnimatedButton("Ayırmayı Başlat")
        self.btn_run.setObjectName("primary")
        self.btn_run.setMinimumHeight(50)
        self.btn_run.clicked.connect(self.start_separation)
        run_layout.addWidget(self.btn_run)

        self.btn_cancel = AnimatedButton("İptal Et")
        self.btn_cancel.setObjectName("danger")
        self.btn_cancel.setMinimumHeight(50)
        self.btn_cancel.clicked.connect(self.cancel_separation)
        self.btn_cancel.setVisible(False)
        run_layout.addWidget(self.btn_cancel)

        self.file_label = QLabel("")
        self.file_label.setObjectName("fileLabel")
        run_layout.addWidget(self.file_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setVisible(False)
        run_layout.addWidget(self.progress)
        self._progress_anim = QPropertyAnimation(self.progress, b"value", self)
        self._progress_anim.setDuration(220)
        self._progress_anim.setEasingCurve(QEasingCurve.OutCubic)

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(500)
        # Esnek: pencere büyüyünce log büyür, küçülünce log küçülür (min 64) —
        # böylece boyut değişimi butonları sıkıştırıp metni kırpmıyor.
        self.log_view.setMinimumHeight(64)
        self.log_view.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        run_layout.addWidget(self.log_view)

        self.btn_open_folder = AnimatedButton("Çıktı Klasörünü Aç")
        self.btn_open_folder.setObjectName("secondary")
        self.btn_open_folder.setEnabled(False)
        self.btn_open_folder.clicked.connect(self.open_output_folder)
        run_layout.addWidget(self.btn_open_folder)

        outer.addWidget(run_card)

        signature = QLabel(f"made by {APP_AUTHOR}  ·  v{APP_VERSION}")
        signature.setObjectName("signature")
        signature.setAlignment(Qt.AlignRight)
        outer.addWidget(signature)

        # İşlem sırasında kilitlenecek kontroller (aynı anda ayar değiştirilmesin)
        self._lockable = [
            self.btn_add, self.btn_clear, self.engine_combo, self.model_combo,
            self.mode_combo, self.quality_combo, self.format_combo, self.list_widget,
        ]

        self.on_engine_changed(self.engine_combo.currentText())
        self.update_count_label()

    def _center_on_screen(self):
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        x = geo.x() + (geo.width() - self.width()) // 2
        y = geo.y() + (geo.height() - self.height()) // 2
        self.move(max(geo.x(), x), max(geo.y(), y))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.bg.setGeometry(self.rect())

    def showEvent(self, event):
        super().showEvent(event)
        try:
            apply_dark_titlebar(int(self.winId()))
        except Exception:
            pass
        if not self._faded_in:
            self._faded_in = True
            QTimer.singleShot(0, self._center_on_screen)
            self.setWindowOpacity(0.0)
            self._entrance_anim = QPropertyAnimation(self, b"windowOpacity", self)
            self._entrance_anim.setDuration(380)
            self._entrance_anim.setStartValue(0.0)
            self._entrance_anim.setEndValue(1.0)
            self._entrance_anim.setEasingCurve(QEasingCurve.OutCubic)
            self._entrance_anim.start()

    def set_progress_animated(self, value):
        self._progress_anim.stop()
        self._progress_anim.setStartValue(self.progress.value())
        self._progress_anim.setEndValue(value)
        self._progress_anim.start()

    def on_engine_changed(self, engine_label):
        engine = ENGINES[engine_label]
        self.model_combo.clear()
        self.mode_combo.clear()
        if engine == "demucs":
            self.model_combo.addItems(DEMUCS_MODELS.keys())
            self.mode_combo.addItems(DEMUCS_MODE_LABELS)
            self.quality_combo.setEnabled(True)
        elif engine == "ultra":
            self.model_combo.addItems(ULTRA_MODELS.keys())
            self.mode_combo.addItems(STEM_MODE_LABELS)
            self.quality_combo.setEnabled(True)
        else:
            self.model_combo.addItems(ENSEMBLE_PRESETS.keys())
            self.mode_combo.addItems(STEM_MODE_LABELS)
            self.quality_combo.setEnabled(False)

    def browse_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Ses Dosyası Seç", "",
            "Ses Dosyaları (*.mp3 *.wav *.flac *.m4a *.ogg *.aac *.opus *.wma *.aiff);;Tüm Dosyalar (*)"
        )
        if files:
            self.add_files(files)

    def add_files(self, paths):
        added = 0
        skipped = 0
        for p in paths:
            if not os.path.isfile(p):
                skipped += 1  # klasör veya geçersiz yol
                continue
            if Path(p).suffix.lower() not in AUDIO_EXTS:
                skipped += 1  # ses dosyası değil
                continue
            if p in self.selected_files:
                continue  # zaten listede
            self.selected_files.append(p)
            self.list_widget.addItem(QListWidgetItem(p))
            added += 1
        self.update_count_label()
        if skipped and not added:
            self.count_label.setText(f"{skipped} öğe atlandı (ses dosyası değil veya klasör).")

    def remove_files(self, texts):
        to_remove = set(texts)
        self.selected_files = [f for f in self.selected_files if f not in to_remove]
        for i in range(self.list_widget.count() - 1, -1, -1):
            if self.list_widget.item(i).text() in to_remove:
                self.list_widget.takeItem(i)
        self.update_count_label()

    def clear_files(self):
        self.selected_files.clear()
        self.list_widget.clear()
        self.update_count_label()

    def update_count_label(self):
        n = len(self.selected_files)
        if n == 0:
            self.count_label.setText(
                "Henüz dosya eklenmedi · sürükle-bırak veya “Dosya Ekle”. (Sil tuşu: seçili dosyayı çıkarır)")
        else:
            self.count_label.setText(
                f"{n} dosya hazır · Sil tuşuyla seçili dosyayı çıkarabilirsin.")

    def start_separation(self):
        if self.worker is not None and self.worker.isRunning():
            return  # zaten çalışıyor, çift tıklamayı yut
        if not self.selected_files:
            QMessageBox.warning(self, "Uyarı", "Önce en az bir ses dosyası ekleyin.")
            return

        engine = ENGINES[self.engine_combo.currentText()]
        if engine == "demucs":
            model_name = DEMUCS_MODELS[self.model_combo.currentText()]
            stem_mode = self.mode_combo.currentIndex() == 0
        elif engine == "ultra":
            model_name = ULTRA_MODELS[self.model_combo.currentText()]
            stem_mode = STEM_MODE_MAP[self.mode_combo.currentText()]
        else:
            model_name = ENSEMBLE_PRESETS[self.model_combo.currentText()]
            stem_mode = STEM_MODE_MAP[self.mode_combo.currentText()]

        # Ultra/Ensemble motorları audio-separator.exe'ye bağlı; yoksa dostça uyar.
        if engine in ("ultra", "ensemble") and not AUDIO_SEPARATOR_EXE.exists():
            QMessageBox.critical(
                self, "Motor bulunamadı",
                "Ultra Kalite / Ensemble motoru için gerekli 'audio-separator' bulunamadı.\n\n"
                "Kurulum için (proje klasöründe):\n"
                "venv\\Scripts\\pip install \"audio-separator[gpu]\"")
            return

        quality_label = self.quality_combo.currentText()
        format_label = self.format_combo.currentText()

        self.btn_run.setVisible(False)
        self.btn_cancel.setVisible(True)
        self.btn_cancel.setEnabled(True)
        self.btn_open_folder.setEnabled(False)
        self.set_controls_locked(True)
        self.progress.setVisible(True)
        self.progress.setValue(0)
        self.log_view.clear()
        self.file_label.setText("Başlatılıyor... (ilk çalıştırmada model indirilir, biraz sürebilir)")

        self.worker = SeparationWorker(
            list(self.selected_files), engine, model_name, stem_mode, quality_label, format_label)
        self.worker.file_progress.connect(self.on_file_progress)
        self.worker.percent_progress.connect(self.set_progress_animated)
        self.worker.log_line.connect(self.on_log_line)
        self.worker.finished_ok.connect(self.on_finished_ok)
        self.worker.finished_err.connect(self.on_finished_err)
        self.worker.cancelled.connect(self.on_cancelled)
        self.worker.start()

    def set_controls_locked(self, locked):
        for w in self._lockable:
            w.setEnabled(not locked)
        # Ensemble motorunda Kalite zaten devre dışıdır; kilit açılırken bozma.
        if not locked:
            engine = ENGINES[self.engine_combo.currentText()]
            self.quality_combo.setEnabled(engine != "ensemble")

    def cancel_separation(self):
        if self.worker:
            self.btn_cancel.setEnabled(False)
            self.file_label.setText("İptal ediliyor...")
            self.worker.cancel()

    def on_file_progress(self, idx, total, filename):
        self.file_label.setText(f"Dosya {idx}/{total}: {filename}")

    def on_log_line(self, line):
        self.log_view.appendPlainText(line)

    def _reset_run_controls(self):
        self.progress.setVisible(False)
        self.btn_run.setVisible(True)
        self.btn_run.setEnabled(True)
        self.btn_cancel.setVisible(False)
        self.set_controls_locked(False)

    def on_finished_ok(self, out_dir):
        self._reset_run_controls()
        self.last_output_dir = out_dir
        self.btn_open_folder.setEnabled(True)
        self.file_label.setText(f"Tamamlandı! Çıktı: {out_dir}")
        QMessageBox.information(self, "Bitti", f"Ayırma tamamlandı.\n\nKlasör:\n{out_dir}")

    def on_finished_err(self, err):
        self._reset_run_controls()
        self.file_label.setText(f"Hata: {err}")
        QMessageBox.critical(self, "Hata", f"Ayırma sırasında hata oluştu:\n\n{err}")

    def on_cancelled(self):
        self._reset_run_controls()
        self.file_label.setText("İptal edildi.")

    def open_output_folder(self):
        if self.last_output_dir and os.path.isdir(self.last_output_dir):
            os.startfile(self.last_output_dir)

    def closeEvent(self, event):
        # İşlem sürerken pencere kapatılırsa: subprocess'i öldür, thread'i beklet.
        # Aksi halde yetim audio-separator/python süreçleri arkada kalır ve
        # "QThread: Destroyed while thread is still running" çökmesi olur.
        if self.worker is not None and self.worker.isRunning():
            self.worker.cancel()
            if not self.worker.wait(4000):
                self.worker.terminate()
                self.worker.wait(1000)
        event.accept()


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    ULTRA_MODEL_DIR.mkdir(exist_ok=True)
    # Windows görev çubuğunda kendi kimliğiyle gruplanması için AppUserModelID
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                f"uritchan.AliwanchiVocalIsolator.{APP_VERSION}")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    icon_path = APP_DIR / "icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))
    win = MainWindow()
    win.show()

    # ffmpeg olmadan hiçbir motor ses okuyamaz — başlangıçta dostça uyar.
    if shutil.which("ffmpeg") is None:
        QMessageBox.warning(
            win, "FFmpeg bulunamadı",
            "Ses dosyalarını okumak için FFmpeg gerekli ve PATH'te bulunamadı.\n\n"
            "Kurulum:\n"
            "  winget install Gyan.FFmpeg\n"
            "veya https://ffmpeg.org adresinden indirip PATH'e ekleyin.\n\n"
            "FFmpeg kurulana kadar ayırma çalışmayacaktır.")

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
