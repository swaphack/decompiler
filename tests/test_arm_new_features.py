#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ARM新功能测试
==============

测试新实现的ARM转换功能
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from converter.cpp.arm.arm_converter import ARMAssemblyToCConverter
from converter.cpp.arm.arm64_converter import ARM64AssemblyToCConverter


def test_conditional_execution():
    """测试条件执行"""
    print("=" * 80)
    print("测试: 条件执行支持")
    print("=" * 80)
    
    test_cases = [
        {
            'name': 'MOV with EQ condition',
            'asm': '0x1000: moveq r0, #10',
            'expected': ['if', 'cpsr.zero_flag', 'reg_r0 = 10']
        },
        {
            'name': 'ADD with NE condition',
            'asm': '0x1000: addne r0, r1, r2',
            'expected': ['if', '!cpsr.zero_flag', 'reg_r0']
        },
        {
            'name': 'SUB with GT condition',
            'asm': '0x1000: subgt r0, r1, #5',
            'expected': ['if', 'cpsr.zero_flag', 'reg_r0']
        },
    ]
    
    converter = ARMAssemblyToCConverter()
    all_passed = True
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n测试 {i}: {test['name']}")
        print(f"  汇编: {test['asm']}")
        
        try:
            c_code = converter.convert_assembly_line(test['asm'])
            print(f"  C代码: {c_code.strip()}")
            
            passed = all(exp in c_code for exp in test['expected'])
            if passed:
                print(f"  ✅ 通过")
            else:
                print(f"  ❌ 失败: 期望包含 {test['expected']}")
                all_passed = False
                
        except Exception as e:
            print(f"  ❌ 异常: {e}")
            all_passed = False
    
    return all_passed


def test_enhanced_flags():
    """测试增强的标志位计算"""
    print("\n" + "=" * 80)
    print("测试: 增强的标志位计算")
    print("=" * 80)
    
    test_cases = [
        {
            'name': 'ADD with flag calculation',
            'asm': '0x1000: add r0, r1, r2',
            'expected': ['set_flags_add', '__op1', '__op2']
        },
        {
            'name': 'SUB with flag calculation',
            'asm': '0x1000: sub r0, r1, r2',
            'expected': ['set_flags_sub', '__op1', '__op2']
        },
    ]
    
    converter = ARMAssemblyToCConverter()
    all_passed = True
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n测试 {i}: {test['name']}")
        print(f"  汇编: {test['asm']}")
        
        try:
            c_code = converter.convert_assembly_line(test['asm'])
            print(f"  C代码: {c_code.strip()}")
            
            passed = all(exp in c_code for exp in test['expected'])
            if passed:
                print(f"  ✅ 通过")
            else:
                print(f"  ❌ 失败: 期望包含 {test['expected']}")
                all_passed = False
                
        except Exception as e:
            print(f"  ❌ 异常: {e}")
            all_passed = False
    
    return all_passed


def test_new_instructions():
    """测试新增的指令"""
    print("\n" + "=" * 80)
    print("测试: 新增指令支持")
    print("=" * 80)
    
    test_cases = [
        {
            'name': 'MVN (Move NOT)',
            'asm': '0x1000: mvn r0, r1',
            'expected': ['reg_r0 = ~reg_r1']
        },
        {
            'name': 'ADC (Add with Carry)',
            'asm': '0x1000: adc r0, r1, r2',
            'expected': ['reg_r0', 'reg_r1', 'reg_r2', 'cpsr.carry_flag']
        },
        {
            'name': 'SBC (Subtract with Carry)',
            'asm': '0x1000: sbc r0, r1, r2',
            'expected': ['reg_r0', 'reg_r1', 'reg_r2', 'carry_flag']
        },
        {
            'name': 'RSB (Reverse Subtract)',
            'asm': '0x1000: rsb r0, r1, r2',
            'expected': ['reg_r0', 'reg_r2 - reg_r1']
        },
        {
            'name': 'BIC (Bit Clear)',
            'asm': '0x1000: bic r0, r1, r2',
            'expected': ['reg_r0', 'reg_r1 & ~reg_r2']
        },
        {
            'name': 'CMN (Compare Negative)',
            'asm': '0x1000: cmn r0, r1',
            'expected': ['set_flags_add', '__op1', '__op2']
        },
        {
            'name': 'TEQ (Test Equivalence)',
            'asm': '0x1000: teq r0, r1',
            'expected': ['set_flags_from_result', '^']
        },
        {
            'name': 'LSL (Logical Shift Left)',
            'asm': '0x1000: lsl r0, r1, #2',
            'expected': ['reg_r0', 'reg_r1', '<<', '2']
        },
        {
            'name': 'LSR (Logical Shift Right)',
            'asm': '0x1000: lsr r0, r1, #4',
            'expected': ['reg_r0', 'reg_r1', '>>', '4']
        },
    ]
    
    converter = ARMAssemblyToCConverter()
    all_passed = True
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n测试 {i}: {test['name']}")
        print(f"  汇编: {test['asm']}")
        
        try:
            c_code = converter.convert_assembly_line(test['asm'])
            print(f"  C代码: {c_code.strip()}")
            
            if c_code and not c_code.strip().startswith('//'):
                passed = all(exp in c_code for exp in test['expected'])
                if passed:
                    print(f"  ✅ 通过")
                else:
                    print(f"  ⚠️  生成了代码但可能不完整")
                    print(f"     期望包含: {test['expected']}")
                    all_passed = False
            else:
                print(f"  ❌ 失败: 未生成有效C代码")
                all_passed = False
                
        except Exception as e:
            print(f"  ❌ 异常: {e}")
            import traceback
            traceback.print_exc()
            all_passed = False
    
    return all_passed


def test_shift_operations():
    """测试移位操作"""
    print("\n" + "=" * 80)
    print("测试: 移位操作支持")
    print("=" * 80)
    
    test_cases = [
        {
            'name': 'ASR (Arithmetic Shift Right)',
            'asm': '0x1000: asr r0, r1, #3',
            'expected': ['reg_r0', 'int32_t', 'reg_r1', '>>', '3']
        },
        {
            'name': 'ROR (Rotate Right)',
            'asm': '0x1000: ror r0, r1, #8',
            'expected': ['reg_r0', 'reg_r1', '>>', '8', '<<', '32']
        },
    ]
    
    converter = ARMAssemblyToCConverter()
    all_passed = True
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n测试 {i}: {test['name']}")
        print(f"  汇编: {test['asm']}")
        
        try:
            c_code = converter.convert_assembly_line(test['asm'])
            print(f"  C代码: {c_code.strip()}")
            
            if c_code and not c_code.strip().startswith('//'):
                passed = all(exp in c_code for exp in test['expected'])
                if passed:
                    print(f"  ✅ 通过")
                else:
                    print(f"  ⚠️  生成了代码但可能不完整")
                    all_passed = False
            else:
                print(f"  ❌ 失败: 未生成有效C代码")
                all_passed = False
                
        except Exception as e:
            print(f"  ❌ 异常: {e}")
            all_passed = False
    
    return all_passed


def test_complete_program():
    """测试完整程序生成"""
    print("\n" + "=" * 80)
    print("测试: 完整程序生成")
    print("=" * 80)
    
    # 包含条件执行的示例代码
    asm_code = """
0x1000: cmp r0, #0
0x1004: moveq r1, #1
0x1008: movne r1, #0
0x100c: add r2, r0, r1
"""
    
    converter = ARMAssemblyToCConverter()
    c_code = converter.convert_assembly_to_c(asm_code)
    
    print("\n生成的C代码片段:")
    print("-" * 80)
    
    # 只显示main函数部分
    lines = c_code.split('\n')
    in_main = False
    line_count = 0
    for line in lines:
        if 'int main()' in line:
            in_main = True
        if in_main and line_count < 30:
            print(line)
            line_count += 1
            if 'return 0' in line:
                break
    
    print("-" * 80)
    
    # 验证
    checks = [
        ('包含条件判断', 'if' in c_code and 'cpsr' in c_code),
        ('包含标志位设置', 'set_flags' in c_code),
        ('包含增强的标志位函数', 'set_flags_add' in c_code or 'set_flags_sub' in c_code),
    ]
    
    print("\n验证结果:")
    all_passed = True
    for check_name, result in checks:
        status = "✅" if result else "❌"
        print(f"  {status} {check_name}")
        if not result:
            all_passed = False
    
    return all_passed


def main():
    """主测试函数"""
    print("\n")
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 25 + "ARM新功能测试" + " " * 41 + "║")
    print("╚" + "═" * 78 + "╝")
    print()
    
    results = []
    
    # 运行测试
    results.append(("条件执行", test_conditional_execution()))
    results.append(("增强标志位", test_enhanced_flags()))
    results.append(("新增指令", test_new_instructions()))
    results.append(("移位操作", test_shift_operations()))
    results.append(("完整程序", test_complete_program()))
    
    # 总结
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
    
    if pass_rate >= 80:
        print("\n✅ 新功能实现成功!")
    else:
        print("\n⚠️  部分功能需要改进")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    main()
