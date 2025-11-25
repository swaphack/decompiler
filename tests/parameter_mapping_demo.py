#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
参数映射示例
===========

演示如何将函数参数与汇编转C/C++代码关联起来
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.types import FunctionInfo, Parameter, DataType, FunctionType
from core.functions.parameter_mapper import generate_function_c_code, ParameterMapper
from platforms.types import Architecture


def create_sample_function_arm32():
    """创建ARM32示例函数"""
    # 示例函数: int add(int a, int b, int c)
    params = [
        Parameter(name="a", data_type=DataType.INT, size=4, type_string="int"),
        Parameter(name="b", data_type=DataType.INT, size=4, type_string="int"),
        Parameter(name="c", data_type=DataType.INT, size=4, type_string="int"),
    ]
    
    # ARM32汇编代码示例
    asm_code = """
0x1000: add r0, r0, r1
0x1004: add r0, r0, r2
0x1008: bx lr
"""
    
    return FunctionInfo(
        name="add",
        mangled_name="_Z3addiii",
        address=0x1000,
        size=12,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=params,
        calling_convention="AAPCS",
        assembly_code=asm_code
    )


def create_sample_function_arm64():
    """创建ARM64示例函数"""
    # 示例函数: double multiply(double x, double y, int count)
    params = [
        Parameter(name="x", data_type=DataType.DOUBLE, size=8, type_string="double"),
        Parameter(name="y", data_type=DataType.DOUBLE, size=8, type_string="double"),
        Parameter(name="count", data_type=DataType.INT, size=4, type_string="int"),
    ]
    
    # ARM64汇编代码示例
    asm_code = """
0x2000: fmul d0, d0, d1
0x2004: scvtf d2, w0
0x2008: fmul d0, d0, d2
0x200c: ret
"""
    
    return FunctionInfo(
        name="multiply",
        mangled_name="_Z8multiplyddi",
        address=0x2000,
        size=16,
        function_type=FunctionType.REGULAR,
        return_type=DataType.DOUBLE,
        parameters=params,
        calling_convention="AAPCS64",
        assembly_code=asm_code
    )


def create_complex_function():
    """创建复杂函数示例"""
    # 示例函数: void process(const char* str, int* array, size_t size, bool flag)
    params = [
        Parameter(name="str", data_type=DataType.POINTER, size=4, type_string="const char*"),
        Parameter(name="array", data_type=DataType.POINTER, size=4, type_string="int*"),
        Parameter(name="size", data_type=DataType.INT, size=4, type_string="size_t"),
        Parameter(name="flag", data_type=DataType.INT, size=1, type_string="bool"),
    ]
    
    asm_code = """
0x3000: push {r4, r5, lr}
0x3004: mov r4, r0
0x3008: mov r5, r1
0x300c: cmp r3, #0
0x3010: beq 0x3020
0x3014: ldr r0, [r5]
0x3018: add r0, r0, #1
0x301c: str r0, [r5]
0x3020: pop {r4, r5, pc}
"""
    
    return FunctionInfo(
        name="process",
        mangled_name="_Z7processPKcPijb",
        address=0x3000,
        size=36,
        function_type=FunctionType.REGULAR,
        return_type=DataType.VOID,
        parameters=params,
        calling_convention="AAPCS",
        assembly_code=asm_code
    )


def demo_parameter_mapping():
    """演示参数映射"""
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 25 + "参数映射演示" + " " * 41 + "║")
    print("╚" + "═" * 78 + "╝")
    print()
    
    # 示例1: ARM32简单函数
    print("=" * 80)
    print("示例 1: ARM32 简单加法函数")
    print("=" * 80)
    
    func1 = create_sample_function_arm32()
    print(f"\n函数签名: int {func1.name}(int a, int b, int c)")
    print(f"地址: 0x{func1.address:x}")
    print(f"调用约定: {func1.calling_convention}")
    
    # 显示参数映射
    mapper = ParameterMapper(Architecture.ARM)
    mappings = mapper.map_parameters(func1.parameters)
    print("\n参数到寄存器映射:")
    for mapping in mappings:
        print(f"  {mapping.parameter.name} ({mapping.parameter.data_type_string()}) -> {mapping.register}")
    
    # 生成C代码
    print("\n生成的C代码:")
    print("-" * 80)
    c_code = generate_function_c_code(func1, Architecture.ARM)
    print(c_code)
    print("-" * 80)
    
    # 示例2: ARM64浮点函数
    print("\n" + "=" * 80)
    print("示例 2: ARM64 浮点乘法函数")
    print("=" * 80)
    
    func2 = create_sample_function_arm64()
    print(f"\n函数签名: double {func2.name}(double x, double y, int count)")
    print(f"地址: 0x{func2.address:x}")
    print(f"调用约定: {func2.calling_convention}")
    
    # 显示参数映射
    mapper64 = ParameterMapper(Architecture.ARM64)
    mappings64 = mapper64.map_parameters(func2.parameters)
    print("\n参数到寄存器映射:")
    for mapping in mappings64:
        print(f"  {mapping.parameter.name} ({mapping.parameter.data_type_string()}) -> {mapping.register}")
    
    # 生成C代码
    print("\n生成的C代码:")
    print("-" * 80)
    c_code2 = generate_function_c_code(func2, Architecture.ARM64)
    print(c_code2)
    print("-" * 80)
    
    # 示例3: 复杂函数
    print("\n" + "=" * 80)
    print("示例 3: 复杂函数 (多种类型参数)")
    print("=" * 80)
    
    func3 = create_complex_function()
    print(f"\n函数签名: void {func3.name}(const char* str, int* array, size_t size, bool flag)")
    print(f"地址: 0x{func3.address:x}")
    print(f"调用约定: {func3.calling_convention}")
    
    # 显示参数映射
    mappings3 = mapper.map_parameters(func3.parameters)
    print("\n参数到寄存器映射:")
    for mapping in mappings3:
        print(f"  {mapping.parameter.name} ({mapping.parameter.data_type_string()}) -> {mapping.register}")
    
    # 生成C代码
    print("\n生成的C代码:")
    print("-" * 80)
    c_code3 = generate_function_c_code(func3, Architecture.ARM)
    print(c_code3)
    print("-" * 80)


def demo_calling_conventions():
    """演示不同的调用约定"""
    print("\n" + "=" * 80)
    print("不同架构的调用约定对比")
    print("=" * 80)
    
    # 创建相同的函数,使用不同架构
    params = [
        Parameter(name="p1", data_type=DataType.INT, size=4, type_string="int"),
        Parameter(name="p2", data_type=DataType.INT, size=4, type_string="int"),
        Parameter(name="p3", data_type=DataType.INT, size=4, type_string="int"),
        Parameter(name="p4", data_type=DataType.INT, size=4, type_string="int"),
        Parameter(name="p5", data_type=DataType.INT, size=4, type_string="int"),
    ]
    
    architectures = [
        (Architecture.ARM, "ARM32 (AAPCS)"),
        (Architecture.ARM64, "ARM64 (AAPCS64)"),
        (Architecture.X86_64, "x86_64 (System V)"),
    ]
    
    for arch, name in architectures:
        print(f"\n{name}:")
        mapper = ParameterMapper(arch)
        mappings = mapper.map_parameters(params)
        
        for mapping in mappings:
            print(f"  {mapping.parameter.name} -> {mapping.register}")


def main():
    """主函数"""
    demo_parameter_mapping()
    demo_calling_conventions()
    
    print("\n" + "=" * 80)
    print("总结")
    print("=" * 80)
    print("""
参数映射功能完成以下任务:

1. ✅ 根据架构和调用约定,自动将函数参数映射到寄存器
   - ARM32: r0-r3 (前4个参数)
   - ARM64: x0-x7 (整数), v0-v7 (浮点)
   - x86_64: rdi, rsi, rdx, rcx, r8, r9

2. ✅ 生成带参数注释的C/C++代码
   - 函数签名包含参数类型和名称
   - 参数到寄存器映射的注释
   - 参数初始化代码

3. ✅ 将汇编代码转换为C代码,并关联参数
   - 使用ARM/ARM64转换器将汇编转为C
   - 保留参数名称和类型信息
   - 生成可读的函数体

4. ✅ 支持多种调用约定
   - ARM AAPCS (ARM32)
   - ARM AAPCS64 (ARM64)
   - x86_64 System V ABI
   - Windows x64

使用方法:
    from core.functions.parameter_mapper import generate_function_c_code
    from platforms.types import Architecture
    
    c_code = generate_function_c_code(function_info, Architecture.ARM)
    print(c_code)
    """)
    print("=" * 80)


if __name__ == "__main__":
    main()
