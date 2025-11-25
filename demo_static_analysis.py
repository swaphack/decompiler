#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
跨平台静态分析示例 - 无需QEMU
演示在Windows上分析ARM Linux SO文件
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def demo_static_analysis():
    """演示静态分析功能 - 跨平台工作"""
    
    from core.decompiler import Decompiler
    from converter.cpp.arm.arm_converter import ARMAssemblyToCConverter
    from core.functions.parameter_mapper import FunctionCodeGenerator
    
    library_path = r"I:/Tools/lib/armeabi-v7a/libgame.so"
    
    print("=" * 80)
    print("跨平台静态分析示例")
    print("=" * 80)
    print(f"\n目标文件: {library_path}")
    print(f"当前平台: {sys.platform}")
    print("分析方式: 静态分析 (无需执行)")
    
    print("\n" + "=" * 80)
    print("步骤1: 加载二进制文件")
    print("=" * 80)
    
    try:
        decompiler = Decompiler(library_path)
        print("[成功] 二进制文件已加载")
        print("注意: 这是跨平台分析,无需执行二进制代码")
        
    except Exception as e:
        print(f"[错误] 加载失败: {e}")
        return
    
    print("\n" + "=" * 80)
    print("步骤2: 提取函数列表")
    print("=" * 80)
    
    try:
        functions = decompiler.get_functions()
        print(f"[成功] 找到 {len(functions)} 个函数")
        
        # 显示前10个函数
        print("\n前10个函数:")
        for i, func in enumerate(functions[:10], 1):
            print(f"{i:2d}. {func.name:40s} @ 0x{func.address:08x} ({func.size:4d} bytes)")
            
    except Exception as e:
        print(f"[错误] 提取函数失败: {e}")
        return
    
    print("\n" + "=" * 80)
    print("步骤3: 反汇编函数")
    print("=" * 80)
    
    # 选择一个较小的函数进行演示
    demo_func = None
    for func in functions:
        if 50 < func.size < 200:  # 选择中等大小的函数
            demo_func = func
            break
    
    if not demo_func:
        demo_func = functions[0]
    
    print(f"\n演示函数: {demo_func.name}")
    print(f"地址: 0x{demo_func.address:08x}")
    print(f"大小: {demo_func.size} bytes")
    
    try:
        instructions = decompiler.disassemble_function(demo_func)
        print(f"[成功] 反汇编得到 {len(instructions)} 条指令")
        
        print("\n汇编代码 (前20条):")
        print("-" * 80)
        for instr in instructions[:20]:
            print(f"  0x{instr.address:08x}: {instr.mnemonic:8s} {instr.op_str}")
        
        if len(instructions) > 20:
            print(f"  ... ({len(instructions) - 20} more instructions)")
            
    except Exception as e:
        print(f"[错误] 反汇编失败: {e}")
        return
    
    print("\n" + "=" * 80)
    print("步骤4: 转换为C/C++代码")
    print("=" * 80)
    
    try:
        converter = ARMAssemblyToCConverter()
        c_code = converter.convert_to_c(instructions, demo_func)
        
        print("[成功] 生成C代码:")
        print("-" * 80)
        print(c_code)
        print("-" * 80)
        
    except Exception as e:
        print(f"[错误] 转换失败: {e}")
        return
    
    print("\n" + "=" * 80)
    print("步骤5: 参数映射分析")
    print("=" * 80)
    
    try:
        generator = FunctionCodeGenerator()
        code_with_params = generator.generate_function_with_parameters(
            demo_func,
            instructions,
            architecture='arm'
        )
        
        print("[成功] 带参数注释的代码:")
        print("-" * 80)
        print(code_with_params)
        print("-" * 80)
        
    except Exception as e:
        print(f"[错误] 参数映射失败: {e}")


def compare_approaches():
    """比较不同分析方法"""
    
    print("\n" + "=" * 80)
    print("分析方法对比")
    print("=" * 80)
    
    comparison = """
+----------------------+------------------+------------------+------------------+
| 特性                 | 静态分析         | QEMU模拟         | 本机执行         |
+----------------------+------------------+------------------+------------------+
| 跨平台支持           | [Y] 完全支持     | [Y] 需要QEMU     | [N] 不支持       |
| 速度                 | [+++] 很快       | [+] 较慢         | [+++] 最快       |
| 安全性               | [+++] 很安全     | [++] 较安全      | [+] 有风险       |
| 获取实际结果         | [N] 不支持       | [Y] 支持         | [Y] 支持         |
| 代码结构分析         | [Y] 支持         | [N] 不支持       | [N] 不支持       |
| 算法提取             | [Y] 支持         | [N] 不支持       | [N] 不支持       |
| 依赖要求             | 无               | QEMU + 交叉编译  | 本机环境         |
+----------------------+------------------+------------------+------------------+

推荐使用场景:

静态分析 (当前示例):
  - 理解代码逻辑和算法
  - 查找安全漏洞
  - 提取函数接口
  - 批量处理多个文件
  - 不信任的二进制文件

QEMU模拟:
  - 需要验证算法的实际输出
  - 测试特定输入的行为
  - 调试复杂逻辑
  - 已知函数是安全的

本机执行:
  - 有匹配平台的环境
  - 需要最佳性能
  - 生产环境测试
"""
    
    print(comparison)


def show_practical_examples():
    """显示实际应用示例"""
    
    print("\n" + "=" * 80)
    print("实际应用示例")
    print("=" * 80)
    
    examples = """
示例1: 查找字符串加密函数
----------------------------------------
from core.decompiler import Decompiler

decompiler = Decompiler("libgame.so")
decompiler.load()

# 搜索可能的加密函数
for func in decompiler.get_functions():
    if 'encrypt' in func.name.lower() or 'decrypt' in func.name.lower():
        instructions = decompiler.disassemble_function(func)
        c_code = converter.convert_to_c(instructions, func)
        
        # 分析代码逻辑
        print(f"找到加密函数: {func.name}")
        print(c_code)


示例2: 批量分析所有函数
----------------------------------------
functions = decompiler.get_functions()
converter = ARMAssemblyToCConverter()

for func in functions:
    try:
        instructions = decompiler.disassemble_function(func)
        c_code = converter.convert_to_c(instructions, func)
        
        # 保存到文件
        output_file = f"output/{func.name}.c"
        with open(output_file, 'w') as f:
            f.write(c_code)
            
        print(f"已处理: {func.name}")
    except Exception as e:
        print(f"跳过 {func.name}: {e}")


示例3: 分析函数调用关系
----------------------------------------
from core.classes.searchers import FunctionCallSearcher

# 查找调用特定函数的所有位置
searcher = FunctionCallSearcher(decompiler)
callers = searcher.find_callers("target_function")

print(f"函数 'target_function' 被以下函数调用:")
for caller in callers:
    print(f"  - {caller.name} @ 0x{caller.address:08x}")


示例4: 提取网络协议函数
----------------------------------------
network_keywords = ['send', 'recv', 'connect', 'socket', 'http', 'tcp']

for func in decompiler.get_functions():
    if any(kw in func.name.lower() for kw in network_keywords):
        print(f"\\n网络函数: {func.name}")
        
        instructions = decompiler.disassemble_function(func)
        c_code = converter.convert_to_c(instructions, func)
        
        # 分析参数
        generator = FunctionCodeGenerator()
        code_with_params = generator.generate_function_with_parameters(
            func, instructions, 'arm'
        )
        
        print(code_with_params)
"""
    
    print(examples)


def main():
    """主函数"""
    
    print("\n" + "▓" * 80)
    print("▓" + " " * 78 + "▓")
    print("▓" + " " * 20 + "Windows 平台分析 ARM Linux SO 文件" + " " * 23 + "▓")
    print("▓" + " " * 30 + "静态分析演示" + " " * 36 + "▓")
    print("▓" + " " * 78 + "▓")
    print("▓" * 80)
    
    # 运行静态分析演示
    demo_static_analysis()
    
    # 显示对比
    compare_approaches()
    
    # 显示实际应用示例
    show_practical_examples()
    
    # 总结
    print("\n" + "=" * 80)
    print("总结")
    print("=" * 80)
    print("""
本示例演示了在Windows上分析ARM Linux SO文件的完整流程:

[OK] 二进制文件加载 - 跨平台支持
[OK] 函数提取 - 无需执行即可获取所有函数
[OK] 反汇编 - 将机器码转为汇编指令
[OK] C代码生成 - 将汇编转为可读的C/C++代码
[OK] 参数映射 - 关联函数参数与寄存器

这些功能完全不需要:
  [X] QEMU模拟器
  [X] 交叉编译工具链
  [X] 目标平台环境
  [X] 实际执行二进制代码

静态分析已经可以满足大部分逆向工程需求!
只有在需要验证实际执行结果时,才需要使用QEMU模拟或本机环境。
""")
    
    print("\n如需使用QEMU模拟执行,请参考:")
    print("  docs/CROSS_PLATFORM_CALLING.md")


if __name__ == '__main__':
    main()
