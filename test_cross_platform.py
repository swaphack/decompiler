#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
跨平台兼容性测试
===============

测试在Windows上加载ARM Linux SO文件时的错误处理
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.functions.functions_call import FunctionCaller, FunctionCallError
from core.types import FunctionInfo, Parameter, DataType, FunctionType
from platforms.types import Architecture


def test_cross_platform_error():
    """测试跨平台错误处理"""
    print("=" * 80)
    print("跨平台兼容性测试")
    print("=" * 80)
    
    so_file = "I:/Tools/lib/armeabi-v7a/libgame.so"
    
    print(f"\n测试文件: {so_file}")
    print(f"当前平台: {sys.platform}")
    print(f"文件类型: ARM Linux SO")
    print()
    
    # 创建示例函数信息
    func_info = FunctionInfo(
        name="test_function",
        mangled_name="test_function",
        address=0x1000,
        size=100,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=[
            Parameter(name="a", data_type=DataType.INT, size=4, type_string="int"),
            Parameter(name="b", data_type=DataType.INT, size=4, type_string="int"),
        ],
        calling_convention="AAPCS"
    )
    
    print("尝试加载跨平台库...")
    print("-" * 80)
    
    try:
        caller = FunctionCaller(so_file)
        caller.load()
        print("❌ 错误: 应该抛出异常但没有!")
        
    except FunctionCallError as e:
        print("✅ 正确捕获跨平台错误:")
        print()
        print(str(e))
        print()
        print("-" * 80)
        print("✅ 错误处理正常")
        return True
        
    except Exception as e:
        print(f"❌ 未预期的错误类型: {type(e).__name__}")
        print(f"   错误信息: {e}")
        return False
    
    return False


def test_suggestions():
    """显示解决方案建议"""
    print("\n" + "=" * 80)
    print("解决方案")
    print("=" * 80)
    
    print("""
当遇到跨平台兼容性问题时,有以下解决方案:

1. 【静态分析】使用反编译器的其他功能(推荐):
   - ✅ 二进制文件分析: 可以在任何平台上分析任何格式的二进制文件
   - ✅ 反汇编: 将机器码转换为汇编代码
   - ✅ 汇编转C++: 将汇编代码转换为可读的C/C++代码
   - ✅ 函数签名提取: 获取函数名、参数、返回类型等信息
   
   示例代码:
   ```python
   from core.decompiler import Decompiler
   
   decompiler = Decompiler()
   # 分析文件(跨平台)
   file_info = decompiler.analyze_file("libgame.so")
   # 反汇编(跨平台)
   asm_code = decompiler.decompile_to_assembly("libgame.so")
   # 转换为C代码(跨平台)
   # ... 使用ARM转换器
   ```

2. 【动态调用】使用模拟器或虚拟机:
   - 使用QEMU用户模式模拟ARM环境
   - 使用Android模拟器或真机
   - 使用Linux虚拟机(如果需要x86 Linux SO)

3. 【重新编译】获取平台对应的二进制文件:
   - 在目标平台上重新编译库
   - 使用交叉编译工具链
   - 从供应商获取对应平台的版本

4. 【仅测试】使用本平台的示例库:
   - Windows: 使用.dll或.exe文件
   - Linux: 使用x86/x64的.so文件
   - macOS: 使用x86/x64的.dylib文件

注意:
- 函数调用功能只能用于当前平台的原生二进制文件
- 如果你的目标只是分析代码逻辑,使用反编译功能即可
- 如果你需要实际运行代码,必须使用对应平台的二进制文件
    """)


def show_available_features():
    """显示可用的跨平台功能"""
    print("\n" + "=" * 80)
    print("跨平台可用功能")
    print("=" * 80)
    
    print("""
以下功能在任何平台上都可以使用,不受二进制文件平台限制:

✅ 1. 文件分析
   - 识别文件格式(ELF, PE, Mach-O)
   - 识别架构(ARM, x86, ARM64, x86_64)
   - 提取文件头信息
   
✅ 2. 代码段提取
   - 提取.text段
   - 提取.plt段
   - 提取其他可执行段
   
✅ 3. 反汇编
   - 将机器码转换为汇编指令
   - 支持ARM, ARM64, x86, x86_64等
   - 使用Capstone反汇编引擎
   
✅ 4. 汇编转C/C++
   - 将汇编指令转换为C代码
   - 支持条件执行
   - 支持标志位计算
   - 生成可读的函数体
   
✅ 5. 符号分析
   - 提取函数名
   - 解析函数签名
   - 分析函数调用关系
   - 提取类信息(C++)
   
✅ 6. 参数映射
   - 将函数参数映射到寄存器
   - 根据调用约定生成注释
   - 生成带参数的函数签名

❌ 不可用功能(需要原生二进制):
   - 实际执行函数调用
   - 动态调试
   - 内存dump
    """)


def main():
    """主函数"""
    print("\n")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "跨平台兼容性测试" + " " * 38 + "║")
    print("╚" + "═" * 78 + "╝")
    print()
    
    success = test_cross_platform_error()
    
    if success:
        test_suggestions()
        show_available_features()
    
    print("\n" + "=" * 80)
    print("测试完成")
    print("=" * 80)


if __name__ == "__main__":
    main()
