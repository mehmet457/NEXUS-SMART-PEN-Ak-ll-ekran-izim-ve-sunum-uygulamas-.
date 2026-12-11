import sys
import math
from dataclasses import dataclass

from PySide6.QtCore import Qt, QPoint, QRect, QTimer, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import (
    QPainter, QPen, QColor, QPixmap, QGuiApplication, QImage,
    QPainterPath, QLinearGradient, QPolygon
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QHBoxLayout,
    QVBoxLayout, QSpinBox, QColorDialog, QFileDialog, QMessageBox
)


@dataclass
class Stroke:
    points: list
    color: QColor
    width: int
    eraser: bool = False
    tool: str = "pen"       # pen, highlighter veya shape
    alpha: int = 255
    shape: str = ""         # line, rectangle, ellipse, triangle


class NexusSplash(QWidget):
    """NEXUS açılış ekranı."""
    def __init__(self):
        super().__init__(None)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(520, 270)
        self.setWindowOpacity(1.0)

        screen = QGuiApplication.primaryScreen()
        if screen:
            area = screen.availableGeometry()
            self.move(
                area.x() + (area.width() - self.width()) // 2,
                area.y() + (area.height() - self.height()) // 2
            )

        self.fade = QPropertyAnimation(self, b"windowOpacity", self)
        self.fade.setDuration(750)
        self.fade.setStartValue(1.0)
        self.fade.setEndValue(0.0)
        self.fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade.finished.connect(self.close)
        QTimer.singleShot(1450, self.fade.start)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        panel = self.rect().adjusted(2, 2, -2, -2)
        painter.setPen(QPen(QColor(47, 105, 160, 150), 1.2))
        painter.setBrush(QColor(8, 13, 24, 248))
        painter.drawRoundedRect(panel, 22, 22)

        glow = QLinearGradient(145, 65, 375, 205)
        glow.setColorAt(0.0, QColor(0, 170, 255, 45))
        glow.setColorAt(0.5, QColor(35, 110, 255, 22))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawRoundedRect(30, 30, 460, 210, 18, 18)

        path = QPainterPath()
        path.moveTo(105, 164)
        path.lineTo(105, 100)
        path.lineTo(158, 164)
        path.lineTo(158, 100)
        gradient = QLinearGradient(100, 100, 165, 165)
        gradient.setColorAt(0.0, QColor("#56D8FF"))
        gradient.setColorAt(1.0, QColor("#2875FF"))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(35, 150, 255, 55), 15,
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                            Qt.PenJoinStyle.RoundJoin))
        painter.drawPath(path)
        painter.setPen(QPen(gradient, 7, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPath(path)

        painter.setPen(QColor("#F3F8FF"))
        font = painter.font()
        font.setFamily("Segoe UI")
        font.setPointSize(31)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(190, 137, "NEXUS")

        painter.setPen(QColor("#77BDEB"))
        small = painter.font()
        small.setPointSize(10)
        small.setBold(True)
        painter.setFont(small)
        painter.drawText(193, 164, "SMART PEN")

        painter.setPen(QColor(120, 155, 190, 150))
        tiny = painter.font()
        tiny.setPointSize(8)
        tiny.setBold(False)
        painter.setFont(tiny)
        painter.drawText(0, 222, self.width(), 18,
                         Qt.AlignmentFlag.AlignCenter,
                         "PREPARING YOUR WORKSPACE")
        painter.end()


class StartWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NEXUS SMART PEN")
        self.setFixedSize(390, 205)
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.setStyleSheet("""
            QWidget { background: #171b24; color: white; font-family: Arial; }
            QLabel { font-size: 17px; font-weight: bold; }
            QPushButton {
                background: #273449; color: white; border: 1px solid #3c506d;
                border-radius: 7px; padding: 10px; font-size: 13px;
            }
            QPushButton:hover { background: #345078; }
        """)
        layout = QVBoxLayout(self)
        title = QLabel("NEXUS SMART PEN")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        row = QHBoxLayout()
        live = QPushButton("Şeffaf ekran")
        freeze = QPushButton("Ekranı dondur")
        live.clicked.connect(lambda: self.start_mode("live"))
        freeze.clicked.connect(lambda: self.start_mode("freeze"))
        row.addWidget(live)
        row.addWidget(freeze)
        layout.addLayout(row)

        whiteboard = QPushButton("Beyaz tahta")
        whiteboard.clicked.connect(lambda: self.start_mode("whiteboard"))
        layout.addWidget(whiteboard)

        note = QLabel("Bir çalışma modu seçerek başlayın.")
        note.setStyleSheet("color: #aebbd0; font-size: 11px; font-weight: normal;")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(note)

    def start_mode(self, mode):
        self.hide()
        QTimer.singleShot(450, lambda: self.open_overlay(mode))

    def open_overlay(self, mode):
        screen = QGuiApplication.primaryScreen()
        frozen = screen.grabWindow(0) if mode == "freeze" and screen else None
        self.overlay = DrawingOverlay(mode, frozen)
        self.overlay.showFullScreen()


class DrawingOverlay(QWidget):
    def __init__(self, mode, background):
        super().__init__()
        self.mode = mode
        self.background = background
        self.strokes = []
        self.current_points = []
        self.color = QColor("#e53935")
        self.pen_width = 5
        self.tool = "pen"
        self.eraser = False
        self.current_shape = ""
        self.laser_point = None
        self.laser_timer = QTimer(self)
        self.laser_timer.setSingleShot(True)
        self.laser_timer.timeout.connect(self.clear_laser)
        self.toolbar_visible = True
        self.grid_visible = False
        self.ruler_visible = False

        self.setWindowTitle("NEXUS SMART PEN")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMouseTracking(True)

        self.toolbar = QWidget(self)
        self.toolbar.setStyleSheet("""
            QWidget#toolbar { background: #171b24; border: 1px solid #40506a;
                              border-radius: 9px; }
            QPushButton, QSpinBox {
                background: #29364a; color: white; border: 1px solid #465873;
                border-radius: 5px; padding: 5px 7px; min-height: 22px;
            }
            QPushButton:hover { background: #3a5274; }
            QLabel { color: white; }
        """)
        self.toolbar.setObjectName("toolbar")
        bar = QHBoxLayout(self.toolbar)
        bar.setContentsMargins(8, 6, 8, 6)
        bar.setSpacing(4)

        self.mode_label = QLabel(
            "BEYAZ TAHTA" if mode == "whiteboard" else
            "ŞEFFAF" if mode == "live" else "DONDURULDU"
        )
        bar.addWidget(self.mode_label)

        self.add_button(bar, "Kalem", self.use_pen)
        self.add_button(bar, "Silgi", self.use_eraser)
        self.add_button(bar, "Fosforlu", self.use_highlighter)
        self.add_button(bar, "Lazer", self.use_laser)
        self.add_button(bar, "Şekil", self.use_shape)
        self.add_button(bar, "Renk", self.choose_color)

        self.width_box = QSpinBox()
        self.width_box.setRange(1, 24)
        self.width_box.setValue(5)
        self.width_box.setPrefix("Boyut ")
        self.width_box.valueChanged.connect(self.set_width)
        bar.addWidget(self.width_box)

        self.add_button(bar, "Cetvel", self.toggle_ruler)
        self.add_button(bar, "Izgara", self.toggle_grid)
        self.add_button(bar, "Geri al", self.undo)
        self.add_button(bar, "Temizle", self.clear)
        self.add_button(bar, "OCR", self.recognize_handwriting)
        self.add_button(bar, "PNG", self.save_image)
        self.add_button(bar, "Ekran görüntüsü", self.take_screenshot)
        self.add_button(bar, "Araçları gizle", self.toggle_toolbar)
        self.add_button(bar, "Kapat", self.close)

        self.toolbar.adjustSize()
        self.toolbar.move(12, 12)
        self.toolbar.raise_()

    def add_button(self, layout, text, callback):
        button = QPushButton(text)
        button.clicked.connect(callback)
        layout.addWidget(button)
        return button

    def resizeEvent(self, event):
        self.toolbar.adjustSize()
        self.toolbar.move(12, 12)
        self.toolbar.raise_()
        super().resizeEvent(event)

    def use_pen(self):
        self.tool = "pen"
        self.eraser = False
        self.current_shape = ""

    def use_eraser(self):
        self.tool = "eraser"
        self.eraser = True
        self.current_shape = ""

    def use_highlighter(self):
        self.tool = "highlighter"
        self.eraser = False
        self.current_shape = ""

    def use_laser(self):
        self.tool = "laser"
        self.eraser = False
        self.current_shape = ""
        self.laser_point = None
        self.update()

    def use_shape(self):
        self.tool = "shape"
        self.eraser = False
        self.current_shape = "auto"

    def choose_color(self):
        chosen = QColorDialog.getColor(self.color, self, "Kalem rengi")
        if chosen.isValid():
            self.color = chosen
            if self.tool == "eraser":
                self.tool = "pen"
                self.eraser = False

    def set_width(self, value):
        self.pen_width = value

    def toggle_toolbar(self):
        self.toolbar_visible = not self.toolbar_visible
        self.toolbar.setVisible(self.toolbar_visible)
        self.update()

    def toggle_grid(self):
        self.grid_visible = not self.grid_visible
        self.update()

    def toggle_ruler(self):
        self.ruler_visible = not self.ruler_visible
        self.update()

    def undo(self):
        if self.strokes:
            self.strokes.pop()
            self.update()

    def clear(self):
        self.strokes.clear()
        self.current_points = []
        self.update()

    def clear_laser(self):
        self.laser_point = None
        self.update()

    @staticmethod
    def bounding_rect(points):
        xs = [p.x() for p in points]
        ys = [p.y() for p in points]
        return QRect(QPoint(min(xs), min(ys)), QPoint(max(xs), max(ys))).normalized()

    def recognize_shape(self, points):
        """Serbest çizimi yaklaşık olarak çizgi, daire, dikdörtgen veya üçgene çevirir."""
        if len(points) < 6:
            return ""
        rect = self.bounding_rect(points)
        w, h = rect.width(), rect.height()
        if w < 18 or h < 18:
            return "line"

        first, last = points[0], points[-1]
        closed = math.hypot(last.x() - first.x(), last.y() - first.y()) < max(w, h) * 0.22
        if not closed:
            return "line"

        # Yaklaşık daire: en-boy oranı birbirine yakın ve çizim kapalı.
        ratio = min(w, h) / max(w, h)
        if ratio > 0.72:
            return "ellipse"

        # Kalan kapalı şekillerde köşe sayısını yaklaşık hesapla.
        corners = 0
        prev_angle = None
        for i in range(1, len(points) - 1):
            a = points[i - 1]
            b = points[i]
            c = points[i + 1]
            angle1 = math.atan2(b.y() - a.y(), b.x() - a.x())
            angle2 = math.atan2(c.y() - b.y(), c.x() - b.x())
            diff = abs((angle2 - angle1 + math.pi) % (2 * math.pi) - math.pi)
            if diff > 0.65:
                corners += 1
        return "triangle" if corners <= 5 else "rectangle"

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        point = event.position().toPoint()
        if self.toolbar.isVisible() and self.toolbar.geometry().contains(point):
            return
        if self.tool == "laser":
            self.laser_point = point
            self.laser_timer.start(1200)
            self.update()
            return
        self.current_points = [point]
        self.update()

    def mouseMoveEvent(self, event):
        point = event.position().toPoint()
        if self.tool == "laser":
            self.laser_point = point
            self.laser_timer.start(1200)
            self.update()
            return
        if event.buttons() & Qt.MouseButton.LeftButton and self.current_points:
            self.current_points.append(point)
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or not self.current_points:
            return
        points = self.current_points[:]
        self.current_points = []

        if self.tool == "eraser":
            self.strokes.append(Stroke(points, QColor(0, 0, 0),
                                      max(18, self.pen_width * 4), True, "pen", 255))
        elif self.tool == "highlighter":
            color = QColor(self.color)
            self.strokes.append(Stroke(points, color, self.pen_width * 4,
                                      False, "highlighter", 85))
        elif self.tool == "shape":
            shape = self.recognize_shape(points)
            if shape:
                self.strokes.append(Stroke(points, QColor(self.color),
                                          self.pen_width, False, "shape", 255, shape))
            else:
                self.strokes.append(Stroke(points, QColor(self.color),
                                          self.pen_width, False, "pen", 255))
        else:
            self.strokes.append(Stroke(points, QColor(self.color),
                                      self.pen_width, False, "pen", 255))
        self.update()

    def draw_stroke(self, painter, stroke):
        painter.save()
        if stroke.eraser:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            pen_color = QColor(0, 0, 0, 255)
        else:
            pen_color = QColor(stroke.color)
            pen_color.setAlpha(stroke.alpha)

        pen = QPen(pen_color, stroke.width, Qt.PenStyle.SolidLine,
                   Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        points = stroke.points
        if stroke.shape and len(points) >= 2:
            rect = self.bounding_rect(points)
            if stroke.shape == "line":
                painter.drawLine(points[0], points[-1])
            elif stroke.shape == "rectangle":
                painter.drawRect(rect)
            elif stroke.shape == "ellipse":
                painter.drawEllipse(rect)
            elif stroke.shape == "triangle":
                top = QPoint(rect.center().x(), rect.top())
                left = QPoint(rect.left(), rect.bottom())
                right = QPoint(rect.right(), rect.bottom())
                painter.drawPolygon(QPolygon([top, right, left]))
        else:
            for i in range(1, len(points)):
                painter.drawLine(points[i - 1], points[i])
        painter.restore()

    def draw_guides(self, painter):
        if self.grid_visible:
            painter.save()
            pen = QPen(QColor(120, 160, 200, 65), 1, Qt.PenStyle.DotLine)
            painter.setPen(pen)
            step = 30
            for x in range(0, self.width(), step):
                painter.drawLine(x, 0, x, self.height())
            for y in range(0, self.height(), step):
                painter.drawLine(0, y, self.width(), y)
            painter.restore()

        if self.ruler_visible:
            painter.save()
            y = self.height() - 45
            painter.setPen(QPen(QColor(80, 180, 255, 210), 2))
            painter.drawLine(25, y, self.width() - 25, y)
            painter.setPen(QPen(QColor(80, 180, 255, 180), 1))
            for x in range(25, self.width() - 25, 10):
                height = 14 if (x - 25) % 50 == 0 else 7
                painter.drawLine(x, y, x, y - height)
            painter.restore()

    def paint_canvas(self, painter):
        if self.mode == "whiteboard":
            painter.fillRect(self.rect(), QColor("white"))
        elif self.mode == "freeze" and self.background:
            painter.drawPixmap(self.rect(), self.background)

        self.draw_guides(painter)
        for stroke in self.strokes:
            self.draw_stroke(painter, stroke)

        if self.current_points:
            preview = Stroke(
                self.current_points,
                QColor(self.color),
                max(18, self.pen_width * 4) if self.tool == "eraser" else
                self.pen_width * 4 if self.tool == "highlighter" else self.pen_width,
                self.tool == "eraser",
                "highlighter" if self.tool == "highlighter" else "pen",
                85 if self.tool == "highlighter" else 255
            )
            self.draw_stroke(painter, preview)

        if self.laser_point:
            painter.save()
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 20, 35, 65))
            painter.drawEllipse(self.laser_point, 15, 15)
            painter.setBrush(QColor(255, 25, 35, 235))
            painter.drawEllipse(self.laser_point, 5, 5)
            painter.restore()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.paint_canvas(painter)
        painter.end()

    def render_canvas_image(self):
        image = QImage(self.size(), QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.paint_canvas(painter)
        painter.end()
        return image

    def save_image(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Çizimi kaydet", "nexus_smart_pen.png",
            "PNG Görseli (*.png)"
        )
        if not path:
            return
        image = self.render_canvas_image()
        if image.save(path):
            QMessageBox.information(self, "NEXUS SMART PEN", "Çizim PNG olarak kaydedildi.")
        else:
            QMessageBox.warning(self, "NEXUS SMART PEN", "Görsel kaydedilemedi.")

    def take_screenshot(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Ekran görüntüsünü kaydet", "nexus_ekran_goruntusu.png",
            "PNG Görseli (*.png)"
        )
        if not path:
            return
        self.hide()
        QTimer.singleShot(350, lambda: self.capture_desktop(path))

    def capture_desktop(self, path):
        screen = QGuiApplication.primaryScreen()
        pixmap = screen.grabWindow(0) if screen else QPixmap()
        if not pixmap.isNull() and pixmap.save(path, "PNG"):
            self.showFullScreen()
            QMessageBox.information(self, "NEXUS SMART PEN", "Ekran görüntüsü kaydedildi.")
        else:
            self.showFullScreen()
            QMessageBox.warning(self, "NEXUS SMART PEN", "Ekran görüntüsü alınamadı.")

    def recognize_handwriting(self):
        """Çizim alanındaki el yazısını Tesseract OCR ile metne dönüştürür."""
        try:
            import pytesseract
            from PIL import Image
        except ImportError:
            QMessageBox.warning(
                self, "OCR kurulumu eksik",
                "El yazısı tanıma için terminalde şu komutları çalıştırın:\n\n"
                "pip install pytesseract pillow\n\n"
                "Ayrıca Tesseract OCR programını ve Türkçe dil paketini kurun."
            )
            return

        image = self.render_canvas_image().convertToFormat(QImage.Format.Format_RGBA8888)
        ptr = image.bits()
        raw = bytes(ptr)
        pil_image = Image.frombytes("RGBA", (image.width(), image.height()), raw)
        try:
            text = pytesseract.image_to_string(pil_image, lang="tur+eng")
        except Exception as error:
            QMessageBox.warning(
                self, "OCR hatası",
                "Tesseract OCR bulunamadı veya Türkçe dil paketi eksik.\n\n"
                f"Ayrıntı: {error}"
            )
            return

        if not text.strip():
            text = "Herhangi bir metin algılanamadı. Yazıyı daha büyük ve okunaklı yazmayı deneyin."
        QMessageBox.information(self, "NEXUS – Tanınan metin", text)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("NEXUS SMART PEN")
    window = StartWindow()
    window.show()
    splash = NexusSplash()
    splash.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
