import os
import re
import sys
import json
import math
import socket
import uuid
import tempfile
import mimetypes
import urllib.parse
import urllib.request
import urllib.error
import subprocess
from threading import Thread, Lock
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

# Use XWayland (xcb), disable GBM/Vulkan texture mismatch, and prevent R/B channel swaps on ChromeOS Linux
os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
os.environ.setdefault("QTWEBENGINE_FORCE_USE_GBM", "0")
os.environ.setdefault("QSG_RHI_BACKEND", "opengl")
os.environ.setdefault(
    "QTWEBENGINE_CHROMIUM_FLAGS",
    "--no-sandbox --disable-gpu --use-gl=angle --use-angle=swiftshader --enable-webgl "
    "--ignore-gpu-blocklist --enable-unsafe-swiftshader --disable-gpu-memory-buffer-video-frames "
    "--disable-features=BatteryStatus --disable-blink-features=AutomationControlled "
    "--log-level=3 --autoplay-policy=no-user-gesture-required"
)

try:
    from PyQt6.QtCore import QUrl, Qt, QTimer, QSize, QPointF, QRectF, QObject, pyqtSignal
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QToolBar, QLineEdit,
        QPushButton, QStatusBar, QWidget, QFrame,
        QHBoxLayout, QVBoxLayout, QLabel, QTabWidget,
        QFileDialog, QDialog, QListWidget, QListWidgetItem,
        QPlainTextEdit, QSplitter, QProgressBar, QMenu, QSizePolicy,
        QCheckBox
    )
    from PyQt6.QtGui import (
        QAction, QFont, QIcon, QPixmap, QPainter, QPainterPath,
        QPen, QColor, QBrush, QSyntaxHighlighter, QTextCharFormat,
        QKeySequence, QShortcut, QRadialGradient
    )
    from PyQt6.QtNetwork import QNetworkCookie
    from PyQt6.QtWebEngineCore import (
        QWebEngineProfile, QWebEngineDownloadRequest,
        QWebEngineScript, QWebEnginePage, QWebEngineSettings,
        QWebEngineUrlRequestInterceptor
    )
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    IS_PYQT6 = True
    ALIGN_LEFT = Qt.AlignmentFlag.AlignLeft
    ALIGN_CENTER = Qt.AlignmentFlag.AlignCenter
    TOP_RIGHT = Qt.Corner.TopRightCorner
    HORIZONTAL = Qt.Orientation.Horizontal
    CHECKED = Qt.CheckState.Checked
    UNCHECKED = Qt.CheckState.Unchecked
    ITEM_USER_CHECKABLE = Qt.ItemFlag.ItemIsUserCheckable
    INJECT_START = QWebEngineScript.InjectionPoint.DocumentCreation
    INJECT_READY = QWebEngineScript.InjectionPoint.DocumentReady
    INJECT_IDLE = QWebEngineScript.InjectionPoint.Deferred
    MAIN_WORLD = QWebEngineScript.ScriptWorldId.MainWorld
    JS_OPEN_WINDOWS = QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows
    NAV_FORM_SUBMITTED = QWebEnginePage.NavigationType.NavigationTypeFormSubmitted
    NAV_BACK_FORWARD = QWebEnginePage.NavigationType.NavigationTypeBackForward
    NAV_RELOAD = QWebEnginePage.NavigationType.NavigationTypeReload
    ANTIALIASING = QPainter.RenderHint.Antialiasing
    SMOOTH_TRANSFORM = Qt.TransformationMode.SmoothTransformation
    NO_PEN = Qt.PenStyle.NoPen
    SOLID_LINE = Qt.PenStyle.SolidLine
    ROUND_CAP = Qt.PenCapStyle.RoundCap
    ROUND_JOIN = Qt.PenJoinStyle.RoundJoin
    TRANSPARENT_COLOR = Qt.GlobalColor.transparent
    POINTING_HAND = Qt.CursorShape.PointingHandCursor
    CUSTOM_CONTEXT_MENU = Qt.ContextMenuPolicy.CustomContextMenu
    BOLD_WEIGHT = QFont.Weight.Bold
    EXPANDING = QSizePolicy.Policy.Expanding
    FIXED = QSizePolicy.Policy.Fixed
except ImportError:
    try:
        from PyQt5.QtCore import QUrl, Qt, QTimer, QSize, QPointF, QRectF, QObject, pyqtSignal
        from PyQt5.QtWidgets import (
            QApplication, QMainWindow, QToolBar, QLineEdit,
            QPushButton, QAction, QStatusBar, QWidget, QFrame,
            QHBoxLayout, QVBoxLayout, QLabel, QTabWidget,
            QFileDialog, QDialog, QListWidget, QListWidgetItem,
            QPlainTextEdit, QSplitter, QProgressBar, QMenu, QShortcut,
            QSizePolicy, QCheckBox
        )
        from PyQt5.QtGui import (
            QFont, QIcon, QPixmap, QPainter, QPainterPath,
            QPen, QColor, QBrush, QSyntaxHighlighter, QTextCharFormat,
            QKeySequence, QRadialGradient
        )
        from PyQt5.QtNetwork import QNetworkCookie
        from PyQt5.QtWebEngineWidgets import (
            QWebEngineView, QWebEngineProfile, QWebEngineScript,
            QWebEnginePage, QWebEngineSettings
        )
        try:
            from PyQt5.QtWebEngineCore import QWebEngineUrlRequestInterceptor
        except ImportError:
            QWebEngineUrlRequestInterceptor = None
        IS_PYQT6 = False
        ALIGN_LEFT = Qt.AlignLeft
        ALIGN_CENTER = Qt.AlignCenter
        TOP_RIGHT = Qt.TopRightCorner
        HORIZONTAL = Qt.Horizontal
        CHECKED = Qt.Checked
        UNCHECKED = Qt.Unchecked
        ITEM_USER_CHECKABLE = Qt.ItemIsUserCheckable
        INJECT_START = QWebEngineScript.DocumentCreation
        INJECT_READY = QWebEngineScript.DocumentReady
        INJECT_IDLE = QWebEngineScript.Deferred
        MAIN_WORLD = QWebEngineScript.MainWorld
        JS_OPEN_WINDOWS = QWebEngineSettings.JavascriptCanOpenWindows
        NAV_FORM_SUBMITTED = QWebEnginePage.NavigationTypeFormSubmitted
        NAV_BACK_FORWARD = QWebEnginePage.NavigationTypeBackForward
        NAV_RELOAD = QWebEnginePage.NavigationTypeReload
        ANTIALIASING = QPainter.Antialiasing
        SMOOTH_TRANSFORM = Qt.SmoothTransformation
        NO_PEN = Qt.NoPen
        SOLID_LINE = Qt.SolidLine
        ROUND_CAP = Qt.RoundCap
        ROUND_JOIN = Qt.RoundJoin
        TRANSPARENT_COLOR = Qt.transparent
        POINTING_HAND = Qt.PointingHandCursor
        CUSTOM_CONTEXT_MENU = Qt.CustomContextMenu
        BOLD_WEIGHT = QFont.Bold
        EXPANDING = QSizePolicy.Expanding
        FIXED = QSizePolicy.Fixed
    except ImportError:
        print("Error: PyQt QtWebEngine bindings not found.")
        print("Run: sudo apt update && sudo apt install -y python3-pyqt6 python3-pyqt6.qtwebengine")
        sys.exit(1)

PROXY_PORT = 8888
TOR_DEFAULT_HOST = "127.0.0.1"
TOR_DEFAULT_PORTS = (9050, 9150)
DOWNLOADS_DIR = os.path.expanduser("~/Downloads")
CONFIG_DIR = os.path.expanduser("~/.config/gistro")
SCRIPTS_FILE = os.path.join(CONFIG_DIR, "scripts.json")
TOR_CONFIG_FILE = os.path.join(CONFIG_DIR, "tor.json")
PROXY_COOKIES_FILE = os.path.join(CONFIG_DIR, "proxy_cookies.txt")
LOGO_GITHUB_URL = "https://github.com/Shortlinkr/gistro/blob/main/logo.png"
LOGO_CACHE_FILE = os.path.join(CONFIG_DIR, "logo.png")


def resolve_github_raw_urls(url):
    """
    Converts a GitHub blob URL like:
      https://github.com/owner/repo/blob/branch/path/to/file.png
    into direct raw image download URLs while preserving fallbacks.
    """
    candidates = []
    m = re.match(r"^https?://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.*)$", url.strip())
    if m:
        owner, repo, branch, filepath = m.groups()
        candidates.append(f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{filepath}")
        candidates.append(f"https://github.com/{owner}/{repo}/raw/{branch}/{filepath}")
    if url not in candidates:
        candidates.append(url)
    return candidates


def create_fallback_citrus_logo_pixmap(size=64):
    """
    Draws the Gistro citrus emblem (an orange 'G' shaped like an orange fruit
    with a green leaf on top) as an offline/instant fallback.
    """
    pm = QPixmap(size, size)
    pm.fill(TRANSPARENT_COLOR)

    p = QPainter(pm)
    p.setRenderHint(ANTIALIASING, True)
    s = float(size)

    # Subtle dark rounded badge backdrop
    p.setPen(QPen(QColor("#2c3446"), max(1.0, s * 0.03)))
    p.setBrush(QBrush(QColor("#1a1f2d")))
    p.drawRoundedRect(QRectF(s * 0.04, s * 0.04, s * 0.92, s * 0.92), s * 0.24, s * 0.24)

    # Green leaf at top-right of the orange G
    leaf_path = QPainterPath()
    leaf_path.moveTo(s * 0.54, s * 0.24)
    leaf_path.quadTo(s * 0.64, s * 0.08, s * 0.80, s * 0.14)
    leaf_path.quadTo(s * 0.74, s * 0.28, s * 0.54, s * 0.24)
    p.setPen(NO_PEN)
    p.setBrush(QBrush(QColor("#22c55e")))
    p.drawPath(leaf_path)

    # Leaf central vein
    p.setPen(QPen(QColor("#86efac"), max(1.0, s * 0.022), SOLID_LINE, ROUND_CAP))
    p.drawLine(QPointF(s * 0.56, s * 0.23), QPointF(s * 0.75, s * 0.16))

    # Orange fruit 'G' body with warm citrus gradient
    grad = QRadialGradient(QPointF(s * 0.40, s * 0.42), s * 0.45)
    grad.setColorAt(0.0, QColor("#fb923c"))
    grad.setColorAt(0.65, QColor("#f97316"))
    grad.setColorAt(1.0, QColor("#ea580c"))

    stroke_w = max(2.6, s * 0.145)
    pen = QPen(QBrush(grad), stroke_w, SOLID_LINE, ROUND_CAP, ROUND_JOIN)
    p.setPen(pen)
    p.setBrush(TRANSPARENT_COLOR)

    margin = s * 0.24
    arc_rect = QRectF(margin, s * 0.26, s - 2 * margin, s * 0.54)
    p.drawArc(arc_rect, 38 * 16, 286 * 16)

    # Horizontal crossbar of the 'G'
    mid_y = s * 0.54
    p.drawLine(QPointF(s * 0.51, mid_y), QPointF(s - margin, mid_y))

    p.end()
    return pm


class LogoFetcher(QObject):
    """Fetches logo.png from GitHub in the background and caches it locally."""
    logoReady = pyqtSignal(QPixmap)

    def __init__(self, github_url=LOGO_GITHUB_URL, cache_path=LOGO_CACHE_FILE, parent=None):
        super().__init__(parent)
        self.github_url = github_url
        self.cache_path = cache_path

    def get_initial_pixmap(self):
        if os.path.exists(self.cache_path):
            pm = QPixmap(self.cache_path)
            if not pm.isNull():
                return pm
        return create_fallback_citrus_logo_pixmap(64)

    def start_fetch(self):
        Thread(target=self._download_worker, daemon=True).start()

    def _download_worker(self):
        os.makedirs(os.path.dirname(self.cache_path), exist_ok=True)
        urls = resolve_github_raw_urls(self.github_url)
        data = None

        for raw_url in urls:
            try:
                req = urllib.request.Request(
                    raw_url,
                    headers={"User-Agent": "GistroBrowser/1.0"}
                )
                with urllib.request.urlopen(req, timeout=8) as resp:
                    candidate = resp.read()
                    if candidate and candidate.startswith(b"\x89PNG\r\n\x1a\n"):
                        data = candidate
                        break
            except Exception:
                pass

            # Fallback to wget2 if urllib encounters SSL/network quirks
            if data is None:
                try:
                    proc = subprocess.run(
                        ["wget2", "-q", "-O", "-", "--no-check-certificate", raw_url],
                        capture_output=True,
                        timeout=10
                    )
                    if proc.returncode == 0 and proc.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
                        data = proc.stdout
                        break
                except Exception:
                    pass

        if not data:
            return

        pm = QPixmap()
        if pm.loadFromData(data, "PNG") and not pm.isNull():
            tmp_path = f"{self.cache_path}.tmp"
            try:
                with open(tmp_path, "wb") as f:
                    f.write(data)
                os.replace(tmp_path, self.cache_path)
            except Exception:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            self.logoReady.emit(pm)


def create_vector_icon(kind, color="#cbd5e1", size=18):
    """Draws crisp resolution-independent vector icons using QPainter."""
    if kind == "app":
        return QIcon(create_fallback_citrus_logo_pixmap(size))

    pixmap = QPixmap(size, size)
    pixmap.fill(TRANSPARENT_COLOR)

    painter = QPainter(pixmap)
    painter.setRenderHint(ANTIALIASING, True)

    pen = QPen(QColor(color), 1.8, SOLID_LINE, ROUND_CAP, ROUND_JOIN)
    painter.setPen(pen)
    s = float(size)
    m = s / 2.0

    if kind == "back":
        path = QPainterPath()
        path.moveTo(s * 0.62, s * 0.24)
        path.lineTo(s * 0.34, m)
        path.lineTo(s * 0.62, s * 0.76)
        painter.drawPath(path)
        painter.drawLine(QPointF(s * 0.36, m), QPointF(s * 0.76, m))

    elif kind == "forward":
        path = QPainterPath()
        path.moveTo(s * 0.38, s * 0.24)
        path.lineTo(s * 0.66, m)
        path.lineTo(s * 0.38, s * 0.76)
        painter.drawPath(path)
        painter.drawLine(QPointF(s * 0.24, m), QPointF(s * 0.64, m))

    elif kind == "reload":
        rect = QRectF(s * 0.22, s * 0.22, s * 0.56, s * 0.56)
        painter.drawArc(rect, 35 * 16, 295 * 16)
        path = QPainterPath()
        path.moveTo(s * 0.62, s * 0.18)
        path.lineTo(s * 0.78, s * 0.32)
        path.lineTo(s * 0.58, s * 0.36)
        painter.drawPath(path)

    elif kind == "home":
        path = QPainterPath()
        path.moveTo(s * 0.20, s * 0.48)
        path.lineTo(m, s * 0.22)
        path.lineTo(s * 0.80, s * 0.48)
        painter.drawPath(path)
        path2 = QPainterPath()
        path2.moveTo(s * 0.28, s * 0.44)
        path2.lineTo(s * 0.28, s * 0.78)
        path2.lineTo(s * 0.72, s * 0.78)
        path2.lineTo(s * 0.72, s * 0.44)
        painter.drawPath(path2)

    elif kind == "star":
        path = QPainterPath()
        outer_r = s * 0.34
        inner_r = s * 0.15
        for i in range(10):
            angle = math.radians(-90 + i * 36)
            r = outer_r if i % 2 == 0 else inner_r
            pt = QPointF(m + r * math.cos(angle), m + r * math.sin(angle))
            if i == 0:
                path.moveTo(pt)
            else:
                path.lineTo(pt)
        path.closeSubpath()
        painter.drawPath(path)

    elif kind == "code":
        left = QPainterPath()
        left.moveTo(s * 0.38, s * 0.30)
        left.lineTo(s * 0.20, m)
        left.lineTo(s * 0.38, s * 0.70)
        painter.drawPath(left)
        right = QPainterPath()
        right.moveTo(s * 0.62, s * 0.30)
        right.lineTo(s * 0.80, m)
        right.lineTo(s * 0.62, s * 0.70)
        painter.drawPath(right)
        painter.drawLine(QPointF(s * 0.54, s * 0.26), QPointF(s * 0.46, s * 0.74))

    elif kind == "download":
        painter.drawLine(QPointF(m, s * 0.22), QPointF(m, s * 0.62))
        arrow = QPainterPath()
        arrow.moveTo(s * 0.34, s * 0.48)
        arrow.lineTo(m, s * 0.64)
        arrow.lineTo(s * 0.66, s * 0.48)
        painter.drawPath(arrow)
        tray = QPainterPath()
        tray.moveTo(s * 0.24, s * 0.66)
        tray.lineTo(s * 0.24, s * 0.78)
        tray.lineTo(s * 0.76, s * 0.78)
        tray.lineTo(s * 0.76, s * 0.66)
        painter.drawPath(tray)

    elif kind == "plus":
        painter.drawLine(QPointF(m, s * 0.26), QPointF(m, s * 0.74))
        painter.drawLine(QPointF(s * 0.26, m), QPointF(s * 0.74, m))

    elif kind == "close":
        painter.drawLine(QPointF(s * 0.30, s * 0.30), QPointF(s * 0.70, s * 0.70))
        painter.drawLine(QPointF(s * 0.70, s * 0.30), QPointF(s * 0.30, s * 0.70))

    elif kind == "broom":
        # Sweeping brush handle + bristles for clearing per-site cookies & data
        painter.drawLine(QPointF(s * 0.68, s * 0.20), QPointF(s * 0.46, s * 0.46))
        head = QPainterPath()
        head.moveTo(s * 0.34, s * 0.44)
        head.lineTo(s * 0.58, s * 0.56)
        head.lineTo(s * 0.46, s * 0.80)
        head.lineTo(s * 0.20, s * 0.68)
        head.closeSubpath()
        painter.drawPath(head)
        painter.drawLine(QPointF(s * 0.28, s * 0.72), QPointF(s * 0.34, s * 0.60))
        painter.drawLine(QPointF(s * 0.38, s * 0.76), QPointF(s * 0.44, s * 0.64))

    elif kind == "trash":
        # Trash can icon for full browser data & account sign-out reset
        painter.drawLine(QPointF(s * 0.22, s * 0.30), QPointF(s * 0.78, s * 0.30))
        handle = QPainterPath()
        handle.moveTo(s * 0.38, s * 0.30)
        handle.lineTo(s * 0.38, s * 0.20)
        handle.lineTo(s * 0.62, s * 0.20)
        handle.lineTo(s * 0.62, s * 0.30)
        painter.drawPath(handle)
        bin_path = QPainterPath()
        bin_path.moveTo(s * 0.28, s * 0.30)
        bin_path.lineTo(s * 0.33, s * 0.80)
        bin_path.lineTo(s * 0.67, s * 0.80)
        bin_path.lineTo(s * 0.72, s * 0.30)
        painter.drawPath(bin_path)
        painter.drawLine(QPointF(s * 0.44, s * 0.42), QPointF(s * 0.45, s * 0.68))
        painter.drawLine(QPointF(s * 0.56, s * 0.42), QPointF(s * 0.55, s * 0.68))

    painter.end()
    return QIcon(pixmap)


def ensure_tab_close_icons():
    """Generates crisp tab close icons on disk for QTabBar::close-button styling."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    normal_path = os.path.join(CONFIG_DIR, "tab_close.png")
    hover_path = os.path.join(CONFIG_DIR, "tab_close_hover.png")

    for path, fg, bg in (
        (normal_path, "#8b95a8", None),
        (hover_path, "#f8fafc", "#333b4f"),
    ):
        pm = QPixmap(16, 16)
        pm.fill(TRANSPARENT_COLOR)
        p = QPainter(pm)
        p.setRenderHint(ANTIALIASING, True)
        if bg:
            p.setPen(NO_PEN)
            p.setBrush(QBrush(QColor(bg)))
            p.drawRoundedRect(QRectF(0, 0, 16, 16), 4, 4)
        pen = QPen(QColor(fg), 1.6, SOLID_LINE, ROUND_CAP, ROUND_JOIN)
        p.setPen(pen)
        p.drawLine(QPointF(5.0, 5.0), QPointF(11.0, 11.0))
        p.drawLine(QPointF(11.0, 5.0), QPointF(5.0, 11.0))
        p.end()
        pm.save(path, "PNG")

    return normal_path.replace("\\", "/"), hover_path.replace("\\", "/")


def build_gistro_stylesheet(close_icon_path, close_hover_path):
    return f"""
    QMainWindow, QDialog {{
        background-color: #13161f;
        color: #e2e8f0;
        font-family: "Inter", "Segoe UI", "Cantarell", "DejaVu Sans", sans-serif;
        font-size: 13px;
    }}

    /* Navigation Toolbar */
    QToolBar#GistroNavBar {{
        background-color: #1a1e29;
        border: none;
        border-bottom: 1px solid #262c3a;
        padding: 6px 10px;
        spacing: 6px;
    }}

    QToolBar#GistroNavBar QToolButton {{
        background-color: transparent;
        color: #cbd5e1;
        border: 1px solid transparent;
        border-radius: 8px;
        padding: 6px;
        min-width: 28px;
        min-height: 28px;
    }}

    QToolBar#GistroNavBar QToolButton:hover {{
        background-color: #262c3c;
        border-color: #323a4f;
    }}

    QToolBar#GistroNavBar QToolButton:pressed {{
        background-color: #1e2432;
    }}

    QPushButton#BrandLogoBtn {{
        background-color: #222736;
        border: 1px solid #30374b;
        border-radius: 10px;
        padding: 3px;
        min-width: 32px;
        max-width: 32px;
        min-height: 32px;
        max-height: 32px;
    }}

    QPushButton#BrandLogoBtn:hover {{
        background-color: #2b3246;
        border-color: #f97316;
    }}

    /* Unified Pill Omnibox */
    QFrame#OmniboxContainer {{
        background-color: #11141c;
        border: 1px solid #2c3345;
        border-radius: 17px;
        min-height: 34px;
        max-height: 34px;
    }}

    QFrame#OmniboxContainer:hover {{
        border-color: #3d4760;
        background-color: #131720;
    }}

    QLabel#ProxyBadge {{
        color: #fb923c;
        background-color: rgba(249, 115, 22, 0.13);
        border: 1px solid rgba(249, 115, 22, 0.32);
        border-radius: 10px;
        padding: 2px 9px;
        font-size: 11px;
        font-weight: 600;
    }}

    QLabel#ProxyBadgeOnion {{
        color: #d8b4fe;
        background-color: rgba(168, 85, 247, 0.18);
        border: 1px solid rgba(168, 85, 247, 0.45);
        border-radius: 10px;
        padding: 2px 9px;
        font-size: 11px;
        font-weight: 700;
    }}

    QLineEdit#UrlBar {{
        background-color: transparent;
        border: none;
        color: #f1f5f9;
        font-size: 13px;
        padding: 0px 6px;
        selection-background-color: #f97316;
        selection-color: #ffffff;
    }}

    QPushButton#GoButton {{
        background-color: #ea580c;
        color: #ffffff;
        border: none;
        border-radius: 12px;
        padding: 3px 12px;
        font-size: 12px;
        font-weight: 600;
        min-height: 24px;
        max-height: 24px;
    }}

    QPushButton#GoButton:hover {{
        background-color: #f97316;
    }}

    QPushButton#GoButton:pressed {{
        background-color: #c2410c;
    }}

    /* Toolbar Action Pills */
    QPushButton#NavActionBtn {{
        background-color: #222736;
        color: #cbd5e1;
        border: 1px solid #2e3548;
        border-radius: 8px;
        padding: 5px 11px;
        font-size: 12px;
        font-weight: 500;
        min-height: 22px;
    }}

    QPushButton#NavActionBtn:hover {{
        background-color: #2b3245;
        border-color: #3e4863;
        color: #f8fafc;
    }}

    QPushButton#NavActionBtn:pressed {{
        background-color: #1c202d;
    }}

    QPushButton#NavDangerBtn {{
        background-color: #271c24;
        color: #fca5a5;
        border: 1px solid #4c262f;
        border-radius: 8px;
        padding: 5px 11px;
        font-size: 12px;
        font-weight: 500;
        min-height: 22px;
    }}

    QPushButton#NavDangerBtn:hover {{
        background-color: #3a202b;
        border-color: #7f1d1d;
        color: #fecaca;
    }}

    QPushButton#NavDangerBtn:pressed {{
        background-color: #1f161c;
    }}

    /* Bookmarks Bar */
    QWidget#BookmarksBar {{
        background-color: #171b26;
        border-bottom: 1px solid #242937;
    }}

    QLabel#BookmarksLabel {{
        color: #64748b;
        font-size: 11px;
        font-weight: 600;
        padding-right: 4px;
    }}

    QPushButton#BookmarkChip {{
        background-color: transparent;
        color: #cbd5e1;
        border: 1px solid transparent;
        border-radius: 6px;
        padding: 3px 9px;
        font-size: 12px;
    }}

    QPushButton#BookmarkChip:hover {{
        background-color: #252b3b;
        border-color: #323a4f;
        color: #ffffff;
    }}

    QPushButton#BookmarkChip:pressed {{
        background-color: #1e2330;
    }}

    /* Page Load Progress Bar */
    QProgressBar#LoadProgressBar {{
        background-color: #171b26;
        border: none;
        min-height: 2px;
        max-height: 2px;
    }}

    QProgressBar#LoadProgressBar::chunk {{
        background-color: #f97316;
    }}

    /* Browser Tabs */
    QTabWidget#BrowserTabs::pane {{
        border: none;
        border-top: 1px solid #282e3e;
        background-color: #13161f;
    }}

    QTabWidget#BrowserTabs QTabBar {{
        background-color: #13161f;
        qproperty-drawBase: 0;
    }}

    QTabWidget#BrowserTabs QTabBar::tab {{
        background-color: #181c27;
        color: #8b95a8;
        border: 1px solid #232836;
        border-bottom: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        padding: 6px 12px;
        margin-top: 4px;
        margin-left: 3px;
        min-width: 120px;
        max-width: 210px;
        font-size: 12px;
    }}

    QTabWidget#BrowserTabs QTabBar::tab:hover {{
        background-color: #1f2433;
        color: #dce3f0;
    }}

    QTabWidget#BrowserTabs QTabBar::tab:selected {{
        background-color: #23293a;
        color: #f8fafc;
        border-color: #323b52;
        border-top: 2px solid #f97316;
        font-weight: 600;
    }}

    QTabWidget#BrowserTabs QTabBar::close-button {{
        image: url("{close_icon_path}");
        subcontrol-position: right;
        width: 16px;
        height: 16px;
    }}

    QTabWidget#BrowserTabs QTabBar::close-button:hover {{
        image: url("{close_hover_path}");
    }}

    QPushButton#NewTabButton {{
        background-color: #1f2433;
        color: #cbd5e1;
        border: 1px solid #2d3447;
        border-radius: 7px;
        min-width: 26px;
        max-width: 26px;
        min-height: 26px;
        max-height: 26px;
        margin: 4px 6px 2px 4px;
    }}

    QPushButton#NewTabButton:hover {{
        background-color: #2b3247;
        border-color: #3e4866;
        color: #ffffff;
    }}

    /* Status Bar */
    QStatusBar {{
        background-color: #151822;
        color: #94a3b8;
        border-top: 1px solid #232836;
        font-size: 12px;
        padding: 1px 8px;
    }}

    QStatusBar::item {{
        border: none;
    }}

    QLabel#StatusProxyPill {{
        color: #4ade80;
        font-size: 11px;
        font-weight: 600;
        padding: 1px 6px;
    }}

    QPushButton#StatusTorBtnOnline {{
        background-color: rgba(168, 85, 247, 0.16);
        color: #d8b4fe;
        border: 1px solid rgba(168, 85, 247, 0.38);
        border-radius: 6px;
        font-size: 11px;
        font-weight: 600;
        padding: 1px 8px;
    }}

    QPushButton#StatusTorBtnOnline:hover {{
        background-color: rgba(168, 85, 247, 0.28);
        color: #f3e8ff;
    }}

    QPushButton#StatusTorBtnOffline {{
        background-color: rgba(148, 163, 184, 0.10);
        color: #94a3b8;
        border: 1px solid rgba(148, 163, 184, 0.25);
        border-radius: 6px;
        font-size: 11px;
        font-weight: 500;
        padding: 1px 8px;
    }}

    QPushButton#StatusTorBtnOffline:hover {{
        background-color: rgba(148, 163, 184, 0.20);
        color: #e2e8f0;
    }}

    /* Context Menus */
    QMenu {{
        background-color: #1e2330;
        color: #e2e8f0;
        border: 1px solid #31394d;
        border-radius: 8px;
        padding: 4px;
    }}

    QMenu::item {{
        padding: 6px 16px;
        border-radius: 5px;
    }}

    QMenu::item:selected {{
        background-color: #ea580c;
        color: #ffffff;
    }}

    /* UserScript Manager Dialog */
    QFrame#DialogHeader {{
        background-color: #1a1e29;
        border: 1px solid #282f40;
        border-radius: 10px;
        padding: 10px 14px;
    }}

    QListWidget#ScriptList {{
        background-color: #181c27;
        color: #e2e8f0;
        border: 1px solid #282f40;
        border-radius: 8px;
        padding: 4px;
        outline: none;
    }}

    QListWidget#ScriptList::item {{
        padding: 8px 10px;
        border-radius: 6px;
        margin-bottom: 2px;
    }}

    QListWidget#ScriptList::item:hover {{
        background-color: #222736;
    }}

    QListWidget#ScriptList::item:selected {{
        background-color: #332620;
        color: #ffffff;
        border: 1px solid #c2410c;
    }}

    QPlainTextEdit#CodeEditor {{
        background-color: #0f121a;
        color: #e2e8f0;
        border: 1px solid #282f40;
        border-radius: 8px;
        padding: 10px;
        selection-background-color: #7c2d12;
    }}

    QSplitter::handle {{
        background-color: #252b3b;
        width: 2px;
        margin: 0px 4px;
    }}

    QPushButton#PrimaryBtn {{
        background-color: #ea580c;
        color: #ffffff;
        border: none;
        border-radius: 7px;
        padding: 7px 14px;
        font-weight: 600;
    }}

    QPushButton#PrimaryBtn:hover {{
        background-color: #f97316;
    }}

    QPushButton#SecondaryBtn {{
        background-color: #222736;
        color: #e2e8f0;
        border: 1px solid #31394d;
        border-radius: 7px;
        padding: 7px 14px;
        font-weight: 500;
    }}

    QPushButton#SecondaryBtn:hover {{
        background-color: #2c3347;
        border-color: #424d68;
    }}

    QPushButton#DangerBtn {{
        background-color: #261c24;
        color: #f87171;
        border: 1px solid #4c262d;
        border-radius: 7px;
        padding: 7px 14px;
        font-weight: 500;
    }}

    QPushButton#DangerBtn:hover {{
        background-color: #3b2029;
        border-color: #7f1d1d;
        color: #fca5a5;
    }}

    /* UserScript Trust Install / Update Dialog */
    QLabel#InstallBadgeNew {{
        background-color: rgba(34, 197, 94, 0.16);
        color: #4ade80;
        border: 1px solid rgba(34, 197, 94, 0.35);
        border-radius: 6px;
        padding: 3px 9px;
        font-size: 11px;
        font-weight: 700;
    }}

    QLabel#InstallBadgeUpdate {{
        background-color: rgba(249, 115, 22, 0.16);
        color: #fb923c;
        border: 1px solid rgba(249, 115, 22, 0.38);
        border-radius: 6px;
        padding: 3px 9px;
        font-size: 11px;
        font-weight: 700;
    }}

    QFrame#TrustCard {{
        background-color: #181c27;
        border: 1px solid #282f40;
        border-radius: 9px;
        padding: 10px 12px;
    }}

    QLabel#WarnPill {{
        background-color: rgba(234, 179, 8, 0.14);
        color: #facc15;
        border: 1px solid rgba(234, 179, 8, 0.35);
        border-radius: 6px;
        padding: 4px 8px;
        font-size: 11px;
    }}

    QCheckBox {{
        color: #e2e8f0;
        spacing: 8px;
        font-size: 12px;
        padding: 3px 0px;
    }}

    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid #3b445b;
        background-color: #11141c;
    }}

    QCheckBox::indicator:hover {{
        border-color: #f97316;
    }}

    QCheckBox::indicator:checked {{
        background-color: #ea580c;
        border-color: #f97316;
    }}
    """


class JavaScriptHighlighter(QSyntaxHighlighter):
    """Lightweight syntax highlighter for JavaScript and ==UserScript== headers."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rules = []

        kw_fmt = QTextCharFormat()
        kw_fmt.setForeground(QColor("#c084fc"))
        kw_fmt.setFontWeight(BOLD_WEIGHT)
        keywords = [
            "function", "const", "let", "var", "return", "if", "else",
            "for", "while", "switch", "case", "break", "continue",
            "try", "catch", "finally", "throw", "new", "typeof",
            "async", "await", "true", "false", "null", "undefined"
        ]
        for kw in keywords:
            self.rules.append((re.compile(rf"\b{kw}\b"), kw_fmt))

        gm_fmt = QTextCharFormat()
        gm_fmt.setForeground(QColor("#38bdf8"))
        gm_fmt.setFontWeight(BOLD_WEIGHT)
        self.rules.append((re.compile(r"\b(GM_[A-Za-z0-9_]+|GM|unsafeWindow|document|window|console)\b"), gm_fmt))

        num_fmt = QTextCharFormat()
        num_fmt.setForeground(QColor("#fb923c"))
        self.rules.append((re.compile(r"\b\d+(\.\d+)?\b"), num_fmt))

        str_fmt = QTextCharFormat()
        str_fmt.setForeground(QColor("#4ade80"))
        self.rules.append((re.compile(r"'[^'\\]*(\\.[^'\\]*)*'"), str_fmt))
        self.rules.append((re.compile(r'"[^"\\]*(\\.[^"\\]*)*"'), str_fmt))
        self.rules.append((re.compile(r"`[^`\\]*(\\.[^`\\]*)*`"), str_fmt))

        comment_fmt = QTextCharFormat()
        comment_fmt.setForeground(QColor("#64748b"))
        self.rules.append((re.compile(r"//[^\n]*"), comment_fmt))

        meta_fmt = QTextCharFormat()
        meta_fmt.setForeground(QColor("#facc15"))
        meta_fmt.setFontWeight(BOLD_WEIGHT)
        self.rules.append((re.compile(r"//\s*==/?UserScript==.*"), meta_fmt))
        self.rules.append((re.compile(r"//\s*@\S+.*"), meta_fmt))

    def highlightBlock(self, text):
        for pattern, fmt in self.rules:
            for match in pattern.finditer(text):
                start, end = match.span()
                self.setFormat(start, end - start, fmt)


class ProxyRouteState:
    def __init__(self):
        self.lock = Lock()
        self.last_base_url = "https://html.duckduckgo.com/html/"
        self.resolved_urls = {}
        self.path_to_real_url = {}

    def record_target(self, target_url, is_document=False):
        if not target_url:
            return
        parsed = urllib.parse.urlparse(target_url)
        if is_local_proxy_host(parsed):
            return
        with self.lock:
            if len(self.path_to_real_url) > 2000:
                self.path_to_real_url.clear()
            path = parsed.path or "/"
            full_path = f"{path}?{parsed.query}" if parsed.query else path
            self.path_to_real_url[full_path] = target_url
            self.path_to_real_url[path] = target_url
            if is_document:
                self.last_base_url = target_url

    def record_redirect(self, initial_url, final_url):
        if not initial_url or not final_url or initial_url == final_url:
            return
        with self.lock:
            if len(self.resolved_urls) > 1000:
                self.resolved_urls.clear()
            self.resolved_urls[initial_url] = final_url
        self.record_target(final_url, is_document=True)

    def resolve_final(self, url_str):
        with self.lock:
            cur = url_str
            seen = set()
            while cur in self.resolved_urls and cur not in seen:
                seen.add(cur)
                cur = self.resolved_urls[cur]
            return cur

    def lookup_proxy_path(self, path_with_query, path_only):
        with self.lock:
            return (
                self.path_to_real_url.get(path_with_query)
                or self.path_to_real_url.get(path_only)
                or self.last_base_url
            )

    def clear_domain(self, site_domain):
        if not site_domain:
            return
        with self.lock:
            self.resolved_urls = {
                k: v for k, v in self.resolved_urls.items()
                if not (domain_matches_site(urllib.parse.urlparse(k).hostname or "", site_domain)
                        or domain_matches_site(urllib.parse.urlparse(v).hostname or "", site_domain))
            }
            self.path_to_real_url = {
                k: v for k, v in self.path_to_real_url.items()
                if not domain_matches_site(urllib.parse.urlparse(v).hostname or "", site_domain)
            }

    def clear_all(self):
        with self.lock:
            self.resolved_urls.clear()
            self.path_to_real_url.clear()
            self.last_base_url = "https://html.duckduckgo.com/html/"


ROUTE_STATE = ProxyRouteState()
PROXY_COOKIE_LOCK = Lock()


def clear_proxy_cookie_jar(site_domain=None):
    """Removes stored proxy cookies for a given site domain (or all if site_domain is None)."""
    with PROXY_COOKIE_LOCK:
        if not os.path.exists(PROXY_COOKIES_FILE):
            return
        if not site_domain:
            try:
                os.remove(PROXY_COOKIES_FILE)
            except Exception:
                pass
            return
        try:
            with open(PROXY_COOKIES_FILE, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            kept = []
            for line in lines:
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    kept.append(line)
                    continue
                parts = line.split("\t")
                if len(parts) >= 1 and domain_matches_site(parts[0].lstrip("."), site_domain):
                    continue
                kept.append(line)
            with open(PROXY_COOKIES_FILE, "w", encoding="utf-8") as f:
                f.writelines(kept)
        except Exception:
            pass


def write_cookies_to_proxy_jar(cookies):
    """Syncs Chromium cookieStore cookies into curl's Netscape cookie jar."""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with PROXY_COOKIE_LOCK:
        existing_by_key = {}
        if os.path.exists(PROXY_COOKIES_FILE):
            try:
                with open(PROXY_COOKIES_FILE, "r", encoding="utf-8", errors="replace") as f:
                    for line in f:
                        stripped = line.strip()
                        if not stripped or stripped.startswith("#"):
                            continue
                        parts = line.rstrip("\r\n").split("\t")
                        if len(parts) >= 7:
                            existing_by_key[(parts[0].lower(), parts[2], parts[5])] = parts
            except Exception:
                pass

        for cookie in cookies:
            try:
                dom = (cookie.domain() or "").strip()
                if not dom or dom.lstrip(".") in ("127.0.0.1", "localhost"):
                    continue
                include_sub = "TRUE" if dom.startswith(".") else "FALSE"
                path = cookie.path() or "/"
                secure = "TRUE" if cookie.isSecure() else "FALSE"
                exp_dt = cookie.expirationDate()
                if exp_dt is not None and exp_dt.isValid():
                    expiry = str(max(1, int(exp_dt.toMSecsSinceEpoch() // 1000)))
                else:
                    expiry = "2147483647"
                name = bytes(cookie.name()).decode("utf-8", errors="replace")
                value = bytes(cookie.value()).decode("utf-8", errors="replace")
                if not name or "\t" in name or "\n" in name or "\n" in value:
                    continue
                existing_by_key[(dom.lower(), path, name)] = [
                    dom, include_sub, path, secure, expiry, name, value
                ]
            except Exception:
                continue

        try:
            with open(PROXY_COOKIES_FILE, "w", encoding="utf-8") as f:
                f.write("# Netscape HTTP Cookie File\n")
                for row in existing_by_key.values():
                    f.write("\t".join(row) + "\n")
        except Exception:
            pass


def build_proxied_network_shim_js():
    """
    Injected at DocumentCreation on proxied pages (127.0.0.1:8888/proxy) so
    cross-origin fetch(), XMLHttpRequest, EventSource, and sendBeacon calls
    to external APIs/CDNs route cleanly through Gistro's proxy without CORS,
    Origin/Referer mismatch, or Request-cloning failures.
    """
    return f"""
(function() {{
    if (window.__gistroNetShimInstalled) return;
    window.__gistroNetShimInstalled = true;

    const PROXY_ORIGIN = 'http://127.0.0.1:{PROXY_PORT}';
    const LOCAL_HOSTS = new Set(['127.0.0.1', 'localhost']);
    let isProxiedContext = LOCAL_HOSTS.has(window.location.hostname);
    if (!isProxiedContext && (window.location.protocol === 'about:' || window.location.protocol === 'blob:')) {{
        try {{
            isProxiedContext = LOCAL_HOSTS.has(window.top.location.hostname);
        }} catch (e) {{}}
        if (!isProxiedContext && window.location.ancestorOrigins && window.location.ancestorOrigins.length > 0) {{
            try {{
                const topOrigin = new URL(window.location.ancestorOrigins[window.location.ancestorOrigins.length - 1]);
                isProxiedContext = LOCAL_HOSTS.has(topOrigin.hostname);
            }} catch (e) {{}}
        }}
    }}
    if (!isProxiedContext) return;

    function getRealPageUrl() {{
        try {{
            const p = new URLSearchParams(window.location.search);
            const u = p.get('url');
            if (u) {{
                window.gistroRealUrl = u;
                return u;
            }}
        }} catch (e) {{}}
        if (window.gistroRealUrl) return window.gistroRealUrl;
        try {{
            if (window.top && window.top.gistroRealUrl) return window.top.gistroRealUrl;
        }} catch (e) {{}}
        return '';
    }}

    const initialReal = getRealPageUrl();
    if (initialReal) {{
        window.gistroRealUrl = initialReal;
    }}

    function toProxiedUrl(rawUrl) {{
        if (!rawUrl || typeof rawUrl !== 'string') return rawUrl;
        const trimmed = rawUrl.trim();
        if (!trimmed || trimmed.startsWith('data:') || trimmed.startsWith('blob:') ||
            trimmed.startsWith('javascript:') || trimmed.startsWith('about:') || trimmed.startsWith('#')) {{
            return rawUrl;
        }}
        try {{
            const realBase = getRealPageUrl() || window.location.href;
            const resolved = new URL(trimmed, realBase);
            if (resolved.protocol !== 'http:' && resolved.protocol !== 'https:') {{
                return rawUrl;
            }}
            if (LOCAL_HOSTS.has(resolved.hostname) && String(resolved.port || '{PROXY_PORT}') === '{PROXY_PORT}') {{
                return rawUrl;
            }}
            return PROXY_ORIGIN + '/proxy?url=' + encodeURIComponent(resolved.href);
        }} catch (e) {{
            return rawUrl;
        }}
    }}

    const origFetch = window.fetch;
    if (typeof origFetch === 'function') {{
        window.fetch = async function(input, init) {{
            try {{
                if (typeof input === 'string' || input instanceof URL) {{
                    const proxied = toProxiedUrl(String(input));
                    return origFetch.call(this, proxied, init);
                }} else if (input && typeof input === 'object' && typeof input.url === 'string') {{
                    const proxied = toProxiedUrl(input.url);
                    if (proxied !== input.url) {{
                        const reqInit = {{
                            method: (init && init.method) || input.method || 'GET',
                            headers: (init && init.headers) || input.headers,
                            credentials: (init && init.credentials) || input.credentials,
                            cache: (init && init.cache) || input.cache,
                            redirect: (init && init.redirect) || input.redirect,
                            referrerPolicy: (init && init.referrerPolicy) || input.referrerPolicy,
                        }};
                        if (init && init.signal) {{
                            reqInit.signal = init.signal;
                        }} else if (input.signal) {{
                            reqInit.signal = input.signal;
                        }}
                        const upperMethod = String(reqInit.method).toUpperCase();
                        if (upperMethod !== 'GET' && upperMethod !== 'HEAD') {{
                            if (init && init.body !== undefined) {{
                                reqInit.body = init.body;
                            }} else if (input.body !== null) {{
                                reqInit.body = await input.clone().arrayBuffer();
                            }}
                        }}
                        return origFetch.call(this, proxied, reqInit);
                    }}
                }}
            }} catch (e) {{}}
            return origFetch.apply(this, arguments);
        }};
    }}

    const OrigXHR = window.XMLHttpRequest;
    if (OrigXHR && OrigXHR.prototype && OrigXHR.prototype.open) {{
        const origOpen = OrigXHR.prototype.open;
        OrigXHR.prototype.open = function(method, url, async, user, password) {{
            try {{
                if (typeof url === 'string' || url instanceof URL) {{
                    const proxied = toProxiedUrl(String(url));
                    return origOpen.call(this, method, proxied, async !== false, user, password);
                }}
            }} catch (e) {{}}
            return origOpen.apply(this, arguments);
        }};
    }}

    const OrigEventSource = window.EventSource;
    if (typeof OrigEventSource === 'function') {{
        window.EventSource = function(url, config) {{
            return new OrigEventSource(toProxiedUrl(String(url)), config);
        }};
        window.EventSource.prototype = OrigEventSource.prototype;
    }}

    if (navigator && typeof navigator.sendBeacon === 'function') {{
        const origBeacon = navigator.sendBeacon.bind(navigator);
        navigator.sendBeacon = function(url, data) {{
            return origBeacon(toProxiedUrl(String(url)), data);
        }};
    }}

    // Keep SPA history.pushState / replaceState calls (e.g. ?q=... search routes)
    // anchored to canonical /proxy?url=... paths so Chromium's URL state stays valid.
    function wrapHistoryMethod(methodName) {{
        const orig = window.history && window.history[methodName];
        if (typeof orig !== 'function') return;
        window.history[methodName] = function(state, title, url) {{
            if (url !== undefined && url !== null) {{
                try {{
                    const rawStr = String(url);
                    const realBase = getRealPageUrl() || window.location.href;
                    const resolved = new URL(rawStr, realBase);
                    if (!LOCAL_HOSTS.has(resolved.hostname)) {{
                        window.gistroRealUrl = resolved.href;
                        return orig.call(this, state, title, toProxiedUrl(resolved.href));
                    }}
                }} catch (e) {{}}
            }}
            return orig.apply(this, arguments);
        }};
    }}
    wrapHistoryMethod('pushState');
    wrapHistoryMethod('replaceState');
}})();
"""


DEFAULT_SCRIPT_TEMPLATE = """// ==UserScript==
// @name         New UserScript
// @match        *://*/*
// @run-at       document-end
// ==/UserScript==

(function() {
    'use strict';
    console.log('[Gistro UserScript] Running on:', window.gistroRealUrl);
})();
"""

STARTER_SCRIPTS = [
    {
        "id": "starter-dark-mode",
        "name": "Universal Dark Mode (Toggleable)",
        "enabled": False,
        "code": """// ==UserScript==
// @name         Universal Dark Mode (Toggleable)
// @match        *://*/*
// @run-at       document-end
// ==/UserScript==

GM_addStyle(`
    html { filter: invert(90%) hue-rotate(180deg) !important; background: #111 !important; }
    img, video, picture, canvas, iframe { filter: invert(100%) hue-rotate(180deg) !important; }
`);
"""
    },
    {
        "id": "starter-yt-helper",
        "name": "YouTube Ad-Skip & Speed Helper",
        "enabled": False,
        "code": """// ==UserScript==
// @name         YouTube Ad-Skip & Speed Helper
// @match        *://*.youtube.com/*
// @run-at       document-idle
// ==/UserScript==

setInterval(() => {
    const skipBtn = document.querySelector('.ytp-skip-ad-button, .ytp-ad-skip-button, .ytp-ad-skip-button-modern');
    if (skipBtn) skipBtn.click();

    const adShowing = document.querySelector('.ad-showing');
    const video = document.querySelector('video');
    if (adShowing && video && isFinite(video.duration)) {
        video.currentTime = video.duration;
    }
}, 500);
"""
    }
]


def is_local_proxy_host(parsed_url):
    host = (parsed_url.hostname or "").lower()
    port = parsed_url.port
    return host in ("127.0.0.1", "localhost") and port == PROXY_PORT


def is_onion_url(url_str):
    """Returns True if the URL targets a Tor .onion hidden service."""
    if not url_str:
        return False
    clean = unwrap_proxy_url(url_str)
    parsed = urllib.parse.urlparse(clean)
    host = (parsed.hostname or "").lower().rstrip(".")
    return host.endswith(".onion") and len(host) > 6


MULTI_PART_TLDS = {
    "co.uk", "org.uk", "gov.uk", "ac.uk",
    "com.au", "net.au", "org.au",
    "co.jp", "ne.jp", "or.jp",
    "co.nz", "co.za", "com.br", "com.mx", "co.in"
}


def extract_site_domain(url_str):
    """Extracts a clean registrable site domain (e.g. 'youtube.com') from a URL."""
    if not url_str:
        return ""
    clean = unwrap_proxy_url(url_str.strip())
    if "://" not in clean:
        clean = "https://" + clean
    parsed = urllib.parse.urlparse(clean)
    host = (parsed.hostname or "").lower().strip(".")
    if not host:
        return ""
    if host in ("localhost", "127.0.0.1") or host.endswith(".onion"):
        return host
    if host.startswith("www."):
        host = host[4:]
    parts = host.split(".")
    if len(parts) >= 3:
        tail_two = ".".join(parts[-2:])
        if tail_two in MULTI_PART_TLDS:
            return ".".join(parts[-3:])
        return tail_two
    return host


def domain_matches_site(candidate_domain, site_domain):
    """Returns True if candidate_domain equals or is a subdomain of site_domain."""
    cand = (candidate_domain or "").lower().strip(".")
    target = (site_domain or "").lower().strip(".")
    if not cand or not target:
        return False
    return cand == target or cand.endswith("." + target)


class TorProxyConfig:
    """Manages Tor SOCKS5h endpoint configuration and live port detection."""
    def __init__(self):
        self.lock = Lock()
        self.host = TOR_DEFAULT_HOST
        self.port = TOR_DEFAULT_PORTS[0]
        self.route_all_via_tor = False
        self.load()

    def load(self):
        if os.path.exists(TOR_CONFIG_FILE):
            try:
                with open(TOR_CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    self.host = str(data.get("host") or TOR_DEFAULT_HOST).strip()
                    self.port = int(data.get("port") or TOR_DEFAULT_PORTS[0])
                    self.route_all_via_tor = bool(data.get("route_all_via_tor", False))
            except Exception:
                pass

    def save(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with self.lock:
            payload = {
                "host": self.host,
                "port": self.port,
                "route_all_via_tor": self.route_all_via_tor,
            }
        try:
            with open(TOR_CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
        except Exception:
            pass

    def _can_connect(self, host, port):
        try:
            with socket.create_connection((host, int(port)), timeout=0.35):
                return True
        except Exception:
            return False

    def detect_active_endpoint(self):
        """Returns (online_bool, host, port), auto-falling back between 9050 and 9150."""
        with self.lock:
            host = self.host
            preferred_port = self.port

        if self._can_connect(host, preferred_port):
            return True, host, preferred_port

        for alt_port in TOR_DEFAULT_PORTS:
            if alt_port != preferred_port and self._can_connect(host, alt_port):
                with self.lock:
                    self.port = alt_port
                return True, host, alt_port

        return False, host, preferred_port


TOR_CONFIG = TorProxyConfig()


def build_tor_offline_html(target_url, tor_host, tor_port):
    safe_url = (
        target_url.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Tor Connection Required — Gistro</title>
<style>
  body {{
    margin: 0; padding: 40px 20px;
    background: #13161f; color: #e2e8f0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    display: flex; justify-content: center; align-items: center; min-height: 85vh;
  }}
  .card {{
    max-width: 620px; width: 100%;
    background: #1a1e29; border: 1px solid #2d3548; border-radius: 14px;
    padding: 28px 32px; box-shadow: 0 20px 45px rgba(0,0,0,0.45);
  }}
  .badge {{
    display: inline-block; padding: 4px 10px; border-radius: 999px;
    background: rgba(168,85,247,0.18); color: #d8b4fe;
    border: 1px solid rgba(168,85,247,0.4); font-size: 12px; font-weight: 700;
  }}
  h1 {{ margin: 14px 0 8px; font-size: 21px; color: #f8fafc; }}
  p {{ color: #94a3b8; line-height: 1.55; font-size: 14px; }}
  .url-box {{
    background: #11141c; border: 1px solid #282f40; border-radius: 8px;
    padding: 10px 12px; font-family: monospace; font-size: 12px;
    color: #d8b4fe; word-break: break-all; margin: 12px 0 18px;
  }}
  pre {{
    background: #0f121a; border: 1px solid #282f40; border-radius: 8px;
    padding: 12px 14px; color: #4ade80; font-size: 13px; overflow-x: auto;
  }}
  button {{
    margin-top: 14px; background: #9333ea; color: #fff; border: none;
    border-radius: 8px; padding: 10px 18px; font-size: 13px; font-weight: 600;
    cursor: pointer;
  }}
  button:hover {{ background: #a855f7; }}
</style>
</head>
<body>
  <div class="card">
    <span class="badge">ONION SERVICE · TOR SOCKS5 REQUIRED</span>
    <h1>Local Tor Proxy Not Reachable</h1>
    <p>Gistro tried to route this <code>.onion</code> address through Tor SOCKS5h at
       <strong>{tor_host}:{tor_port}</strong>, but no Tor daemon is listening yet.</p>
    <div class="url-box">{safe_url}</div>
    <p><strong>Quick Setup (Debian / Ubuntu / ChromeOS Linux):</strong></p>
    <pre>sudo apt update &amp;&amp; sudo apt install -y tor curl &amp;&amp; sudo service tor start</pre>
    <p>Once Tor is running on port <code>9050</code> (or Tor Browser on <code>9150</code>), click below to reload:</p>
    <button onclick="window.location.reload()">Retry .onion Connection</button>
  </div>
</body>
</html>"""


def make_proxy_url(target_url):
    return f"http://127.0.0.1:{PROXY_PORT}/proxy?url={urllib.parse.quote(target_url, safe='')}"


DDG_HOSTS = {
    "duckduckgo.com",
    "html.duckduckgo.com",
    "lite.duckduckgo.com",
    "safe.duckduckgo.com",
    "start.duckduckgo.com",
    "duckduckgogg42xjoc72x3sjasowoarfbgcmvfimaftt6twagswzczad.onion",
}


def is_duckduckgo_host(hostname):
    host = (hostname or "").lower().rstrip(".")
    return host in DDG_HOSTS or host.endswith(".duckduckgo.com")


def unwrap_redirect_wrapper(url_str):
    """
    Extracts the real destination URL from DuckDuckGo (/l/?uddg=...) and Google
    (/url?q=... or /url?url=...) redirect links so Gistro navigates straight to
    the target site without getting stuck on redirect interstitials.
    """
    if not url_str:
        return url_str

    current = url_str.strip()
    for _ in range(5):
        parsed = urllib.parse.urlparse(current)
        host = (parsed.hostname or "").lower().rstrip(".")
        norm_path = (parsed.path or "").rstrip("/")
        qs = urllib.parse.parse_qs(parsed.query)

        if is_duckduckgo_host(host) and norm_path == "/l" and "uddg" in qs and qs["uddg"]:
            extracted = urllib.parse.unquote(qs["uddg"][0]).strip()
            if extracted.startswith(("http://", "https://")):
                current = extracted
                continue

        if (host == "google.com" or host.endswith(".google.com")) and norm_path == "/url":
            for param_key in ("q", "url"):
                if param_key in qs and qs[param_key]:
                    extracted = urllib.parse.unquote(qs[param_key][0]).strip()
                    if extracted.startswith(("http://", "https://")):
                        current = extracted
                        break
            else:
                break
            continue

        break

    return current


def extract_proxy_target_param(raw_query):
    """
    Extracts the target URL from a /proxy?url=... query string without truncating
    at unencoded '&' parameters (such as ?q=query&sca_esv=...&sclient=...).
    """
    if not raw_query:
        return ""
    if raw_query.startswith("url="):
        raw_val = raw_query[4:]
        return urllib.parse.unquote(raw_val)
    qs = urllib.parse.parse_qs(raw_query)
    if "url" in qs and qs["url"]:
        return qs["url"][0]
    return ""


def unwrap_proxy_url(url_str, fallback_base=None):
    """
    Extracts the real upstream URL from any /proxy?url=... URL, unwraps
    DuckDuckGo/Google redirect links, and resolves relative 127.0.0.1:8888 paths
    back onto the real origin so the URL bar never degrades across redirects.
    """
    if not url_str:
        return url_str

    current = unwrap_redirect_wrapper(url_str.strip())
    for _ in range(10):
        parsed = urllib.parse.urlparse(current)
        if not is_local_proxy_host(parsed):
            return unwrap_redirect_wrapper(current)

        if parsed.path == "/proxy":
            extracted_target = extract_proxy_target_param(parsed.query)
            if extracted_target:
                current = unwrap_redirect_wrapper(extracted_target)
                continue

        path = parsed.path or "/"
        full_path = f"{path}?{parsed.query}" if parsed.query else path
        base = fallback_base or ROUTE_STATE.lookup_proxy_path(full_path, path)
        if base and not is_local_proxy_host(urllib.parse.urlparse(base)):
            base_parsed = urllib.parse.urlparse(base)
            # Never resolve relative links against a bare DuckDuckGo /l/ redirect path
            if is_duckduckgo_host(base_parsed.hostname) and (base_parsed.path or "").rstrip("/") == "/l":
                base = f"{base_parsed.scheme}://{base_parsed.netloc}/html/"
            rel = full_path + (f"#{parsed.fragment}" if parsed.fragment else "")
            current = unwrap_redirect_wrapper(urllib.parse.urljoin(base, rel))
            continue

        break

    return current


def sanitize_external_forwarding_url(url_str, fallback_origin=None, depth=0):
    """
    Rewrites any local proxy URLs (http://127.0.0.1:8888/proxy?url=...) or
    127.0.0.1:8888 origins embedded inside query parameters (such as Google/YouTube's
    `continue`, `followup`, `next`, `origin`, or `redirect_uri`) back into real
    upstream HTTPS URLs so identity providers do not reject sign-in with HTTP 400.
    """
    if not url_str or depth > 4:
        return url_str

    parsed = urllib.parse.urlparse(url_str)
    if parsed.scheme not in ("http", "https") or is_local_proxy_host(parsed):
        return url_str

    if not parsed.query:
        return url_str

    changed = False
    new_pairs = []
    for key, val in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True):
        new_val = val
        if val:
            candidate_val = val
            if "%3a%2f%2f" in candidate_val.lower() and not candidate_val.startswith(("http://", "https://")):
                candidate_val = urllib.parse.unquote(candidate_val)
            val_parsed = urllib.parse.urlparse(candidate_val)
            if is_local_proxy_host(val_parsed):
                unwrapped = unwrap_proxy_url(candidate_val)
                if unwrapped and not is_local_proxy_host(urllib.parse.urlparse(unwrapped)):
                    new_val = unwrapped
                    changed = True
                elif fallback_origin:
                    new_val = fallback_origin
                    changed = True
            elif val_parsed.scheme in ("http", "https") and ("127.0.0.1" in candidate_val or "localhost" in candidate_val):
                nested = sanitize_external_forwarding_url(candidate_val, fallback_origin=fallback_origin, depth=depth + 1)
                if nested != candidate_val:
                    new_val = nested
                    changed = True
        new_pairs.append((key, new_val))

    if not changed:
        return url_str

    rebuilt_query = urllib.parse.urlencode(new_pairs, doseq=True)
    return urllib.parse.urlunparse((
        parsed.scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        rebuilt_query,
        parsed.fragment,
    ))


AUTH_NATIVE_HOSTS = {
    "accounts.google.com",
    "myaccount.google.com",
    "consent.google.com",
    "ogs.google.com",
    "gds.google.com",
    "accounts.youtube.com",
}

FIREFOX_AUTH_UA = "Mozilla/5.0 (X11; Linux x86_64; rv:136.0) Gecko/20100101 Firefox/136.0"


def is_native_auth_host(hostname):
    """Returns True for Google/YouTube identity and consent hostnames."""
    host = (hostname or "").lower().rstrip(".")
    if not host:
        return False
    if host in AUTH_NATIVE_HOSTS:
        return True
    if host.startswith("accounts.google."):
        return True
    return False


def build_auth_stealth_js():
    """
    Aligns navigator properties with FIREFOX_AUTH_UA and clears navigator.webdriver
    on Google identity hosts so Google's sign-in checks do not flag QtWebEngine
    as an incomplete or automated Chromium build.
    """
    return f"""
(function() {{
    const host = (window.location.hostname || '').toLowerCase();
    const isAuthHost = (
        host === 'accounts.google.com' ||
        host === 'myaccount.google.com' ||
        host === 'consent.google.com' ||
        host === 'ogs.google.com' ||
        host === 'gds.google.com' ||
        host === 'accounts.youtube.com' ||
        host.startsWith('accounts.google.')
    );
    if (!isAuthHost) return;

    try {{
        Object.defineProperty(navigator, 'webdriver', {{
            get: () => undefined,
            configurable: true
        }});
    }} catch (e) {{}}

    try {{
        Object.defineProperty(navigator, 'userAgent', {{
            get: () => {json.dumps(FIREFOX_AUTH_UA)},
            configurable: true
        }});
        Object.defineProperty(navigator, 'appVersion', {{
            get: () => '5.0 (X11)',
            configurable: true
        }});
        Object.defineProperty(navigator, 'vendor', {{
            get: () => '',
            configurable: true
        }});
        Object.defineProperty(navigator, 'userAgentData', {{
            get: () => undefined,
            configurable: true
        }});
    }} catch (e) {{}}
}})();
"""


def is_native_auth_navigation(url_str):
    """
    Returns True for OAuth / Google Sign-In / YouTube signin callbacks and Google
    Search / webhp pages that require native HTTPS origin & ES module execution.
    """
    parsed = urllib.parse.urlparse(url_str)
    host = (parsed.hostname or "").lower().rstrip(".")
    path = (parsed.path or "").lower()
    if is_native_auth_host(host):
        return True
    if host.endswith("youtube.com") and (path.startswith("/signin") or "/signin/" in path):
        return True
    if host == "google.com" or host.endswith(".google.com"):
        if path.startswith(("/o/oauth2", "/signin", "/search", "/webhp", "/sorry")):
            return True
        if path in ("", "/") and ("q=" in (parsed.query or "")):
            return True
    return False


def parse_userscript_metadata(code):
    """Parses // ==UserScript== header directives from a UserScript string."""
    meta = {
        "name": "Untitled Script",
        "namespace": "",
        "version": "",
        "author": "",
        "description": "",
        "matches": [],
        "excludes": [],
        "grants": [],
        "run_at": "document-end",
        "update_url": "",
    }
    block_match = re.search(r"//\s*==UserScript==(.*?)//\s*==/UserScript==", code or "", re.DOTALL)
    if not block_match:
        return meta

    for line in block_match.group(1).splitlines():
        m = re.match(r"^\s*//\s*@(\S+)\s+(.*)$", line)
        if not m:
            continue
        key, val = m.group(1).strip().lower(), m.group(2).strip()
        if not val:
            continue
        if key == "name":
            meta["name"] = val
        elif key == "namespace":
            meta["namespace"] = val
        elif key == "version":
            meta["version"] = val
        elif key == "author":
            meta["author"] = val
        elif key == "description":
            meta["description"] = val
        elif key in ("match", "include"):
            meta["matches"].append(val)
        elif key == "exclude":
            meta["excludes"].append(val)
        elif key == "grant":
            meta["grants"].append(val)
        elif key == "run-at":
            meta["run_at"] = val.lower()
        elif key in ("updateurl", "downloadurl") and not meta["update_url"]:
            meta["update_url"] = val

    return meta


def normalize_remote_url(url_str):
    """Safely encodes non-ASCII characters (like emojis in GreasyFork slugs) while keeping valid URL syntax."""
    parts = urllib.parse.urlsplit(url_str.strip())
    encoded_path = urllib.parse.quote(urllib.parse.unquote(parts.path), safe="/:@!$&'()*+,;=-._~")
    encoded_query = urllib.parse.quote(urllib.parse.unquote(parts.query), safe="=&?:@!$'()*+,;/-._~")
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, encoded_path, encoded_query, parts.fragment))


def is_userscript_url(url_str):
    """Returns True when a URL points to a .user.js UserScript file."""
    if not url_str:
        return False
    clean = unwrap_proxy_url(url_str)
    parsed = urllib.parse.urlparse(clean)
    if parsed.scheme not in ("http", "https"):
        return False
    path_decoded = urllib.parse.unquote(parsed.path or "").lower()
    if path_decoded.endswith(".user.js"):
        return True
    query_decoded = urllib.parse.unquote(parsed.query or "").lower()
    return ".user.js" in query_decoded


def extract_greasyfork_script_id(url_str):
    """Extracts permanent numeric script ID from GreasyFork/SleazyFork script URLs if present."""
    if not url_str:
        return None
    m = re.search(r"https?://(?:update\.)?(?:greasyfork|sleazyfork)\.org/(?:[a-z-]+/)?scripts/(\d+)", url_str, re.IGNORECASE)
    return m.group(1) if m else None


def find_matching_installed_script(userscripts, incoming_meta, source_url=""):
    """Finds an existing installed UserScript that matches the incoming script for updating."""
    incoming_gf_id = extract_greasyfork_script_id(source_url) or extract_greasyfork_script_id(incoming_meta.get("update_url", ""))
    incoming_name = (incoming_meta.get("name") or "").strip().lower()
    incoming_ns = (incoming_meta.get("namespace") or "").strip().lower()

    for idx, existing in enumerate(userscripts):
        existing_src = existing.get("source_url", "")
        existing_meta = parse_userscript_metadata(existing.get("code", ""))
        existing_gf_id = extract_greasyfork_script_id(existing_src) or extract_greasyfork_script_id(existing_meta.get("update_url", ""))

        if incoming_gf_id and existing_gf_id and incoming_gf_id == existing_gf_id:
            return idx, existing

        if source_url and existing_src and normalize_remote_url(source_url) == normalize_remote_url(existing_src):
            return idx, existing

        ex_name = (existing_meta.get("name") or existing.get("name") or "").strip().lower()
        ex_ns = (existing_meta.get("namespace") or existing.get("namespace") or "").strip().lower()
        if incoming_name and ex_name == incoming_name:
            if not incoming_ns or not ex_ns or incoming_ns == ex_ns:
                return idx, existing

    return -1, None


def analyze_userscript_security(code, meta):
    """Inspects metadata and source code to surface trust & permission indicators."""
    grants = [g for g in meta.get("grants", []) if g.lower() != "none"]
    matches = meta.get("matches") or ["*://*/*"]
    runs_everywhere = any(p in ("*", "<all_urls>", "*://*/*", "http://*/*", "https://*/*") for p in matches)

    capabilities = []
    if "GM_xmlhttpRequest" in grants or "GM.xmlHttpRequest" in grants or "GM_xmlhttpRequest" in code:
        capabilities.append("Cross-origin network requests (GM_xmlhttpRequest)")
    if any(g in grants for g in ("GM_setValue", "GM_getValue", "GM.setValue", "GM.getValue")):
        capabilities.append("Persistent local storage (GM_setValue / GM_getValue)")
    if "unsafeWindow" in grants or "unsafeWindow" in code:
        capabilities.append("Direct page window access (unsafeWindow)")
    if re.search(r"\b(eval|Function)\s*\(", code):
        capabilities.append("Dynamic code execution (eval / Function)")
    if "document.cookie" in code:
        capabilities.append("Reads or modifies page cookies (document.cookie)")

    return {
        "grants": grants,
        "matches": matches,
        "runs_everywhere": runs_everywhere,
        "capabilities": capabilities
    }


def match_pattern_to_regex(pattern):
    if pattern in ("*", "<all_urls>", "*://*/*", "http://*/*", "https://*/*"):
        return "^.*$"
    escaped = re.escape(pattern)
    escaped = escaped.replace(r"\*\.", r"(?:[^/]+\.)?")
    escaped = escaped.replace(r"\*", ".*")
    return f"^{escaped}$"


def build_injected_js(script_obj, force_run=False):
    code = script_obj.get("code", "")
    script_id = script_obj.get("id", "default")
    meta = parse_userscript_metadata(code)
    patterns = meta["matches"] or ["*://*/*"]
    excludes = meta.get("excludes", [])
    regex_list = [match_pattern_to_regex(p) for p in patterns]
    exclude_list = [match_pattern_to_regex(p) for p in excludes]
    gm_info_payload = {
        "script": {
            "name": meta["name"],
            "namespace": meta.get("namespace", ""),
            "version": meta.get("version", "1.0"),
            "description": meta.get("description", ""),
            "matches": patterns,
            "excludes": excludes
        },
        "scriptHandler": "Gistro",
        "version": "1.0"
    }

    return f"""
(function() {{
    const __params = new URLSearchParams(window.location.search);
    const __realUrl = __params.get('url') || window.gistroRealUrl || window.location.href;
    window.gistroRealUrl = __realUrl;

    const __patterns = {json.dumps(regex_list)};
    const __excludes = {json.dumps(exclude_list)};
    const __forceRun = {json.dumps(force_run)};
    const __excluded = !__forceRun && __excludes.some(rx => {{
        try {{ return new RegExp(rx).test(__realUrl); }} catch (e) {{ return false; }}
    }});
    if (__excluded) return;

    const __matched = __forceRun || __patterns.some(rx => {{
        try {{ return new RegExp(rx).test(__realUrl); }} catch (e) {{ return false; }}
    }});
    if (!__matched) return;

    const __prefix = 'gistro_gm_{script_id}_';
    const unsafeWindow = window;
    const GM_info = {json.dumps(gm_info_payload)};

    function GM_addStyle(css) {{
        const style = document.createElement('style');
        style.textContent = css;
        (document.head || document.documentElement).appendChild(style);
        return style;
    }}

    function GM_setValue(key, value) {{
        localStorage.setItem(__prefix + key, JSON.stringify(value));
    }}

    function GM_getValue(key, defaultValue) {{
        const raw = localStorage.getItem(__prefix + key);
        if (raw === null) return defaultValue;
        try {{ return JSON.parse(raw); }} catch (e) {{ return raw; }}
    }}

    function GM_deleteValue(key) {{
        localStorage.removeItem(__prefix + key);
    }}

    function GM_listValues() {{
        const keys = [];
        for (let i = 0; i < localStorage.length; i++) {{
            const k = localStorage.key(i);
            if (k && k.startsWith(__prefix)) keys.push(k.slice(__prefix.length));
        }}
        return keys;
    }}

    function GM_openInTab(url, options) {{
        window.open(url, '_blank');
    }}

    function GM_setClipboard(text) {{
        if (navigator.clipboard && navigator.clipboard.writeText) {{
            navigator.clipboard.writeText(String(text)).catch(() => {{}});
        }}
    }}

    function GM_notification(details, title) {{
        const msg = typeof details === 'string' ? details : (details && details.text) || '';
        console.log('[Gistro GM_notification]', title || '', msg);
    }}

    function GM_registerMenuCommand(caption, onClick) {{
        return caption;
    }}

    function GM_xmlhttpRequest(details) {{
        const proxied = 'http://127.0.0.1:{PROXY_PORT}/proxy?url=' + encodeURIComponent(details.url);
        fetch(proxied, {{
            method: details.method || 'GET',
            headers: details.headers || {{}},
            body: details.data || undefined
        }})
        .then(async res => {{
            const text = await res.text();
            let parsedResponse = text;
            if (details.responseType === 'json') {{
                try {{ parsedResponse = JSON.parse(text); }} catch (e) {{ parsedResponse = null; }}
            }}
            const respObj = {{
                readyState: 4,
                status: res.status,
                statusText: res.statusText,
                responseText: text,
                response: parsedResponse,
                responseHeaders: '',
                finalUrl: details.url
            }};
            if (details.onreadystatechange) details.onreadystatechange(respObj);
            if (details.onload) details.onload(respObj);
        }})
        .catch(err => {{
            if (details.onerror) details.onerror(err);
        }});
    }}

    const GM = {{
        info: GM_info,
        addStyle: GM_addStyle,
        setValue: async (k, v) => GM_setValue(k, v),
        getValue: async (k, d) => GM_getValue(k, d),
        deleteValue: async (k) => GM_deleteValue(k),
        listValues: async () => GM_listValues(),
        openInTab: GM_openInTab,
        setClipboard: GM_setClipboard,
        notification: GM_notification,
        registerMenuCommand: GM_registerMenuCommand,
        xmlHttpRequest: GM_xmlhttpRequest
    }};

    try {{
{code}
    }} catch (err) {{
        console.error('[Gistro UserScript Error: {meta["name"].replace("'", "")}]', err);
    }}
}})();
"""


def guess_content_type(target_url):
    parsed = urllib.parse.urlparse(target_url)
    qs = urllib.parse.parse_qs(parsed.query)
    path_low = parsed.path.lower()
    full_low = target_url.lower()

    if "mime" in qs and qs["mime"]:
        return qs["mime"][0]

    if path_low.endswith(".css") or "only=styles" in full_low:
        return "text/css; charset=utf-8"
    if path_low.endswith((".js", ".mjs")) or "only=scripts" in full_low:
        return "application/javascript; charset=utf-8"

    if path_low.endswith((".html", ".htm", ".php", ".asp", ".aspx", ".jsp")):
        return "text/html; charset=utf-8"

    download_exts = (
        ".zip", ".tar", ".gz", ".tgz", ".xz", ".bz2", ".7z", ".rar",
        ".deb", ".rpm", ".appimage", ".iso", ".bin", ".run", ".sh",
        ".exe", ".msi", ".dmg", ".apk"
    )
    if path_low.endswith(download_exts):
        return "application/octet-stream"

    guessed_type, _ = mimetypes.guess_type(path_low)
    if guessed_type:
        return guessed_type

    if "googlevideo.com" in full_low:
        return "video/mp4"

    return "text/html; charset=utf-8"


class GistroProxyHandler(BaseHTTPRequestHandler):
    """
    Multithreaded Local HTTP Proxy Server:
    Forwards full HTTP methods, auth/custom headers, cookies, and request bodies
    to clearnet or Tor (.onion) endpoints while preserving exact upstream status
    codes, headers, and streaming responses.
    """
    HOP_BY_HOP_REQUEST_HEADERS = {
        "host", "connection", "keep-alive", "proxy-authenticate",
        "proxy-authorization", "te", "trailers", "transfer-encoding",
        "upgrade", "content-length", "accept-encoding", "origin", "referer",
        "cookie"
    }

    PASSTHROUGH_RESPONSE_HEADERS = {
        "content-type", "content-range", "accept-ranges", "content-disposition",
        "cache-control", "etag", "last-modified", "retry-after", "vary"
    }

    def do_GET(self):
        self.handle_proxy_request()

    def do_POST(self):
        self.handle_proxy_request()

    def do_PUT(self):
        self.handle_proxy_request()

    def do_PATCH(self):
        self.handle_proxy_request()

    def do_DELETE(self):
        self.handle_proxy_request()

    def do_HEAD(self):
        self.handle_proxy_request()

    def do_OPTIONS(self):
        req_origin = self.headers.get("Origin", "*")
        req_headers = self.headers.get("Access-Control-Request-Headers", "*")
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", req_origin)
        if req_origin != "*":
            self.send_header("Access-Control-Allow-Credentials", "true")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", req_headers)
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def _send_cors_and_upstream_headers(self, status_code, upstream_headers, final_url, fallback_url):
        req_origin = self.headers.get("Origin", "*")
        self.send_response(status_code)
        self.send_header("Access-Control-Allow-Origin", req_origin)
        if req_origin != "*":
            self.send_header("Access-Control-Allow-Credentials", "true")
        self.send_header("Access-Control-Expose-Headers", "*")
        self.send_header("X-Gistro-Final-URL", final_url or fallback_url)

        has_content_type = False
        has_accept_ranges = False
        target_path_low = urllib.parse.urlparse(final_url or fallback_url).path.lower()
        for k, v in upstream_headers:
            low = k.lower()
            if low in self.PASSTHROUGH_RESPONSE_HEADERS or low.startswith("x-"):
                if low == "content-type":
                    has_content_type = True
                    if v.lower().startswith("text/plain"):
                        if target_path_low.endswith((".js", ".mjs")):
                            v = "application/javascript; charset=utf-8"
                        elif target_path_low.endswith(".css"):
                            v = "text/css; charset=utf-8"
                elif low == "accept-ranges":
                    has_accept_ranges = True
                self.send_header(k, v)

        if not has_accept_ranges:
            self.send_header("Accept-Ranges", "bytes")
        if not has_content_type and status_code != 204:
            self.send_header("Content-Type", guess_content_type(final_url or fallback_url))
        self.end_headers()

    def _parse_curl_header_dump(self, header_dump_path, initial_url, track_redirect=True):
        status_code = 206 if "Range" in self.headers else 200
        final_headers = []
        cur_url = initial_url

        if not header_dump_path or not os.path.exists(header_dump_path):
            return status_code, final_headers, cur_url

        try:
            with open(header_dump_path, "rb") as hf:
                raw = hf.read().decode("latin-1", errors="replace")
        except Exception:
            return status_code, final_headers, cur_url

        blocks = [b.strip() for b in re.split(r"\r?\n\r?\n", raw) if b.strip()]
        for block in blocks:
            lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
            if not lines:
                continue
            status_match = re.match(r"^HTTP/\S+\s+(\d{3})", lines[0], re.IGNORECASE)
            if not status_match:
                continue
            code = int(status_match.group(1))
            if code == 100:
                continue

            parsed_hdrs = []
            for ln in lines[1:]:
                if ":" not in ln:
                    continue
                hk, hv = ln.split(":", 1)
                hk_clean = hk.strip()
                hv_clean = hv.strip()
                parsed_hdrs.append((hk_clean, hv_clean))
                if hk_clean.lower() == "location" and hv_clean:
                    resolved = unwrap_proxy_url(
                        urllib.parse.urljoin(cur_url, hv_clean),
                        cur_url
                    )
                    cur_url = resolved
                    if track_redirect:
                        ROUTE_STATE.record_redirect(initial_url, resolved)

            status_code = code
            final_headers = parsed_hdrs

        return status_code, final_headers, cur_url

    def _fallback_urllib_proxy(self, target_url, forward_headers, body_bytes, track_redirect=True):
        req = urllib.request.Request(
            target_url,
            data=body_bytes,
            headers=dict(forward_headers),
            method=self.command
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                final_url = resp.geturl() or target_url
                if track_redirect and final_url != target_url:
                    ROUTE_STATE.record_redirect(target_url, final_url)
                hdrs = list(resp.headers.items())
                self._send_cors_and_upstream_headers(resp.status, hdrs, final_url, target_url)
                while True:
                    chunk = resp.read(16384)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
        except urllib.error.HTTPError as e:
            hdrs = list(e.headers.items()) if e.headers else []
            self._send_cors_and_upstream_headers(e.code, hdrs, target_url, target_url)
            err_body = e.read()
            if err_body:
                self.wfile.write(err_body)
                self.wfile.flush()

    def handle_proxy_request(self):
        parsed_path = urllib.parse.urlparse(self.path)

        referer = self.headers.get("Referer", "")
        ref_base = ROUTE_STATE.resolve_final(unwrap_proxy_url(referer)) if referer else None

        raw_proxy_target = extract_proxy_target_param(parsed_path.query) if parsed_path.path == "/proxy" else ""
        is_canonical_proxy = bool(raw_proxy_target)
        if is_canonical_proxy:
            target_url = unwrap_proxy_url(raw_proxy_target, ref_base)
        else:
            base_url = ref_base or ROUTE_STATE.lookup_proxy_path(self.path, parsed_path.path or "/")
            if not base_url:
                self.send_error(400, "Bad Request: No target URL specified")
                return
            target_url = unwrap_proxy_url(urllib.parse.urljoin(base_url, self.path), base_url)

        if not target_url or is_local_proxy_host(urllib.parse.urlparse(target_url)):
            self.send_error(400, "Bad Request: Invalid target URL")
            return

        sec_dest = self.headers.get("Sec-Fetch-Dest", "").lower()
        sec_mode = self.headers.get("Sec-Fetch-Mode", "").lower()
        is_subresource = (
            (sec_dest and sec_dest not in ("document", "iframe", "frame"))
            or (sec_mode in ("cors", "no-cors") and sec_dest != "document")
        )
        is_doc = (sec_dest == "document") or (is_canonical_proxy and not is_subresource)
        ROUTE_STATE.record_target(target_url, is_document=is_doc)

        # Only redirect top-level document navigations onto the native HTTPS origin;
        # background fetch()/XHR subresources must stay proxied with CORS headers.
        if is_doc and is_native_auth_navigation(target_url):
            native_auth_url = sanitize_external_forwarding_url(target_url, fallback_origin=ref_base)
            self.send_response(302)
            self.send_header("Location", native_auth_url)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return

        target_is_onion = is_onion_url(target_url)
        use_tor = target_is_onion or TOR_CONFIG.route_all_via_tor

        body_bytes = None
        temp_body_path = None
        header_dump_path = None

        content_length = int(self.headers.get("Content-Length", 0))
        if content_length > 0:
            body_bytes = self.rfile.read(content_length)
            tmp = tempfile.NamedTemporaryFile(delete=False)
            tmp.write(body_bytes)
            tmp.close()
            temp_body_path = tmp.name

        # Build authentic upstream headers (preserving Authorization, X-*, Content-Type, etc.)
        parsed_target = urllib.parse.urlparse(target_url)
        target_origin = f"{parsed_target.scheme}://{parsed_target.netloc}"
        forward_headers = []

        for hk, hv in self.headers.items():
            low = hk.lower()
            if low in self.HOP_BY_HOP_REQUEST_HEADERS or low.startswith("sec-fetch-"):
                continue
            forward_headers.append((hk, hv))

        # Rewrite Origin & Referer so external services never see 127.0.0.1:8888
        is_google_endpoint = parsed_target.hostname and (
            parsed_target.hostname.endswith(".google.com")
            or parsed_target.hostname.endswith(".googleapis.com")
            or parsed_target.hostname.endswith(".youtube.com")
        )
        if ref_base and not is_local_proxy_host(urllib.parse.urlparse(ref_base)):
            if is_onion_url(ref_base) == target_is_onion:
                parsed_ref = urllib.parse.urlparse(ref_base)
                ref_origin = f"{parsed_ref.scheme}://{parsed_ref.netloc}"
                forward_headers.append(("Referer", ref_base))
                if "Origin" in self.headers or self.command not in ("GET", "HEAD"):
                    ref_is_google = parsed_ref.hostname and (
                        parsed_ref.hostname.endswith(".google.com")
                        or parsed_ref.hostname.endswith(".youtube.com")
                    )
                    use_target_origin = is_google_endpoint and not ref_is_google
                    forward_headers.append(("Origin", target_origin if use_target_origin else ref_origin))
        elif "Origin" in self.headers:
            forward_headers.append(("Origin", target_origin))

        if use_tor:
            tor_online, tor_host, tor_port = TOR_CONFIG.detect_active_endpoint()
            if not tor_online:
                if temp_body_path and os.path.exists(temp_body_path):
                    os.remove(temp_body_path)
                err_html = build_tor_offline_html(target_url, tor_host, tor_port).encode("utf-8")
                self.send_response(503)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(err_html)))
                self.end_headers()
                self.wfile.write(err_html)
                return

        hdr_tmp = tempfile.NamedTemporaryFile(delete=False)
        hdr_tmp.close()
        header_dump_path = hdr_tmp.name

        os.makedirs(CONFIG_DIR, exist_ok=True)
        cmd = [
            "curl",
            "-sS",
            "-L",
            "-k",
            "--compressed",
            "--no-buffer",
            "--connect-timeout", "30",
            "-D", header_dump_path,
            "-H", "Expect:",
        ]

        if use_tor:
            cmd.extend(["--socks5-hostname", f"{tor_host}:{tor_port}"])
        else:
            cmd.extend(["-b", PROXY_COOKIES_FILE, "-c", PROXY_COOKIES_FILE])

        for hk, hv in forward_headers:
            cmd.extend(["-H", f"{hk}: {hv}"])

        if self.command == "HEAD":
            cmd.append("-I")
        elif self.command != "GET":
            cmd.extend(["-X", self.command])

        if temp_body_path:
            cmd.extend(["--data-binary", f"@{temp_body_path}"])

        cmd.append(target_url)

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )

            # Wait until response headers are complete and either the first body byte arrives or EOF
            first_byte = proc.stdout.read(1)
            if not first_byte:
                proc.wait()

            status_code, upstream_headers, final_url = self._parse_curl_header_dump(
                header_dump_path, target_url, track_redirect=is_doc
            )
            if is_doc and is_native_auth_navigation(final_url):
                proc.stdout.close()
                proc.stderr.close()
                proc.wait()
                native_auth_url = sanitize_external_forwarding_url(final_url, fallback_origin=ref_base)
                self.send_response(302)
                self.send_header("Location", native_auth_url)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return

            self._send_cors_and_upstream_headers(status_code, upstream_headers, final_url, target_url)

            if first_byte:
                try:
                    self.wfile.write(first_byte)
                    self.wfile.flush()
                    while True:
                        chunk = proc.stdout.read(16384)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    pass

            proc.stdout.close()
            proc.stderr.close()
            proc.wait()

        except FileNotFoundError:
            if not use_tor:
                try:
                    self._fallback_urllib_proxy(target_url, forward_headers, body_bytes, track_redirect=is_doc)
                except Exception as e:
                    try:
                        self.send_error(500, str(e))
                    except Exception:
                        pass
            else:
                try:
                    self.send_error(500, "curl not found. Run: sudo apt install curl tor")
                except Exception:
                    pass
        except Exception as e:
            try:
                self.send_error(500, str(e))
            except Exception:
                pass
        finally:
            if temp_body_path and os.path.exists(temp_body_path):
                os.remove(temp_body_path)
            if header_dump_path and os.path.exists(header_dump_path):
                os.remove(header_dump_path)

    def log_message(self, format, *args):
        pass


def start_local_proxy_server():
    server = ThreadingHTTPServer(("127.0.0.1", PROXY_PORT), GistroProxyHandler)
    server.serve_forever()


if QWebEngineUrlRequestInterceptor is not None:
    class GistroRequestInterceptor(QWebEngineUrlRequestInterceptor):
        """
        Redirects any direct *.onion subresource requests inside Chromium to Gistro's
        local Tor SOCKS5h proxy so Chromium never leaks .onion DNS queries, aligns
        User-Agent / Client Hints headers on Google identity hosts, and sanitizes
        127.0.0.1:8888 forwarding parameters on GET Google auth requests.
        """
        def interceptRequest(self, info):
            url_str = info.requestUrl().toString()
            if not url_str:
                return
            parsed = urllib.parse.urlparse(url_str)
            if parsed.scheme not in ("http", "https") or is_local_proxy_host(parsed):
                return

            if is_onion_url(url_str):
                info.redirect(QUrl(make_proxy_url(url_str)))
                return

            method = bytes(info.requestMethod()).upper()
            host = (parsed.hostname or "").lower().rstrip(".")
            if is_native_auth_host(host):
                info.setHttpHeader(b"User-Agent", FIREFOX_AUTH_UA.encode("utf-8"))
                info.setHttpHeader(b"Sec-CH-UA", b"")
                info.setHttpHeader(b"Sec-CH-UA-Mobile", b"")
                info.setHttpHeader(b"Sec-CH-UA-Platform", b"")
                info.setHttpHeader(b"Sec-CH-UA-Full-Version-List", b"")

                if (
                    method == b"GET"
                    and parsed.query
                    and ("127.0.0.1" in parsed.query or "localhost" in parsed.query)
                ):
                    fallback_origin = None
                    try:
                        fp_url = info.firstPartyUrl().toString()
                        real_fp = unwrap_proxy_url(fp_url)
                        fp_parsed = urllib.parse.urlparse(real_fp)
                        if fp_parsed.scheme in ("http", "https") and not is_local_proxy_host(fp_parsed):
                            fallback_origin = f"{fp_parsed.scheme}://{fp_parsed.netloc}"
                    except Exception:
                        pass
                    sanitized = sanitize_external_forwarding_url(url_str, fallback_origin=fallback_origin)
                    if sanitized != url_str:
                        info.redirect(QUrl(sanitized))
                        return
else:
    GistroRequestInterceptor = None


class GistroWebPage(QWebEnginePage):
    """
    Custom QWebEnginePage that resolves relative new-tab links from proxied pages
    onto the real origin while allowing external HTTPS sign-in flows and OAuth
    popups to run natively without frame-ancestor blocks.
    """
    NOISY_CONSOLE_PATTERNS = (
        "Unrecognized feature:",
        "Origin trial controlled feature not enabled:",
        "Unrecognized document policy feature name",
        "can escape its sandboxing",
        "Failed to create WebGPU Context Provider",
        "[GSI_LOGGER]",
        "preloaded using link preload but not used within a few seconds",
    )

    def __init__(self, view, browser_window, opener_real_url=None, is_popup_tab=False):
        super().__init__(QWebEngineProfile.defaultProfile(), view)
        self.view = view
        self.browser_window = browser_window
        self.real_url = opener_real_url or ""
        self.is_popup_tab = is_popup_tab
        self.awaiting_initial_nav = is_popup_tab
        self.in_native_auth_flow = False

    def javaScriptConsoleMessage(self, level, message, line_number, source_id):
        if any(pat in message for pat in self.NOISY_CONSOLE_PATTERNS):
            return
        low = message.lower()
        if any(tok in low for tok in ("[gistro", "error", "uncaught", "refused", "failed", "blocked")):
            print(f"js: {message}")

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        url_str = url.toString()
        if not url_str or url_str == "about:blank":
            return True

        parsed = urllib.parse.urlparse(url_str)
        if parsed.scheme not in ("http", "https") or not is_main_frame:
            return True

        if nav_type in (NAV_BACK_FORWARD, NAV_RELOAD):
            return True

        # Canonicalize GET form submissions (such as search forms with ?q=...) on proxied
        # pages into /proxy?url=... so window.location and query params stay intact.
        if nav_type == NAV_FORM_SUBMITTED:
            if is_local_proxy_host(parsed) and parsed.path != "/proxy":
                resolved_form_url = unwrap_proxy_url(url_str, self.real_url or None)
                if resolved_form_url and not is_local_proxy_host(urllib.parse.urlparse(resolved_form_url)):
                    self.real_url = resolved_form_url
                    QTimer.singleShot(0, lambda t=resolved_form_url: self.browser_window.load_url(t, self.view))
                    return False
            return True

        is_initial = self.awaiting_initial_nav
        self.awaiting_initial_nav = False

        candidate_target = unwrap_proxy_url(url_str, self.real_url or None)
        if is_userscript_url(candidate_target):
            is_empty_popup = is_initial and self.view.url().toString() in ("", "about:blank")
            QTimer.singleShot(
                0,
                lambda t=candidate_target, v=self.view, close_blank=is_empty_popup: self.browser_window.handle_userscript_link(
                    t, source_view=v, close_if_blank=close_blank
                )
            )
            return False

        if not is_local_proxy_host(parsed) and is_onion_url(url_str):
            self.real_url = url_str
            QTimer.singleShot(0, lambda t=url_str: self.browser_window.load_url(t, self.view))
            return False

        if is_local_proxy_host(parsed):
            if parsed.path == "/proxy":
                raw_target = extract_proxy_target_param(parsed.query)
                if raw_target:
                    clean_target = unwrap_proxy_url(raw_target, self.real_url or None)
                    self.real_url = clean_target
                    if is_native_auth_navigation(clean_target) or clean_target != raw_target:
                        QTimer.singleShot(0, lambda t=clean_target: self.browser_window.load_url(t, self.view))
                        return False
                    return True

            # Resolve any relative link on a proxied page (such as DuckDuckGo's /l/?uddg=...)
            # directly into a canonical /proxy?url=... navigation
            resolved = unwrap_proxy_url(url_str, self.real_url or None)
            if resolved and not is_local_proxy_host(urllib.parse.urlparse(resolved)):
                self.real_url = resolved
                QTimer.singleShot(0, lambda t=resolved: self.browser_window.load_url(t, self.view))
                return False
            return True

        # Unwrap protocol-relative DuckDuckGo/Google redirect links
        unwrapped_external = unwrap_redirect_wrapper(url_str)
        if unwrapped_external != url_str:
            self.real_url = unwrapped_external
            QTimer.singleShot(0, lambda t=unwrapped_external: self.browser_window.load_url(t, self.view))
            return False

        # If returning from a native Google/YouTube sign-in or Google Search page onto a
        # regular external website, restore default User-Agent, sync cookies, and resume proxying
        if self.in_native_auth_flow and not is_native_auth_navigation(url_str):
            self.in_native_auth_flow = False
            profile = QWebEngineProfile.defaultProfile()
            default_ua = getattr(profile, "default_clean_ua", None)
            if default_ua and profile.httpUserAgent() != default_ua:
                profile.setHttpUserAgent(default_ua)
            self.real_url = url_str
            self.browser_window.sync_cookies_to_proxy_jar()
            if self.is_popup_tab:
                return True
            QTimer.singleShot(0, lambda t=url_str: self.browser_window.load_url(t, self.view))
            return False

        # Allow external https:// navigations (e.g., Google Sign-In, Google Search, OAuth popups)
        # to load natively with their real origin and window.opener intact
        profile = QWebEngineProfile.defaultProfile()
        if is_native_auth_host(parsed.hostname):
            profile.setHttpUserAgent(FIREFOX_AUTH_UA)
            self.in_native_auth_flow = True
        else:
            default_ua = getattr(profile, "default_clean_ua", None)
            if default_ua and profile.httpUserAgent() != default_ua:
                profile.setHttpUserAgent(default_ua)
            if is_native_auth_navigation(url_str):
                self.in_native_auth_flow = True
        self.real_url = url_str
        return True


class GistroWebView(QWebEngineView):
    """
    Custom QWebEngineView that opens target="_blank", window.open(), middle-clicks,
    and context-menu "Open link in new tab" requests in a new Gistro tab.
    """
    def __init__(self, browser_window, opener_real_url=None, is_popup_tab=False):
        super().__init__()
        self.browser_window = browser_window
        self.custom_page = GistroWebPage(
            self,
            browser_window,
            opener_real_url=opener_real_url,
            is_popup_tab=is_popup_tab
        )
        self.setPage(self.custom_page)

    def createWindow(self, win_type):
        opener_url = getattr(self.custom_page, "real_url", None)
        return self.browser_window.create_blank_tab(
            opener_real_url=opener_url,
            is_popup_tab=True
        )


class UserScriptFetcher(QObject):
    """Fetches a remote .user.js script asynchronously without blocking the UI."""
    scriptReady = pyqtSignal(str, str)
    fetchFailed = pyqtSignal(str, str)

    def fetch(self, url_str):
        Thread(target=self._worker, args=(url_str,), daemon=True).start()

    def _worker(self, url_str):
        normalized = normalize_remote_url(url_str)
        code_text = None
        last_err = "Unable to download UserScript."

        try:
            req = urllib.request.Request(
                normalized,
                headers={
                    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Gistro/1.0",
                    "Accept": "text/javascript, application/javascript, text/plain, */*"
                }
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                raw = resp.read()
                if raw:
                    code_text = raw.decode("utf-8", errors="replace")
        except Exception as e:
            last_err = str(e)

        if not code_text:
            try:
                proc = subprocess.run(
                    ["wget2", "-q", "-O", "-", "--no-check-certificate", normalized],
                    capture_output=True,
                    timeout=15
                )
                if proc.returncode == 0 and proc.stdout:
                    code_text = proc.stdout.decode("utf-8", errors="replace")
            except Exception as e:
                last_err = str(e)

        if not code_text or not code_text.strip():
            self.fetchFailed.emit(url_str, last_err)
            return

        stripped = code_text.lstrip()
        if stripped.startswith(("<!DOCTYPE html", "<html")) and "// ==UserScript==" not in code_text:
            self.fetchFailed.emit(url_str, "Server returned an HTML page instead of a .user.js script.")
            return

        self.scriptReady.emit(url_str, code_text)


class UserScriptInstallDialog(QDialog):
    """
    Security-focused Trust Prompt for installing or updating external .user.js scripts.
    """
    def __init__(self, browser_window, source_url, code, existing_script=None):
        super().__init__(browser_window)
        self.browser_window = browser_window
        self.source_url = source_url
        self.code = code
        self.existing_script = existing_script
        self.meta = parse_userscript_metadata(code)
        self.sec = analyze_userscript_security(code, self.meta)

        is_update = existing_script is not None
        self.setWindowTitle("Update Trusted UserScript" if is_update else "Install Trusted UserScript")
        self.resize(780, 600)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        is_update = self.existing_script is not None
        parsed_src = urllib.parse.urlparse(self.source_url)
        domain = parsed_src.netloc or "unknown source"

        # Header card
        header = QFrame()
        header.setObjectName("DialogHeader")
        h_layout = QVBoxLayout(header)
        h_layout.setContentsMargins(4, 4, 4, 4)
        h_layout.setSpacing(6)

        top_row = QHBoxLayout()
        badge = QLabel("UPDATE EXISTING USERSCRIPT" if is_update else "NEW USERSCRIPT INSTALL")
        badge.setObjectName("InstallBadgeUpdate" if is_update else "InstallBadgeNew")
        top_row.addWidget(badge)

        domain_lbl = QLabel(f"<span style='color:#94a3b8; font-size:12px;'>Source: <b style='color:#e2e8f0;'>{domain}</b></span>")
        top_row.addSpacing(8)
        top_row.addWidget(domain_lbl)
        top_row.addStretch()
        h_layout.addLayout(top_row)

        script_title = self.meta["name"]
        ver_str = self.meta.get("version", "")
        if is_update:
            old_meta = parse_userscript_metadata(self.existing_script.get("code", ""))
            old_ver = old_meta.get("version") or "unversioned"
            new_ver = ver_str or "unversioned"
            ver_display = f"Version: <b style='color:#94a3b8;'>{old_ver}</b> &rarr; <b style='color:#4ade80;'>{new_ver}</b>"
        else:
            ver_display = f"Version: <b style='color:#e2e8f0;'>{ver_str or 'unspecified'}</b>"

        author_str = self.meta.get("author") or "Unknown author"
        title_lbl = QLabel(f"<span style='font-size:16px; font-weight:700; color:#f8fafc;'>{script_title}</span>")
        sub_lbl = QLabel(
            f"<span style='color:#94a3b8; font-size:12px;'>{ver_display} &nbsp;&bull;&nbsp; Author: <b style='color:#cbd5e1;'>{author_str}</b></span>"
        )
        h_layout.addWidget(title_lbl)
        h_layout.addWidget(sub_lbl)

        if self.meta.get("description"):
            desc_lbl = QLabel(f"<span style='color:#cbd5e1; font-size:12px;'>{self.meta['description']}</span>")
            desc_lbl.setWordWrap(True)
            h_layout.addWidget(desc_lbl)

        layout.addWidget(header)

        # Trust & Permissions card
        trust_card = QFrame()
        trust_card.setObjectName("TrustCard")
        t_layout = QVBoxLayout(trust_card)
        t_layout.setContentsMargins(4, 4, 4, 4)
        t_layout.setSpacing(6)

        trust_heading = QLabel("<b style='color:#f8fafc; font-size:12px;'>Trust &amp; Permission Review — Only install scripts from authors you trust</b>")
        t_layout.addWidget(trust_heading)

        matches_preview = ", ".join(self.sec["matches"][:6])
        if len(self.sec["matches"]) > 6:
            matches_preview += f" (+{len(self.sec['matches']) - 6} more)"
        match_lbl = QLabel(f"<span style='color:#94a3b8; font-size:12px;'><b style='color:#38bdf8;'>Runs on:</b> {matches_preview}</span>")
        match_lbl.setWordWrap(True)
        t_layout.addWidget(match_lbl)

        grants_text = ", ".join(self.sec["grants"]) if self.sec["grants"] else "None declared (standard DOM access)"
        grants_lbl = QLabel(f"<span style='color:#94a3b8; font-size:12px;'><b style='color:#c084fc;'>Grants:</b> {grants_text}</span>")
        grants_lbl.setWordWrap(True)
        t_layout.addWidget(grants_lbl)

        if self.sec["runs_everywhere"] or self.sec["capabilities"]:
            notes = []
            if self.sec["runs_everywhere"]:
                notes.append("Matches ALL websites (*://*/*)")
            notes.extend(self.sec["capabilities"])
            warn_lbl = QLabel("⚠  " + "  •  ".join(notes))
            warn_lbl.setObjectName("WarnPill")
            warn_lbl.setWordWrap(True)
            t_layout.addWidget(warn_lbl)

        url_lbl = QLabel(f"<span style='color:#64748b; font-size:11px;'>URL: {self.source_url}</span>")
        url_lbl.setWordWrap(True)
        t_layout.addWidget(url_lbl)

        layout.addWidget(trust_card)

        # Read-only code inspection preview
        code_lbl = QLabel("<span style='color:#94a3b8; font-size:12px; font-weight:600;'>Source Code Inspection:</span>")
        layout.addWidget(code_lbl)

        self.code_preview = QPlainTextEdit()
        self.code_preview.setObjectName("CodeEditor")
        self.code_preview.setReadOnly(True)
        mono = QFont("JetBrains Mono", 10)
        mono.setStyleHint(QFont.StyleHint.Monospace if IS_PYQT6 else QFont.Monospace)
        self.code_preview.setFont(mono)
        self.code_preview.setPlainText(self.code)
        self.highlighter = JavaScriptHighlighter(self.code_preview.document())
        layout.addWidget(self.code_preview)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("SecondaryBtn")
        btn_cancel.setCursor(POINTING_HAND)
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        btn_row.addStretch()

        btn_save_file = QPushButton("Save .user.js File")
        btn_save_file.setObjectName("SecondaryBtn")
        btn_save_file.setCursor(POINTING_HAND)
        btn_save_file.clicked.connect(self.save_raw_file)
        btn_row.addWidget(btn_save_file)

        trust_label = "Trust && Update Script" if is_update else "Trust && Install Script"
        btn_trust = QPushButton(trust_label)
        btn_trust.setObjectName("PrimaryBtn")
        btn_trust.setCursor(POINTING_HAND)
        btn_trust.clicked.connect(self.accept)
        btn_row.addWidget(btn_trust)

        layout.addLayout(btn_row)

    def save_raw_file(self):
        os.makedirs(DOWNLOADS_DIR, exist_ok=True)
        raw_name = os.path.basename(urllib.parse.unquote(urllib.parse.urlparse(self.source_url).path)) or "script.user.js"
        if not raw_name.endswith(".user.js"):
            raw_name += ".user.js"
        save_path, _ = QFileDialog.getSaveFileName(self, "Save UserScript File", os.path.join(DOWNLOADS_DIR, raw_name))
        if save_path:
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(self.code)
            self.browser_window.status_bar.showMessage(f"Saved raw UserScript to {save_path}", 4000)


class UserScriptManagerDialog(QDialog):
    """
    Tampermonkey-style built-in UserScript editor and manager.
    """
    def __init__(self, browser_window):
        super().__init__(browser_window)
        self.browser_window = browser_window
        self.setWindowTitle("Gistro UserScripts — Tampermonkey Engine")
        self.resize(940, 600)
        self.current_script_index = -1

        self.init_ui()
        self.populate_list()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        header = QFrame()
        header.setObjectName("DialogHeader")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(2, 2, 2, 2)
        header_layout.setSpacing(4)

        title_lbl = QLabel("<span style='font-size:15px; font-weight:700; color:#f8fafc;'>UserScripts &amp; JavaScript Injector</span>")
        info_lbl = QLabel(
            "<span style='color:#94a3b8; font-size:12px;'>"
            "Supports <b style='color:#facc15;'>// ==UserScript==</b> headers "
            "(<code style='color:#38bdf8;'>@name</code>, <code style='color:#38bdf8;'>@match</code>, "
            "<code style='color:#38bdf8;'>@run-at</code>) and "
            "<code style='color:#38bdf8;'>GM_addStyle</code>, <code style='color:#38bdf8;'>GM_getValue</code>, "
            "<code style='color:#38bdf8;'>GM_setValue</code>, <code style='color:#38bdf8;'>GM_xmlhttpRequest</code>."
            "</span>"
        )
        info_lbl.setWordWrap(True)
        header_layout.addWidget(title_lbl)
        header_layout.addWidget(info_lbl)
        layout.addWidget(header)

        splitter = QSplitter(HORIZONTAL)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)

        self.script_list = QListWidget()
        self.script_list.setObjectName("ScriptList")
        self.script_list.currentRowChanged.connect(self.on_select_script)
        self.script_list.itemChanged.connect(self.on_toggle_script)
        left_layout.addWidget(self.script_list)

        left_btns = QHBoxLayout()
        left_btns.setSpacing(8)

        btn_new = QPushButton(" New Script")
        btn_new.setObjectName("PrimaryBtn")
        btn_new.setIcon(create_vector_icon("plus", "#ffffff", 15))
        btn_new.setCursor(POINTING_HAND)
        btn_new.clicked.connect(self.create_new_script)
        left_btns.addWidget(btn_new)

        btn_from_url = QPushButton("From URL")
        btn_from_url.setObjectName("SecondaryBtn")
        btn_from_url.setCursor(POINTING_HAND)
        btn_from_url.setToolTip("Install or update a UserScript from a .user.js link (e.g. GreasyFork)")
        btn_from_url.clicked.connect(self.prompt_install_from_url)
        left_btns.addWidget(btn_from_url)

        btn_del = QPushButton("Delete")
        btn_del.setObjectName("DangerBtn")
        btn_del.setCursor(POINTING_HAND)
        btn_del.clicked.connect(self.delete_selected_script)
        left_btns.addWidget(btn_del)
        left_layout.addLayout(left_btns)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)

        self.editor = QPlainTextEdit()
        self.editor.setObjectName("CodeEditor")
        mono = QFont("JetBrains Mono", 10)
        mono.setStyleHint(QFont.StyleHint.Monospace if IS_PYQT6 else QFont.Monospace)
        self.editor.setFont(mono)
        self.editor.setTabStopDistance(28)
        self.editor.setPlaceholderText("Select or create a UserScript to edit...")
        self.highlighter = JavaScriptHighlighter(self.editor.document())
        right_layout.addWidget(self.editor)

        right_btns = QHBoxLayout()
        right_btns.setSpacing(8)

        btn_run_now = QPushButton(" Run Now on Active Tab")
        btn_run_now.setObjectName("SecondaryBtn")
        btn_run_now.setIcon(create_vector_icon("forward", "#fb923c", 15))
        btn_run_now.setCursor(POINTING_HAND)
        btn_run_now.setToolTip("Immediately inject this script into the active tab without reloading")
        btn_run_now.clicked.connect(self.run_now_on_active_tab)
        right_btns.addWidget(btn_run_now)

        right_btns.addStretch()

        btn_check_upd = QPushButton("Check Update")
        btn_check_upd.setObjectName("SecondaryBtn")
        btn_check_upd.setCursor(POINTING_HAND)
        btn_check_upd.setToolTip("Fetch latest version from the selected script's source or @updateURL")
        btn_check_upd.clicked.connect(self.check_selected_script_update)
        right_btns.addWidget(btn_check_upd)

        btn_save = QPushButton("Save & Apply")
        btn_save.setObjectName("PrimaryBtn")
        btn_save.setCursor(POINTING_HAND)
        btn_save.clicked.connect(self.save_current_script)
        right_btns.addWidget(btn_save)

        right_layout.addLayout(right_btns)

        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([270, 670])
        layout.addWidget(splitter)

    def populate_list(self, select_row=0):
        self.script_list.blockSignals(True)
        self.script_list.clear()
        for script in self.browser_window.userscripts:
            item = QListWidgetItem(script["name"])
            item.setFlags(item.flags() | ITEM_USER_CHECKABLE)
            item.setCheckState(CHECKED if script.get("enabled", True) else UNCHECKED)
            self.script_list.addItem(item)
        self.script_list.blockSignals(False)

        if self.browser_window.userscripts:
            row = max(0, min(select_row, len(self.browser_window.userscripts) - 1))
            self.script_list.setCurrentRow(row)
        else:
            self.current_script_index = -1
            self.editor.clear()

    def on_select_script(self, row):
        self.current_script_index = row
        if 0 <= row < len(self.browser_window.userscripts):
            self.editor.setPlainText(self.browser_window.userscripts[row]["code"])
        else:
            self.editor.clear()

    def on_toggle_script(self, item):
        row = self.script_list.row(item)
        if 0 <= row < len(self.browser_window.userscripts):
            self.browser_window.userscripts[row]["enabled"] = (item.checkState() == CHECKED)
            self.browser_window.save_and_apply_userscripts()

    def create_new_script(self):
        new_script = {
            "id": str(uuid.uuid4())[:8],
            "name": "New UserScript",
            "enabled": True,
            "code": DEFAULT_SCRIPT_TEMPLATE
        }
        self.browser_window.userscripts.append(new_script)
        self.browser_window.save_and_apply_userscripts()
        self.populate_list(select_row=len(self.browser_window.userscripts) - 1)

    def delete_selected_script(self):
        row = self.script_list.currentRow()
        if 0 <= row < len(self.browser_window.userscripts):
            name = self.browser_window.userscripts[row]["name"]
            del self.browser_window.userscripts[row]
            self.browser_window.save_and_apply_userscripts()
            self.populate_list(select_row=max(0, row - 1))
            self.browser_window.status_bar.showMessage(f"Deleted UserScript: {name}", 3000)

    def save_current_script(self):
        row = self.current_script_index
        if row < 0 or row >= len(self.browser_window.userscripts):
            self.create_new_script()
            row = len(self.browser_window.userscripts) - 1

        code = self.editor.toPlainText()
        meta = parse_userscript_metadata(code)
        self.browser_window.userscripts[row]["code"] = code
        self.browser_window.userscripts[row]["name"] = meta["name"]

        self.browser_window.save_and_apply_userscripts()
        self.populate_list(select_row=row)
        self.browser_window.status_bar.showMessage(f"Saved & applied UserScript: {meta['name']}", 3000)

    def run_now_on_active_tab(self):
        active_browser = self.browser_window.tabs.currentWidget()
        if not active_browser:
            return
        code = self.editor.toPlainText()
        if not code.strip():
            return

        temp_script = {"id": "live-inject", "code": code}
        wrapped_js = build_injected_js(temp_script, force_run=True)
        active_browser.page().runJavaScript(wrapped_js)
        self.browser_window.status_bar.showMessage("Injected script into active tab.", 3000)

    def prompt_install_from_url(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Install / Update UserScript from URL")
        dlg.resize(560, 150)
        v = QVBoxLayout(dlg)
        v.setContentsMargins(14, 14, 14, 14)
        v.setSpacing(10)

        lbl = QLabel("Paste a <b>.user.js</b> URL (GreasyFork, GitHub Raw, etc.) to inspect &amp; trust:")
        lbl.setWordWrap(True)
        v.addWidget(lbl)

        url_edit = QLineEdit()
        url_edit.setObjectName("UrlBar")
        url_edit.setStyleSheet("background-color:#11141c; border:1px solid #2c3345; border-radius:8px; padding:7px 10px;")
        url_edit.setPlaceholderText("https://update.greasyfork.org/scripts/.../script.user.js")
        v.addWidget(url_edit)

        row = QHBoxLayout()
        row.addStretch()
        cancel_b = QPushButton("Cancel")
        cancel_b.setObjectName("SecondaryBtn")
        cancel_b.clicked.connect(dlg.reject)
        row.addWidget(cancel_b)

        fetch_b = QPushButton("Fetch & Review")
        fetch_b.setObjectName("PrimaryBtn")
        fetch_b.clicked.connect(dlg.accept)
        row.addWidget(fetch_b)
        v.addLayout(row)

        url_edit.returnPressed.connect(dlg.accept)
        accepted = (dlg.exec() if IS_PYQT6 else dlg.exec_())
        target = url_edit.text().strip()
        if accepted and target:
            self.browser_window.prompt_userscript_install_from_url(target)

    def check_selected_script_update(self):
        row = self.current_script_index
        if row < 0 or row >= len(self.browser_window.userscripts):
            return
        script = self.browser_window.userscripts[row]
        meta = parse_userscript_metadata(script.get("code", ""))
        update_url = script.get("source_url") or meta.get("update_url")
        if not update_url:
            self.browser_window.status_bar.showMessage(
                "This script has no source URL or @updateURL metadata.", 4000
            )
            return
        self.browser_window.prompt_userscript_install_from_url(update_url)


class SiteDataClearDialog(QDialog):
    """
    Per-site cookie and browser storage cleanup dialog.
    """
    def __init__(self, browser_window, initial_domain=""):
        super().__init__(browser_window)
        self.browser_window = browser_window
        self.initial_domain = initial_domain
        self.setWindowTitle("Clear Site Cookies & Browser Data")
        self.resize(500, 355)
        self.init_ui()
        self.refresh_counts()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QFrame()
        header.setObjectName("DialogHeader")
        h_layout = QVBoxLayout(header)
        h_layout.setContentsMargins(4, 4, 4, 4)
        h_layout.setSpacing(4)

        title = QLabel("<span style='font-size:15px; font-weight:700; color:#f8fafc;'>Clear Site Cookies &amp; Data</span>")
        subtitle = QLabel(
            "<span style='color:#94a3b8; font-size:12px;'>"
            "Remove cookies, local web storage, and cached data for a specific website without affecting other sites."
            "</span>"
        )
        subtitle.setWordWrap(True)
        h_layout.addWidget(title)
        h_layout.addWidget(subtitle)
        layout.addWidget(header)

        domain_card = QFrame()
        domain_card.setObjectName("TrustCard")
        d_layout = QVBoxLayout(domain_card)
        d_layout.setContentsMargins(4, 4, 4, 4)
        d_layout.setSpacing(8)

        d_row = QHBoxLayout()
        d_row.addWidget(QLabel("<b style='color:#e2e8f0;'>Site Domain:</b>"))
        self.domain_edit = QLineEdit(self.initial_domain)
        self.domain_edit.setPlaceholderText("e.g. youtube.com")
        self.domain_edit.setStyleSheet(
            "background-color:#11141c; border:1px solid #2c3345; border-radius:7px; padding:6px 10px; color:#f8fafc;"
        )
        self.domain_edit.textChanged.connect(self.refresh_counts)
        d_row.addWidget(self.domain_edit)
        d_layout.addLayout(d_row)

        self.chk_cookies = QCheckBox("Site cookies (0 matching cookies)")
        self.chk_cookies.setChecked(True)
        d_layout.addWidget(self.chk_cookies)

        self.chk_storage = QCheckBox("Web storage (localStorage, sessionStorage, IndexedDB, Cache API, Service Workers)")
        self.chk_storage.setChecked(True)
        d_layout.addWidget(self.chk_storage)

        self.chk_cache = QCheckBox("Visited link history & HTTP cache")
        self.chk_cache.setChecked(True)
        d_layout.addWidget(self.chk_cache)

        self.chk_proxy_cookies = QCheckBox("Shared local proxy cookies (127.0.0.1)")
        self.chk_proxy_cookies.setChecked(False)
        self.chk_proxy_cookies.setToolTip(
            "Optional: clears cookies stored under 127.0.0.1 from proxied pages"
        )
        d_layout.addWidget(self.chk_proxy_cookies)

        self.chk_reload = QCheckBox("Reload active tab after clearing")
        self.chk_reload.setChecked(True)
        d_layout.addWidget(self.chk_reload)

        layout.addWidget(domain_card)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("SecondaryBtn")
        btn_cancel.setCursor(POINTING_HAND)
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        btn_row.addStretch()

        self.btn_clear = QPushButton("Clear Site Data")
        self.btn_clear.setObjectName("DangerBtn")
        self.btn_clear.setCursor(POINTING_HAND)
        self.btn_clear.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_clear)

        layout.addLayout(btn_row)

    def refresh_counts(self):
        target = extract_site_domain(self.domain_edit.text())
        site_count = self.browser_window.count_cookies_for_domain(target) if target else 0
        proxy_count = self.browser_window.count_cookies_for_domain("127.0.0.1")
        label_domain = target or "site"
        self.chk_cookies.setText(f"Site cookies ({site_count} matching for {label_domain})")
        self.chk_proxy_cookies.setText(f"Shared local proxy cookies (127.0.0.1 — {proxy_count} stored)")
        self.btn_clear.setEnabled(bool(target))

    def get_options(self):
        return {
            "domain": extract_site_domain(self.domain_edit.text()),
            "clear_cookies": self.chk_cookies.isChecked(),
            "clear_storage": self.chk_storage.isChecked(),
            "clear_cache": self.chk_cache.isChecked(),
            "clear_proxy_cookies": self.chk_proxy_cookies.isChecked(),
            "reload_active": self.chk_reload.isChecked(),
        }


class ClearAllDataDialog(QDialog):
    """
    Confirmation dialog for wiping all browser data across all websites,
    including signed-in accounts, cookies, web storage, caches, and proxy state.
    """
    def __init__(self, browser_window):
        super().__init__(browser_window)
        self.browser_window = browser_window
        self.setWindowTitle("Clear All Browser Data & Sign Out")
        self.resize(510, 350)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QFrame()
        header.setObjectName("DialogHeader")
        h_layout = QVBoxLayout(header)
        h_layout.setContentsMargins(4, 4, 4, 4)
        h_layout.setSpacing(4)

        title = QLabel("<span style='font-size:15px; font-weight:700; color:#f8fafc;'>Clear All Browser Data &amp; Accounts</span>")
        subtitle = QLabel(
            "<span style='color:#94a3b8; font-size:12px;'>"
            "Sign out of all websites (including Google, YouTube, and proxied sites) and erase all browsing traces."
            "</span>"
        )
        subtitle.setWordWrap(True)
        h_layout.addWidget(title)
        h_layout.addWidget(subtitle)
        layout.addWidget(header)

        card = QFrame()
        card.setObjectName("TrustCard")
        c_layout = QVBoxLayout(card)
        c_layout.setContentsMargins(4, 4, 4, 4)
        c_layout.setSpacing(8)

        total_cookies = len(self.browser_window.tracked_cookies)
        self.chk_cookies = QCheckBox(
            f"All cookies & signed-in accounts ({total_cookies} stored cookie{'s' if total_cookies != 1 else ''})"
        )
        self.chk_cookies.setChecked(True)
        c_layout.addWidget(self.chk_cookies)

        self.chk_storage = QCheckBox("All site storage (localStorage, sessionStorage, IndexedDB, Cache API, Service Workers)")
        self.chk_storage.setChecked(True)
        c_layout.addWidget(self.chk_storage)

        self.chk_cache = QCheckBox("All browsing history, visited links & HTTP disk/memory cache")
        self.chk_cache.setChecked(True)
        c_layout.addWidget(self.chk_cache)

        self.chk_proxy_jar = QCheckBox("Local proxy cookie jar & redirect route cache")
        self.chk_proxy_jar.setChecked(True)
        c_layout.addWidget(self.chk_proxy_jar)

        self.chk_reset_tabs = QCheckBox("Close all open tabs and open a clean home tab (ends active in-page sessions)")
        self.chk_reset_tabs.setChecked(True)
        c_layout.addWidget(self.chk_reset_tabs)

        warn_lbl = QLabel("⚠  Bookmarks and installed UserScripts will be kept.")
        warn_lbl.setObjectName("WarnPill")
        c_layout.addWidget(warn_lbl)

        layout.addWidget(card)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("SecondaryBtn")
        btn_cancel.setCursor(POINTING_HAND)
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_cancel)

        btn_row.addStretch()

        btn_confirm = QPushButton("Clear All & Sign Out")
        btn_confirm.setObjectName("DangerBtn")
        btn_confirm.setCursor(POINTING_HAND)
        btn_confirm.clicked.connect(self.accept)
        btn_row.addWidget(btn_confirm)

        layout.addLayout(btn_row)

    def get_options(self):
        return {
            "clear_cookies": self.chk_cookies.isChecked(),
            "clear_storage": self.chk_storage.isChecked(),
            "clear_cache": self.chk_cache.isChecked(),
            "clear_proxy_jar": self.chk_proxy_jar.isChecked(),
            "reset_tabs": self.chk_reset_tabs.isChecked(),
        }


class GistroBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gistro")
        self.resize(1280, 820)

        self.logo_fetcher = LogoFetcher(LOGO_GITHUB_URL, LOGO_CACHE_FILE, parent=self)
        self.logo_pixmap = self.logo_fetcher.get_initial_pixmap()
        self.logo_fetcher.logoReady.connect(self.on_remote_logo_loaded)

        self.script_fetcher = UserScriptFetcher(parent=self)
        self.script_fetcher.scriptReady.connect(self.on_remote_userscript_fetched)
        self.script_fetcher.fetchFailed.connect(self.on_remote_userscript_failed)

        self.active_downloads = []
        self.tracked_cookies = {}
        self.script_manager_dialog = None
        self.userscripts = self.load_userscripts()

        self.bookmarks = {
            "YouTube": "https://www.youtube.com",
            "DuckDuckGo": "https://html.duckduckgo.com/html/",
            "Wikipedia": "https://en.wikipedia.org",
            "Python.org": "https://www.python.org"
        }

        profile = QWebEngineProfile.defaultProfile()
        raw_ua = profile.httpUserAgent()
        clean_ua = re.sub(r"\s*QtWebEngine/\S+", "", raw_ua).strip()
        if clean_ua and clean_ua != raw_ua:
            profile.setHttpUserAgent(clean_ua)
        profile.default_clean_ua = profile.httpUserAgent()
        profile.settings().setAttribute(JS_OPEN_WINDOWS, True)
        if GistroRequestInterceptor is not None:
            self.request_interceptor = GistroRequestInterceptor()
            if hasattr(profile, "setUrlRequestInterceptor"):
                profile.setUrlRequestInterceptor(self.request_interceptor)
        self.cookie_sync_timer = QTimer(self)
        self.cookie_sync_timer.setSingleShot(True)
        self.cookie_sync_timer.timeout.connect(self.sync_cookies_to_proxy_jar)

        cookie_store = profile.cookieStore()
        cookie_store.cookieAdded.connect(self.on_cookie_added)
        cookie_store.cookieRemoved.connect(self.on_cookie_removed)
        cookie_store.loadAllCookies()

        self.apply_userscripts_to_profile()

        self.init_ui()
        self.apply_logo_pixmap(self.logo_pixmap)
        self.logo_fetcher.start_fetch()

        self.tor_status_timer = QTimer(self)
        self.tor_status_timer.timeout.connect(self.refresh_tor_status_indicator)
        self.tor_status_timer.start(5000)
        self.refresh_tor_status_indicator()

        self.setup_shortcuts()
        self.add_new_tab("https://html.duckduckgo.com/html/", "New Tab")

    def on_remote_logo_loaded(self, pixmap):
        self.logo_pixmap = pixmap
        self.apply_logo_pixmap(pixmap)

    def apply_logo_pixmap(self, pixmap):
        if pixmap.isNull():
            return
        app_icon = QIcon()
        for sz in (16, 24, 32, 48, 64, 128):
            app_icon.addPixmap(pixmap.scaled(sz, sz, Qt.AspectRatioMode.KeepAspectRatio if IS_PYQT6 else Qt.KeepAspectRatio, SMOOTH_TRANSFORM))
        self.setWindowIcon(app_icon)
        app_inst = QApplication.instance()
        if app_inst:
            app_inst.setWindowIcon(app_icon)
        if hasattr(self, "brand_logo_btn"):
            self.brand_logo_btn.setIcon(app_icon)
            self.brand_logo_btn.setIconSize(QSize(22, 22))

    def load_userscripts(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        if os.path.exists(SCRIPTS_FILE):
            try:
                with open(SCRIPTS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return data
            except Exception:
                pass
        return [dict(s) for s in STARTER_SCRIPTS]

    def save_and_apply_userscripts(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(SCRIPTS_FILE, "w", encoding="utf-8") as f:
            json.dump(self.userscripts, f, indent=2)
        self.apply_userscripts_to_profile()
        self.update_scripts_button_label()

    def apply_userscripts_to_profile(self):
        profile = QWebEngineProfile.defaultProfile()
        script_collection = profile.scripts()
        script_collection.clear()

        # Built-in runtime network shim for proxied tabs so cross-origin external APIs work
        net_shim = QWebEngineScript()
        net_shim.setName("gistro_builtin_network_shim")
        net_shim.setSourceCode(build_proxied_network_shim_js())
        net_shim.setInjectionPoint(INJECT_START)
        net_shim.setWorldId(MAIN_WORLD)
        net_shim.setRunsOnSubFrames(True)
        script_collection.insert(net_shim)

        # Built-in auth stealth script for Google Sign-In hosts
        auth_stealth = QWebEngineScript()
        auth_stealth.setName("gistro_builtin_auth_stealth")
        auth_stealth.setSourceCode(build_auth_stealth_js())
        auth_stealth.setInjectionPoint(INJECT_START)
        auth_stealth.setWorldId(MAIN_WORLD)
        auth_stealth.setRunsOnSubFrames(True)
        script_collection.insert(auth_stealth)

        for s in self.userscripts:
            if not s.get("enabled", True):
                continue

            meta = parse_userscript_metadata(s.get("code", ""))
            run_at = meta["run_at"]
            if run_at == "document-start":
                injection_point = INJECT_START
            elif run_at == "document-idle":
                injection_point = INJECT_IDLE
            else:
                injection_point = INJECT_READY

            web_script = QWebEngineScript()
            web_script.setName(f"gistro_{s.get('id', 'script')}")
            web_script.setSourceCode(build_injected_js(s, force_run=False))
            web_script.setInjectionPoint(injection_point)
            web_script.setWorldId(MAIN_WORLD)
            web_script.setRunsOnSubFrames(False)
            script_collection.insert(web_script)

    def update_scripts_button_label(self):
        if not hasattr(self, "btn_scripts"):
            return
        active_count = sum(1 for s in self.userscripts if s.get("enabled", True))
        self.btn_scripts.setText(f" Scripts ({active_count})" if active_count else " Scripts")

    def open_script_manager(self):
        if self.script_manager_dialog is None:
            self.script_manager_dialog = UserScriptManagerDialog(self)
        else:
            self.script_manager_dialog.populate_list(self.script_manager_dialog.current_script_index)
        self.script_manager_dialog.show()
        self.script_manager_dialog.raise_()
        self.script_manager_dialog.activateWindow()

    def setup_shortcuts(self):
        shortcuts = [
            ("Ctrl+T", lambda: self.add_new_tab("https://html.duckduckgo.com/html/", "New Tab")),
            ("Ctrl+W", lambda: self.close_tab(self.tabs.currentIndex())),
            ("Ctrl+L", self.focus_url_bar),
            ("Alt+D", self.focus_url_bar),
            ("Ctrl+R", self.reload_page),
            ("F5", self.reload_page),
            ("Alt+Left", self.navigate_back),
            ("Alt+Right", self.navigate_forward),
            ("Ctrl+Shift+Delete", self.open_site_data_dialog),
        ]
        self._shortcuts = []
        for seq, slot in shortcuts:
            sc = QShortcut(QKeySequence(seq), self)
            sc.activated.connect(slot)
            self._shortcuts.append(sc)

    def focus_url_bar(self):
        self.url_bar.setFocus()
        self.url_bar.selectAll()

    def init_ui(self):
        toolbar = QToolBar("Navigation")
        toolbar.setObjectName("GistroNavBar")
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        toolbar.setIconSize(QSize(18, 18))
        self.addToolBar(toolbar)

        self.brand_logo_btn = QPushButton()
        self.brand_logo_btn.setObjectName("BrandLogoBtn")
        self.brand_logo_btn.setCursor(POINTING_HAND)
        self.brand_logo_btn.setToolTip("Gistro — Home")
        self.brand_logo_btn.clicked.connect(lambda: self.load_url("https://html.duckduckgo.com/html/"))
        toolbar.addWidget(self.brand_logo_btn)

        self.btn_back = QAction(create_vector_icon("back"), "Back", self)
        self.btn_back.setToolTip("Back (Alt+Left)")
        self.btn_back.triggered.connect(self.navigate_back)
        toolbar.addAction(self.btn_back)

        self.btn_forward = QAction(create_vector_icon("forward"), "Forward", self)
        self.btn_forward.setToolTip("Forward (Alt+Right)")
        self.btn_forward.triggered.connect(self.navigate_forward)
        toolbar.addAction(self.btn_forward)

        self.btn_reload = QAction(create_vector_icon("reload"), "Reload", self)
        self.btn_reload.setToolTip("Reload (Ctrl+R)")
        self.btn_reload.triggered.connect(self.reload_page)
        toolbar.addAction(self.btn_reload)

        self.btn_home = QAction(create_vector_icon("home"), "Home", self)
        self.btn_home.setToolTip("DuckDuckGo Home")
        self.btn_home.triggered.connect(lambda: self.load_url("https://html.duckduckgo.com/html/"))
        toolbar.addAction(self.btn_home)

        # Unified Pill Omnibox Container
        omnibox = QFrame()
        omnibox.setObjectName("OmniboxContainer")
        omnibox.setSizePolicy(EXPANDING, FIXED)
        omni_layout = QHBoxLayout(omnibox)
        omni_layout.setContentsMargins(6, 0, 5, 0)
        omni_layout.setSpacing(6)

        proxy_badge = QLabel("Gistro Proxy")
        proxy_badge.setObjectName("ProxyBadge")
        proxy_badge.setToolTip(f"Streaming via local wget2 proxy on 127.0.0.1:{PROXY_PORT}")
        self.proxy_badge = proxy_badge
        omni_layout.addWidget(proxy_badge)

        self.url_bar = QLineEdit()
        self.url_bar.setObjectName("UrlBar")
        self.url_bar.setClearButtonEnabled(True)
        self.url_bar.setPlaceholderText("Search with DuckDuckGo or enter address (e.g. youtube.com)...")
        self.url_bar.returnPressed.connect(self.handle_input_url)
        omni_layout.addWidget(self.url_bar)

        btn_go = QPushButton("Go")
        btn_go.setObjectName("GoButton")
        btn_go.setCursor(POINTING_HAND)
        btn_go.clicked.connect(self.handle_input_url)
        omni_layout.addWidget(btn_go)

        toolbar.addWidget(omnibox)

        btn_add_bm = QPushButton(" Bookmark")
        btn_add_bm.setObjectName("NavActionBtn")
        btn_add_bm.setIcon(create_vector_icon("star", "#fbbf24", 16))
        btn_add_bm.setCursor(POINTING_HAND)
        btn_add_bm.setToolTip("Bookmark Current Page")
        btn_add_bm.clicked.connect(self.add_current_bookmark)
        toolbar.addWidget(btn_add_bm)

        btn_site_data = QPushButton(" Site Data")
        btn_site_data.setObjectName("NavActionBtn")
        btn_site_data.setIcon(create_vector_icon("broom", "#f87171", 16))
        btn_site_data.setCursor(POINTING_HAND)
        btn_site_data.setToolTip("Clear Cookies & Browser Data for Current Site (Ctrl+Shift+Delete)")
        btn_site_data.clicked.connect(self.open_site_data_dialog)
        toolbar.addWidget(btn_site_data)

        btn_clear_all = QPushButton(" Clear All")
        btn_clear_all.setObjectName("NavDangerBtn")
        btn_clear_all.setIcon(create_vector_icon("trash", "#fca5a5", 16))
        btn_clear_all.setCursor(POINTING_HAND)
        btn_clear_all.setToolTip("Clear All Browser Data & Sign Out of All Accounts")
        btn_clear_all.clicked.connect(self.open_clear_all_data_dialog)
        toolbar.addWidget(btn_clear_all)

        self.btn_scripts = QPushButton(" Scripts")
        self.btn_scripts.setObjectName("NavActionBtn")
        self.btn_scripts.setIcon(create_vector_icon("code", "#38bdf8", 16))
        self.btn_scripts.setCursor(POINTING_HAND)
        self.btn_scripts.setToolTip("Open Built-in UserScript Manager / JS Injector")
        self.btn_scripts.clicked.connect(self.open_script_manager)
        toolbar.addWidget(self.btn_scripts)
        self.update_scripts_button_label()

        btn_downloads = QPushButton(" Downloads")
        btn_downloads.setObjectName("NavActionBtn")
        btn_downloads.setIcon(create_vector_icon("download", "#4ade80", 16))
        btn_downloads.setCursor(POINTING_HAND)
        btn_downloads.setToolTip("Open Downloads Folder")
        btn_downloads.clicked.connect(self.open_downloads_folder)
        toolbar.addWidget(btn_downloads)

        # Compact bookmarks bar
        self.bm_bar_layout = QHBoxLayout()
        self.bm_bar_layout.setContentsMargins(12, 3, 12, 3)
        self.bm_bar_layout.setSpacing(4)
        self.bm_bar_layout.setAlignment(ALIGN_LEFT)

        bm_container = QWidget()
        bm_container.setObjectName("BookmarksBar")
        bm_container.setLayout(self.bm_bar_layout)
        bm_container.setFixedHeight(32)

        self.render_bookmark_bar()

        # Subtle loading progress bar
        self.load_progress = QProgressBar()
        self.load_progress.setObjectName("LoadProgressBar")
        self.load_progress.setTextVisible(False)
        self.load_progress.setRange(0, 100)
        self.load_progress.setValue(0)

        # Tabs setup
        self.tabs = QTabWidget()
        self.tabs.setObjectName("BrowserTabs")
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.current_tab_changed)

        btn_new_tab = QPushButton()
        btn_new_tab.setObjectName("NewTabButton")
        btn_new_tab.setIcon(create_vector_icon("plus", "#cbd5e1", 15))
        btn_new_tab.setCursor(POINTING_HAND)
        btn_new_tab.setToolTip("Open New Tab (Ctrl+T)")
        btn_new_tab.clicked.connect(lambda: self.add_new_tab("https://html.duckduckgo.com/html/", "New Tab"))
        self.tabs.setCornerWidget(btn_new_tab, TOP_RIGHT)

        central_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(bm_container)
        main_layout.addWidget(self.load_progress)
        main_layout.addWidget(self.tabs)
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.tor_status_btn = QPushButton("○ Tor offline")
        self.tor_status_btn.setObjectName("StatusTorBtnOffline")
        self.tor_status_btn.setCursor(POINTING_HAND)
        self.tor_status_btn.setToolTip("Configure Tor SOCKS5h settings for .onion links")
        self.tor_status_btn.clicked.connect(self.open_tor_settings_dialog)
        self.status_bar.addPermanentWidget(self.tor_status_btn)

        proxy_status_pill = QLabel(f"● proxy :{PROXY_PORT}")
        proxy_status_pill.setObjectName("StatusProxyPill")
        self.status_bar.addPermanentWidget(proxy_status_pill)
        self.status_bar.showMessage("Ready.")

    def refresh_tor_status_indicator(self):
        if not hasattr(self, "tor_status_btn"):
            return
        online, host, port = TOR_CONFIG.detect_active_endpoint()
        if online:
            mode_suffix = " (All)" if TOR_CONFIG.route_all_via_tor else ""
            self.tor_status_btn.setText(f"● Tor :{port}{mode_suffix}")
            self.tor_status_btn.setObjectName("StatusTorBtnOnline")
            self.tor_status_btn.setToolTip(
                f"Tor SOCKS5h active at {host}:{port} — .onion links route automatically"
            )
        else:
            self.tor_status_btn.setText("○ Tor offline")
            self.tor_status_btn.setObjectName("StatusTorBtnOffline")
            self.tor_status_btn.setToolTip(
                f"Tor SOCKS5h not detected on {host}:{port}. Click to configure or start Tor."
            )
        self.tor_status_btn.style().unpolish(self.tor_status_btn)
        self.tor_status_btn.style().polish(self.tor_status_btn)

    def update_omnibox_mode_badge(self, url_str):
        if not hasattr(self, "proxy_badge"):
            return
        if is_onion_url(url_str) or TOR_CONFIG.route_all_via_tor:
            self.proxy_badge.setText("Onion · Tor")
            self.proxy_badge.setObjectName("ProxyBadgeOnion")
            self.proxy_badge.setToolTip(
                f"Routing via Tor SOCKS5h ({TOR_CONFIG.host}:{TOR_CONFIG.port})"
            )
        else:
            self.proxy_badge.setText("Gistro Proxy")
            self.proxy_badge.setObjectName("ProxyBadge")
            self.proxy_badge.setToolTip(
                f"Streaming via local wget2 proxy on 127.0.0.1:{PROXY_PORT}"
            )
        self.proxy_badge.style().unpolish(self.proxy_badge)
        self.proxy_badge.style().polish(self.proxy_badge)

    def open_tor_settings_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Tor & .onion Routing Settings")
        dlg.resize(460, 260)
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        online, cur_host, cur_port = TOR_CONFIG.detect_active_endpoint()
        status_color = "#4ade80" if online else "#f87171"
        status_text = (
            f"Connected to Tor SOCKS5h at {cur_host}:{cur_port}"
            if online
            else f"Tor not detected at {cur_host}:{cur_port} (install with: sudo apt install tor curl)"
        )
        header = QLabel(
            f"<b style='font-size:14px; color:#f8fafc;'>Tor Hidden Service (.onion) Proxy</b><br>"
            f"<span style='color:{status_color}; font-size:12px;'>● {status_text}</span>"
        )
        header.setWordWrap(True)
        layout.addWidget(header)

        form_row = QHBoxLayout()
        host_edit = QLineEdit(TOR_CONFIG.host)
        host_edit.setStyleSheet("background:#11141c; border:1px solid #2c3345; border-radius:7px; padding:6px 10px;")
        port_edit = QLineEdit(str(TOR_CONFIG.port))
        port_edit.setFixedWidth(90)
        port_edit.setStyleSheet("background:#11141c; border:1px solid #2c3345; border-radius:7px; padding:6px 10px;")
        form_row.addWidget(QLabel("SOCKS5 Host:"))
        form_row.addWidget(host_edit)
        form_row.addWidget(QLabel("Port:"))
        form_row.addWidget(port_edit)
        layout.addLayout(form_row)

        route_all_btn = QPushButton(
            "Route Clearnet via Tor: ON" if TOR_CONFIG.route_all_via_tor else "Route Clearnet via Tor: OFF (.onion only)"
        )
        route_all_btn.setCheckable(True)
        route_all_btn.setChecked(TOR_CONFIG.route_all_via_tor)
        route_all_btn.setObjectName("SecondaryBtn")
        route_all_btn.toggled.connect(
            lambda checked: route_all_btn.setText(
                "Route Clearnet via Tor: ON" if checked else "Route Clearnet via Tor: OFF (.onion only)"
            )
        )
        layout.addWidget(route_all_btn)

        btn_row = QHBoxLayout()
        start_tor_btn = QPushButton("Start Local Tor Service")
        start_tor_btn.setObjectName("SecondaryBtn")

        def try_start_tor():
            try:
                subprocess.Popen(["sudo", "-n", "service", "tor", "start"])
            except Exception:
                pass
            QTimer.singleShot(1200, self.refresh_tor_status_indicator)
            self.status_bar.showMessage("Attempted to start local Tor service (or run: sudo service tor start)", 4500)

        start_tor_btn.clicked.connect(try_start_tor)
        btn_row.addWidget(start_tor_btn)
        btn_row.addStretch()

        save_btn = QPushButton("Save")
        save_btn.setObjectName("PrimaryBtn")
        save_btn.clicked.connect(dlg.accept)
        btn_row.addWidget(save_btn)
        layout.addLayout(btn_row)

        if dlg.exec() if IS_PYQT6 else dlg.exec_():
            TOR_CONFIG.host = host_edit.text().strip() or TOR_DEFAULT_HOST
            try:
                TOR_CONFIG.port = int(port_edit.text().strip())
            except ValueError:
                TOR_CONFIG.port = 9050
            TOR_CONFIG.route_all_via_tor = route_all_btn.isChecked()
            TOR_CONFIG.save()
            self.refresh_tor_status_indicator()
            self.update_omnibox_mode_badge(self.url_bar.text())
            self.status_bar.showMessage(f"Saved Tor SOCKS5h settings ({TOR_CONFIG.host}:{TOR_CONFIG.port})", 3500)

    def handle_download(self, download):
        os.makedirs(DOWNLOADS_DIR, exist_ok=True)

        dl_url = download.url().toString()
        suggested_name = download.suggestedFileName() if IS_PYQT6 else os.path.basename(download.path())

        real_url = unwrap_proxy_url(dl_url)
        if is_userscript_url(real_url) or (suggested_name and suggested_name.lower().endswith(".user.js")):
            download.cancel()
            self.prompt_userscript_install_from_url(real_url)
            return

        if real_url != dl_url:
            real_basename = os.path.basename(urllib.parse.urlparse(real_url).path)
            if real_basename and (not suggested_name or suggested_name == "proxy"):
                suggested_name = urllib.parse.unquote(real_basename)

        if not suggested_name or suggested_name == "proxy":
            suggested_name = "download"

        default_path = os.path.join(DOWNLOADS_DIR, suggested_name)
        save_path, _ = QFileDialog.getSaveFileName(self, "Save File", default_path)

        if not save_path:
            download.cancel()
            self.status_bar.showMessage("Download canceled.", 3000)
            return

        file_name = os.path.basename(save_path)
        save_dir = os.path.dirname(save_path)

        if IS_PYQT6:
            download.setDownloadDirectory(save_dir)
            download.setDownloadFileName(file_name)
            download.receivedBytesChanged.connect(
                lambda d=download, name=file_name: self.on_download_progress(
                    name, d.receivedBytes(), d.totalBytes()
                )
            )
            download.stateChanged.connect(
                lambda state, d=download, name=file_name: self.on_download_state_changed_qt6(
                    state, d, name
                )
            )
        else:
            download.setPath(save_path)
            download.downloadProgress.connect(
                lambda recv, total, name=file_name: self.on_download_progress(name, recv, total)
            )
            download.finished.connect(
                lambda d=download, name=file_name: self.on_download_finished(d, name)
            )

        self.active_downloads.append(download)
        download.accept()
        self.status_bar.showMessage(f"Downloading {file_name}...")

    def on_download_progress(self, file_name, received, total):
        recv_mb = received / (1024 * 1024)
        if total > 0:
            total_mb = total / (1024 * 1024)
            pct = int((received / total) * 100)
            self.status_bar.showMessage(f"Downloading {file_name}: {pct}% ({recv_mb:.1f} MB / {total_mb:.1f} MB)")
        else:
            self.status_bar.showMessage(f"Downloading {file_name}: {recv_mb:.1f} MB downloaded...")

    def on_download_state_changed_qt6(self, state, download, file_name):
        if state == QWebEngineDownloadRequest.DownloadState.DownloadCompleted:
            self.on_download_finished(download, file_name)
        elif state in (
            QWebEngineDownloadRequest.DownloadState.DownloadCancelled,
            QWebEngineDownloadRequest.DownloadState.DownloadInterrupted,
        ):
            self.status_bar.showMessage(f"Download failed or canceled: {file_name}", 5000)
            if download in self.active_downloads:
                self.active_downloads.remove(download)

    def on_download_finished(self, download, file_name):
        self.status_bar.showMessage(f"Download complete: {file_name}", 6000)
        if download in self.active_downloads:
            self.active_downloads.remove(download)

    def open_downloads_folder(self):
        os.makedirs(DOWNLOADS_DIR, exist_ok=True)
        subprocess.Popen(["xdg-open", DOWNLOADS_DIR])
        self.status_bar.showMessage(f"Opened {DOWNLOADS_DIR}", 3000)

    def create_blank_tab(self, label="New Tab", opener_real_url=None, is_popup_tab=False):
        browser = GistroWebView(
            self,
            opener_real_url=opener_real_url,
            is_popup_tab=is_popup_tab
        )
        browser.page().setAudioMuted(False)

        browser.urlChanged.connect(lambda qurl, b=browser: self.update_urlbar(qurl, b))
        browser.loadProgress.connect(lambda pct, b=browser: self.on_page_load_progress(pct, b))
        browser.loadFinished.connect(lambda ok, b=browser: self.on_page_load_finished(ok, b))
        browser.titleChanged.connect(lambda title, b=browser: self.update_tab_title(title, b))

        i = self.tabs.addTab(browser, label)
        self.tabs.setCurrentIndex(i)
        return browser

    def add_new_tab(self, target_url, label="New Tab"):
        browser = self.create_blank_tab(label=label, opener_real_url=target_url, is_popup_tab=False)
        self.load_url(target_url, browser)
        return browser

    def close_tab(self, i):
        if self.tabs.count() < 2 or i < 0:
            return
        widget = self.tabs.widget(i)
        self.tabs.removeTab(i)
        if widget:
            widget.deleteLater()

    def current_tab_changed(self, i):
        current_browser = self.tabs.currentWidget()
        if current_browser:
            self.update_urlbar(current_browser.url(), current_browser)
            self.load_progress.setValue(0)

    def update_tab_title(self, title, browser):
        i = self.tabs.indexOf(browser)
        if i >= 0:
            clean_title = title.strip() or "Untitled"
            short_title = clean_title[:22] + "..." if len(clean_title) > 22 else clean_title
            self.tabs.setTabText(i, short_title)
            real_url = getattr(browser.page(), "real_url", "")
            self.tabs.setTabToolTip(i, f"{clean_title}\n{real_url}" if real_url else clean_title)

    def on_page_load_progress(self, pct, browser):
        if browser == self.tabs.currentWidget():
            self.load_progress.setValue(pct if pct < 100 else 0)

    def on_page_load_finished(self, ok, browser):
        if browser == self.tabs.currentWidget():
            self.load_progress.setValue(0)
            self.status_bar.showMessage("Ready.", 2500)
        self.update_urlbar(browser.url(), browser)

    def update_urlbar(self, qurl, browser):
        url_str = qurl.toString()
        if not url_str or url_str == "about:blank":
            return

        page_real_url = getattr(browser.page(), "real_url", None)
        unwrapped = unwrap_proxy_url(url_str, page_real_url)
        display_url = ROUTE_STATE.resolve_final(unwrapped)

        if hasattr(browser.page(), "real_url") and display_url and not is_local_proxy_host(urllib.parse.urlparse(display_url)):
            browser.page().real_url = display_url
            ROUTE_STATE.record_target(display_url, is_document=False)

        if browser == self.tabs.currentWidget():
            self.url_bar.setText(display_url)
            self.url_bar.setCursorPosition(0)
            self.update_omnibox_mode_badge(display_url)

    def render_bookmark_bar(self):
        while self.bm_bar_layout.count():
            item = self.bm_bar_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        lbl = QLabel("BOOKMARKS")
        lbl.setObjectName("BookmarksLabel")
        self.bm_bar_layout.addWidget(lbl)

        for name, url in self.bookmarks.items():
            btn = QPushButton(name)
            btn.setObjectName("BookmarkChip")
            btn.setCursor(POINTING_HAND)
            btn.setToolTip(url)
            btn.setContextMenuPolicy(CUSTOM_CONTEXT_MENU)
            btn.clicked.connect(lambda checked, target=url: self.load_url(target))
            btn.customContextMenuRequested.connect(
                lambda pos, b=btn, n=name, u=url: self.show_bookmark_context_menu(b, pos, n, u)
            )
            self.bm_bar_layout.addWidget(btn)

    def show_bookmark_context_menu(self, button, pos, name, url):
        menu = QMenu(self)
        open_tab_act = menu.addAction("Open in New Tab")
        remove_act = menu.addAction("Remove Bookmark")
        global_pos = button.mapToGlobal(pos)
        chosen = menu.exec(global_pos) if IS_PYQT6 else menu.exec_(global_pos)
        if chosen == open_tab_act:
            self.add_new_tab(url, name)
        elif chosen == remove_act and name in self.bookmarks:
            del self.bookmarks[name]
            self.render_bookmark_bar()
            self.status_bar.showMessage(f"Removed bookmark: {name}", 3000)

    def add_current_bookmark(self):
        current_url = self.url_bar.text().strip()
        if current_url:
            name = current_url.replace("https://", "").replace("http://", "").split("/")[0]
            self.bookmarks[name] = current_url
            self.render_bookmark_bar()
            self.status_bar.showMessage(f"Bookmarked: {name}", 3000)

    def handle_input_url(self):
        raw_input = self.url_bar.text().strip()
        if not raw_input:
            return

        if not (raw_input.startswith("http://") or raw_input.startswith("https://")):
            authority_and_path = raw_input.split("?", 1)[0].split("#", 1)[0]
            if "." in authority_and_path and " " not in authority_and_path:
                host_part = authority_and_path.split("/")[0].split(":")[0].lower()
                scheme = "http://" if host_part.endswith(".onion") else "https://"
                target_url = scheme + raw_input
            else:
                query = urllib.parse.quote(raw_input)
                target_url = f"https://html.duckduckgo.com/html/?q={query}"
        else:
            target_url = raw_input

        self.load_url(target_url)

    def load_url(self, target_url, browser=None):
        if browser is None:
            browser = self.tabs.currentWidget()
        if not browser:
            return

        page_real_url = getattr(browser.page(), "real_url", None)
        clean_target = unwrap_proxy_url(target_url, page_real_url)

        if is_userscript_url(clean_target):
            self.prompt_userscript_install_from_url(clean_target)
            return

        profile = QWebEngineProfile.defaultProfile()
        if is_native_auth_navigation(clean_target):
            parsed_clean = urllib.parse.urlparse(clean_target)
            if is_native_auth_host(parsed_clean.hostname):
                profile.setHttpUserAgent(FIREFOX_AUTH_UA)
            else:
                default_ua = getattr(profile, "default_clean_ua", None)
                if default_ua and profile.httpUserAgent() != default_ua:
                    profile.setHttpUserAgent(default_ua)
            if hasattr(browser.page(), "real_url"):
                browser.page().real_url = clean_target
            if hasattr(browser.page(), "in_native_auth_flow"):
                browser.page().in_native_auth_flow = True
            self.status_bar.showMessage(f"Opening {clean_target} natively for sign-in...")
            if browser == self.tabs.currentWidget():
                self.url_bar.setText(clean_target)
                self.load_progress.setValue(12)
                self.update_omnibox_mode_badge(clean_target)
            browser.setUrl(QUrl(clean_target))
            return

        default_ua = getattr(profile, "default_clean_ua", None)
        if default_ua and profile.httpUserAgent() != default_ua:
            profile.setHttpUserAgent(default_ua)

        if hasattr(browser.page(), "real_url"):
            browser.page().real_url = clean_target
        ROUTE_STATE.record_target(clean_target, is_document=True)

        if is_onion_url(clean_target) or TOR_CONFIG.route_all_via_tor:
            self.status_bar.showMessage(f"Routing {clean_target} via Tor SOCKS5h ({TOR_CONFIG.host}:{TOR_CONFIG.port})...")
        else:
            self.status_bar.showMessage(f"Streaming {clean_target} via wget2 proxy...")
        if browser == self.tabs.currentWidget():
            self.url_bar.setText(clean_target)
            self.load_progress.setValue(12)
            self.update_omnibox_mode_badge(clean_target)

        browser.setUrl(QUrl(make_proxy_url(clean_target)))

    def navigate_back(self):
        current_browser = self.tabs.currentWidget()
        if current_browser:
            current_browser.back()

    def navigate_forward(self):
        current_browser = self.tabs.currentWidget()
        if current_browser:
            current_browser.forward()

    def reload_page(self):
        current_browser = self.tabs.currentWidget()
        if current_browser:
            current_browser.reload()

    def _cookie_key(self, cookie):
        return (
            (cookie.domain() or "").lower(),
            bytes(cookie.name()),
            cookie.path() or "/",
        )

    def on_cookie_added(self, cookie):
        try:
            stored = QNetworkCookie(cookie)
        except Exception:
            stored = cookie
        self.tracked_cookies[self._cookie_key(stored)] = stored
        if hasattr(self, "cookie_sync_timer"):
            self.cookie_sync_timer.start(250)

    def on_cookie_removed(self, cookie):
        self.tracked_cookies.pop(self._cookie_key(cookie), None)
        if hasattr(self, "cookie_sync_timer"):
            self.cookie_sync_timer.start(250)

    def sync_cookies_to_proxy_jar(self):
        write_cookies_to_proxy_jar(list(self.tracked_cookies.values()))

    def count_cookies_for_domain(self, site_domain):
        if not site_domain:
            return 0
        return sum(
            1 for cookie in self.tracked_cookies.values()
            if domain_matches_site(cookie.domain(), site_domain)
        )

    def open_site_data_dialog(self):
        current_url = self.url_bar.text().strip()
        active_browser = self.tabs.currentWidget()
        if not current_url and active_browser:
            current_url = getattr(active_browser.page(), "real_url", "") or active_browser.url().toString()
        site_domain = extract_site_domain(current_url)

        dlg = SiteDataClearDialog(self, initial_domain=site_domain)
        accepted = (dlg.exec() if IS_PYQT6 else dlg.exec_())
        if not accepted:
            return

        opts = dlg.get_options()
        if opts["domain"]:
            self.clear_site_data(
                site_domain=opts["domain"],
                clear_cookies=opts["clear_cookies"],
                clear_storage=opts["clear_storage"],
                clear_cache=opts["clear_cache"],
                clear_proxy_cookies=opts["clear_proxy_cookies"],
                reload_active=opts["reload_active"],
            )

    def clear_site_data(
        self,
        site_domain,
        clear_cookies=True,
        clear_storage=True,
        clear_cache=True,
        clear_proxy_cookies=False,
        reload_active=True,
    ):
        profile = QWebEngineProfile.defaultProfile()
        cookie_store = profile.cookieStore()
        deleted_cookies = 0

        if clear_cookies or clear_proxy_cookies:
            to_delete = []
            for key, cookie in list(self.tracked_cookies.items()):
                c_dom = cookie.domain()
                if clear_cookies and domain_matches_site(c_dom, site_domain):
                    to_delete.append((key, cookie))
                elif clear_proxy_cookies and domain_matches_site(c_dom, "127.0.0.1"):
                    to_delete.append((key, cookie))

            for key, cookie in to_delete:
                cookie_store.deleteCookie(cookie)
                self.tracked_cookies.pop(key, None)
                deleted_cookies += 1

        cleared_tabs = 0
        if clear_storage:
            clear_js = """
            (async function() {
                try { localStorage.clear(); } catch (e) {}
                try { sessionStorage.clear(); } catch (e) {}
                try {
                    if (window.indexedDB && indexedDB.databases) {
                        const dbs = await indexedDB.databases();
                        for (const db of dbs) {
                            if (db && db.name) indexedDB.deleteDatabase(db.name);
                        }
                    }
                } catch (e) {}
                try {
                    if (window.caches && caches.keys) {
                        const keys = await caches.keys();
                        for (const k of keys) await caches.delete(k);
                    }
                } catch (e) {}
                try {
                    if (navigator.serviceWorker && navigator.serviceWorker.getRegistrations) {
                        const regs = await navigator.serviceWorker.getRegistrations();
                        for (const r of regs) await r.unregister();
                    }
                } catch (e) {}
            })();
            """
            for idx in range(self.tabs.count()):
                tab_view = self.tabs.widget(idx)
                if not tab_view:
                    continue
                tab_real = getattr(tab_view.page(), "real_url", "") or unwrap_proxy_url(tab_view.url().toString())
                tab_dom = extract_site_domain(tab_real)
                if domain_matches_site(tab_dom, site_domain):
                    tab_view.page().runJavaScript(clear_js)
                    cleared_tabs += 1

        if clear_cache:
            urls_to_forget = []
            for base in (f"https://{site_domain}/", f"https://www.{site_domain}/", f"http://{site_domain}/"):
                urls_to_forget.append(QUrl(base))
                urls_to_forget.append(QUrl(make_proxy_url(base)))
            for idx in range(self.tabs.count()):
                tab_view = self.tabs.widget(idx)
                if not tab_view:
                    continue
                tab_real = getattr(tab_view.page(), "real_url", "") or unwrap_proxy_url(tab_view.url().toString())
                if domain_matches_site(extract_site_domain(tab_real), site_domain):
                    urls_to_forget.append(QUrl(tab_real))
                    urls_to_forget.append(QUrl(make_proxy_url(tab_real)))
            try:
                profile.clearVisitedLinks(urls_to_forget)
            except Exception:
                pass
            try:
                profile.clearHttpCache()
            except Exception:
                pass

        ROUTE_STATE.clear_domain(site_domain)
        clear_proxy_cookie_jar(site_domain)

        if reload_active:
            active_browser = self.tabs.currentWidget()
            if active_browser:
                active_real = getattr(active_browser.page(), "real_url", "") or unwrap_proxy_url(active_browser.url().toString())
                if domain_matches_site(extract_site_domain(active_real), site_domain):
                    self.load_url(active_real, active_browser)

        summary = [f"{deleted_cookies} cookie{'s' if deleted_cookies != 1 else ''}"]
        if clear_storage:
            summary.append(f"web storage ({cleared_tabs} tab{'s' if cleared_tabs != 1 else ''})")
        if clear_cache:
            summary.append("cache & history")
        self.status_bar.showMessage(
            f"Cleared {', '.join(summary)} for {site_domain}.", 5000
        )

    def open_clear_all_data_dialog(self):
        dlg = ClearAllDataDialog(self)
        accepted = (dlg.exec() if IS_PYQT6 else dlg.exec_())
        if not accepted:
            return
        opts = dlg.get_options()
        self.clear_all_browser_data(
            clear_cookies=opts["clear_cookies"],
            clear_storage=opts["clear_storage"],
            clear_cache=opts["clear_cache"],
            clear_proxy_jar=opts["clear_proxy_jar"],
            reset_tabs=opts["reset_tabs"],
        )

    def clear_all_browser_data(
        self,
        clear_cookies=True,
        clear_storage=True,
        clear_cache=True,
        clear_proxy_jar=True,
        reset_tabs=True,
    ):
        profile = QWebEngineProfile.defaultProfile()
        cookie_store = profile.cookieStore()
        deleted_cookies = len(self.tracked_cookies)

        if clear_cookies:
            for cookie in list(self.tracked_cookies.values()):
                try:
                    cookie_store.deleteCookie(cookie)
                except Exception:
                    pass
            self.tracked_cookies.clear()
            try:
                cookie_store.deleteAllCookies()
            except Exception:
                pass

        if clear_storage:
            clear_js = """
            (async function() {
                try { localStorage.clear(); } catch (e) {}
                try { sessionStorage.clear(); } catch (e) {}
                try {
                    if (window.indexedDB && indexedDB.databases) {
                        const dbs = await indexedDB.databases();
                        for (const db of dbs) {
                            if (db && db.name) indexedDB.deleteDatabase(db.name);
                        }
                    }
                } catch (e) {}
                try {
                    if (window.caches && caches.keys) {
                        const keys = await caches.keys();
                        for (const k of keys) await caches.delete(k);
                    }
                } catch (e) {}
                try {
                    if (navigator.serviceWorker && navigator.serviceWorker.getRegistrations) {
                        const regs = await navigator.serviceWorker.getRegistrations();
                        for (const r of regs) await r.unregister();
                    }
                } catch (e) {}
            })();
            """
            for idx in range(self.tabs.count()):
                tab_view = self.tabs.widget(idx)
                if tab_view:
                    tab_view.page().runJavaScript(clear_js)

        if clear_cache:
            try:
                profile.clearAllVisitedLinks()
            except Exception:
                pass
            try:
                profile.clearHttpCache()
            except Exception:
                pass

        if clear_proxy_jar:
            ROUTE_STATE.clear_all()
            clear_proxy_cookie_jar(site_domain=None)

        if reset_tabs:
            old_widgets = []
            while self.tabs.count() > 0:
                w = self.tabs.widget(0)
                self.tabs.removeTab(0)
                if w:
                    old_widgets.append(w)
            self.add_new_tab("https://html.duckduckgo.com/html/", "New Tab")
            for w in old_widgets:
                w.deleteLater()
        else:
            active_browser = self.tabs.currentWidget()
            if active_browser:
                active_browser.reload()

        self.status_bar.showMessage(
            f"Cleared all browser data ({deleted_cookies} cookies) and signed out of all accounts.",
            6000,
        )

    def handle_userscript_link(self, target_url, source_view=None, close_if_blank=False):
        if close_if_blank and source_view is not None and self.tabs.count() > 1:
            idx = self.tabs.indexOf(source_view)
            if idx >= 0:
                self.close_tab(idx)
        self.prompt_userscript_install_from_url(target_url)

    def prompt_userscript_install_from_url(self, target_url):
        clean_target = unwrap_proxy_url(target_url)
        self.status_bar.showMessage(f"Fetching UserScript from {clean_target}...")
        self.script_fetcher.fetch(clean_target)

    def on_remote_userscript_failed(self, url_str, error_msg):
        self.status_bar.showMessage(f"Failed to fetch UserScript: {error_msg}", 6000)

    def on_remote_userscript_fetched(self, url_str, code):
        self.status_bar.showMessage("UserScript downloaded. Review trust permissions...", 4000)
        incoming_meta = parse_userscript_metadata(code)
        match_idx, existing = find_matching_installed_script(self.userscripts, incoming_meta, url_str)

        dlg = UserScriptInstallDialog(self, url_str, code, existing_script=existing)
        accepted = (dlg.exec() if IS_PYQT6 else dlg.exec_())
        if not accepted:
            self.status_bar.showMessage("UserScript installation canceled.", 3000)
            return

        canonical_source = normalize_remote_url(url_str)
        if match_idx >= 0 and existing is not None:
            self.userscripts[match_idx]["name"] = incoming_meta["name"]
            self.userscripts[match_idx]["namespace"] = incoming_meta.get("namespace", "")
            self.userscripts[match_idx]["version"] = incoming_meta.get("version", "")
            self.userscripts[match_idx]["author"] = incoming_meta.get("author", "")
            self.userscripts[match_idx]["description"] = incoming_meta.get("description", "")
            self.userscripts[match_idx]["source_url"] = canonical_source
            self.userscripts[match_idx]["code"] = code
            target_row = match_idx
            action_verb = f"Updated UserScript: {incoming_meta['name']}"
            if incoming_meta.get("version"):
                action_verb += f" (v{incoming_meta['version']})"
        else:
            new_entry = {
                "id": str(uuid.uuid4())[:8],
                "name": incoming_meta["name"],
                "namespace": incoming_meta.get("namespace", ""),
                "version": incoming_meta.get("version", ""),
                "author": incoming_meta.get("author", ""),
                "description": incoming_meta.get("description", ""),
                "source_url": canonical_source,
                "enabled": True,
                "code": code
            }
            self.userscripts.append(new_entry)
            target_row = len(self.userscripts) - 1
            action_verb = f"Installed trusted UserScript: {incoming_meta['name']}"

        self.save_and_apply_userscripts()

        if self.script_manager_dialog is not None and self.script_manager_dialog.isVisible():
            self.script_manager_dialog.populate_list(select_row=target_row)

        # Immediately inject into the active tab if its URL matches the newly trusted script
        active_browser = self.tabs.currentWidget()
        if active_browser and self.userscripts[target_row].get("enabled", True):
            active_browser.page().runJavaScript(build_injected_js(self.userscripts[target_row], force_run=False))

        self.status_bar.showMessage(action_verb, 5000)


if __name__ == "__main__":
    proxy_thread = Thread(target=start_local_proxy_server, daemon=True)
    proxy_thread.start()

    app = QApplication(sys.argv)
    close_icon, close_hover = ensure_tab_close_icons()
    app.setStyleSheet(build_gistro_stylesheet(close_icon, close_hover))

    browser = GistroBrowser()
    browser.show()
    sys.exit(app.exec() if IS_PYQT6 else app.exec_())