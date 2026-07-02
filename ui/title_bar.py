"""
title_bar.py — 蓝色渐变标题栏组件
"""
from PyQt5.QtWidgets import QLabel
from config import APP_NAME, APP_VERSION, COLORS


class TitleBar(QLabel):
    """蓝色渐变标题栏"""

    def __init__(self, parent=None):
        super().__init__(parent)
        title = f"  {APP_NAME} {APP_VERSION}"
        self.setText(title)
        self.setFixedHeight(36)
        c = COLORS
        self.setStyleSheet(
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:0,"
            f"stop:0 {c['title_gradient_start']},"
            f"stop:0.5 {c['title_gradient_mid']},"
            f"stop:1 {c['title_gradient_end']});"
            f"color:white;font-weight:bold;font-size:15px;padding-left:10px;"
        )
