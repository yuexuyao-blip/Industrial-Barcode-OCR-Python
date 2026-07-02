"""
image_viewer.py — 图像显示区（QLabel + QScrollArea 安全版）
"""
import cv2
import numpy as np
from PyQt5.QtWidgets import QLabel, QScrollArea
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtCore import Qt


class ImageViewer(QLabel):
    """安全的图像显示控件 — 基于 QLabel，无自定义 paintEvent"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(400, 300)
        self.setText("请打开图片...")
        self.setStyleSheet("color:#999;font-size:16px;background:#F0F0F2;")
        self._pixmap = None

    def set_image(self, cv_img):
        """从 OpenCV 图像设置显示"""
        rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        bytes_per_line = ch * w
        q_img = QImage(rgb.data, w, h, bytes_per_line, QImage.Format_RGB888).copy()
        self._pixmap = QPixmap.fromImage(q_img)
        self._update_display()

    def set_pixmap_directly(self, pixmap):
        self._pixmap = pixmap
        self._update_display()

    def clear_image(self):
        self._pixmap = None
        self.setPixmap(QPixmap())
        self.setText("请打开图片...")

    def resizeEvent(self, event):
        self._update_display()
        super().resizeEvent(event)

    def _update_display(self):
        if self._pixmap and not self._pixmap.isNull():
            self.setStyleSheet("")
            scaled = self._pixmap.scaled(
                self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            super().setPixmap(scaled)
