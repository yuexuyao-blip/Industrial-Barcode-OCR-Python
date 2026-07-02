"""
annotator.py — 图像标注（框 + 置信度 + 颜色编码）
"""
import cv2
import numpy as np
from typing import List

from .result import DetectionResult
from config import COLORS


class ImageAnnotator:
    """在图像上绘制检测标注"""

    def __init__(self):
        self.barcode_color = COLORS["barcode_box"]
        self.ocr_color = COLORS["ocr_box"]
        self.ocr_label_bg = COLORS["ocr_label_bg"]

    def annotate_barcode(self, img: np.ndarray, result: DetectionResult, polygon_pts: list) -> np.ndarray:
        """标注条码/QR码"""
        pts_arr = np.array(polygon_pts, dtype=np.int32)
        overlay = img.copy()
        cv2.fillPoly(overlay, [pts_arr], self.barcode_color)
        cv2.addWeighted(overlay, 0.2, img, 0.8, 0, img)
        cv2.polylines(img, [pts_arr], True, self.barcode_color, 3)

        label = f"#{result.idx} {result.type}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(img,
                      (result.x, result.y - th - 8),
                      (result.x + tw + 6, result.y),
                      self.barcode_color, -1)
        cv2.putText(img, label, (result.x + 3, result.y - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        return img

    def annotate_ocr(self, img: np.ndarray, result: DetectionResult,
                     tl: tuple, br: tuple) -> np.ndarray:
        """标注 OCR 文字"""
        overlay = img.copy()
        cv2.rectangle(overlay, tl, br, self.ocr_color, -1)
        cv2.addWeighted(overlay, 0.2, img, 0.8, 0, img)
        cv2.rectangle(img, tl, br, self.ocr_color, 2)

        label = f"#{result.idx} OCR {result.content[:20]}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
        cv2.rectangle(img,
                      (tl[0], tl[1] - th - 8),
                      (tl[0] + tw + 6, tl[1]),
                      self.ocr_label_bg, -1)
        cv2.putText(img, label, (tl[0] + 3, tl[1] - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        return img

    def annotate_all(self, img: np.ndarray, barcode_items: list, ocr_items: list) -> np.ndarray:
        """批量标注"""
        annotated = img.copy()
        for result, pts in barcode_items:
            annotated = self.annotate_barcode(annotated, result, pts)
        for result, (tl, br) in ocr_items:
            annotated = self.annotate_ocr(annotated, result, tl, br)
        return annotated
