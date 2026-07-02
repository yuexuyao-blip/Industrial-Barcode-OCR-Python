#!/usr/bin/env python3
"""
main.py — 工业读码识别系统 V2.0 入口
模块化版本
"""
import sys
import os

# 将项目根目录加入 sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QTimer
from config import APP_NAME, APP_VERSION, SCREENSHOT_OUTPUT_DIR


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName(f"{APP_NAME} {APP_VERSION}")

    from ui.main_window import MainWindow
    window = MainWindow()
    window.show()

    # ── 命令行参数解析 ──
    screenshot = False
    img_path = ""
    for i in range(1, len(sys.argv)):
        arg = sys.argv[i]
        if arg == "--screenshot":
            screenshot = True
        elif not arg.startswith("-"):
            img_path = arg

    if img_path:
        QTimer.singleShot(1000, lambda: window.load_and_process(img_path))

    if screenshot:
        def take_shot():
            pix = window.grab()
            out = os.path.join(SCREENSHOT_OUTPUT_DIR, "pyqt_v2_screenshot.png")
            pix.save(out)
            print(f"Screenshot saved: {out}")
            app.quit()
        QTimer.singleShot(5000, take_shot)

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
