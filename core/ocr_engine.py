"""
ocr_engine.py — OCR 文字识别引擎 (easyocr)
"""
import logging
from typing import List, Tuple
import cv2
import numpy as np

from .result import DetectionResult
from config import OCR_LANGUAGES, OCR_USE_GPU, OCR_CONFIDENCE_THRESHOLD

logger = logging.getLogger(__name__)


class OCREngine:
    """OCR 引擎 — 懒加载"""

    def __init__(self):
        self._reader = None
        self._available = False
        try:
            import easyocr
            self._available = True
        except ImportError:
            logger.warning("easyocr 不可用")

    @property
    def available(self) -> bool:
        return self._available

    def ensure_loaded(self) -> bool:
        """懒加载 OCR 模型"""
        if self._reader is not None:
            return True
        if not self._available:
            return False
        try:
            import easyocr
            logger.info("正在初始化 EasyOCR 引擎...")
            self._reader = easyocr.Reader(OCR_LANGUAGES, gpu=OCR_USE_GPU, verbose=False)
            logger.info("EasyOCR 引擎就绪")
            return True
        except Exception as e:
            logger.error(f"EasyOCR 初始化失败: {e}")
            return False

    def detect(self, img: np.ndarray) -> List[Tuple[DetectionResult, tuple]]:
        """
        OCR 文字检测。
        返回: [(result, (top_left, bottom_right)), ...]
        """
        if not self.ensure_loaded():
            return []
        results = []
        try:
            ocr_results = self._reader.readtext(img)
            for (bbox, text, conf) in ocr_results:
                if conf < OCR_CONFIDENCE_THRESHOLD:
                    continue
                tl = tuple(map(int, bbox[0]))
                br = tuple(map(int, bbox[2]))
                r = DetectionResult(
                    idx=0,
                    type="OCR_TEXT",
                    content=text.strip(),
                    confidence=float(conf),
                    x=tl[0],
                    y=tl[1],
                    w=br[0] - tl[0],
                    h=br[1] - tl[1],
                )
                results.append((r, (tl, br)))
        except Exception as e:
            logger.error(f"OCR 检测异常: {e}")
        return results
