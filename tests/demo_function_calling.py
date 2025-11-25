#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单演示: 如何使用函数调用功能

这个脚本展示了如何结合反编译器和函数调用功能来:
1. 分析二进制文件
2. 查找函数
3. 调用函数
"""

from core.functions.functions_call import FunctionCaller, FunctionCallError
from core.types import FunctionInfo, Parameter, DataType, FunctionType


def demo_simple_call():
    """演示: 简单函数调用"""
    print("=" * 60)
    print("演示1: 简单函数调用")
    print("=" * 60)
    
    # 创建一个简单的函数信息
    # 假设我们要调用: int add(int a, int b)
    func_info = FunctionInfo(
        name="add",
        mangled_name="add",  # C函数,无混淆
        actual_name="add",
        address=0,
        size=0,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=[
            Parameter(name="a", data_type=DataType.INT),
            Parameter(name="b", data_type=DataType.INT)
        ],
        calling_convention="cdecl"
    )
    
    print(f"函数名: {func_info.name}")
    print(f"返回类型: {func_info.return_type.value}")
    print(f"参数: {len(func_info.parameters)}")
    for param in func_info.parameters:
        print(f"  - {param.name}: {param.data_type.value}")
    print()
    
    # 注意: 实际使用时需要替换为真实的库路径
    library_path = "path/to/your/library.so"
    
    print(f"尝试加载库: {library_path}")
    print("调用函数: add(10, 20)")
    print()
    
    try:
        caller = FunctionCaller(library_path)
        result = caller.call_function(func_info, 10, 20)
        print(f"✓ 调用成功!")
        print(f"✓ 结果: {result}")
    except FunctionCallError as e:
        print(f"✗ 调用失败: {e}")
        print(f"提示: 请将 '{library_path}' 替换为实际的库文件路径")
    
    print()


def demo_with_analysis():
    """演示: 结合反编译分析"""
    print("=" * 60)
    print("演示2: 结合反编译分析")
    print("=" * 60)
    
    print("通常的工作流程:")
    print()
    print("1. 使用反编译器分析二进制文件")
    print("   decompiler = Decompiler('myapp.so')")
    print("   decompiler.analyze()")
    print()
    print("2. 获取所有函数")
    print("   functions = decompiler.get_functions()")
    print()
    print("3. 查找目标函数")
    print("   target = next(f for f in functions if f.name == 'calculate')")
    print()
    print("4. 调用函数")
    print("   caller = FunctionCaller('myapp.so')")
    print("   result = caller.call_function(target, arg1, arg2)")
    print()
    print("5. 输出结果")
    print("   print(f'Result: {result}')")
    print()


def demo_error_handling():
    """演示: 错误处理"""
    print("=" * 60)
    print("演示3: 错误处理")
    print("=" * 60)
    
    func_info = FunctionInfo(
        name="test",
        mangled_name="test",
        actual_name="test",
        address=0,
        size=0,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=[
            Parameter(name="x", data_type=DataType.INT)
        ],
        calling_convention="cdecl"
    )
    
    print("常见错误类型:")
    print()
    
    # 错误1: 库不存在
    print("1. 库文件不存在")
    try:
        caller = FunctionCaller("nonexistent.so")
        caller.load()
    except FunctionCallError as e:
        print(f"   错误: {e}")
    print()
    
    # 错误2: 参数数量错误
    print("2. 参数数量错误")
    print("   函数需要1个参数,但提供了2个")
    # 注意: 实际调用会失败,这里只是演示错误信息
    print("   错误: Function 'test' expects 1 arguments, got 2")
    print()
    
    # 正确的错误处理方式
    print("3. 正确的错误处理方式:")
    print()
    print("   try:")
    print("       result = caller.call_function(func_info, args)")
    print("       print(f'成功: {result}')")
    print("   except FunctionCallError as e:")
    print("       print(f'失败: {e}')")
    print("       # 记录日志或其他处理")
    print()


def demo_advanced_usage():
    """演示: 高级用法"""
    print("=" * 60)
    print("演示4: 高级用法")
    print("=" * 60)
    
    print("1. 命名参数调用")
    print("   result = caller.call_function(func_info, y=20, x=10)")
    print()
    
    print("2. 混合参数调用")
    print("   result = caller.call_function(func_info, 10, y=20)")
    print()
    
    print("3. 快速调用(无需FunctionInfo)")
    print("   result = caller.call_by_name(")
    print("       'add',")
    print("       DataType.INT,")
    print("       [DataType.INT, DataType.INT],")
    print("       10, 20")
    print("   )")
    print()
    
    print("4. 管理多个库")
    print("   manager = FunctionCallerManager()")
    print("   r1 = manager.call_function('lib1.so', func1, args1)")
    print("   r2 = manager.call_function('lib2.so', func2, args2)")
    print("   manager.unload_all()")
    print()
    
    print("5. 获取函数地址")
    print("   addr = caller.get_function_address(func_info)")
    print("   print(f'函数地址: 0x{addr:x}')")
    print()


def demo_type_examples():
    """演示: 不同类型的参数"""
    print("=" * 60)
    print("演示5: 不同类型的参数")
    print("=" * 60)
    
    print("1. 整数参数")
    print("   Parameter(name='x', data_type=DataType.INT)")
    print("   调用: caller.call_function(func_info, 42)")
    print()
    
    print("2. 浮点数参数")
    print("   Parameter(name='f', data_type=DataType.FLOAT)")
    print("   调用: caller.call_function(func_info, 3.14)")
    print()
    
    print("3. 字符串参数")
    print("   Parameter(name='s', data_type=DataType.CHAR, is_pointer=True)")
    print("   调用: caller.call_function(func_info, 'Hello')")
    print()
    
    print("4. 指针参数")
    print("   import ctypes")
    print("   value = ctypes.c_int(100)")
    print("   Parameter(name='p', data_type=DataType.INT, is_pointer=True)")
    print("   调用: caller.call_function(func_info, ctypes.pointer(value))")
    print()


def demo_platform_specific():
    """演示: 平台特定功能"""
    print("=" * 60)
    print("演示6: 平台特定功能")
    print("=" * 60)
    
    import sys
    
    print(f"当前平台: {sys.platform}")
    print()
    
    if sys.platform == 'win32':
        print("Windows平台:")
        print("  - 库文件: .dll, .exe")
        print("  - 调用约定: stdcall, cdecl")
        print("  - 示例: user32.dll, kernel32.dll")
        print()
        print("  示例代码:")
        print("    from platforms.types import Platform")
        print("    caller = FunctionCaller('user32.dll', Platform.WINDOWS_X86_64)")
    
    elif sys.platform.startswith('linux'):
        print("Linux平台:")
        print("  - 库文件: .so")
        print("  - 调用约定: cdecl")
        print("  - 示例: libc.so.6, libm.so.6")
        print()
        print("  示例代码:")
        print("    caller = FunctionCaller('libc.so.6')")
    
    elif sys.platform == 'darwin':
        print("macOS平台:")
        print("  - 库文件: .dylib")
        print("  - 调用约定: cdecl")
        print("  - 示例: libSystem.dylib")
        print()
        print("  示例代码:")
        print("    caller = FunctionCaller('libSystem.dylib')")
    
    print()


def main():
    """主函数"""
    print()
    print("╔" + "═" * 58 + "╗")
    print("║" + " " * 15 + "函数调用功能演示" + " " * 27 + "║")
    print("╚" + "═" * 58 + "╝")
    print()
    print("本演示展示如何使用函数调用功能来动态调用SO/DLL/EXE中的函数")
    print()
    
    demos = [
        demo_simple_call,
        demo_with_analysis,
        demo_error_handling,
        demo_advanced_usage,
        demo_type_examples,
        demo_platform_specific,
    ]
    
    for demo in demos:
        demo()
        input("按Enter继续...")
        print()
    
    print("=" * 60)
    print("演示结束")
    print("=" * 60)
    print()
    print("更多信息:")
    print("  - 完整文档: docs/FUNCTION_CALLING.md")
    print("  - 快速入门: docs/QUICKSTART_FUNCTION_CALLING.md")
    print("  - 示例代码: examples/function_call_example.py")
    print("  - 单元测试: tests/test_function_call.py")
    print()


if __name__ == "__main__":
    main()
