#!/usr/bin/env python3
"""
run_tests.py — V2.0 语法和模块导入测试
"""
import sys
import os
import py_compile

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

def test_syntax():
    """测试所有 .py 文件语法"""
    print("=== 语法检查 ===")
    files = []
    for root, dirs, fns in os.walk(PROJECT_ROOT):
        if '__pycache__' in root:
            continue
        for f in fns:
            if f.endswith('.py'):
                files.append(os.path.join(root, f))
    
    all_ok = True
    for f in sorted(files):
        rel = os.path.relpath(f, PROJECT_ROOT)
        try:
            py_compile.compile(f, doraise=True)
            print(f"  OK: {rel}")
        except py_compile.PyCompileError as e:
            print(f"  FAIL: {rel} — {e}")
            all_ok = False
    return all_ok

def test_imports():
    """测试模块导入"""
    print("\n=== 模块导入检查 ===")
    modules = [
        'config',
        'core.result',
        'core.detector',
        'core.ocr_engine',
        'core.annotator',
        'utils.csv_exporter',
    ]
    all_ok = True
    for mod in modules:
        try:
            __import__(mod)
            print(f"  OK: {mod}")
        except Exception as e:
            print(f"  FAIL: {mod} — {e}")
            all_ok = False
    return all_ok

def test_result_model():
    """测试数据模型"""
    print("\n=== 数据模型测试 ===")
    from core.result import DetectionResult
    r = DetectionResult(1, "QR_CODE", "test data", 0.95, 10, 20, 30, 40)
    row = r.to_table_row()
    assert len(row) == 5
    csv = r.to_csv_row("test.png")
    assert len(csv) == 9
    print("  OK: DetectionResult")
    return True

if __name__ == "__main__":
    ok1 = test_syntax()
    ok2 = test_imports()
    ok3 = test_result_model()
    print(f"\n{'='*40}")
    if ok1 and ok2 and ok3:
        print("ALL TESTS PASSED")
        sys.exit(0)
    else:
        print("SOME TESTS FAILED")
        sys.exit(1)
