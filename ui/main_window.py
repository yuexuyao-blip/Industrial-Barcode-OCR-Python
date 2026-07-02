"""
main_window.py — 主窗口（组合所有 UI 组件 + 检测逻辑）
"""
import os
import sys
import time
import logging
from datetime import datetime

import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QFileDialog, QMessageBox, QTextEdit, QTabWidget, QLabel,
    QStackedWidget, QMenu, QApplication
)
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal

from config import APP_NAME, APP_VERSION, COLORS, SUPPORTED_EXTENSIONS, SCREENSHOT_OUTPUT_DIR
from core.detector import BarcodeDetector
from core.ocr_engine import OCREngine
from core.annotator import ImageAnnotator
from core.result import DetectionResult
from .title_bar import TitleBar
from .toolbar import ToolBar
from .result_table import ResultTable, TypeBadgeWidget
from .image_viewer import ImageViewer
from .status_bar import StatusBar

logger = logging.getLogger(__name__)


# ─── 浅色工业 HMI QSS ───
LIGHT_QSS = """
QMainWindow, QWidget {
    background-color: #F5F5F7; color: #333333;
    font-family: "Microsoft YaHei", "PingFang SC", "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
}
QToolBar { background-color: #FFFFFF; border: none; border-bottom: 1px solid #E4E7EC; padding: 6px; spacing: 6px; }
QToolButton, QPushButton {
    background-color: transparent; color: #333333;
    border: 1px solid transparent; border-radius: 4px;
    padding: 4px 10px; font-size: 13px; min-height: 26px;
}
QToolButton:hover { background-color: #EEF2FF; border: 1px solid #C7D2FE; color: #0066CC; }
QToolButton:pressed, QToolButton:checked { background-color: #E0F0FF; color: #0066CC; border: 1px solid #93C5FD; }
QToolButton#btnPrimary, QPushButton#btnPrimary {
    background-color: #0066CC; color: #FFFFFF;
    border: 1px solid #0055AA; border-radius: 6px; font-weight: bold;
}
QToolButton#btnPrimary:hover { background-color: #0055AA; }
QToolButton#btnPrimary:pressed { background-color: #004488; }
QTableWidget {
    background-color: #FFFFFF; alternate-background-color: #F7F9FB;
    gridline-color: #E0E0E0; color: #333333;
    selection-background-color: #CCE2F5; selection-color: #003366;
    border: 1px solid #D0D0D0; border-radius: 2px;
}
QTableWidget::item { padding: 4px 8px; border: none; }
QHeaderView::section {
    background-color: #FAFBFC; color: #667085;
    border: none; border-right: 1px solid #E4E7EC;
    border-bottom: 1px solid #E4E7EC;
    padding: 8px 8px; font-weight: bold; font-size: 12px;
}
QTextEdit {
    background-color: #FAFBFC; color: #333333;
    border: 1px solid #D0D0D0; border-radius: 2px;
    font-family: "Consolas", "Menlo", monospace; font-size: 12px;
}
QTabWidget::pane { border: 1px solid #E4E7EC; }
QTabBar::tab { padding: 6px 20px; background: #FAFBFC; color: #667085; border: none; }
QTabBar::tab:selected { background: #FFFFFF; color: #0066CC; border-bottom: 2px solid #0066CC; }
QScrollBar:vertical { background: #F0F0F0; width: 10px; border: none; }
QScrollBar::handle:vertical { background: #C0C5CC; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #0066CC; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: #F0F0F0; height: 10px; border: none; }
QScrollBar::handle:horizontal { background: #C0C5CC; border-radius: 4px; min-width: 30px; }
QScrollBar::handle:horizontal:hover { background: #0066CC; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QLabel#countBadge {
    background-color: #0066CC; color: white;
    border-radius: 9px; padding: 2px 10px;
    font-size: 11px; font-weight: bold;
}
QMenu { background-color: #FFFFFF; border: 1px solid #E4E7EC; border-radius: 6px; padding: 4px; }
QMenu::item { padding: 6px 24px; border-radius: 4px; }
QMenu::item:selected { background-color: #EEF2FF; color: #0066CC; }
QPushButton {
    background-color: #F0F0F0; border: 1px solid #C0C0C0;
    border-radius: 4px; padding: 5px 16px; color: #333333;
}
QPushButton:hover { background-color: #DDE7F0; border-color: #0066CC; }
QPushButton:pressed { background-color: #0066CC; color: white; }
"""


class EmptyStateWidget(QWidget):
    """无图片时显示虚线框 + 拖拽提示"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(400, 300)

    def paintEvent(self, event):
        from PyQt5.QtGui import QPainter, QColor, QPen, QFont
        from PyQt5.QtCore import QRect
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        m = 40
        r = self.rect().adjusted(m, m, -m, -m)
        if r.width() < 20 or r.height() < 20:
            return
        pen = QPen(QColor("#C0C5CC"), 2, Qt.DashLine)
        pen.setDashPattern([8, 4])
        p.setPen(pen)
        p.setBrush(QColor("#FAFBFC"))
        p.drawRoundedRect(r, 12, 12)
        p.setPen(QColor("#666666"))
        f2 = QFont("Microsoft YaHei", 14)
        f2.setBold(True)
        p.setFont(f2)
        p.drawText(r, Qt.AlignCenter, "将图片拖拽到此处")
        f3 = QFont("Microsoft YaHei", 10)
        p.setFont(f3)
        p.setPen(QColor("#999999"))
        p.drawText(r.adjusted(0, 30, 0, 0), Qt.AlignCenter,
                   "支持 PNG / JPG / BMP / TIFF 格式")


class DetectionWorker(QThread):
    """检测线程 — 不直接依赖 UI"""
    results_ready = pyqtSignal(list, object, str)
    error_occurred = pyqtSignal(str)
    progress_update = pyqtSignal(int, int)

    def __init__(self, image_paths, barcode_detector, ocr_engine, ocr_enabled):
        super().__init__()
        self.image_paths = image_paths
        self.barcode_detector = barcode_detector
        self.ocr_engine = ocr_engine
        self.ocr_enabled = ocr_enabled
        self.annotator = ImageAnnotator()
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
                results, annotated = self._process_single(path)
                self.results_ready.emit(results, annotated, path)
            except Exception as e:
                self.error_occurred.emit(f"[{os.path.basename(path)}] {str(e)}")

    def _process_single(self, image_path):
        img = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError(f"无法读取图片: {image_path}")

        idx = 1
        barcode_items = []
        ocr_items = []

        # 条码检测
        if self.barcode_detector and self.barcode_detector.available:
            for r, pts in self.barcode_detector.detect(img):
                r.idx = idx
                idx += 1
                barcode_items.append((r, pts))

        # OCR 检测
        if self.ocr_enabled and self.ocr_engine and self.ocr_engine.available:
            for r, bbox in self.ocr_engine.detect(img):
                r.idx = idx
                idx += 1
                ocr_items.append((r, bbox))

        annotated = self.annotator.annotate_all(img, barcode_items, ocr_items)
        all_results = [r for r, _ in barcode_items] + [r for r, _ in ocr_items]
        return all_results, annotated


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME}  |  Industrial Barcode & OCR System  {APP_VERSION}")
        self.resize(1280, 800)
        self.setMinimumSize(1000, 650)
        self.setAcceptDrops(True)
        self.setStyleSheet(LIGHT_QSS)

        # ── 引擎初始化 ──
        self.barcode_detector = BarcodeDetector()
        self.ocr_engine = OCREngine()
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
        self.log("系统就绪。请打开图片或文件夹进行检测。")

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 标题栏
        self.title_bar = TitleBar()
        root_layout.addWidget(self.title_bar)

        # 工具栏
        self.toolbar = ToolBar()
        root_layout.addWidget(self.toolbar)

        btn_open = self.toolbar.add_primary_button("open", "📂 打开图片", "Ctrl+O")
        btn_open.clicked.connect(self.open_single_image)
        btn_folder = self.toolbar.add_secondary_button("folder", "📁 批量文件夹")
        btn_folder.clicked.connect(self.open_folder)
        self.toolbar.add_separator()
        btn_export = self.toolbar.add_secondary_button("export", "💾 导出CSV")
        btn_export.clicked.connect(self.export_csv)
        btn_clear = self.toolbar.add_secondary_button("clear", "🗑 清空")
        btn_clear.clicked.connect(self.clear_all)
        self.toolbar.add_separator()
        self.btn_ocr = self.toolbar.add_toggle_button("ocr", "OCR开关", checked=True)
        self.btn_ocr.clicked.connect(self.toggle_ocr)

        # 内容区
        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.addWidget(content)

        splitter = QSplitter(Qt.Horizontal)
        content_layout.addWidget(splitter)

        # 左侧：图像区
        self.empty_state = EmptyStateWidget()
        self.viewer = ImageViewer()
        self.stacked_image = QStackedWidget()
        self.stacked_image.addWidget(self.empty_state)
        self.stacked_image.addWidget(self.viewer)
        self.stacked_image.setCurrentWidget(self.empty_state)
        splitter.addWidget(self.stacked_image)

        # 图例
        self.legend_label = QLabel(self.stacked_image)
        self.legend_label.setText("■ 条码/QR  ■ 文字OCR")
        self.legend_label.setStyleSheet(
            "background:rgba(255,255,255,200);padding:4px 8px;"
            "border-radius:4px;font-size:11px;color:#333;"
        )
        self.legend_label.adjustSize()
        self.legend_label.raise_()

        # 右侧：Tab
        self.tab_widget = QTabWidget()
        self.tab_widget.setMinimumWidth(380)

        # Tab1: 结果
        result_tab = QWidget()
        result_layout = QVBoxLayout(result_tab)
        result_layout.setContentsMargins(0, 0, 0, 0)

        header_layout = QHBoxLayout()
        lbl_title = QLabel("检测结果")
        lbl_title.setStyleSheet("font-weight:bold;font-size:14px;padding:8px 8px 4px 8px;")
        self.lbl_count_badge = QLabel("0项")
        self.lbl_count_badge.setObjectName("countBadge")
        self.lbl_count_badge.setAlignment(Qt.AlignCenter)
        self.lbl_count_badge.setFixedSize(50, 22)
        header_layout.addWidget(lbl_title)
        header_layout.addWidget(self.lbl_count_badge)
        header_layout.addStretch()
        result_layout.addLayout(header_layout)

        self.table = ResultTable()
        result_layout.addWidget(self.table)
        self.tab_widget.addTab(result_tab, "检测结果 (0项)")

        # Tab2: 日志
        self.log_widget = QTextEdit()
        self.log_widget.setReadOnly(True)
        self.tab_widget.addTab(self.log_widget, "日志")

        splitter.addWidget(self.tab_widget)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([845, 435])
        splitter.setHandleWidth(1)

        # 状态栏
        self.status_bar = StatusBar()
        self.setStatusBar(self.status_bar)

    def log(self, msg, level=logging.INFO):
        timestamp = datetime.now().strftime("%H:%M:%S")
        color_map = {"DEBUG":"#888","INFO":"#333","WARNING":"#CC7A00","ERROR":"#CC0000"}
        color = color_map.get(logging.getLevelName(level), "#333")
        self.log_widget.append(
            f'<span style="color:{color};font-family:Consolas,monospace;font-size:12px;">'
            f'[{timestamp}] {msg}</span>'
        )

    def toggle_ocr(self, checked):
        self._ocr_enabled = checked
        self.log(f"OCR {'已启用' if checked else '已禁用'}")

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
        files = sorted([
            os.path.join(folder, f) for f in os.listdir(folder)
            if os.path.splitext(f)[1].lower() in SUPPORTED_EXTENSIONS
        ])
        if not files:
            QMessageBox.information(self, "提示", "所选文件夹中没有图片文件。")
            return
        self.log(f"批量模式: 找到 {len(files)} 张图片")
        self._process_files(files)

    def _process_files(self, file_list):
        if self._worker and self._worker.isRunning():
            self._worker.stop()
            self._worker.wait()
        self.clear_results()
        self.status_bar.set_status("🔄 处理中...")
        self._file_index = 0
        self._total_files = len(file_list)
        self._total_success = 0
        self._total_fail = 0
        self._t_start = time.time()

        self._worker = DetectionWorker(
            file_list, self.barcode_detector,
            self.ocr_engine if self._ocr_enabled else None,
            self._ocr_enabled
        )
        self._worker.results_ready.connect(self.on_results_ready)
        self._worker.error_occurred.connect(lambda msg: self.log(msg, logging.ERROR))
        self._worker.progress_update.connect(
            lambda c, t: self.status_bar.set_status(f"🔄 处理中 ({c}/{t})")
        )
        self._worker.start()

    def on_results_ready(self, results, annotated_img, filepath):
        self._file_index += 1
        if filepath:
            self.status_bar.set_file(f"📁 {os.path.basename(filepath)}")
            self._current_image_path = filepath

        self.stacked_image.setCurrentWidget(self.viewer)
        self.viewer.set_image(annotated_img)

        for r in results:
            self.table.add_result(r)
            self._all_results.append(r)

        if results:
            self._total_success += 1
        else:
            self._total_fail += 1

        total = len(self._all_results)
        self.lbl_count_badge.setText(f"{total}项")
        self.tab_widget.setTabText(0, f"检测结果 ({total}项)")
        self.log(f"  [{os.path.basename(filepath)}] → 检测到 {len(results)} 个目标")

        if self._file_index >= self._total_files:
            elapsed = time.time() - self._t_start
            fps = self._total_files / elapsed if elapsed > 0 else 0
            rate = self._total_success / self._total_files * 100 if self._total_files else 0
            self.status_bar.set_status("✅ 完成")
            self.status_bar.set_info(
                f"FPS:{fps:.1f} 识别:{len(self._all_results)} "
                f"总计:{self._total_files} 成功:{self._total_success} "
                f"识别率:{rate:.1f}% 耗时:{elapsed:.2f}s"
            )
            self.log(
                f"━━━ 完成: 共{self._total_files}张, "
                f"成功{self._total_success}, 识别率{rate:.1f}%, "
                f"耗时{elapsed:.2f}s ━━━"
            )

    def export_csv(self):
        if not self._all_results:
            QMessageBox.information(self, "提示", "没有可导出的结果。")
            return
        default_name = f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        path, _ = QFileDialog.getSaveFileName(self, "导出CSV", default_name, "CSV Files (*.csv)")
        if not path:
            return
        try:
            import csv
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(["序号","类型","内容","置信度","X","Y","宽","高","来源文件"])
                for r in self._all_results:
                    writer.writerow(r.to_csv_row(self._current_image_path or ""))
            self.log(f"已导出 {len(self._all_results)} 条结果到 {path}")
        except Exception as e:
            self.log(f"导出失败: {e}", logging.ERROR)

    def clear_all(self):
        self.clear_results()
        self.stacked_image.setCurrentWidget(self.empty_state)
        self.viewer.clear_image()
        self.status_bar.reset()
        self.log("已清空")

    def clear_results(self):
        self.table.setRowCount(0)
        self._all_results = []
        self.lbl_count_badge.setText("0项")
        self.tab_widget.setTabText(0, "检测结果 (0项)")

    # 拖拽
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        files = [u.toLocalFile() for u in urls
                 if os.path.splitext(u.toLocalFile())[1].lower() in SUPPORTED_EXTENSIONS]
        if files:
            self._process_files(files)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'legend_label'):
            x = self.stacked_image.width() - self.legend_label.width() - 10
            self.legend_label.move(x, 10)
            self.legend_label.raise_()

    def load_and_process(self, path):
        self._process_files([path])

    def closeEvent(self, event):
        if self._worker and self._worker.isRunning():
            self._worker.stop()
            self._worker.wait(3000)
        event.accept()
