"""Qt widgets shared by the launcher and the approval screen."""

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

STYLE = """
QWidget { background:transparent; color:#f1f5fa; font-size:14px; }
QWidget#root,QDialog { background:#0d1118; }
QLabel#brand { font-size:20px; font-weight:700; }
QLabel#title { font-size:32px; font-weight:700; }
QLabel#heading { font-size:18px; font-weight:600; }
QLabel#muted { color:#a2afc2; }
QLabel#eyebrow { color:#90a1b7; font-size:12px; font-weight:600; letter-spacing:1.6px; }
QLabel#badge { background:#13312e; border-radius:12px; color:#75edd2; padding:5px 11px; font-size:12px; font-weight:600; }
QFrame#panel { background:#161d28; border:1px solid #324054; border-radius:18px; }
QFrame#mode { background:#0e141d; border-radius:11px; }
QLineEdit { padding:10px; border-radius:8px; background:#1b2431; border:1px solid #354151; }
QLineEdit#goal { background:transparent; border:0; padding:8px 2px; font-size:19px; }
QPushButton { border:1px solid #344052; border-radius:10px; background:#1a222f; padding:10px 15px; font-weight:600; }
QPushButton:hover { background:#273345; border-color:#627089; }
QPushButton:focus { border-color:#76e5cf; }
QPushButton#primary { background:#78eed1; border-color:#78eed1; color:#09231f; }
QPushButton#primary:hover { background:#a1ffe8; }
QPushButton#primary:disabled, QPushButton:disabled { background:#1e2833; color:#758599; border-color:#354153; }
QPushButton#segment { padding:7px 12px; color:#a3b3c7; background:transparent; border:0; border-radius:8px; }
QPushButton#segment:checked { background:#2b3748; color:#f7fbff; }
QPushButton#card { text-align:left; background:#151c26; border:1px solid #27313f; padding:18px 14px; border-radius:13px; }
QPushButton#card:hover { background:#1c2834; border-color:#639e9c; }
QPushButton#subtle { border:none; background:transparent; padding:6px; color:#b3c2d5; }
QPushButton#subtle:hover { color:#75eed3; }
QToolTip { background:#202938; border:1px solid #506074; padding:5px; color:white; }
"""
PATHS = {
    "logo": '<path fill="#7bf0d4" stroke="none" d="M1 5 23 1 15 23 10 13 20 4 8 11Z"/>',
    "mic": '<rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 17v5M9 22h6"/>',
    "arrow": '<path d="M4 12h16m-7-7 7 7-7 7"/>',
    "settings": '<path d="M4 7h7m5 0h4M4 17h3m5 0h8"/><circle cx="13.5" cy="7" r="2.5"/><circle cx="9.5" cy="17" r="2.5"/>',
    "click": '<path d="M4 3l16 9-7 1-4 7zM14 15l5 6"/>',
    "scroll": '<path d="M12 3v18M7 8l5-5 5 5M7 16l5 5 5-5"/>',
    "type": '<path d="M4 7V4h16v3M12 4v16M8 20h8"/>',
    "shield": '<path d="M12 2 3 6v6q1 7 9 10 8-3 9-10V6zM8 12l3 3 5-6"/>',
    "guide": '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/>',
    "monitor": '<rect x="2" y="4" width="20" height="14" rx="2"/><path d="M12 18v3M9 21h6"/>',
}


def icon(name, color="#9cbbcf"):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{PATHS[name]}</svg>'
    pix = QPixmap(72, 72)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    return QIcon(pix)


def label(text, style=""):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(style)
    return w


def button(text, callback, style="", symbol="", color="#a7b8cb"):
    w = QPushButton(text)
    w.setObjectName(style)
    w.setAutoDefault(False)
    w.setCursor(Qt.PointingHandCursor)
    if symbol:
        w.setIcon(icon(symbol, color))
        w.setIconSize(QSize(20, 20))
    w.clicked.connect(callback)
    return w


def box(parent=None, margin=0, gap=10, horizontal=False):
    layout = (QHBoxLayout if horizontal else QVBoxLayout)(parent)
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(gap)
    return layout


def frame(name="panel"):
    w = QFrame()
    w.setObjectName(name)
    return w


class Waves(QWidget):
    """A resolution-independent waveform behind the command prompt."""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.scale(self.width() / 760, self.height() / 140)
        glow = QRadialGradient(617, 72, 155)
        glow.setColorAt(0, QColor(38, 143, 160, 43))
        glow.setColorAt(1, QColor(20, 40, 70, 0))
        painter.fillRect(QRectF(0, 0, 760, 140), glow)
        gradient = QLinearGradient(360, 0, 760, 0)
        for at, c in [
            (0, "#0065c5fa"),
            (0.28, "#588793ff"),
            (0.64, "#ad61edcf"),
            (0.85, "#886ed8fa"),
            (1, "#0065c5fa"),
        ]:
            gradient.setColorAt(at, QColor(c))
        painter.setPen(QPen(gradient, 0.95))
        for i in range(41):
            t = i / 40
            curve = QPainterPath(QPointF(360, 83))
            curve.cubicTo(476, 86 - 68 * t, 501, 151 - 63 * t, 564, 61 + 34 * t)
            curve.cubicTo(618, -21 + 123 * t, 650, 21 + 130 * t, 696, 67)
            curve.cubicTo(718, 86 - 124 * t, 746, 71 + 10 * t, 763, 64)
            painter.drawPath(curve)
        painter.end()


class Preview(QWidget):
    picked = Signal(int, int)

    def __init__(self, image, selectable):
        super().__init__()
        self.image = image
        self.selectable = selectable
        self.target = None
        self.setMinimumSize(380, 180)
        if selectable:
            self.setCursor(Qt.CrossCursor)

    def bounds(self):
        rect = self.image.rect()
        rect.setSize(rect.size().scaled(self.size(), Qt.KeepAspectRatio))
        rect.moveCenter(self.rect().center())
        return rect

    def mousePressEvent(self, event):
        r = self.bounds()
        p = event.position().toPoint()
        if self.selectable and event.button() == Qt.LeftButton and r.contains(p):
            self.picked.emit(
                round(1000 * (p.x() - r.x()) / (r.width() - 1)),
                round(1000 * (p.y() - r.y()) / (r.height() - 1)),
            )

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        r = self.bounds()
        p.drawImage(r, self.image)
        if self.target:
            x, y = self.target
            center = QPointF(
                r.x() + x * (r.width() - 1) / 1000, r.y() + y * (r.height() - 1) / 1000
            )
            for color, width, radius in [
                ("#152332", 6, 14),
                ("#64ffcc", 3, 14),
                ("#172534", 5, 2),
                ("#ffffff", 2, 2),
            ]:
                p.setPen(QPen(QColor(color), width))
                p.drawEllipse(center, radius, radius)
        p.end()
