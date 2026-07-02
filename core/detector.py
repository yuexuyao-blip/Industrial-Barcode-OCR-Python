"""
detector.py — 条码/QR/DM 检测引擎 (pyzbar + pylibdmtx)
可扩展设计：新增检测器只需在 _detect_* 方法中添加
"""
import logging
from typing import List, Tuple
import cv2
import numpy as np

from .result import DetectionResult
from config import BARCODE_QUALITY_DEFAULT

logger = logging.getLogger(__name__)


class BarcodeDetector:
    """条码/二维码检测器 — 可扩展"""

    def __init__(self):
        self._available = False
        try:
            from pyzbar.pyzbar import decode
            self._available = True
            logger.info("pyzbar 初始化成功")
        except ImportError:
            logger.warning("pyzbar 不可用，条码检测将跳过")

    @property
    def available(self) -> bool:
        return self._available

    def detect(self, img: np.ndarray) -> List[Tuple[DetectionResult, list]]:
        """
        检测图片中的条码/QR码。
        返回: [(result, polygon_points), ...]
        """
        if not self._available:
            return []
        results = []
        try:
            from pyzbar.pyzbar import decode
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            barcodes = decode(gray)
            for bc in barcodes:
                det_type = "QR_CODE" if bc.type == "QRCODE" else f"BARCODE({bc.type})"
                r = DetectionResult(
                    idx=0,  # 由调用者分配
                    type=det_type,
                    content=bc.data.decode("utf-8", errors="replace"),
                    confidence=bc.quality / 100.0 if bc.quality else BARCODE_QUALITY_DEFAULT,
                    x=bc.rect.left,
                    y=bc.rect.top,
                    w=bc.rect.width,
                    h=bc.rect.height,
                )
                pts = [(p.x, p.y) for p in bc.polygon]
                results.append((r, pts))
        except Exception as e:
            logger.error(f"条码检测异常: {e}")
        return results
