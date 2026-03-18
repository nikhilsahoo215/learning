from PyQt5.QtWidgets import QWidget
from PyQt5.QtGui import QPainter, QPen, QColor, QFont
from PyQt5.QtCore import Qt, QRectF, QPointF
import math

class ArcGauge(QWidget):
    def __init__(self, min_val, max_val, zones, unit):
        super().__init__()
        self.min = min_val
        self.max = max_val
        self.value = min_val
        self.zones = zones      # [(start, end, color), ...]
        self.unit = unit

    def setValue(self, v):
        self.value = max(self.min, min(v, self.max))
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(20, 20, self.width()-40, self.height()-40)
        start = 225
        span = 270

        # Zones
        for z in self.zones:
            self.draw_arc(p, rect, z[0], z[1], QColor(z[2]), start, span)

        # Needle
        angle = start - ((self.value - self.min) / (self.max - self.min)) * span
        rad = math.radians(angle)
        cx, cy = rect.center().x(), rect.center().y()
        r = rect.width()/2 - 10

        p.setPen(QPen(Qt.white, 3))
        p.drawLine(
            QPointF(cx, cy),
            QPointF(cx + r * math.cos(rad), cy - r * math.sin(rad))
        )

        # Text
        p.setFont(QFont("Arial", 11, QFont.Bold))
        p.drawText(self.rect(), Qt.AlignCenter, f"{self.value:.1f} {self.unit}")

        p.end()

    def draw_arc(self, p, rect, a, b, color, start, span):
        p.setPen(QPen(color, 10))
        sa = (a - self.min) / (self.max - self.min) * span
        sb = (b - self.min) / (self.max - self.min) * span
        p.drawArc(rect, int((start - sa) * 16), int(-(sb - sa) * 16))
