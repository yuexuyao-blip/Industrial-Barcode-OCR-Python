"""
status_bar.py — 状态栏组件（等宽字体 + 耗时统计）
"""
from PyQt5.QtWidgets import QStatusBar, QLabel
from PyQt5.QtGui import QFont


MONACO_FONT = "Monaco, Consolas, Menlo, monospace"


class StatusBar(QStatusBar):
    """状态栏 — 等宽字体显示统计信息"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(
            f"QStatusBar{{background:#FFFFFF;border-top:1px solid #E4E7EC;color:#1A1A2E;}}"
            f"QStatusBar QLabel{{padding:2px 12px;color:#1A1A2E;"
            f"font-family:{MONACO_FONT};font-size:12px;}}"
        )

        self.lbl_file = QLabel("无文件")
        self.lbl_status = QLabel("就绪")
        self.lbl_info = QLabel("")

        self.addWidget(self.lbl_file)
        self.addWidget(self.lbl_status)
        self.addPermanentWidget(self.lbl_info)

    def set_file(self, filename):
        self.lbl_file.setText(filename)

    def set_status(self, text):
        self.lbl_status.setText(text)

    def set_info(self, text):
        self.lbl_info.setText(text)

    def reset(self):
        self.lbl_file.setText("无文件")
        self.lbl_status.setText("就绪")
        self.lbl_info.setText("")
