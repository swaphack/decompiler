#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实际SO文件转换测试
================

使用真实的libgame.so测试机器码->汇编->C/C++转换
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.decompiler import Decompiler
from core.disassembler import DisassemblerEngine
from converter.cpp.arm.arm_converter import ARMAssemblyToCConverter
from platforms.types import Architecture
import capstone


def test_libgame_conversion():
    """测试libgame.so的转换"""
    so_file = "I:/Tools/lib/armeabi-v7a/libgame.so"
    
    print("╔" + "═" * 78 + "╗")
    print("║" + " " * 20 + "libgame.so 转换测试" + " " * 38 + "║")
    print("╚" + "═" * 78 + "╝")
    print()
    
    # 1. 分析文件
    print("=" * 80)
    print("步骤 1: 分析SO文件")
    print("=" * 80)
    
    decompiler = Decompiler()
    
    try:
        file_info = decompiler.analyze_file(so_file)
        print(f"文件路径: {file_info['path']}")
        print(f"文件大小: {file_info['size']:,} bytes")
        print(f"文件格式: {file_info['format']}")
        print(f"架构: {file_info['architecture']}")
    except Exception as e:
        print(f"❌ 分析失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 2. 提取代码段
    print("\n" + "=" * 80)
    print("步骤 2: 提取代码段")
    print("=" * 80)
    
    try:
        code_sections = decompiler.extract_code_sections(so_file)
        print(f"找到 {len(code_sections)} 个代码段")
        
        for i, (code, base_addr) in enumerate(code_sections[:3]):  # 只显示前3个
            print(f"  段 {i+1}: 基址=0x{base_addr:x}, 大小={len(code)} bytes")
    except Exception as e:
        print(f"❌ 提取代码段失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 3. 反汇编前256字节
    print("\n" + "=" * 80)
    print("步骤 3: 机器码 -> 汇编 (测试前256字节)")
    print("=" * 80)
    
    if not code_sections:
        print("❌ 没有代码段可供测试")
        return False
    
    code, base_addr = code_sections[0]
    test_code = code  # 只测试前256字节
    
    try:
        disasm = DisassemblerEngine()
        instructions = disasm.disassemble(test_code, Architecture.ARM, base_addr)
        
        print(f"\n成功反汇编 {len(instructions)} 条指令:")
        print("-" * 80)
        
        # 显示前20条指令
        asm_lines = []
        for i, insn in enumerate(instructions[:20]):
            asm_line = f"{insn['address']}: {insn['mnemonic']} {insn['operands']}"
            asm_lines.append(asm_line)
            print(f"  {asm_line}")
        
        if len(instructions) > 20:
            print(f"  ... (还有 {len(instructions) - 20} 条指令)")
        
        print("-" * 80)
        
    except Exception as e:
        print(f"❌ 反汇编失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 4. 汇编转C/C++
    print("\n" + "=" * 80)
    print("步骤 4: 汇编 -> C/C++ (前20条指令)")
    print("=" * 80)
    
    try:
        converter = ARMAssemblyToCConverter()
        
        # 准备汇编代码
        asm_code = "\n".join(asm_lines)
        
        print("\n输入汇编代码:")
        print("-" * 80)
        print(asm_code)
        print("-" * 80)
        
        # 转换为C代码
        print("\n转换为C代码:")
        print("-" * 80)
        
        c_code = converter.convert_assembly_to_c(asm_code)
        
        # 提取main函数部分显示
        lines = c_code.split('\n')
        in_main = False
        main_lines = []
        
        for line in lines:
            if 'int main()' in line:
                in_main = True
            if in_main:
                main_lines.append(line)
                if 'return 0' in line:
                    main_lines.append('}')
                    break
        
        if main_lines:
            for line in main_lines[:50]:  # 显示前50行
                print(line)
            if len(main_lines) > 50:
                print(f"... (还有 {len(main_lines) - 50} 行)")
        else:
            # 如果没找到main,显示全部
            for line in lines[:50]:
                print(line)
        
        print("-" * 80)
        
    except Exception as e:
        print(f"❌ 汇编转C失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # 5. 测试具体的指令模式
    print("\n" + "=" * 80)
    print("步骤 5: 测试常见指令转换")
    print("=" * 80)
    
    test_instructions = []
    
    # 收集不同类型的指令
    instruction_types = {
        'mov': [],
        'ldr': [],
        'str': [],
        'add': [],
        'sub': [],
        'b': [],
        'bl': [],
        'push': [],
        'pop': [],
        'cmp': [],
    }
    
    for insn in instructions:
        mnemonic = insn['mnemonic'].lower()
        base_mnemonic = mnemonic.rstrip('0123456789')
        
        # 移除条件后缀
        for suffix in ['eq', 'ne', 'cs', 'cc', 'mi', 'pl', 'vs', 'vc', 'hi', 'ls', 'ge', 'lt', 'gt', 'le']:
            if base_mnemonic.endswith(suffix):
                base_mnemonic = base_mnemonic[:-len(suffix)]
                break
        
        if base_mnemonic in instruction_types:
            if len(instruction_types[base_mnemonic]) < 2:  # 每种收集2个
                asm_line = f"{insn['address']}: {insn['mnemonic']} {insn['operands']}"
                instruction_types[base_mnemonic].append(asm_line)
    
    # 测试每种指令
    print("\n测试各类指令转换:")
    success_count = 0
    total_count = 0
    
    for inst_type, examples in instruction_types.items():
        if not examples:
            continue
        
        print(f"\n  {inst_type.upper()} 指令:")
        for asm_line in examples:
            total_count += 1
            try:
                c_result = converter.convert_assembly_line(asm_line)
                if c_result and not c_result.strip().startswith('//'):
                    print(f"    [OK] {asm_line}")
                    print(f"       -> {c_result.strip()}")
                    success_count += 1
                else:
                    print(f"    [WARN] {asm_line}")
                    print(f"       -> {c_result.strip() if c_result else 'None'}")
            except Exception as e:
                print(f"    [ERROR] {asm_line}")
                print(f"       -> Error: {e}")
    
    print(f"\n指令转换成功率: {success_count}/{total_count} ({success_count/total_count*100:.1f}%)")
    
    # 6. 检测问题
    print("\n" + "=" * 80)
    print("步骤 6: 问题检测")
    print("=" * 80)
    
    issues = []
    
    # 检查未转换的指令
    unconverted = []
    for insn in instructions[:50]:  # 检查前50条
        asm_line = f"{insn['address']}: {insn['mnemonic']} {insn['operands']}"
        try:
            c_result = converter.convert_assembly_line(asm_line)
            if c_result and c_result.strip().startswith('//'):
                unconverted.append((asm_line, insn['mnemonic']))
        except:
            pass
    
    if unconverted:
        # 统计未转换指令
        mnemonic_count = {}
        for _, mnemonic in unconverted:
            base = mnemonic.lower()
            for suffix in ['eq', 'ne', 'cs', 'cc', 'mi', 'pl', 'vs', 'vc', 'hi', 'ls', 'ge', 'lt', 'gt', 'le']:
                if base.endswith(suffix):
                    base = base[:-len(suffix)]
                    break
            mnemonic_count[base] = mnemonic_count.get(base, 0) + 1
        
        issues.append(f"发现 {len(unconverted)} 条未转换指令")
        print(f"\n[WARN] 发现 {len(unconverted)} 条未转换的指令:")
        for mnemonic, count in sorted(mnemonic_count.items(), key=lambda x: -x[1])[:5]:
            print(f"    {mnemonic}: {count} 次")
    
    # 总结
    print("\n" + "=" * 80)
    print("测试总结")
    print("=" * 80)
    
    if not issues:
        print("\n[OK] 所有测试通过!")
        print(f"   - 成功分析SO文件")
        print(f"   - 成功提取代码段")
        print(f"   - 成功反汇编 {len(instructions)} 条指令")
        print(f"   - 成功转换为C代码")
        return True
    else:
        print("\n[WARN] 发现以下问题:")
        for i, issue in enumerate(issues, 1):
            print(f"   {i}. {issue}")
        return False


def analyze_unconverted_instructions():
    """详细分析未转换的指令"""
    print("\n" + "=" * 80)
    print("详细分析未转换指令")
    print("=" * 80)
    
    so_file = "I:/Tools/lib/armeabi-v7a/libgame.so"
    
    decompiler = Decompiler()
    code_sections = decompiler.extract_code_sections(so_file)
    
    if not code_sections:
        print("没有代码段")
        return
    
    code, base_addr = code_sections[0]
    test_code = code[:1024]  # 测试前1KB
    
    disasm = DisassemblerEngine()
    instructions = disasm.disassemble(test_code, Architecture.ARM, base_addr)
    
    converter = ARMAssemblyToCConverter()
    
    # 收集未转换的指令
    unconverted_details = {}
    
    for insn in instructions:
        asm_line = f"{insn['address']}: {insn['mnemonic']} {insn['operands']}"
        
        try:
            c_result = converter.convert_assembly_line(asm_line)
            if c_result and c_result.strip().startswith('//'):
                mnemonic = insn['mnemonic'].lower()
                
                # 移除条件后缀
                base_mnemonic = mnemonic
                for suffix in ['eq', 'ne', 'cs', 'cc', 'mi', 'pl', 'vs', 'vc', 'hi', 'ls', 'ge', 'lt', 'gt', 'le']:
                    if base_mnemonic.endswith(suffix):
                        base_mnemonic = base_mnemonic[:-len(suffix)]
                        break
                
                if base_mnemonic not in unconverted_details:
                    unconverted_details[base_mnemonic] = []
                
                if len(unconverted_details[base_mnemonic]) < 3:  # 每种保留3个示例
                    unconverted_details[base_mnemonic].append({
                        'asm': asm_line,
                        'mnemonic': insn['mnemonic'],
                        'operands': insn['operands']
                    })
        except Exception as e:
            pass
    
    if unconverted_details:
        print(f"\n发现 {len(unconverted_details)} 种未实现的指令类型:\n")
        
        for i, (base_mnemonic, examples) in enumerate(sorted(unconverted_details.items()), 1):
            print(f"{i}. {base_mnemonic.upper()} ({len(examples)} 个示例)")
            for example in examples:
                print(f"   {example['asm']}")
            print()
    else:
        print("\n[OK] 所有指令都已支持转换!")


if __name__ == "__main__":
    success = test_libgame_conversion()
    
    if not success:
        print("\n" + "=" * 80)
        analyze_unconverted_instructions()
