#!/usr/bin/env python3
"""生成测试图片：QR码、条形码、文字标签"""

import os
import sys

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def gen_qr(save_path):
    import qrcode
    qr = qrcode.QRCode(version=3, error_correction=qrcode.constants.ERROR_CORRECT_M,
                        box_size=15, border=4)
    qr.add_data("https://example.com/SN/A001-2026/LOT0042")
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(save_path)
    print(f"✅ QR码已保存: {save_path}")

def gen_barcode(save_path):
    import barcode
    from barcode.writer import ImageWriter
    code = barcode.get("code128", "LOT0042-A001-2026", writer=ImageWriter())
    img = code.render(writer_options={"module_width": 0.4, "module_height": 20, "quiet_zone": 6})
    img.save(save_path)
    print(f"✅ 条形码已保存: {save_path}")

def gen_text_label(save_path):
    from PIL import Image, ImageDraw, ImageFont
    import textwrap
    
    width, height = 800, 400
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    lines = [
        "SN:A001-2026",
        "Date:2026-06-27",
        "Batch:LOT0042",
    ]
    
    y = 40
    for line in lines:
        draw.text((50, y), line, fill='black', font=None)
        y += 60
    
    # 画一个边框
    draw.rectangle([(10, 10), (width-10, height-10)], outline='black', width=3)
    img.save(save_path)
    print(f"✅ 文字标签已保存: {save_path}")

def gen_combined(save_path):
    """生成一张包含QR码+文字的综合测试图"""
    import qrcode
    from PIL import Image, ImageDraw
    import io
    
    width, height = 1000, 600
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # 左侧放QR码
    qr = qrcode.QRCode(version=2, box_size=8, border=2)
    qr.add_data("PRODUCT:BICC-2026 SN:A001 BATCH:LOT0042")
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white")
    qr_img = qr_img.resize((250, 250))
    img.paste(qr_img, (50, 150))
    
    # 右侧放文字
    lines = [
        "SN:A001-2026",
        "Date:2026-06-27", 
        "Batch:LOT0042",
    ]
    y = 180
    for line in lines:
        draw.text((400, y), line, fill='black')
        y += 40
    
    # 顶部标题
    draw.text((300, 50), "QUALITY CERTIFICATE", fill='black')
    draw.text((280, 90), "Beijing Institute Of Graphic Comm.", fill='gray')
    
    # 边框
    draw.rectangle([(5, 5), (width-5, height-5)], outline='black', width=4)
    
    img.save(save_path)
    print(f"✅ 综合测试图已保存: {save_path}")

if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(__file__), "test_images")
    ensure_dir(out_dir)
    
    try:
        gen_qr(os.path.join(out_dir, "qr_test.png"))
    except ImportError:
        print("⚠ 请先安装 qrcode: pip install qrcode")
    
    try:
        gen_barcode(os.path.join(out_dir, "barcode_test.png"))
    except ImportError:
        print("⚠ 请先安装 python-barcode: pip install python-barcode")
    
    try:
        gen_text_label(os.path.join(out_dir, "text_label.png"))
    except ImportError:
        print("⚠ 请先安装 pillow: pip install pillow")
    
    try:
        gen_combined(os.path.join(out_dir, "combined_test.png"))
    except Exception as e:
        print(f"⚠ 综合图生成失败: {e}")
    
    print("\n测试图片生成完成！")
