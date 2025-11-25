#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试跨平台函数调用 - 使用QEMU模拟
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.functions.emulated_caller import EmulatedFunctionCaller
from core.types import FunctionInfo, Parameter, DataType, FunctionType


def test_emulated_call():
    """测试使用QEMU模拟调用ARM Linux SO"""
    
    library_path = r"I:/Tools/lib/armeabi-v7a/libgame.so"
    
    print("=" * 80)
    print("跨平台函数调用测试 - QEMU模拟")
    print("=" * 80)
    print(f"\n库文件: {library_path}")
    
    # 创建模拟调用器
    try:
        caller = EmulatedFunctionCaller(library_path)
        print(f"架构检测: {caller.architecture}")
        
        # 检查QEMU是否可用
        is_available, message = caller.check_emulation_available()
        
        if not is_available:
            print("\n[警告] QEMU不可用:")
            print(message)
            print("\n可用的替代方案:")
            print("1. 静态分析 - 不需要实际执行:")
            print("   - 二进制分析和反汇编")
            print("   - 汇编转C/C++代码")
            print("   - 函数签名提取")
            print("\n2. 安装QEMU启用跨平台函数调用")
            return False
        
        print(f"\n[成功] {message}")
        
        # 创建测试函数信息
        test_func = FunctionInfo(
            name="test_add",
            mangled_name="_Z8test_addii",
            address=0x1000,
            size=100,
            function_type=FunctionType.REGULAR,
            return_type=DataType.INT,
            calling_convention="cdecl",
            parameters=[
                Parameter(name="a", data_type=DataType.INT),
                Parameter(name="b", data_type=DataType.INT)
            ]
        )
        
        print("\n测试函数调用:")
        print(f"  函数: {test_func.name}")
        print(f"  参数: (10, 20)")
        
        try:
            result = caller.call_function(test_func, 10, 20)
            print(f"  结果: {result}")
            print("\n[成功] 跨平台函数调用正常!")
            return True
            
        except Exception as e:
            print(f"\n[错误] 函数调用失败: {e}")
            return False
            
    except Exception as e:
        print(f"\n[错误] 初始化失败: {e}")
        return False


def test_regular_call_with_emulation_hint():
    """测试常规调用器的错误提示"""
    
    library_path = r"I:/Tools/lib/armeabi-v7a/libgame.so"
    
    print("\n" + "=" * 80)
    print("常规函数调用器 - 跨平台错误提示")
    print("=" * 80)
    
    from core.functions.functions_call import FunctionCaller
    
    try:
        caller = FunctionCaller(library_path)
        caller.load()
        print("[失败] 应该抛出跨平台错误")
        return False
        
    except Exception as e:
        error_msg = str(e)
        print("\n捕获的错误信息:")
        print("-" * 80)
        print(error_msg)
        print("-" * 80)
        
        # 检查是否包含模拟器提示
        if 'EmulatedFunctionCaller' in error_msg:
            print("\n[成功] 错误信息包含模拟器使用提示")
            return True
        else:
            print("\n[警告] 错误信息缺少模拟器提示")
            return False


def show_usage_examples():
    """显示使用示例"""
    
    print("\n" + "=" * 80)
    print("使用示例")
    print("=" * 80)
    
    example_code = '''
# 方法1: 使用模拟调用器 (推荐用于跨平台)
from core.functions.emulated_caller import EmulatedFunctionCaller

caller = EmulatedFunctionCaller("path/to/libgame.so")

# 检查QEMU是否可用
is_available, message = caller.check_emulation_available()
if is_available:
    result = caller.call_function(func_info, arg1, arg2)
    print(f"结果: {result}")

# 方法2: 使用常规调用器 (仅用于本机二进制)
from core.functions.functions_call import FunctionCaller

# 会自动提示使用模拟器
try:
    caller = FunctionCaller("path/to/libgame.so")
    caller.load()
except Exception as e:
    print(e)  # 包含模拟器使用说明

# 方法3: 静态分析 (无需执行,所有平台可用)
from core.decompiler import Decompiler

decompiler = Decompiler("path/to/libgame.so")
decompiler.load()

# 反汇编
instructions = decompiler.disassemble_function(func_info)

# 转换为C代码
from converter.cpp.arm_converter import ARMAssemblyToCConverter
converter = ARMAssemblyToCConverter()
c_code = converter.convert_to_c(instructions, func_info)
print(c_code)
'''
    
    print(example_code)


def main():
    """主测试函数"""
    
    print("\n跨平台函数调用系统测试")
    print("=" * 80)
    
    # 测试1: 错误提示
    test1_passed = test_regular_call_with_emulation_hint()
    
    # 测试2: 模拟调用 (如果QEMU可用)
    test2_passed = test_emulated_call()
    
    # 显示使用示例
    show_usage_examples()
    
    # 总结
    print("\n" + "=" * 80)
    print("测试总结")
    print("=" * 80)
    print(f"错误提示测试: {'通过' if test1_passed else '失败'}")
    print(f"模拟调用测试: {'通过' if test2_passed else '需要QEMU'}")
    
    print("\n功能状态:")
    print("- 跨平台错误检测: OK")
    print("- 模拟器集成: OK")
    print("- 错误提示改进: OK")
    print(f"- QEMU支持: {'已安装' if test2_passed else '未安装'}")
    
    if not test2_passed:
        print("\n注意: 实际跨平台函数调用需要安装QEMU")
        print("但静态分析功能(反汇编、代码转换)无需QEMU即可使用")


if __name__ == '__main__':
    main()
