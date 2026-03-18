from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QPen, QColor, QFont
from PyQt5.QtCore import Qt, QRectF, QPointF
import math

class SpeedGauge(QWidget):
    def __init__(self):
        super().__init__()
        self.min = 0
        self.max = 300
        self.value = 0

    def setValue(self, v):
        self.value = max(self.min, min(v, self.max))
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(20, 20, self.width()-40, self.height()-40)
        start = 225
        span = 270

        self.draw_arc(p, rect, 0, 180, QColor("#2ecc71"), start, span)
        self.draw_arc(p, rect, 180, 240, QColor("#f1c40f"), start, span)
        self.draw_arc(p, rect, 240, 300, QColor("#e74c3c"), start, span)

        angle = start - (self.value/self.max) * span
        rad = math.radians(angle)
        cx, cy = rect.center().x(), rect.center().y()
        r = rect.width()/2 - 10

        p.setPen(QPen(Qt.white, 3))
        p.drawLine(
            QPointF(cx, cy),
            QPointF(cx + r * math.cos(rad), cy - r * math.sin(rad))
        )

        p.setFont(QFont("Arial", 12, QFont.Bold))
        p.drawText(self.rect(), Qt.AlignCenter, f"{int(self.value)} m/s")

        p.end()

    def draw_arc(self, p, rect, a, b, color, start, span):
        p.setPen(QPen(color, 10))
        sa = (a/self.max)*span
        sb = (b/self.max)*span
        p.drawArc(rect, int((start-sa)*16), int(-(sb-sa)*16))
