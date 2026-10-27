from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QPainter, QPen, QColor
from PySide6.QtWidgets import QWidget

class SyntheticPlot(QWidget):
    def __init__(self, points):
        super().__init__()
        self.points = points
        self.setMinimumSize(330, 230)
        self.setAccessibleName("Fixed synthetic load settlement curve; not live data")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        left, top, right, bottom = 65, 55, w-25, h-42
        painter.drawText(10, 22, "SYNTHETIC curve - no interpretation")
        painter.drawLine(left, top, right, top)
        painter.drawLine(left, top, left, bottom)
        painter.drawText(left, 43, "0")
        painter.drawText((left+right)//2-35, 43, "Load (kN)")
        painter.drawText(right-24, 43, "100")
        painter.save()
        painter.translate(18, bottom)
        painter.rotate(-90)
        painter.drawText(0, 0, "Movement (mm)")
        painter.restore()
        painter.drawText(35, bottom, "0.7")
        painter.setPen(QPen(QColor("#087e82"), 2))
        previous = None
        for load, settlement in self.points:
            point = QPointF(left + load/100*(right-left), top + settlement/0.7*(bottom-top))
            if previous is not None:
                painter.drawLine(previous, point)
            painter.drawEllipse(point, 4, 4)
            previous = point
