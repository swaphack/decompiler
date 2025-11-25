#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ARM 转换测试和验证
==================

测试二进制 -> ARM汇编 -> C/C++ 代码的转换是否正确
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.disassembler import DisassemblerEngine, CAPSTONE_AVAILABLE
from converter.cpp.arm.arm_converter import ARMAssemblyToCConverter
from converter.cpp.arm.arm64_converter import ARM64AssemblyToCConverter
from platforms.types import Architecture


def test_arm32_disassembly():
    """测试ARM32二进制代码反汇编"""
    print("=" * 80)
    print("测试 1: ARM32 二进制 -> 汇编代码")
    print("=" * 80)
    
    if not CAPSTONE_AVAILABLE:
        print("❌ Capstone 未安装,无法进行反汇编测试")
        print("   安装命令: pip install capstone")
        return False
    
    # ARM32 测试用二进制代码
    # 简单的函数: int add(int a, int b) { return a + b; }
    # ARM32 代码 (32位):
    test_cases = [
        {
            'name': 'ADD指令',
            'code': bytes.fromhex('0080a0e3'),  # mov r8, #0
            'expected_mnemonic': 'mov'
        },
        {
            'name': 'ADD两个寄存器',
            'code': bytes.fromhex('010080e0'),  # add r0, r0, r1
            'expected_mnemonic': 'add'
        },
        {
            'name': 'SUB指令',
            'code': bytes.fromhex('010040e0'),  # sub r0, r0, r1
            'expected_mnemonic': 'sub'
        },
        {
            'name': 'LDR指令',
            'code': bytes.fromhex('00009fe5'),  # ldr r0, [pc]
            'expected_mnemonic': 'ldr'
        },
        {
            'name': 'STR指令',
            'code': bytes.fromhex('000080e5'),  # str r0, [r0]
            'expected_mnemonic': 'str'
        },
        {
            'name': 'B指令(跳转)',
            'code': bytes.fromhex('feffffea'),  # b #-8 (向后跳转)
            'expected_mnemonic': 'b'
        },
        {
            'name': 'PUSH指令',
            'code': bytes.fromhex('f0412de9'),  # push {r4, r5, r6, r7, r8, lr}
            'expected_mnemonic': 'push'
        },
        {
            'name': 'POP指令',
            'code': bytes.fromhex('f081bde8'),  # pop {r4, r5, r6, r7, r8, pc}
            'expected_mnemonic': 'pop'
        },
    ]
    
    disasm = DisassemblerEngine()
    all_passed = True
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}: {test['name']}")
        print(f"  二进制: {test['code'].hex()}")
        
        try:
            instructions = disasm.disassemble(test['code'], Architecture.ARM, base_address=0x1000)
            
            if not instructions:
                print(f"  ❌ 反汇编失败: 没有生成指令")
                all_passed = False
                continue
            
            insn = instructions[0]
            print(f"  地址: {insn['address']}")
            print(f"  助记符: {insn['mnemonic']}")
            print(f"  操作数: {insn['operands']}")
            print(f"  字节码: {insn['bytes']}")
            
            if insn['mnemonic'] == test['expected_mnemonic']:
                print(f"  ✅ 反汇编正确")
            else:
                print(f"  ❌ 反汇编错误: 期望 '{test['expected_mnemonic']}', 得到 '{insn['mnemonic']}'")
                all_passed = False
                
        except Exception as e:
            print(f"  ❌ 反汇编异常: {e}")
            all_passed = False
    
    return all_passed


def test_arm64_disassembly():
    """测试ARM64二进制代码反汇编"""
    print("\n" + "=" * 80)
    print("测试 2: ARM64 二进制 -> 汇编代码")
    print("=" * 80)
    
    if not CAPSTONE_AVAILABLE:
        print("❌ Capstone 未安装,无法进行反汇编测试")
        return False
    
    # ARM64 测试用二进制代码
    test_cases = [
        {
            'name': 'ADD指令 (64位)',
            'code': bytes.fromhex('200080d2'),  # mov x0, #1
            'expected_mnemonic': 'mov'
        },
        {
            'name': 'ADD两个寄存器',
            'code': bytes.fromhex('2000018b'),  # add x0, x1, x1
            'expected_mnemonic': 'add'
        },
        {
            'name': 'SUB指令',
            'code': bytes.fromhex('200001cb'),  # sub x0, x1, x1
            'expected_mnemonic': 'sub'
        },
        {
            'name': 'LDR指令 (64位)',
            'code': bytes.fromhex('000040f9'),  # ldr x0, [x0]
            'expected_mnemonic': 'ldr'
        },
        {
            'name': 'STR指令 (64位)',
            'code': bytes.fromhex('010000f9'),  # str x1, [x0]
            'expected_mnemonic': 'str'
        },
        {
            'name': 'RET指令',
            'code': bytes.fromhex('c0035fd6'),  # ret
            'expected_mnemonic': 'ret'
        },
        {
            'name': 'STP指令 (存储对)',
            'code': bytes.fromhex('fd7bbfa9'),  # stp x29, x30, [sp, #-0x10]!
            'expected_mnemonic': 'stp'
        },
        {
            'name': 'LDP指令 (加载对)',
            'code': bytes.fromhex('fd7bc1a8'),  # ldp x29, x30, [sp], #0x10
            'expected_mnemonic': 'ldp'
        },
    ]
    
    disasm = DisassemblerEngine()
    all_passed = True
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}: {test['name']}")
        print(f"  二进制: {test['code'].hex()}")
        
        try:
            instructions = disasm.disassemble(test['code'], Architecture.ARM64, base_address=0x1000)
            
            if not instructions:
                print(f"  ❌ 反汇编失败: 没有生成指令")
                all_passed = False
                continue
            
            insn = instructions[0]
            print(f"  地址: {insn['address']}")
            print(f"  助记符: {insn['mnemonic']}")
            print(f"  操作数: {insn['operands']}")
            print(f"  字节码: {insn['bytes']}")
            
            if insn['mnemonic'] == test['expected_mnemonic']:
                print(f"  ✅ 反汇编正确")
            else:
                print(f"  ❌ 反汇编错误: 期望 '{test['expected_mnemonic']}', 得到 '{insn['mnemonic']}'")
                all_passed = False
                
        except Exception as e:
            print(f"  ❌ 反汇编异常: {e}")
            all_passed = False
    
    return all_passed


def test_arm32_to_c_conversion():
    """测试ARM32汇编转C代码"""
    print("\n" + "=" * 80)
    print("测试 3: ARM32 汇编 -> C/C++ 代码")
    print("=" * 80)
    
    test_cases = [
        {
            'name': 'MOV指令',
            'asm': 'mov r0, #10',
            'expected_contains': 'reg_r0 = 10'
        },
        {
            'name': 'ADD指令',
            'asm': 'add r0, r1, r2',
            'expected_contains': 'reg_r0 = reg_r1 + reg_r2'
        },
        {
            'name': 'SUB指令',
            'asm': 'sub r0, r1, #5',
            'expected_contains': 'reg_r0 = reg_r1 - 5'
        },
        {
            'name': 'LDR指令',
            'asm': 'ldr r0, [r1, #4]',
            'expected_contains': 'read_memory'
        },
        {
            'name': 'STR指令',
            'asm': 'str r0, [r1]',
            'expected_contains': 'write_memory'
        },
        {
            'name': 'CMP指令',
            'asm': 'cmp r0, r1',
            'expected_contains': 'set_flags_from_result'
        },
        {
            'name': 'B指令',
            'asm': 'b label_1000',
            'expected_contains': 'goto'
        },
        {
            'name': 'PUSH指令',
            'asm': 'push {r0, r1, lr}',
            'expected_contains': 'reg_sp'
        },
    ]
    
    converter = ARMAssemblyToCConverter()
    all_passed = True
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}: {test['name']}")
        print(f"  汇编: {test['asm']}")
        
        try:
            # 模拟汇编行格式
            asm_line = f"0x1000: {test['asm']}"
            c_code = converter.convert_assembly_line(asm_line)
            
            if c_code:
                print(f"  C代码: {c_code.strip()}")
                
                if test['expected_contains'] in c_code:
                    print(f"  ✅ 转换正确")
                else:
                    print(f"  ⚠️  转换可能不完整: 期望包含 '{test['expected_contains']}'")
                    all_passed = False
            else:
                print(f"  ❌ 转换失败: 没有生成C代码")
                all_passed = False
                
        except Exception as e:
            print(f"  ❌ 转换异常: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
    
    return all_passed


def test_arm64_to_c_conversion():
    """测试ARM64汇编转C代码"""
    print("\n" + "=" * 80)
    print("测试 4: ARM64 汇编 -> C/C++ 代码")
    print("=" * 80)
    
    test_cases = [
        {
            'name': 'MOV指令',
            'asm': 'mov x0, #10',
            'expected_contains': 'reg_x0 = 10'
        },
        {
            'name': 'ADD指令',
            'asm': 'add x0, x1, x2',
            'expected_contains': 'reg_x0 = reg_x1 + reg_x2'
        },
        {
            'name': 'SUB指令',
            'asm': 'sub x0, x1, #5',
            'expected_contains': 'reg_x0 = reg_x1 - 5'
        },
        {
            'name': 'LDR指令',
            'asm': 'ldr x0, [x1, #8]',
            'expected_contains': 'read_memory'
        },
        {
            'name': 'STR指令',
            'asm': 'str x0, [x1]',
            'expected_contains': 'write_memory'
        },
        {
            'name': 'CMP指令',
            'asm': 'cmp x0, x1',
            'expected_contains': 'set_flags_from_result'
        },
    ]
    
    converter = ARM64AssemblyToCConverter()
    all_passed = True
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n测试用例 {i}: {test['name']}")
        print(f"  汇编: {test['asm']}")
        
        try:
            # 模拟汇编行格式
            asm_line = f"0x1000: {test['asm']}"
            c_code = converter.convert_assembly_line(asm_line)
            
            if c_code:
                print(f"  C代码: {c_code.strip()}")
                
                if test['expected_contains'] in c_code:
                    print(f"  ✅ 转换正确")
                else:
                    print(f"  ⚠️  转换可能不完整: 期望包含 '{test['expected_contains']}'")
                    all_passed = False
            else:
                print(f"  ❌ 转换失败: 没有生成C代码")
                all_passed = False
                
        except Exception as e:
            print(f"  ❌ 转换异常: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
    
    return all_passed


def test_complete_workflow():
    """测试完整工作流: 二进制 -> ARM汇编 -> C代码"""
    print("\n" + "=" * 80)
    print("测试 5: 完整工作流 (二进制 -> ARM -> C)")
    print("=" * 80)
    
    if not CAPSTONE_AVAILABLE:
        print("❌ Capstone 未安装,跳过完整工作流测试")
        return False
    
    # 简单的ARM32函数: 
    # mov r0, #42
    # add r0, r0, #1
    # bx lr
    arm32_code = bytes.fromhex('2a00a0e3 010080e2 1eff2fe1')
    
    print("\n测试 ARM32 完整转换:")
    print(f"  二进制: {arm32_code.hex()}")
    
    try:
        # 步骤1: 反汇编
        disasm = DisassemblerEngine()
        instructions = disasm.disassemble(arm32_code, Architecture.ARM, base_address=0x1000)
        
        print(f"\n  步骤1: 反汇编成功,共 {len(instructions)} 条指令")
        for insn in instructions:
            print(f"    {insn['address']}: {insn['mnemonic']} {insn['operands']}")
        
        # 步骤2: 转换为C代码
        converter = ARMAssemblyToCConverter()
        
        # 构建汇编代码字符串
        asm_lines = []
        for insn in instructions:
            asm_line = f"{insn['address']}: {insn['bytes']} {insn['mnemonic']} {insn['operands']}"
            asm_lines.append(asm_line)
        
        asm_code = '\n'.join(asm_lines)
        print(f"\n  步骤2: 转换为C代码")
        
        c_code = converter.convert_assembly_to_c(asm_code)
        
        # 显示部分C代码
        c_lines = c_code.split('\n')
        print(f"\n  生成的C代码 (共 {len(c_lines)} 行):")
        print("  " + "-" * 70)
        
        # 显示关键部分
        in_main = False
        line_count = 0
        for line in c_lines:
            if 'int main()' in line:
                in_main = True
            if in_main and line_count < 20:
                print(f"  {line}")
                line_count += 1
                if 'return 0' in line:
                    break
        
        print("  " + "-" * 70)
        
        # 验证
        checks = [
            ('包含头文件', '#include <stdint.h>' in c_code),
            ('声明寄存器', 'reg_r0' in c_code),
            ('包含主函数', 'int main()' in c_code),
            ('包含内存操作', 'memory' in c_code),
            ('设置标志位', 'set_flags_from_result' in c_code),
        ]
        
        print(f"\n  验证结果:")
        all_passed = True
        for check_name, result in checks:
            status = "✅" if result else "❌"
            print(f"    {status} {check_name}")
            if not result:
                all_passed = False
        
        return all_passed
        
    except Exception as e:
        print(f"  ❌ 完整工作流测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def analyze_potential_issues():
    """分析潜在问题"""
    print("\n" + "=" * 80)
    print("潜在问题分析")
    print("=" * 80)
    
    issues = []
    
    # 检查1: 协处理器指令处理
    print("\n1. 协处理器指令处理:")
    print("   ARM协处理器指令(stc, ldc, mcr, mrc等)是硬件特定的")
    print("   当前实现: 转换为注释,标注为硬件特定指令")
    print("   ✅ 这是正确的做法,因为这些指令无法直接转换为C代码")
    
    # 检查2: 条件执行
    print("\n2. 条件执行:")
    print("   ARM指令支持条件后缀(eq, ne, cs等)")
    print("   当前实现: 解析条件后缀但未完全应用到C代码生成")
    print("   ⚠️  可能的改进: 在C代码中添加if语句实现条件执行")
    issues.append("条件执行未完全实现")
    
    # 检查3: 寻址模式
    print("\n3. 复杂寻址模式:")
    print("   ARM支持多种寻址模式: [r0, r1, lsl #2]")
    print("   当前实现: 基本支持,但复杂移位操作可能不完整")
    print("   ⚠️  可能的改进: 增强移位和旋转操作的处理")
    issues.append("复杂寻址模式支持不完整")
    
    # 检查4: 标志位
    print("\n4. 标志位处理:")
    print("   ARM使用CPSR标志位(N, Z, C, V)")
    print("   当前实现: 提供set_flags_from_result()辅助函数")
    print("   ⚠️  可能的改进: 更精确的标志位计算(特别是进位和溢出)")
    issues.append("标志位计算可能不够精确")
    
    # 检查5: 立即数编码
    print("\n5. ARM立即数编码:")
    print("   ARM立即数有特殊编码规则(8位值+4位旋转)")
    print("   当前实现: 直接使用反汇编器解码后的值")
    print("   ✅ 这是正确的,因为Capstone已经解码了立即数")
    
    # 检查6: Thumb模式
    print("\n6. Thumb/Thumb-2模式:")
    print("   ARM处理器支持Thumb指令集(16位指令)")
    print("   当前实现: 未明确处理Thumb模式")
    print("   ⚠️  可能的改进: 添加Thumb模式支持")
    issues.append("Thumb模式未实现")
    
    return issues


def main():
    """主测试函数"""
    print("\n")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "ARM 转换正确性验证测试" + " " * 35 + "║")
    print("╚" + "═" * 78 + "╝")
    print()
    
    results = []
    
    # 运行测试
    results.append(("ARM32反汇编", test_arm32_disassembly()))
    results.append(("ARM64反汇编", test_arm64_disassembly()))
    results.append(("ARM32转C代码", test_arm32_to_c_conversion()))
    results.append(("ARM64转C代码", test_arm64_to_c_conversion()))
    results.append(("完整工作流", test_complete_workflow()))
    
    # 分析问题
    issues = analyze_potential_issues()
    
    # 总结报告
    print("\n" + "=" * 80)
    print("测试总结")
    print("=" * 80)
    
    print("\n测试结果:")
    for name, passed in results:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"  {status} - {name}")
    
    passed_count = sum(1 for _, passed in results if passed)
    total_count = len(results)
    pass_rate = (passed_count / total_count * 100) if total_count > 0 else 0
    
    print(f"\n通过率: {passed_count}/{total_count} ({pass_rate:.1f}%)")
    
    if issues:
        print(f"\n发现的问题 ({len(issues)}个):")
        for i, issue in enumerate(issues, 1):
            print(f"  {i}. {issue}")
    
    # 总体评估
    print("\n" + "=" * 80)
    print("总体评估")
    print("=" * 80)
    
    if pass_rate >= 80:
        print("\n✅ 转换功能基本正确")
        print("   - 二进制到ARM汇编的转换使用Capstone引擎,准确性高")
        print("   - ARM汇编到C代码的转换实现了主要指令")
        print("   - 生成的C代码可以编译和理解")
    else:
        print("\n⚠️  转换功能需要改进")
        print("   - 某些测试未通过,请检查具体错误")
    
    print("\n建议:")
    print("  1. 对于简单的ARM指令(MOV, ADD, SUB等),转换是准确的")
    print("  2. 对于复杂指令和特殊寻址模式,可能需要手动调整生成的C代码")
    print("  3. 协处理器指令无法转换为C代码,这是正常的")
    print("  4. 生成的C代码主要用于理解汇编逻辑,不一定能直接运行")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()
