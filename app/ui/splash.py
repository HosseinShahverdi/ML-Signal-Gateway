"""Animated logo intro. The mark sweeps in, the wordmark reveals, a progress line fills,
then the intro pops (scale up + fade) and the logo flies into the program's sidebar."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import (QEasingCurve, QPointF, QRectF, Qt, QTimer, QVariantAnimation,
                            Signal)
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QWidget

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def _ease(t: float, curve: QEasingCurve.Type) -> float:
    return QEasingCurve(curve).valueForProgress(max(0.0, min(1.0, t)))


def _seg(p: float, a: float, b: float) -> float:
    return 0.0 if p <= a else 1.0 if p >= b else (p - a) / (b - a)


class SplashIntro(QWidget):
    finished = Signal()

    INTRO_MS = 2600
    POP_MS = 380

    def __init__(self, subtitle: str = "ML Signal Gateway", version: str = "v0.1"):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.SplashScreen)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.mark = QPixmap(str(ASSETS / "logo_mark.png"))
        self.word = QPixmap(str(ASSETS / "logo_text.png"))
        self.subtitle, self.version = subtitle, version
        self.resize(520, 420)
        scr = QGuiApplication.primaryScreen().availableGeometry()
        self.move(scr.center() - self.rect().center())
        self.p = 0.0      # intro progress
        self.pop = 0.0    # exit progress
        self.status = "Loading"

        self.anim = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=self.INTRO_MS)
        self.anim.valueChanged.connect(self._on_intro)
        self.anim.finished.connect(self._start_pop)
        self.pop_anim = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=self.POP_MS)
        self.pop_anim.setEasingCurve(QEasingCurve.InCubic)
        self.pop_anim.valueChanged.connect(self._on_pop)
        self.pop_anim.finished.connect(self._done)
        self._steps = ["Loading config", "Opening encrypted database", "Loading active models",
                       "Starting price monitor", "Ready"]

    def start(self) -> None:
        self.show()
        self.anim.start()

    def skip(self) -> None:
        if self.anim.state() == QVariantAnimation.Running:
            self.anim.stop()
            self.p = 1.0
            self._start_pop()

    def mousePressEvent(self, _):
        self.skip()

    def keyPressEvent(self, _):
        self.skip()

    def _on_intro(self, v: float) -> None:
        self.p = float(v)
        self.status = self._steps[min(len(self._steps) - 1, int(self.p * len(self._steps)))]
        self.update()

    def _start_pop(self) -> None:
        QTimer.singleShot(120, self.pop_anim.start)

    def _on_pop(self, v: float) -> None:
        self.pop = float(v)
        self.setWindowOpacity(1.0 - self.pop)
        self.update()

    def _done(self) -> None:
        self.finished.emit()
        self.close()

    # -- painting ---------------------------------------------------------------------
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        W, H = self.width(), self.height()
        scale = 1.0 + 0.12 * self.pop
        p.translate(W / 2, H / 2)
        p.scale(scale, scale)
        p.translate(-W / 2, -H / 2)

        # card (white, so the navy/red logo keeps its contrast in both themes)
        card_in = _ease(_seg(self.p, 0.0, 0.18), QEasingCurve.OutCubic)
        card = QRectF(20, 20, W - 40, H - 40)
        p.setOpacity(card_in)
        p.setPen(QColor("#E1E4EE"))
        p.setBrush(QColor("#FFFFFF"))
        p.drawRoundedRect(card, 14, 14)

        # mark: rotate + scale with overshoot
        t = _seg(self.p, 0.05, 0.42)
        s = _ease(t, QEasingCurve.OutBack)
        rot = -28 * (1 - _ease(t, QEasingCurve.OutCubic))
        mh = 150
        mw = mh * self.mark.width() / self.mark.height()
        cx, cy = W / 2, 135
        p.save()
        p.setOpacity(min(1.0, t * 1.6))
        p.translate(cx, cy)
        p.rotate(rot)
        p.scale(max(0.01, 0.35 + 0.65 * s), max(0.01, 0.35 + 0.65 * s))
        # slide the arrow up from bottom-left along its direction
        off = 40 * (1 - _ease(t, QEasingCurve.OutCubic))
        p.drawPixmap(QRectF(-mw / 2 - off, -mh / 2 + off, mw, mh), self.mark, QRectF(self.mark.rect()))
        p.restore()

        # sweeping red accent arc under the mark
        a = _seg(self.p, 0.30, 0.55)
        if a > 0:
            p.setOpacity(1.0 - _seg(self.p, 0.55, 0.75))
            pen = p.pen()
            pen.setColor(QColor("#B3192A"))
            pen.setWidthF(3)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawArc(QRectF(cx - 95, cy - 95, 190, 190), 200 * 16, int(-220 * 16 * _ease(a, QEasingCurve.OutCubic)))

        # wordmark: clip-reveal left to right, slight rise
        w = _ease(_seg(self.p, 0.38, 0.68), QEasingCurve.OutCubic)
        if w > 0:
            ww = 230
            wh = ww * self.word.height() / self.word.width()
            r = QRectF(cx - ww / 2, 225 + 10 * (1 - w), ww, wh)
            p.save()
            p.setOpacity(1.0)
            clip = QPainterPath()
            clip.addRect(QRectF(r.left(), r.top() - 4, r.width() * w, r.height() + 8))
            p.setClipPath(clip)
            p.drawPixmap(r, self.word, QRectF(self.word.rect()))
            p.restore()

        # subtitle + progress line
        st = _ease(_seg(self.p, 0.62, 0.85), QEasingCurve.OutCubic)
        p.setOpacity(st)
        f = QFont(self.font())
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor("#0B2E57"))
        p.drawText(QRectF(0, 318, W, 18), Qt.AlignCenter, self.subtitle)
        f.setBold(False)
        f.setPixelSize(10)
        p.setFont(f)
        p.setPen(QColor("#6B7190"))
        p.drawText(QRectF(0, 338, W, 14), Qt.AlignCenter, f"{self.status}  ·  {self.version}")
        bar = QRectF(W / 2 - 90, 360, 180, 3)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#E7ECFF"))
        p.drawRoundedRect(bar, 1.5, 1.5)
        p.setBrush(QColor("#0B2E57"))
        prog = _ease(self.p, QEasingCurve.InOutQuad)
        p.drawRoundedRect(QRectF(bar.left(), bar.top(), bar.width() * prog, 3), 1.5, 1.5)
        p.end()


class LogoFlyIn(QWidget):
    """Overlay inside the main window: the logo pops in at the center and flies to the brand slot."""

    def __init__(self, parent: QWidget, target: QRectF, on_done=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.mark = QPixmap(str(ASSETS / "logo_mark.png"))
        self.target = target
        self.on_done = on_done
        self.setGeometry(parent.rect())
        self.v = 0.0
        self.anim = QVariantAnimation(self, startValue=0.0, endValue=1.0, duration=850)
        self.anim.valueChanged.connect(self._tick)
        self.anim.finished.connect(self._finish)

    def start(self) -> None:
        self.show()
        self.raise_()
        self.anim.start()

    def _tick(self, v):
        self.v = float(v)
        self.update()

    def _finish(self):
        if self.on_done:
            self.on_done()
        self.close()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        pop = _ease(_seg(self.v, 0.0, 0.35), QEasingCurve.OutBack)
        fly = _ease(_seg(self.v, 0.35, 1.0), QEasingCurve.InOutCubic)
        start_size = 120.0
        size = (start_size * pop) * (1 - fly) + self.target.height() * fly
        c0 = QPointF(self.width() / 2, self.height() / 2)
        c1 = self.target.center()
        c = c0 * (1 - fly) + c1 * fly
        # backdrop dims out as the logo leaves
        p.setOpacity(0.35 * (1 - fly))
        p.fillRect(self.rect(), QColor("#000000"))
        p.setOpacity(1.0)
        tile = QRectF(c.x() - size * 0.62, c.y() - size * 0.62, size * 1.24, size * 1.24)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#FFFFFF"))
        p.drawRoundedRect(tile, 6 + 10 * (1 - fly), 6 + 10 * (1 - fly))
        w = size * self.mark.width() / self.mark.height()
        p.drawPixmap(QRectF(c.x() - w / 2, c.y() - size / 2, w, size), self.mark, QRectF(self.mark.rect()))
        p.end()
