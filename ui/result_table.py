"""
result_table.py — 结果表格 + 色条 Badge + Delegate
"""
from PyQt5.QtWidgets import (
    QTableWidget, QTableWidgetItem, QHeaderView, QWidget, QMenu
)
from PyQt5.QtGui import QPainter, QColor, QFont, QPainterPath, QFontMetrics
from PyQt5.QtCore import Qt, QRect
from config import COLORS, TABLE_COLUMNS, TABLE_ROW_HEIGHT, TABLE_COL_WIDTHS


class TypeBadgeWidget(QWidget):
    """表格类型列色条 badge: QR=蓝, Barcode=橙, OCR=绿"""
    STYLE_MAP = {
        "QR":       ("#E0F0FF", "#0066CC", "QR Code"),
        "BARCODE":  ("#FFF4E6", "#EA8C00", "Barcode"),
        "OCR":      ("#E8F5E9", "#00A000", "OCR Text"),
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


class ResultTable(QTableWidget):
    """检测结果表格"""

    def __init__(self, parent=None):
        super().__init__(0, 5, parent)
        self.setHorizontalHeaderLabels(TABLE_COLUMNS)
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Fixed)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Fixed)
        header.setSectionResizeMode(4, QHeaderView.Fixed)
        for col, width in TABLE_COL_WIDTHS.items():
            self.setColumnWidth(col, width)
        self.setAlternatingRowColors(True)
        self.verticalHeader().setDefaultSectionSize(TABLE_ROW_HEIGHT)
        self.verticalHeader().setVisible(False)
        self.setSelectionBehavior(QTableWidget.SelectRows)
        self.setEditTriggers(QTableWidget.NoEditTriggers)
        self.setMouseTracking(True)

    def add_result(self, result):
        """添加一行检测结果"""
        row = self.rowCount()
        self.insertRow(row)
        self.setItem(row, 0, QTableWidgetItem(str(result.idx)))
        badge = TypeBadgeWidget(result.type)
        self.setCellWidget(row, 1, badge)
        content_item = QTableWidgetItem(result.content)
        content_item.setToolTip(result.content)
        self.setItem(row, 2, content_item)
        conf_str = f"{result.confidence:.2%}" if isinstance(result.confidence, float) else str(result.confidence)
        self.setItem(row, 3, QTableWidgetItem(conf_str))
        self.setItem(row, 4, QTableWidgetItem(f"({result.x},{result.y}) {result.w}x{result.h}"))
        self.scrollToBottom()
