import os
import re
import sys
import json
import uuid
import tempfile
import mimetypes
import urllib.parse
import subprocess
from threading import Thread, Lock
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

# Use XWayland (xcb), disable GBM/Vulkan texture mismatch, and prevent R/B channel swaps on ChromeOS Linux
os.environ.setdefault("QT_QPA_PLATFORM", "xcb")
os.environ.setdefault("QTWEBENGINE_FORCE_USE_GBM", "0")
os.environ.setdefault("QSG_RHI_BACKEND", "opengl")
os.environ.setdefault(
    "QTWEBENGINE_CHROMIUM_FLAGS",
    "--no-sandbox --disable-gpu --disable-gpu-memory-buffer-video-frames --disable-web-security --autoplay-policy=no-user-gesture-required"
)

try:
    from PyQt6.QtCore import QUrl, Qt, QTimer, QSize, QPointF, QRectF
    from PyQt6.QtWidgets import (
        QApplication, QMainWindow, QToolBar, QLineEdit,
        QPushButton, QStatusBar, QWidget, QFrame,
        QHBoxLayout, QVBoxLayout, QLabel, QTabWidget,
        QFileDialog, QDialog, QListWidget, QListWidgetItem,
        QPlainTextEdit, QSplitter, QProgressBar, QMenu, QSizePolicy
    )
    from PyQt6.QtGui import (
        QAction, QFont, QIcon, QPixmap, QPainter, QPainterPath,
        QPen, QColor, QBrush, QSyntaxHighlighter, QTextCharFormat,
        QKeySequence, QShortcut
    )
    from PyQt6.QtWebEngineCore import (
        QWebEngineProfile, QWebEngineDownloadRequest,
        QWebEngineScript, QWebEnginePage, QWebEngineSettings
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
        from PyQt5.QtCore import QUrl, Qt, QTimer, QSize, QPointF, QRectF
        from PyQt5.QtWidgets import (
            QApplication, QMainWindow, QToolBar, QLineEdit,
            QPushButton, QAction, QStatusBar, QWidget, QFrame,
            QHBoxLayout, QVBoxLayout, QLabel, QTabWidget,
            QFileDialog, QDialog, QListWidget, QListWidgetItem,
            QPlainTextEdit, QSplitter, QProgressBar, QMenu, QShortcut,
            QSizePolicy
        )
        from PyQt5.QtGui import (
            QFont, QIcon, QPixmap, QPainter, QPainterPath,
            QPen, QColor, QBrush, QSyntaxHighlighter, QTextCharFormat,
            QKeySequence
        )
        from PyQt5.QtWebEngineWidgets import (
            QWebEngineView, QWebEngineProfile, QWebEngineScript,
            QWebEnginePage, QWebEngineSettings
        )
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
DOWNLOADS_DIR = os.path.expanduser("~/Downloads")
CONFIG_DIR = os.path.expanduser("~/.config/gistro")
SCRIPTS_FILE = os.path.join(CONFIG_DIR, "scripts.json")


def create_vector_icon(kind, color="#cbd5e1", size=18):
    """Draws crisp resolution-independent vector icons using QPainter."""
    pixmap = QPixmap(size, size)
    pixmap.fill(TRANSPARENT_COLOR)

    painter = QPainter(pixmap)
    painter.setRenderHint(ANTIALIASING, True)

    if kind == "app":
        painter.setPen(NO_PEN)
        painter.setBrush(QBrush(QColor("#3b82f6")))
        painter.drawRoundedRect(QRectF(1, 1, size - 2, size - 2), 6, 6)
        pen = QPen(QColor("#ffffff"), 2.2, SOLID_LINE, ROUND_CAP, ROUND_JOIN)
        painter.setPen(pen)
        painter.setBrush(TRANSPARENT_COLOR)
        arc_rect = QRectF(5, 5, size - 10, size - 10)
        painter.drawArc(arc_rect, 40 * 16, 285 * 16)
        mid = size / 2.0
        painter.drawLine(QPointF(mid, mid), QPointF(size - 5.2, mid))
        painter.end()
        return QIcon(pixmap)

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

    elif kind == "shield":
        path = QPainterPath()
        path.moveTo(m, s * 0.18)
        path.lineTo(s * 0.78, s * 0.30)
        path.lineTo(s * 0.78, s * 0.52)
        path.quadTo(s * 0.78, s * 0.74, m, s * 0.84)
        path.quadTo(s * 0.22, s * 0.74, s * 0.22, s * 0.52)
        path.lineTo(s * 0.22, s * 0.30)
        path.closeSubpath()
        painter.drawPath(path)
        bolt = QPainterPath()
        bolt.moveTo(s * 0.53, s * 0.35)
        bolt.lineTo(s * 0.43, s * 0.51)
        bolt.lineTo(s * 0.52, s * 0.51)
        bolt.lineTo(s * 0.47, s * 0.67)
        painter.drawPath(bolt)

    elif kind == "go":
        path = QPainterPath()
        path.moveTo(s * 0.46, s * 0.28)
        path.lineTo(s * 0.70, m)
        path.lineTo(s * 0.46, s * 0.72)
        painter.drawPath(path)
        painter.drawLine(QPointF(s * 0.28, m), QPointF(s * 0.68, m))

    elif kind == "star":
        import math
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
        color: #34d399;
        background-color: rgba(52, 211, 153, 0.12);
        border: 1px solid rgba(52, 211, 153, 0.25);
        border-radius: 10px;
        padding: 2px 8px;
        font-size: 11px;
        font-weight: 600;
    }}

    QLineEdit#UrlBar {{
        background-color: transparent;
        border: none;
        color: #f1f5f9;
        font-size: 13px;
        padding: 0px 6px;
        selection-background-color: #3b82f6;
        selection-color: #ffffff;
    }}

    QPushButton#GoButton {{
        background-color: #2563eb;
        color: #ffffff;
        border: none;
        border-radius: 12px;
        padding: 3px 11px;
        font-size: 12px;
        font-weight: 600;
        min-height: 24px;
        max-height: 24px;
    }}

    QPushButton#GoButton:hover {{
        background-color: #3b82f6;
    }}

    QPushButton#GoButton:pressed {{
        background-color: #1d4ed8;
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
        background-color: #3b82f6;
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
        border-top: 2px solid #3b82f6;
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
        color: #34d399;
        font-size: 11px;
        font-weight: 600;
        padding: 1px 6px;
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
        background-color: #2563eb;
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
        background-color: #26334d;
        color: #ffffff;
        border: 1px solid #3b5998;
    }}

    QPlainTextEdit#CodeEditor {{
        background-color: #0f121a;
        color: #e2e8f0;
        border: 1px solid #282f40;
        border-radius: 8px;
        padding: 10px;
        selection-background-color: #264f78;
    }}

    QSplitter::handle {{
        background-color: #252b3b;
        width: 2px;
        margin: 0px 4px;
    }}

    QPushButton#PrimaryBtn {{
        background-color: #2563eb;
        color: #ffffff;
        border: none;
        border-radius: 7px;
        padding: 7px 14px;
        font-weight: 600;
    }}

    QPushButton#PrimaryBtn:hover {{
        background-color: #3b82f6;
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


ROUTE_STATE = ProxyRouteState()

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


def make_proxy_url(target_url):
    return f"http://127.0.0.1:{PROXY_PORT}/proxy?url={urllib.parse.quote(target_url, safe='')}"


def unwrap_proxy_url(url_str, fallback_base=None):
    """
    Extracts the real upstream URL from any /proxy?url=... URL, and resolves
    relative 127.0.0.1:8888 paths back onto the real origin so the URL bar
    never degrades into an IP address across multi-hop links or redirects.
    """
    if not url_str:
        return url_str

    current = url_str.strip()
    for _ in range(10):
        parsed = urllib.parse.urlparse(current)
        if not is_local_proxy_host(parsed):
            return current

        qs = urllib.parse.parse_qs(parsed.query)
        if parsed.path == "/proxy" and "url" in qs and qs["url"]:
            current = qs["url"][0]
            continue

        path = parsed.path or "/"
        full_path = f"{path}?{parsed.query}" if parsed.query else path
        base = fallback_base or ROUTE_STATE.lookup_proxy_path(full_path, path)
        if base and not is_local_proxy_host(urllib.parse.urlparse(base)):
            rel = full_path + (f"#{parsed.fragment}" if parsed.fragment else "")
            current = urllib.parse.urljoin(base, rel)
            continue

        break

    return current


def parse_userscript_metadata(code):
    meta = {
        "name": "Untitled Script",
        "matches": [],
        "run_at": "document-end"
    }
    block_match = re.search(r"//\s*==UserScript==(.*?)//\s*==/UserScript==", code, re.DOTALL)
    if not block_match:
        return meta

    for line in block_match.group(1).splitlines():
        m = re.match(r"^\s*//\s*@(\S+)\s+(.*)$", line)
        if not m:
            continue
        key, val = m.group(1).strip().lower(), m.group(2).strip()
        if key == "name" and val:
            meta["name"] = val
        elif key in ("match", "include") and val:
            meta["matches"].append(val)
        elif key == "run-at" and val:
            meta["run_at"] = val.lower()

    return meta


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
    regex_list = [match_pattern_to_regex(p) for p in patterns]

    return f"""
(function() {{
    const __params = new URLSearchParams(window.location.search);
    const __realUrl = __params.get('url') || window.gistroRealUrl || window.location.href;
    window.gistroRealUrl = __realUrl;

    const __patterns = {json.dumps(regex_list)};
    const __forceRun = {json.dumps(force_run)};
    const __matched = __forceRun || __patterns.some(rx => {{
        try {{ return new RegExp(rx).test(__realUrl); }} catch (e) {{ return false; }}
    }});
    if (!__matched) return;

    const __prefix = 'gistro_gm_{script_id}_';
    const unsafeWindow = window;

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

    function GM_xmlhttpRequest(details) {{
        const proxied = 'http://127.0.0.1:{PROXY_PORT}/proxy?url=' + encodeURIComponent(details.url);
        fetch(proxied, {{
            method: details.method || 'GET',
            headers: details.headers || {{}},
            body: details.data || undefined
        }})
        .then(async res => {{
            const text = await res.text();
            if (details.onload) {{
                details.onload({{
                    status: res.status,
                    statusText: res.statusText,
                    responseText: text,
                    finalUrl: details.url
                }});
            }}
        }})
        .catch(err => {{
            if (details.onerror) details.onerror(err);
        }});
    }}

    const GM = {{
        addStyle: GM_addStyle,
        setValue: async (k, v) => GM_setValue(k, v),
        getValue: async (k, d) => GM_getValue(k, d),
        deleteValue: async (k) => GM_deleteValue(k),
        listValues: async () => GM_listValues(),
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
    Executes wget2 on-the-fly, streams stdout data back to the browser in real time,
    and tracks redirect chains via stderr so multi-hop relative paths never lose context.
    """
    def do_GET(self):
        self.handle_proxy_request()

    def do_POST(self):
        self.handle_proxy_request()

    def do_HEAD(self):
        self.handle_proxy_request()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def handle_proxy_request(self):
        parsed_path = urllib.parse.urlparse(self.path)
        query_params = urllib.parse.parse_qs(parsed_path.query)

        referer = self.headers.get("Referer", "")
        ref_base = ROUTE_STATE.resolve_final(unwrap_proxy_url(referer)) if referer else None

        is_canonical_proxy = (parsed_path.path == "/proxy" and "url" in query_params and query_params["url"])
        if is_canonical_proxy:
            target_url = unwrap_proxy_url(query_params["url"][0], ref_base)
        else:
            base_url = ref_base or ROUTE_STATE.lookup_proxy_path(self.path, parsed_path.path or "/")
            if not base_url:
                self.send_error(400, "Bad Request: No target URL specified")
                return
            target_url = unwrap_proxy_url(urllib.parse.urljoin(base_url, self.path), base_url)

        if not target_url or is_local_proxy_host(urllib.parse.urlparse(target_url)):
            self.send_error(400, "Bad Request: Invalid target URL")
            return

        sec_dest = self.headers.get("Sec-Fetch-Dest", "")
        is_doc = is_canonical_proxy or sec_dest == "document"
        ROUTE_STATE.record_target(target_url, is_document=is_doc)

        cmd = [
            "wget2",
            "-nv",
            "-S",
            "-O", "-",
            "--no-check-certificate",
            "--header", f"User-Agent: {self.headers.get('User-Agent', 'Mozilla/5.0 (X11; Linux x86_64)')}",
        ]

        if ref_base and not is_local_proxy_host(urllib.parse.urlparse(ref_base)):
            cmd.extend(["--header", f"Referer: {ref_base}"])

        for hdr in ("Range", "Accept", "Content-Type"):
            if hdr in self.headers:
                cmd.extend(["--header", f"{hdr}: {self.headers[hdr]}"])

        temp_body_path = None
        if self.command == "POST":
            cmd.append("--method=POST")
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length > 0:
                post_data = self.rfile.read(content_length)
                tmp = tempfile.NamedTemporaryFile(delete=False)
                tmp.write(post_data)
                tmp.close()
                temp_body_path = tmp.name
                cmd.append(f"--post-file={temp_body_path}")

        cmd.append(target_url)

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )

            stderr_state = {"final_url": target_url}

            def drain_stderr():
                try:
                    for raw_line in proc.stderr:
                        line = raw_line.decode("latin-1", errors="replace").strip()
                        loc_match = re.match(r"^location:\s*(\S+)", line, re.IGNORECASE)
                        if loc_match:
                            loc = loc_match.group(1).strip()
                            resolved = unwrap_proxy_url(
                                urllib.parse.urljoin(stderr_state["final_url"], loc),
                                stderr_state["final_url"]
                            )
                            stderr_state["final_url"] = resolved
                            ROUTE_STATE.record_redirect(target_url, resolved)
                except Exception:
                    pass
                finally:
                    try:
                        proc.stderr.close()
                    except Exception:
                        pass

            stderr_thread = Thread(target=drain_stderr, daemon=True)
            stderr_thread.start()

            self.send_response(206 if "Range" in self.headers else 200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Type", guess_content_type(target_url))
            self.end_headers()

            while True:
                chunk = proc.stdout.read(65536)
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    break

            proc.stdout.close()
            proc.wait()
            stderr_thread.join(timeout=0.5)

        except FileNotFoundError:
            try:
                self.send_error(500, "wget2 not found. Run: sudo apt install wget2")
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

    def log_message(self, format, *args):
        pass


def start_local_proxy_server():
    server = ThreadingHTTPServer(("127.0.0.1", PROXY_PORT), GistroProxyHandler)
    server.serve_forever()


class GistroWebPage(QWebEnginePage):
    """
    Custom QWebEnginePage that resolves relative new-tab links from proxied pages
    onto the real origin while allowing external HTTPS sign-in flows and OAuth
    popups to run natively without frame-ancestor blocks.
    """
    def __init__(self, view, browser_window, opener_real_url=None, is_popup_tab=False):
        super().__init__(QWebEngineProfile.defaultProfile(), view)
        self.view = view
        self.browser_window = browser_window
        self.real_url = opener_real_url or ""
        self.awaiting_initial_nav = is_popup_tab

    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        url_str = url.toString()
        if not url_str or url_str == "about:blank":
            return True

        parsed = urllib.parse.urlparse(url_str)
        if parsed.scheme not in ("http", "https") or not is_main_frame:
            return True

        if nav_type in (NAV_FORM_SUBMITTED, NAV_BACK_FORWARD, NAV_RELOAD):
            return True

        is_initial = self.awaiting_initial_nav
        self.awaiting_initial_nav = False

        if is_local_proxy_host(parsed):
            qs = urllib.parse.parse_qs(parsed.query)
            if parsed.path == "/proxy" and "url" in qs and qs["url"]:
                raw_target = qs["url"][0]
                clean_target = unwrap_proxy_url(raw_target, self.real_url or None)
                self.real_url = clean_target
                if clean_target != raw_target:
                    QTimer.singleShot(0, lambda t=clean_target: self.browser_window.load_url(t, self.view))
                    return False
                return True

            if is_initial:
                resolved = unwrap_proxy_url(url_str, self.real_url or None)
                if resolved and not is_local_proxy_host(urllib.parse.urlparse(resolved)):
                    self.real_url = resolved
                    QTimer.singleShot(0, lambda t=resolved: self.browser_window.load_url(t, self.view))
                    return False
            return True

        # Allow external https:// navigations (e.g., Google Sign-In, OAuth popups)
        # to load natively with their real origin and window.opener intact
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
        btn_run_now.setIcon(create_vector_icon("forward", "#38bdf8", 15))
        btn_run_now.setCursor(POINTING_HAND)
        btn_run_now.setToolTip("Immediately inject this script into the active tab without reloading")
        btn_run_now.clicked.connect(self.run_now_on_active_tab)
        right_btns.addWidget(btn_run_now)

        right_btns.addStretch()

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


class GistroBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gistro")
        self.setWindowIcon(create_vector_icon("app", size=24))
        self.resize(1280, 820)

        self.active_downloads = []
        self.script_manager_dialog = None
        self.userscripts = self.load_userscripts()

        self.bookmarks = {
            "YouTube": "https://www.youtube.com",
            "DuckDuckGo": "https://html.duckduckgo.com/html/",
            "Wikipedia": "https://en.wikipedia.org",
            "Python.org": "https://www.python.org"
        }

        profile = QWebEngineProfile.defaultProfile()
        profile.settings().setAttribute(JS_OPEN_WINDOWS, True)
        profile.downloadRequested.connect(self.handle_download)
        self.apply_userscripts_to_profile()

        self.init_ui()
        self.setup_shortcuts()
        self.add_new_tab("https://html.duckduckgo.com/html/", "New Tab")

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
        btn_downloads.setIcon(create_vector_icon("download", "#a78bfa", 16))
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

        proxy_status_pill = QLabel(f"● wget2 proxy :{PROXY_PORT}")
        proxy_status_pill.setObjectName("StatusProxyPill")
        self.status_bar.addPermanentWidget(proxy_status_pill)
        self.status_bar.showMessage("Ready.")

    def handle_download(self, download):
        os.makedirs(DOWNLOADS_DIR, exist_ok=True)

        dl_url = download.url().toString()
        suggested_name = download.suggestedFileName() if IS_PYQT6 else os.path.basename(download.path())

        real_url = unwrap_proxy_url(dl_url)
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
            if "." in raw_input and " " not in raw_input:
                target_url = "https://" + raw_input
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

        if hasattr(browser.page(), "real_url"):
            browser.page().real_url = clean_target
        ROUTE_STATE.record_target(clean_target, is_document=True)

        self.status_bar.showMessage(f"Streaming {clean_target} via wget2 proxy...")
        if browser == self.tabs.currentWidget():
            self.url_bar.setText(clean_target)
            self.load_progress.setValue(12)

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


if __name__ == "__main__":
    proxy_thread = Thread(target=start_local_proxy_server, daemon=True)
    proxy_thread.start()

    app = QApplication(sys.argv)
    close_icon, close_hover = ensure_tab_close_icons()
    app.setStyleSheet(build_gistro_stylesheet(close_icon, close_hover))

    browser = GistroBrowser()
    browser.show()
    sys.exit(app.exec() if IS_PYQT6 else app.exec_())
