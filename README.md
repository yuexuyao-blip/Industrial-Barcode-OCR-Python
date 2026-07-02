# Industrial Barcode & OCR System — Python PyQt5

工业产品级读码识别系统，支持QR码/一维码/DataMatrix/OCR文字识别。

## 截图
![多码识别](screenshots/multi_codes.png)
![OCR识别](screenshots/ocr_text.png)

## 安装
```bash
pip install opencv-python pyqt5 pyzbar pylibdmtx easyocr pillow numpy
python3 main.py
```

## 功能
- QR/Code128/Code39/EAN13/DataMatrix检测
- OCR文字识别（EasyOCR）
- 置信度颜色编码
- Tab标签页 + 操作缓存 + 坐标追踪
- CSV导出 + 拖拽支持

## License
MIT
