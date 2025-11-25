#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试函数详情对话框的函数调用功能
===========================
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tkinter as tk
from tkinter import ttk

# 导入必要的类
from core.types import FunctionInfo, Parameter, DataType, FunctionType
from gui.dialogs.function_details import FunctionDetailsDialog
from platforms.types import Platform


class MockDecompiler:
    """模拟反编译器类用于测试"""
    def __init__(self):
        self.current_file = "I:/Tools/lib/armeabi-v7a/libgame.so"
        self.disassembler = None
    
    def analyze_file(self, file_path):
        return {
            'format': 'elf',
            'architecture': 'arm'
        }
    
    def extract_code_sections(self, file_path):
        return []


def create_test_function_exported():
    """创建一个导出的测试函数"""
    params = [
        Parameter(name="x", data_type=DataType.INT, size=4, type_string="int"),
        Parameter(name="y", data_type=DataType.INT, size=4, type_string="int"),
    ]
    
    return FunctionInfo(
        name="add",
        mangled_name="_Z3addii",
        address=0x1000,
        size=32,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=params,
        calling_convention="cdecl",
        is_exported=True,
        is_imported=False,
        calls=set(),
        called_by=set(),
        assembly_code="",
        c_code=""
    )


def create_test_function_complex():
    """创建一个复杂的测试函数"""
    params = [
        Parameter(name="str", data_type=DataType.POINTER, size=8, type_string="const char*"),
        Parameter(name="count", data_type=DataType.INT, size=4, type_string="int"),
        Parameter(name="flag", data_type=DataType.INT, size=1, type_string="bool"),
        Parameter(name="value", data_type=DataType.DOUBLE, size=8, type_string="double"),
    ]
    
    return FunctionInfo(
        name="process_data",
        mangled_name="_Z12process_dataPKcibd",
        address=0x2000,
        size=128,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=params,
        calling_convention="cdecl",
        is_exported=True,
        is_imported=False,
        calls={"malloc", "free", "printf"},
        called_by={"main"},
        assembly_code="",
        c_code=""
    )


def create_test_function_internal():
    """创建一个内部函数(不导出)"""
    params = [
        Parameter(name="data", data_type=DataType.POINTER, size=8, type_string="void*"),
    ]
    
    return FunctionInfo(
        name="internal_helper",
        mangled_name="_ZL15internal_helperPv",
        address=0x3000,
        size=64,
        function_type=FunctionType.STATIC,
        return_type=DataType.VOID,
        parameters=params,
        calling_convention="cdecl",
        is_exported=False,
        is_imported=False,
        calls=set(),
        called_by={"process_data"},
        assembly_code="",
        c_code=""
    )


def create_test_function_no_params():
    """创建一个无参数的测试函数"""
    return FunctionInfo(
        name="get_version",
        mangled_name="_Z11get_versionv",
        address=0x4000,
        size=16,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=[],
        calling_convention="cdecl",
        is_exported=True,
        is_imported=False,
        calls=set(),
        called_by=set(),
        assembly_code="",
        c_code=""
    )


def test_function_details_dialog():
    """测试函数详情对话框"""
    root = tk.Tk()
    root.title("函数详情测试")
    root.geometry("800x600")
    
    # 创建模拟的反编译器
    decompiler = MockDecompiler()
    
    # 创建主界面
    main_frame = ttk.Frame(root, padding=20)
    main_frame.pack(fill=tk.BOTH, expand=True)
    
    ttk.Label(main_frame, text="函数详情对话框测试", 
             font=("Arial", 16, "bold")).pack(pady=10)
    
    ttk.Label(main_frame, text="选择一个测试函数查看详情:", 
             font=("Arial", 10)).pack(pady=5)
    
    # 测试函数列表
    test_functions = [
        ("简单加法函数 (导出)", create_test_function_exported()),
        ("复杂数据处理函数 (导出, 多参数)", create_test_function_complex()),
        ("内部辅助函数 (不导出)", create_test_function_internal()),
        ("无参数函数 (导出)", create_test_function_no_params()),
    ]
    
    # 创建按钮
    button_frame = ttk.Frame(main_frame)
    button_frame.pack(pady=20, fill=tk.BOTH, expand=True)
    
    for i, (desc, func) in enumerate(test_functions):
        btn_text = f"{i+1}. {desc}\n   {func.name}({', '.join([p.name for p in func.parameters])})"
        
        def show_details(f=func):
            # 创建并显示对话框
            dialog = FunctionDetailsDialog(root, f, {}, decompiler)
            dialog.show()
        
        btn = ttk.Button(button_frame, text=btn_text, command=show_details)
        btn.pack(pady=5, fill=tk.X)
    
    # 说明信息
    info_frame = ttk.LabelFrame(main_frame, text="功能说明", padding=10)
    info_frame.pack(pady=10, fill=tk.BOTH)
    
    info_text = """
函数调用功能特性:

1. 参数输入界面
   - 自动识别参数类型
   - 提供默认值建议
   - 支持多种数据类型 (int, float, string, bool, pointer等)

2. 函数调用执行
   - 导出函数: 可以动态调用并获取真实返回值
   - 内部函数: 显示模拟模式,提供函数信息
   - 无参数函数: 直接调用无需输入

3. 结果展示
   - 显示输入参数
   - 显示执行过程
   - 显示返回值
   - 错误处理和提示

4. 辅助功能
   - 重置参数: 恢复到默认值
   - 加载示例: 快速填入测试数据
   - 分页显示: 输入/输出分离

测试说明:
- 点击上方按钮查看不同类型函数的详情
- 切换到 "Function Call" 选项卡测试调用功能
- 尝试修改参数值并执行调用
"""
    
    info_label = tk.Text(info_frame, wrap=tk.WORD, height=20, font=("Consolas", 9))
    info_label.insert(1.0, info_text)
    info_label.config(state=tk.DISABLED)
    info_label.pack(fill=tk.BOTH, expand=True)
    
    # 退出按钮
    ttk.Button(main_frame, text="退出", command=root.quit).pack(pady=10)
    
    root.mainloop()


if __name__ == "__main__":
    print("=" * 70)
    print("函数详情对话框 - 函数调用功能测试")
    print("=" * 70)
    print()
    print("启动图形界面...")
    print()
    
    test_function_details_dialog()
