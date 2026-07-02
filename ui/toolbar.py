"""
toolbar.py — 工具栏组件（主按钮 + 次按钮分级）
"""
from PyQt5.QtWidgets import (
    QFrame, QHBoxLayout, QToolButton, QPushButton
)


class ToolBar(QFrame):
    """自定义工具栏 — 用 QFrame 代替 QToolBar"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(36)
        self.setObjectName("toolbar")
        self.setStyleSheet(
            "QFrame#toolbar{background:#FFFFFF;border-bottom:1px solid #E4E7EC;}"
        )
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(8, 2, 8, 2)
        self.layout.setSpacing(2)
        self._buttons = {}

    def add_primary_button(self, key, text, tooltip="", shortcut=""):
        """添加主按钮（蓝色实心）"""
        btn = QToolButton()
        btn.setObjectName("btnPrimary")
        btn.setText(text)
        if tooltip:
            btn.setToolTip(tooltip)
        if shortcut:
            btn.setShortcut(shortcut)
        self.layout.addWidget(btn)
        self._buttons[key] = btn
        return btn

    def add_secondary_button(self, key, text, tooltip="", checkable=False):
        """添加次按钮"""
        btn = QToolButton()
        btn.setText(text)
        if tooltip:
            btn.setToolTip(tooltip)
        if checkable:
            btn.setCheckable(True)
        self.layout.addWidget(btn)
        self._buttons[key] = btn
        return btn

    def add_toggle_button(self, key, text, tooltip="", checked=True):
        """添加开关按钮（用 QPushButton）"""
        btn = QPushButton(text)
        btn.setCheckable(True)
        btn.setChecked(checked)
        if tooltip:
            btn.setToolTip(tooltip)
        self.layout.addWidget(btn)
        self._buttons[key] = btn
        return btn

    def add_separator(self):
        """添加分隔线"""
        sep = QFrame()
        sep.setFixedWidth(1)
        sep.setStyleSheet('background:#E4E7EC;')
        self.layout.addWidget(sep)

    def add_stretch(self):
        self.layout.addStretch()
