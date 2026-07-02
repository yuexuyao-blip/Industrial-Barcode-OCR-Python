"""
csv_exporter.py — CSV 导出工具
"""
import csv
from datetime import datetime
from typing import List


def export_results(results: list, filepath: str, source_file: str = "") -> bool:
    """
    将检测结果导出为 CSV。
    results: [DetectionResult, ...]
    返回: 成功 True / 失败 False
    """
    try:
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(["序号","类型","内容","置信度","X","Y","宽","高","来源文件"])
            for r in results:
                writer.writerow(r.to_csv_row(source_file))
        return True
    except Exception:
        return False
