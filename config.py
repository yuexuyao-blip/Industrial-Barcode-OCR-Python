"""
config.py — 集中管理所有配置常量
V2.0 模块化版本
"""

# ─── 版本 ───
APP_VERSION = "V2.0"
APP_NAME = "工业读码识别系统"

# ─── 颜色方案 ───
COLORS = {
    # 标题栏渐变
    "title_gradient_start": "#0c1e3e",
    "title_gradient_mid":   "#1a3a6b",
    "title_gradient_end":   "#2563eb",
    # 检测框颜色 (BGR for OpenCV)
    "barcode_box":    (0, 130, 204),
    "barcode_fill":   (0, 130, 204),
    "ocr_box":        (0, 200, 0),
    "ocr_fill":       (0, 200, 0),
    "ocr_label_bg":   (204, 110, 0),
    # Badge 颜色
    "badge_qr_bg":      "#E0F0FF",
    "badge_qr_bar":     "#0066CC",
    "badge_barcode_bg": "#FFF4E6",
    "badge_barcode_bar":"#EA8C00",
    "badge_ocr_bg":     "#E8F5E9",
    "badge_ocr_bar":    "#00A000",
}

# ─── 置信度阈值 ───
OCR_CONFIDENCE_THRESHOLD = 0.5
BARCODE_QUALITY_DEFAULT = 0.95

# ─── OCR 配置 ───
OCR_LANGUAGES = ['ch_sim', 'en']
OCR_USE_GPU = False

# ─── 支持的图片格式 ───
SUPPORTED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif', '.webp'}

# ─── 截图输出 ───
SCREENSHOT_OUTPUT_DIR = "/tmp"

# ─── 表格配置 ───
TABLE_COLUMNS = ["序号", "类型", "内容", "置信度", "位置坐标"]
TABLE_ROW_HEIGHT = 36
TABLE_COL_WIDTHS = {0: 50, 1: 130, 3: 80, 4: 140}
