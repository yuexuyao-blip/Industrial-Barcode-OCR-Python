#!/usr/bin/env python3
"""
工业产品级读码识别+OCR系统
Industrial Barcode/QR Code Recognition + OCR System
使用 PyQt5 + OpenCV + pyzbar + easyocr
浅色工业HMI风格界面
"""

import sys
import os
import csv
import time
import logging
from datetime import datetime
from threading import Thread

import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QToolButton, QStackedWidget, QFrame, QPushButton,
    QToolBar, QAction, QLabel, QTableWidget, QTableWidgetItem,
    QHeaderView, QFileDialog, QStatusBar, QTextEdit, QSplitter,
    QMessageBox, QProgressBar, QTabWidget
)
from PyQt5.QtCore import (
    Qt, QThread, pyqtSignal, QPoint, QSize
)
from PyQt5.QtGui import (
    QImage, QPixmap, QPainter, QColor, QFont, QPen, QBrush,
    QPainterPath,
    QIcon, QFontMetrics
)

# ─── 检测引擎 ──────────────────────────────────────────────────────────────────

class DetectionResult:
    def __init__(self, idx, det_type, content, confidence, x, y, w, h):
        self.idx = idx
        self.type = det_type
        self.content = content
        self.confidence = confidence
        self.x = x
        self.y = y
        self.w = w
        self.h = h

    def to_table_row(self):
        return [
            str(self.idx),
            self.type,
            self.content,
            f"{self.confidence:.2%}" if isinstance(self.confidence, float) else str(self.confidence),
            f"({self.x},{self.y}) {self.w}x{self.h}"
        ]


class DetectionWorker(QThread):
    results_ready = pyqtSignal(list, object, str)  # results, annotated_image, filepath
    error_occurred = pyqtSignal(str)
    progress_update = pyqtSignal(int, int)

    def __init__(self, image_paths, easyocr_reader=None):
        super().__init__()
        self.image_paths = image_paths
        self.easyocr_reader = easyocr_reader
        self._running = True

    def stop(self):
        self._running = False

    def run(self):
        total = len(self.image_paths)
        for i, path in enumerate(self.image_paths):
            if not self._running:
                break
            self.progress_update.emit(i + 1, total)
            try:
                results, annotated = self.process_single(path)
                self.results_ready.emit(results, annotated, path)
            except Exception as e:
                self.error_occurred.emit(f"[{os.path.basename(path)}] {str(e)}")

    def process_single(self, image_path):
        img = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError(f"无法读取图片: {image_path}")

        results = []
        annotated = img.copy()
        idx = 1

        # ─── 1. 条码/二维码检测 (pyzbar) ───
        try:
            from pyzbar.pyzbar import decode
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            barcodes = decode(gray)
            for bc in barcodes:
                r = DetectionResult(
                    idx,
                    "QR_CODE" if bc.type == "QRCODE" else f"BARCODE({bc.type})",
                    bc.data.decode("utf-8", errors="replace"),
                    bc.quality / 100.0 if bc.quality else 0.95,
                    bc.rect.left, bc.rect.top, bc.rect.width, bc.rect.height
                )
                results.append(r)
                idx += 1
                # 绘制标注 - ROI半透明填充 + 描边 (P2-7)
                pts = [(p.x, p.y) for p in bc.polygon]
                pts_arr = np.array(pts, dtype=np.int32)
                overlay = annotated.copy()
                cv2.fillPoly(overlay, [pts_arr], (0, 130, 204))
                cv2.addWeighted(overlay, 0.2, annotated, 0.8, 0, annotated)
                cv2.polylines(annotated, [pts_arr], True, (0, 130, 204), 3)
                label = f"#{r.idx} {r.type}"
                (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                cv2.rectangle(annotated, (bc.rect.left, bc.rect.top - th - 8),
                              (bc.rect.left + tw + 6, bc.rect.top), (0, 130, 204), -1)
                cv2.putText(annotated, label, (bc.rect.left + 3, bc.rect.top - 6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        except ImportError:
            pass
        except Exception as e:
            logging.debug(f"pyzbar error: {e}")

        # ─── 2. OCR 文字识别 (easyocr) ───
        if self.easyocr_reader is not None:
            try:
                ocr_results = self.easyocr_reader.readtext(img)
                for (bbox, text, conf) in ocr_results:
                    tl = tuple(map(int, bbox[0]))
                    br = tuple(map(int, bbox[2]))
                    r = DetectionResult(
                        idx, "OCR_TEXT", text.strip(), float(conf),
                        tl[0], tl[1], br[0] - tl[0], br[1] - tl[1]
                    )
                    results.append(r)
                    idx += 1
                    # 绘制标注 - 绿色系 + ROI半透明填充 (P2-7)
                    overlay2 = annotated.copy()
                    cv2.rectangle(overlay2, tl, br, (0, 200, 0), -1)
                    cv2.addWeighted(overlay2, 0.2, annotated, 0.8, 0, annotated)
                    cv2.rectangle(annotated, tl, br, (0, 200, 0), 2)
                    label = f"#{r.idx} OCR {text.strip()[:20]}"
                    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
                    cv2.rectangle(annotated, (tl[0], tl[1] - th - 8),
                                  (tl[0] + tw + 6, tl[1]), (204, 110, 0), -1)
                    cv2.putText(annotated, label, (tl[0] + 3, tl[1] - 4),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
            except Exception as e:
                logging.debug(f"easyocr error: {e}")

        return results, annotated


# ─── 图像查看器 (支持缩放/拖拽 + 标尺) ──────────────────────────────────────────

class ImageViewer(QWidget):
    """可缩放、可拖拽的图像显示控件,带标尺和坐标"""

    ZOOM_FACTOR = 1.15

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = None
        self._scale = 1.0
        self._min_scale = 0.05
        self._max_scale = 30.0
        self._drag_start = None
        self._pan_offset = QPoint(0, 0)
        self._img_rect = None  # 实际图像绘制区域
        self._mouse_pos = None
        self.setMouseTracking(True)
        self.setMinimumSize(400, 300)

        self._ruler_size = 22  # 标尺像素大小

    def set_image(self, cv_img):
        rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        bytes_per_line = ch * w
        q_img = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888).copy()
        self._pixmap = QPixmap.fromImage(q_img)
        self.fit_to_window()

    def set_pixmap_directly(self, pixmap):
        self._pixmap = pixmap
        self.fit_to_window()

    def fit_to_window(self):
        if not self._pixmap:
            return
        avail_w = self.width() - self._ruler_size
        avail_h = self.height() - self._ruler_size
        pw, ph = self._pixmap.width(), self._pixmap.height()
        if pw == 0 or ph == 0 or avail_w <= 0 or avail_h <= 0:
            return
        sx = avail_w / pw
        sy = avail_h / ph
        self._scale = min(sx, sy) * 0.92
        self._pan_offset = QPoint(0, 0)
        self.update()

    def zoom_in(self):
        self._scale = min(self._scale * self.ZOOM_FACTOR, self._max_scale)
        self.update()

    def zoom_out(self):
        self._scale = max(self._scale / self.ZOOM_FACTOR, self._min_scale)
        self.update()

    def reset_zoom(self):
        self.fit_to_window()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self._img_rect:
            self._drag_start = event.pos()
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        self._mouse_pos = event.pos()
        self.update()

    def mouseReleaseEvent(self, event):
        self._drag_start = None
        self.setCursor(Qt.ArrowCursor)

    def _get_image_rect(self):
        """计算当前图像在 widget 中的绘制区域"""
        if not self._pixmap:
            return None
        dw = int(self._pixmap.width() * self._scale)
        dh = int(self._pixmap.height() * self._scale)
        ox = self._ruler_size + self._pan_offset.x()
        oy = self._ruler_size + self._pan_offset.y()
        return QRect_ex(ox, oy, dw, dh)

    def wheelEvent(self, event):
        if not self._pixmap:
            return
        delta = event.angleDelta().y()
        if delta > 0:
            self.zoom_in()
        else:
            self.zoom_out()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.Antialiasing)

        # ── 背景区域(图像区以外的边距)──
        painter.fillRect(self.rect(), QColor("#E8EAED"))

        if not self._pixmap:
            painter.setPen(QColor("#999999"))
            painter.setFont(QFont("Microsoft YaHei", 11))
            painter.drawText(self.rect(), Qt.AlignCenter,
                             "📷  请打开图片进行检测...")
            self._draw_rulers(painter, None)
            return

        img_rect = self._get_image_rect()
        self._img_rect = img_rect

        # ── 白色画布背景 ──
        canvas_rect = img_rect.adjusted(-2, -2, 2, 2)
        painter.fillRect(canvas_rect, QColor("#FFFFFF"))

        # ── 绘制图像 ──
        painter.drawPixmap(img_rect.x(), img_rect.y(),
                           img_rect.width(), img_rect.height(), self._pixmap)

        # ── 图像边框 ──
        pen = QPen(QColor("#C0C0C0"))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.drawRect(img_rect)

        # ── 标尺 ──
        self._draw_rulers(painter, img_rect)

        # ── 鼠标坐标提示 ──
        if self._mouse_pos and img_rect.contains(self._mouse_pos):
            ix = int((self._mouse_pos.x() - img_rect.x()) / self._scale)
            iy = int((self._mouse_pos.y() - img_rect.y()) / self._scale)
            coord_text = f"  X: {ix}  Y: {iy}  "
            painter.setFont(QFont("Consolas", 9))
            fm = QFontMetrics(painter.font())
            tw = fm.horizontalAdvance(coord_text)
            th = fm.height()
            bx = self.width() - tw - 10
            by = self.height() - th - 10
            painter.fillRect(bx, by, tw + 4, th + 2, QColor(240, 244, 248, 220))
            painter.setPen(QColor("#333333"))
            painter.drawRect(bx, by, tw + 4, th + 2)
            painter.drawText(bx + 2, by + th - 2, coord_text)

    def _draw_rulers(self, painter, img_rect):
        """绘制顶部和左侧标尺"""
        rs = self._ruler_size

        # 标尺背景
        painter.fillRect(0, 0, self.width(), rs, QColor("#E8EEF4"))
        painter.fillRect(0, 0, rs, self.height(), QColor("#E8EEF4"))

        # 边框线
        painter.setPen(QPen(QColor("#C5D0DC"), 1))
        painter.drawLine(0, rs, self.width(), rs)
        painter.drawLine(rs, 0, rs, self.height())

        # 左上角方块
        painter.fillRect(0, 0, rs, rs, QColor("#D8E0E8"))

        if not img_rect or not self._pixmap:
            return

        painter.setPen(QPen(QColor("#8A99A8"), 1))
        painter.setFont(QFont("Consolas", 7))

        # ── 顶部标尺(水平)──
        step = self._choose_ruler_step(self._pixmap.width())
        for v in range(0, self._pixmap.width() + 1, step):
            sx = int(img_rect.x() + v * self._scale)
            if sx < rs or sx > self.width():
                continue
            painter.drawLine(sx, rs - 6, sx, rs)
            label = str(v) if v > 0 else "0"
            painter.drawText(sx - 10, 0, 20, rs - 7,
                             Qt.AlignCenter, label)

        # ── 左侧标尺(垂直)──
        for v in range(0, self._pixmap.height() + 1, step):
            sy = int(img_rect.y() + v * self._scale)
            if sy < rs or sy > self.height():
                continue
            painter.drawLine(rs - 6, sy, rs, sy)
            label = str(v) if v > 0 else "0"
            painter.drawText(0, sy - 7, rs - 7, 14,
                             Qt.AlignCenter, label)

    def _choose_ruler_step(self, img_dimension):
        """根据缩放选择合适的标尺步长"""
        pixel_step = 50 / self._scale  # 目标约50px一步
        for step in [10, 20, 25, 50, 100, 200, 250, 500, 1000]:
            if step >= pixel_step:
                return step
        return 1000

    def resizeEvent(self, event):
        if self._pixmap and self._scale < 0.2:
            self.fit_to_window()
        super().resizeEvent(event)


from PyQt5.QtCore import QRect as QRect_ex  # alias for internal use


# ─── 日志 Handler ──────────────────────────────────────────────────────────────

class QTextEditLogger(logging.Handler):
    def __init__(self, widget):
        super().__init__()
        self.widget = widget

    def emit(self, record):
        msg = self.format(record)
        color_map = {
            "DEBUG":   "#888888",
            "INFO":    "#333333",
            "WARNING": "#CC7A00",
            "ERROR":   "#CC0000",
            "CRITICAL":"#FF0000",
        }
        color = color_map.get(record.levelname, "#333333")
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.widget.append(f'<span style="color:{color};font-family:Consolas,monospace;font-size:12px;">'
                           f'[{timestamp}] {msg}</span>')


# ─── 浅色工业HMI主题 QSS ───────────────────────────────────────────────────────

LIGHT_QSS = """
/* ─── 全局 ─── */
QMainWindow, QWidget {
    background-color: #F5F5F7;
    color: #333333;
    font-family: "Microsoft YaHei", "PingFang SC", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
}

/* ─── 工具栏 ─── */
QToolBar {
    background-color: #FFFFFF;
    border: none;
    border-bottom: 1px solid #E4E7EC;
    padding: 6px;
    spacing: 6px;
}
QToolButton, QPushButton {
    background-color: transparent;
    color: #333333;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 4px 10px;
    font-size: 13px;
    min-height: 26px;
    font-size: 13px;
}
QToolButton:hover {
    background-color: #EEF2FF;
    border: 1px solid #C7D2FE;
    color: #0066CC;
}
QToolButton:pressed,
QToolButton:checked {
    background-color: #E0F0FF;
    color: #0066CC;
    border: 1px solid #93C5FD;
}

/* ─── Primary Button (打开图片) ─── */
QToolButton#btnPrimary, QPushButton#btnPrimary {
    background-color: #0066CC;
    color: #FFFFFF;
    border: 1px solid #0055AA;
    border-radius: 6px;
    font-weight: bold;
}
QToolButton#btnPrimary:hover, QPushButton#btnPrimary:hover {
    background-color: #0055AA;
    color: #FFFFFF;
}
QToolButton#btnPrimary:pressed, QPushButton#btnPrimary:pressed {
    background-color: #004488;
    color: #FFFFFF;
}

/* ─── 表格 ─── */
QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F7F9FB;
    gridline-color: #E0E0E0;
    color: #333333;
    selection-background-color: #CCE2F5;
    selection-color: #003366;
    border: 1px solid #D0D0D0;
    border-radius: 2px;
}
QTableWidget::item {
    padding: 4px 8px;
    border: none;
}
QTableWidget::item:hover {
    background-color: #EEF2FF;
}
QHeaderView::section {
    background-color: #FAFBFC;
    color: #667085;
    border: none;
    border-right: 1px solid #E4E7EC;
    border-bottom: 1px solid #E4E7EC;
    padding: 8px 8px;
    font-weight: bold;
    font-size: 12px;
}
QTableCornerButton::section {
    background-color: #FAFBFC;
    border: none;
    border-bottom: 1px solid #E4E7EC;
    border-right: 1px solid #E4E7EC;
}

/* ─── 日志 ─── */
QTextEdit {
    background-color: #FAFBFC;
    color: #333333;
    border: 1px solid #D0D0D0;
    border-radius: 2px;
    font-family: "Consolas", "Menlo", monospace;
    font-size: 12px;
}

/* ─── 状态栏 (等宽字体) ─── */
QStatusBar {
    background-color: #FFFFFF;
    color: #1A1A2E;
    border-top: 1px solid #E4E7EC;
}
QStatusBar QLabel {
    padding: 3px 10px;
    color: #444444;
    font-family: "Monaco", "Consolas", "Menlo", monospace;
    font-size: 12px;
}

/* ─── 进度条 ─── */
QProgressBar {
    border: 1px solid #C0C0C0;
    border-radius: 3px;
    text-align: center;
    height: 18px;
    background: #F0F0F0;
    color: #333333;
}
QProgressBar::chunk {
    background-color: #0066CC;
    border-radius: 2px;
}

/* ─── 分割器 ─── */
QSplitter::handle {
    background-color: #D0D0D0;
}
QSplitter::handle:hover {
    background-color: #0066CC;
}
QSplitter::handle:horizontal { width: 2px; }
QSplitter::handle:vertical   { height: 2px; }

/* ─── 滚动条 ─── */
QScrollBar:vertical {
    background: #F0F0F0;
    width: 10px;
    border: none;
}
QScrollBar::handle:vertical {
    background: #C0C5CC;
    border-radius: 4px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #0066CC;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar:horizontal {
    background: #F0F0F0;
    height: 10px;
    border: none;
}
QScrollBar::handle:horizontal {
    background: #C0C5CC;
    border-radius: 4px;
    min-width: 30px;
}
QScrollBar::handle:horizontal:hover {
    background: #0066CC;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}

/* ─── 消息框 ─── */
QMessageBox {
    background-color: #FFFFFF;
}
QMessageBox QLabel {
    color: #333333;
}
QPushButton {
    background-color: #F0F0F0;
    border: 1px solid #C0C0C0;
    border-radius: 4px;
    padding: 5px 16px;
    color: #333333;
}
QPushButton:hover {
    background-color: #DDE7F0;
    border-color: #0066CC;
}
QPushButton:pressed {
    background-color: #0066CC;
    color: white;
}

/* ─── 文件对话框 ─── */
QFileDialog {
    background-color: #FFFFFF;
}

/* ─── Tooltip ─── */
QToolTip {
    background-color: #FFFFE0;
    color: #333333;
    border: 1px solid #C0C0C0;
    border-radius: 3px;
    padding: 4px;
}

/* ─── 右键菜单 ─── */
QMenu {
    background-color: #FFFFFF;
    border: 1px solid #E4E7EC;
    border-radius: 6px;
    padding: 4px;
}
QMenu::item {
    padding: 6px 24px;
    border-radius: 4px;
}
QMenu::item:selected {
    background-color: #EEF2FF;
    color: #0066CC;
}

/* ─── 数量Badge ─── */
QLabel#countBadge {
    background-color: #0066CC;
    color: white;
    border-radius: 9px;
    padding: 2px 10px;
    font-size: 11px;
    font-weight: bold;
}

/* ─── Tab标签页 ─── */
QTabWidget::pane {
    border: 1px solid #E4E7EC;
}
QTabBar::tab {
    padding: 6px 20px;
    background: #FAFBFC;
    color: #667085;
    border: none;
}
QTabBar::tab:selected {
    background: #FFFFFF;
    color: #0066CC;
    border-bottom: 2px solid #0066CC;
}
"""


# ─── 主窗口 ─────────────────────────────────────────────────────────────────────



# ─── 类型色条Badge Widget ──────────────────────────────────────────────────────

class TypeBadgeWidget(QWidget):
    """表格类型列色条badge: QR=蓝, Barcode=橙, OCR=绿"""
    STYLE_MAP = {
        "QR":     ("#E0F0FF", "#0066CC", "QR Code"),
        "BARCODE":("#FFF4E6", "#EA8C00", "Barcode"),
        "OCR":    ("#E8F5E9", "#00A000", "OCR Text"),
    }

    def __init__(self, det_type, parent=None):
        super().__init__(parent)
        self.det_type = det_type
        self.bg, self.bar_color, self.label = self._get_style(det_type)
        fm = QFontMetrics(QFont("Microsoft YaHei", 9))
        self._w = 12 + fm.horizontalAdvance(self.label) + 16
        self.setFixedHeight(28)
        self.setFixedWidth(self._w)

    @classmethod
    def _get_style(cls, det_type):
        if det_type.startswith("QR"):
            return cls.STYLE_MAP["QR"]
        elif "BARCODE" in det_type:
            return cls.STYLE_MAP["BARCODE"]
        else:
            return cls.STYLE_MAP["OCR"]

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        # left 3px color bar
        p.fillRect(0, 2, 3, self.height() - 4, QColor(self.bar_color))
        # background rounded rect
        path = QPainterPath()
        path.addRoundedRect(3, 2, self.width() - 6, self.height() - 4, 4, 4)
        p.fillPath(path, QColor(self.bg))
        # label
        p.setPen(QColor("#333333"))
        f = QFont("Microsoft YaHei", 9)
        p.setFont(f)
        fm = QFontMetrics(f)
        p.drawText(8, (self.height() + fm.ascent() - fm.descent()) // 2, self.label)


# ─── 空状态Widget ───────────────────────────────────────────────────────────────

class EmptyStateWidget(QWidget):
    """无图片时显示虚线框 + 拖拽提示"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(400, 300)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        m = 40
        r = self.rect().adjusted(m, m, -m, -m)
        if r.width() < 20 or r.height() < 20:
            return
        # dashed border
        pen = QPen(QColor("#C0C5CC"), 2, Qt.DashLine)
        pen.setDashPattern([8, 4])
        p.setPen(pen)
        p.setBrush(QColor("#FAFBFC"))
        p.drawRoundedRect(r, 12, 12)
        # main text
        p.setPen(QColor("#666666"))
        f2 = QFont("Microsoft YaHei", 14)
        f2.setBold(True)
        p.setFont(f2)
        p.drawText(r, Qt.AlignHCenter | Qt.AlignVCenter, "将图片拖拽到此处")
        # subtitle
        f3 = QFont("Microsoft YaHei", 10)
        p.setFont(f3)
        p.setPen(QColor("#999999"))
        p.drawText(r.adjusted(0, 30, 0, 0), Qt.AlignHCenter | Qt.AlignVCenter,
                   "支持 PNG / JPG / BMP / TIFF 格式")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("工业读码识别系统  |  Industrial Barcode & OCR System  v1.0")
        self.resize(1280, 800)
        self.setMinimumSize(1000, 650)
        self.setAcceptDrops(True)  # P2-9: 拖拽支持

        self._ocr_reader = None
        self._ocr_enabled = True
        self._worker = None
        self._all_results = []
        self._current_image_path = None
        self._total_files = 0
        self._file_index = 0
        self._total_success = 0
        self._total_fail = 0
        self._t_start = 0

        self._init_ui()
        self._init_logger()
        self.setStyleSheet(LIGHT_QSS)

        self.log("系统就绪。请打开图片或文件夹进行检测。")
        self.log("提示:首次启用 OCR 会自动下载模型(约 80MB),请耐心等待。")

    # ─── UI 构建 ───

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        # ── 蓝色标题栏 ──
        self.title_label = QLabel("  工业读码识别系统 V2.0")
        self.title_label.setFixedHeight(36)
        self.title_label.setStyleSheet(
            "background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            "stop:0 #0c1e3e,stop:0.5 #1a3a6b,stop:1 #2563eb);"
            "color:white;font-weight:bold;font-size:15px;padding-left:10px;"
        )

        # ── 主布局 (标题栏 + 工具栏 + 内容区) ──
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        root_layout.addWidget(self.title_label)

        # 工具栏区域 (用QFrame代替QToolBar)
        toolbar_frame = QFrame()
        toolbar_frame.setFixedHeight(36)
        toolbar_frame.setObjectName("toolbar")
        toolbar_frame.setStyleSheet("QFrame#toolbar{background:#FFFFFF;border-bottom:1px solid #E4E7EC;}")
        toolbar_layout = QHBoxLayout(toolbar_frame)
        toolbar_layout.setContentsMargins(8, 2, 8, 2)
        toolbar_layout.setSpacing(2)
        root_layout.addWidget(toolbar_frame)
        self._toolbar_frame = toolbar_frame
        self._toolbar_layout = toolbar_layout

        # 内容区
        content_widget = QWidget()
        content_layout = QHBoxLayout(content_widget)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.setSpacing(0)
        root_layout.addWidget(content_widget)

        # ── 主分割器 (左60% / 右40%) ──
        splitter = QSplitter(Qt.Horizontal)
        content_layout.addWidget(splitter)

        # 左侧:图像显示(空状态 + 带标尺)
        self.empty_state = EmptyStateWidget()
        self.viewer = ImageViewer()
        self.viewer.setContentsMargins(0, 0, 0, 0)
        self.stacked_image = QStackedWidget()
        self.stacked_image.setContentsMargins(0, 0, 0, 0)
        self.stacked_image.addWidget(self.empty_state)
        self.stacked_image.addWidget(self.viewer)
        self.stacked_image.setCurrentWidget(self.empty_state)
        splitter.addWidget(self.stacked_image)

        # 图例标签(浮动在图像区右上角)
        self.legend_label = QLabel(self.stacked_image)
        self.legend_label.setText("■ 条码/QR  ■ 文字OCR")
        self.legend_label.setStyleSheet(
            "background:rgba(255,255,255,200);padding:4px 8px;"
            "border-radius:4px;font-size:11px;color:#333;"
        )
        self.legend_label.adjustSize()
        self.legend_label.raise_()
        self.legend_label.show()

        # 右侧:Tab标签页(检测结果 + 日志)
        self.tab_widget = QTabWidget()
        self.tab_widget.setMinimumWidth(380)

        # ── Tab1: 检测结果 ──
        result_tab = QWidget()
        result_layout = QVBoxLayout(result_tab)
        result_layout.setContentsMargins(0, 0, 0, 0)
        result_layout.setSpacing(0)

        # 数量Badge标题
        table_header_layout = QHBoxLayout()
        lbl_result_title = QLabel("检测结果")
        lbl_result_title.setStyleSheet("font-weight:bold;font-size:14px;padding:8px 8px 4px 8px;")
        self.lbl_count_badge = QLabel("0项")
        self.lbl_count_badge.setObjectName("countBadge")
        self.lbl_count_badge.setAlignment(Qt.AlignCenter)
        self.lbl_count_badge.setFixedSize(50, 22)
        table_header_layout.addWidget(lbl_result_title)
        table_header_layout.addWidget(self.lbl_count_badge)
        table_header_layout.addStretch()
        result_layout.addLayout(table_header_layout)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["序号", "类型", "内容", "置信度", "位置坐标"])
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Fixed)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Fixed)
        header.setSectionResizeMode(4, QHeaderView.Fixed)
        self.table.setColumnWidth(0, 50)
        self.table.setColumnWidth(1, 130)
        self.table.setColumnWidth(3, 80)
        self.table.setColumnWidth(4, 140)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(36)  # P0-3: 36px行高
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setMouseTracking(True)  # P0-3: hover
        self.table.itemEntered.connect(self._on_table_item_hover)
        # P2-8: 右键菜单
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._on_table_context_menu)
        result_layout.addWidget(self.table)

        self.tab_widget.addTab(result_tab, "检测结果 (0项)")

        # ── Tab2: 日志 ──
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.tab_widget.addTab(self.log_widget, "日志")

        splitter.addWidget(self.tab_widget)

        # 设置分割比例 60:40
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([845, 435])
        splitter.setHandleWidth(1)

        # ── 工具栏 ──
        toolbar = self._toolbar_layout  # Use QFrame toolbar instead of QToolBar
        
        # Primary button: Open Image (蓝色实心)
        btn_open = QToolButton()
        btn_open.setObjectName("btnPrimary")
        btn_open.setText("📂 打开图片 (O)")
        btn_open.setToolTip("打开单张图片进行检测 (Ctrl+O)")
        btn_open.setShortcut("Ctrl+O")
        btn_open.clicked.connect(self.open_single_image)
        toolbar.addWidget(btn_open)

        # Secondary: Batch Folder
        btn_open_dir = QToolButton()
        btn_open_dir.setText("📁 批量文件夹 (B)")
        btn_open_dir.setToolTip("打开文件夹批量处理 (Ctrl+Shift+O)")
        btn_open_dir.clicked.connect(self.open_folder)
        toolbar.addWidget(btn_open_dir)

        sep = QFrame(); sep.setFixedWidth(1); sep.setStyleSheet('background:#E4E7EC;'); toolbar.addWidget(sep)

        # Secondary: Export
        btn_export = QToolButton()
        btn_export.setText("💾 导出CSV (E)")
        btn_export.setToolTip("导出检测结果到CSV文件 (Ctrl+E)")
        btn_export.setShortcut("Ctrl+E")
        btn_export.clicked.connect(self.export_csv)
        toolbar.addWidget(btn_export)

        # Secondary: Clear
        btn_clear = QToolButton()
        btn_clear.setText("🗑 清空")
        btn_clear.setToolTip("清空所有结果 (Ctrl+R)")
        btn_clear.clicked.connect(self.clear_all)
        toolbar.addWidget(btn_clear)

        sep = QFrame(); sep.setFixedWidth(1); sep.setStyleSheet('background:#E4E7EC;'); toolbar.addWidget(sep)

        btn_zoom_in = QToolButton()
        btn_zoom_in.setText("🔍+ 放大")
        btn_zoom_in.clicked.connect(self.viewer.zoom_in)
        toolbar.addWidget(btn_zoom_in)

        btn_zoom_out = QToolButton()
        btn_zoom_out.setText("🔍- 缩小")
        btn_zoom_out.clicked.connect(self.viewer.zoom_out)
        toolbar.addWidget(btn_zoom_out)

        btn_fit = QToolButton()
        btn_fit.setText("📐 适应窗口")
        btn_fit.clicked.connect(self.viewer.reset_zoom)
        toolbar.addWidget(btn_fit)

        sep = QFrame(); sep.setFixedWidth(1); sep.setStyleSheet('background:#E4E7EC;'); toolbar.addWidget(sep)

        btn_ocr = QPushButton("OCR开关")
        btn_ocr.setCheckable(True)
        btn_ocr.setChecked(True)
        btn_ocr.setToolTip("启用/禁用 OCR 文字识别")
        btn_ocr.clicked.connect(self.toggle_ocr)
        toolbar.addWidget(btn_ocr)

        # ── 状态栏 ──
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.lbl_file = QLabel("📁 无文件")
        self.lbl_status = QLabel("⚪ 待机")
        self.lbl_fps = QLabel("FPS: --")
        self.lbl_count = QLabel("识别: 0")
        self.lbl_stats = QLabel("")

        self.status_bar.addWidget(self.lbl_file, 2)
        self.status_bar.addWidget(self.lbl_status, 1)
        self.status_bar.addPermanentWidget(self.lbl_fps)
        self.status_bar.addPermanentWidget(self.lbl_count)
        self.status_bar.addPermanentWidget(self.lbl_stats)

    def _init_logger(self):
        self.logger = logging.getLogger("BarcodeOCR")
        self.logger.setLevel(logging.DEBUG)
        handler = QTextEditLogger(self.log_widget)
        handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
        self.logger.addHandler(handler)
        self.logger.propagate = False

    def log(self, msg, level=logging.INFO):
        self.logger.log(level, msg)

    # ─── OCR 懒加载 ───

    def get_ocr_reader(self):
        if self._ocr_reader is not None or not self._ocr_enabled:
            return self._ocr_reader
        self.log("正在初始化 EasyOCR 引擎(首次加载较慢)...")
        try:
            import easyocr
            self._ocr_reader = easyocr.Reader(['ch_sim', 'en'], gpu=False, verbose=False)
            self.log("✅ EasyOCR 引擎就绪。")
        except Exception as e:
            self.log(f"⚠ EasyOCR 初始化失败: {e}", logging.WARNING)
            self._ocr_reader = None
        return self._ocr_reader

    def toggle_ocr(self, checked):
        self._ocr_enabled = checked
        self.log(f"OCR {'已启用' if checked else '已禁用'}。")

    # ─── 操作 ───

    def open_single_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "",
            "Images (*.png *.jpg *.jpeg *.bmp *.tiff *.webp);;All Files (*)"
        )
        if path:
            self._process_files([path])

    def open_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if not folder:
            return
        exts = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif', '.webp'}
        files = sorted([
            os.path.join(folder, f) for f in os.listdir(folder)
            if os.path.splitext(f)[1].lower() in exts
        ])
        if not files:
            QMessageBox.information(self, "提示", "所选文件夹中没有图片文件。")
            return
        self.log(f"批量模式:找到 {len(files)} 张图片。")
        self._process_files(files)

    def _process_files(self, file_list):
        if self._worker and self._worker.isRunning():
            self._worker.stop()
            self._worker.wait()

        self.clear_results()
        self.lbl_status.setText("🔄 处理中...")
        self._file_queue = file_list
        self._file_index = 0
        self._total_files = len(file_list)
        self._total_success = 0
        self._total_fail = 0
        self._t_start = time.time()

        ocr_reader = self.get_ocr_reader() if self._ocr_enabled else None

        self._worker = DetectionWorker(file_list, ocr_reader)
        self._worker.results_ready.connect(self.on_results_ready)
        self._worker.error_occurred.connect(lambda msg: self.log(msg, logging.ERROR))
        self._worker.progress_update.connect(self.on_progress)
        self._worker.start()

    def on_progress(self, current, total):
        self.lbl_status.setText(f"🔄 处理中 ({current}/{total})")

    def on_results_ready(self, results, annotated_img, filepath):
        self._file_index += 1

        if filepath:
            self.lbl_file.setText(f"📁 {os.path.basename(filepath)}")
            self.lbl_file.setToolTip(filepath)
            self._current_image_path = filepath

        # 显示标注图(切换到viewer)
        self.stacked_image.setCurrentWidget(self.viewer)
        self.viewer.set_image(annotated_img)

        # 更新表格
        for r in results:
            self._add_result_row(r)

        if results:
            self._total_success += 1
        else:
            self._total_fail += 1

        n = len(results)
        self.lbl_count.setText(f"识别: {n}")
        total = len(self._all_results)
        self.lbl_count_badge.setText(f"{total}项")
        self.tab_widget.setTabText(0, f"检测结果 ({total}项)")
        self.log(f"  [{os.path.basename(filepath)}] → 检测到 {n} 个目标")

        # 批量完成
        if self._file_index >= self._total_files:
            elapsed = time.time() - self._t_start
            fps = self._total_files / elapsed if elapsed > 0 else 0
            self.lbl_fps.setText(f"FPS: {fps:.1f}")
            total = self._total_files
            rate = self._total_success / total * 100 if total else 0
            self.lbl_status.setText("✅ 完成")
            self.lbl_stats.setText(
                f"总计:{total} 成功:{self._total_success} 识别率:{rate:.1f}% 耗时:{elapsed:.2f}s"
            )
            self.log(
                f"━━━ 批量处理完成:共 {total} 张,"
                f"成功 {self._total_success},失败 {self._total_fail},"
                f"识别率 {rate:.1f}%,耗时 {elapsed:.2f}s ━━━"
            )

    def _add_result_row(self, result):
        self._all_results.append(result)
        row = self.table.rowCount()
        self.table.insertRow(row)
        # col 0: index
        self.table.setItem(row, 0, QTableWidgetItem(str(result.idx)))
        # col 1: type badge widget (P0-2)
        badge = TypeBadgeWidget(result.type)
        self.table.setCellWidget(row, 1, badge)
        # col 2: content with tooltip (P0-3)
        content_item = QTableWidgetItem(result.content)
        content_item.setToolTip(result.content)
        self.table.setItem(row, 2, content_item)
        # col 3: confidence
        conf_str = f"{result.confidence:.2%}" if isinstance(result.confidence, float) else str(result.confidence)
        self.table.setItem(row, 3, QTableWidgetItem(conf_str))
        # col 4: position
        self.table.setItem(row, 4, QTableWidgetItem(f"({result.x},{result.y}) {result.w}x{result.h}"))
        self.table.scrollToBottom()

    def _on_table_item_hover(self, item):
        """P0-3: 表格内容列hover显示tooltip"""
        if item and item.column() == 2:
            item.setToolTip(item.text())

    def _on_table_context_menu(self, pos):
        """P2-8: 表格右键菜单"""
        item = self.table.itemAt(pos)
        if not item:
            return
        row = item.row()
        from PyQt5.QtWidgets import QMenu
        menu = QMenu()
        act_copy = menu.addAction("📋 复制内容")
        menu.addSeparator()
        act_locate = menu.addAction("🎯 定位到图")
        sel = menu.exec_(self.table.viewport().mapToGlobal(pos))
        if sel == act_copy:
            content = self.table.item(row, 2).text() if self.table.item(row, 2) else ""
            QApplication.clipboard().setText(content)
            self.log(f"已复制: {content}")
        elif sel == act_locate:
            if row < len(self._all_results):
                r = self._all_results[row]
                self.log(f"定位: #{r.idx} {r.type} at ({r.x},{r.y}) {r.w}x{r.h}")

    def export_csv(self):
        if not self._all_results:
            QMessageBox.information(self, "提示", "没有可导出的结果。")
            return
        default_name = f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        path, _ = QFileDialog.getSaveFileName(
            self, "导出CSV", default_name, "CSV Files (*.csv)"
        )
        if not path:
            return
        try:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(["序号", "类型", "内容", "置信度", "X", "Y", "宽", "高", "来源文件"])
                for r in self._all_results:
                    writer.writerow([
                        r.idx, r.type, r.content,
                        f"{r.confidence:.4f}" if isinstance(r.confidence, float) else r.confidence,
                        r.x, r.y, r.w, r.h,
                        self._current_image_path or ""
                    ])
            self.log(f"✅ 已导出 {len(self._all_results)} 条结果到 {path}")
            QMessageBox.information(self, "导出成功", f"已保存到:\n{path}")
        except Exception as e:
            self.log(f"导出失败: {e}", logging.ERROR)
            QMessageBox.critical(self, "导出失败", str(e))

    def clear_all(self):
        self.clear_results()
        self.stacked_image.setCurrentWidget(self.empty_state)
        self.viewer._pixmap = None
        self.viewer.update()
        self.lbl_file.setText("📁 无文件")
        self.lbl_status.setText("⚪ 待机")
        self.lbl_fps.setText("FPS: --")
        self.lbl_count.setText("识别: 0")
        self.lbl_stats.setText("")
        self.log("已清空。")

    def clear_results(self):
        self.table.setRowCount(0)
        self._all_results = []
        self.lbl_count.setText("识别: 0")
        if hasattr(self, 'lbl_count_badge'):
            self.lbl_count_badge.setText("0项")
        if hasattr(self, 'tab_widget'):
            self.tab_widget.setTabText(0, "检测结果 (0项)")

    # P2-9: 拖拽支持
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        files = []
        exts = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif', '.webp'}
        for u in urls:
            p = u.toLocalFile()
            if os.path.splitext(p)[1].lower() in exts:
                files.append(p)
        if files:
            self._process_files(files)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_legend()

    def _position_legend(self):
        if hasattr(self, 'legend_label'):
            x = self.stacked_image.width() - self.legend_label.width() - 10
            y = 10
            self.legend_label.move(x, y)
            self.legend_label.raise_()

    def closeEvent(self, event):
        if self._worker and self._worker.isRunning():
            self._worker.stop()
            self._worker.wait(3000)
        event.accept()


# ─── 入口 ──────────────────────────────────────────────────────────────────────

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Industrial Barcode OCR")

    # 高DPI支持
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
