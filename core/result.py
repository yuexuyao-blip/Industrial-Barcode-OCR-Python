"""
result.py — DetectionResult 数据模型
"""
from dataclasses import dataclass


@dataclass
class DetectionResult:
    """单个检测结果"""
    idx: int
    type: str
    content: str
    confidence: float
    x: int
    y: int
    w: int
    h: int

    def to_table_row(self) -> list:
        """转换为表格行"""
        return [
            str(self.idx),
            self.type,
            self.content,
            f"{self.confidence:.2%}" if isinstance(self.confidence, float) else str(self.confidence),
            f"({self.x},{self.y}) {self.w}x{self.h}"
        ]

    def to_csv_row(self, source_file: str = "") -> list:
        """转换为 CSV 行"""
        return [
            self.idx, self.type, self.content,
            f"{self.confidence:.4f}" if isinstance(self.confidence, float) else self.confidence,
            self.x, self.y, self.w, self.h,
            source_file
        ]
