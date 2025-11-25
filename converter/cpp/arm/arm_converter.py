#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ARM/ARM64 Assembly to C/C++ Converter
======================================

Converts ARM and ARM64 assembly instructions to equivalent C/C++ code.
"""

from typing import List, Optional
from ..base_converter import BaseAssemblyToCConverter
from ...converters import Register


class ARMAssemblyToCConverter(BaseAssemblyToCConverter):
    """Converts ARM assembly code to C/C++ code"""
    
    def setup_registers(self):
        """Setup register mappings for ARM"""
        # ARM registers (r0-r15, including special registers)
        self.registers = {}
        for i in range(16):
            reg_name = f'r{i}'
            self.registers[reg_name] = Register(reg_name, 4)
        
        # Special ARM registers
        self.registers['sp'] = Register('sp', 4, 'r13')  # Stack pointer
        self.registers['lr'] = Register('lr', 4, 'r14')  # Link register
        self.registers['pc'] = Register('pc', 4, 'r15')  # Program counter
        
        # Register to C variable mapping
        self.reg_to_var = {}
        for i in range(16):
            self.reg_to_var[f'r{i}'] = f'reg_r{i}'
        self.reg_to_var['sp'] = 'reg_sp'
        self.reg_to_var['lr'] = 'reg_lr'
        self.reg_to_var['pc'] = 'reg_pc'
    
    def generate_c_headers(self) -> List[str]:
        """Generate C/C++ headers and variable declarations"""
        headers = [
            "// Generated C code from ARM assembly disassembly",
            "// Note: This is a best-effort conversion and may not be completely accurate",
            "",
            "#include <stdint.h>",
            "#include <stdio.h>",
            "#include <stdlib.h>",
            "#include <string.h>",
            "",
            "// ARM Register variables",
        ]
        
        # Add register declarations
        reg_decls = []
        for i in range(16):
            reg_decls.append(f"reg_r{i}")
        reg_decls.extend(["reg_sp", "reg_lr", "reg_pc"])
        
        headers.append(f"uint32_t {', '.join(reg_decls)} = 0;")
        headers.extend([
            "",
            "// Flags register (CPSR)",
            "struct {",
            "    int negative_flag;",
            "    int zero_flag;",
            "    int carry_flag;",
            "    int overflow_flag;",
            "} cpsr = {0};",
            "",
            "// Memory simulation",
            "uint8_t memory[0x100000];  // 1MB of simulated memory",
            "",
            "// Helper functions",
            "void set_flags_from_result(uint32_t result) {",
            "    cpsr.zero_flag = (result == 0);",
            "    cpsr.negative_flag = (result & 0x80000000) != 0;",
            "}",
            "",
            "void set_flags_add(uint32_t op1, uint32_t op2, uint32_t result) {",
            "    cpsr.zero_flag = (result == 0);",
            "    cpsr.negative_flag = (result & 0x80000000) != 0;",
            "    // Carry: unsigned overflow",
            "    cpsr.carry_flag = (result < op1);",
            "    // Overflow: signed overflow (same sign inputs, different sign output)",
            "    cpsr.overflow_flag = ((op1 ^ result) & (op2 ^ result) & 0x80000000) != 0;",
            "}",
            "",
            "void set_flags_sub(uint32_t op1, uint32_t op2, uint32_t result) {",
            "    cpsr.zero_flag = (result == 0);",
            "    cpsr.negative_flag = (result & 0x80000000) != 0;",
            "    // Carry: NOT borrow (op1 >= op2)",
            "    cpsr.carry_flag = (op1 >= op2);",
            "    // Overflow: signed overflow (different sign inputs, op1 sign != result sign)",
            "    cpsr.overflow_flag = ((op1 ^ op2) & (op1 ^ result) & 0x80000000) != 0;",
            "}",
            "",
            "uint32_t read_memory(uint32_t address, int size) {",
            "    if (address >= sizeof(memory)) return 0;",
            "    uint32_t value = 0;",
            "    for (int i = 0; i < size && (address + i) < sizeof(memory); i++) {",
            "        value |= (uint32_t)memory[address + i] << (i * 8);",
            "    }",
            "    return value;",
            "}",
            "",
            "void write_memory(uint32_t address, uint32_t value, int size) {",
            "    if (address >= sizeof(memory)) return;",
            "    for (int i = 0; i < size && (address + i) < sizeof(memory); i++) {",
            "        memory[address + i] = (value >> (i * 8)) & 0xFF;",
            "    }",
            "}",
            "",
            "int main() {",
            "    // Initialize stack pointer",
            "    reg_sp = 0x80000;",
            "",
            "    // Assembly code conversion begins here"
        ])
        return headers
    
    def convert_assembly_line(self, line: str) -> Optional[str]:
        """Convert a single assembly line to C code"""
        if not line or line.startswith(';'):
            if line.startswith(';'):
                return f"    // {line[1:].strip()}"
            return ""
        
        # ARM instruction format: 0x1fbc5ad: b5 03 af 2d stchs	p3, c0, [pc, #0x2d4]!
        return self._convert_arm_instruction(line)
    
    def _convert_arm_instruction(self, line: str) -> str:
        """Convert ARM assembly instruction to C code"""
        # Handle various formats:
        # 1. "0x1000: mov r0, #10"
        # 2. "0x1000: 0a 00 a0 e3 mov r0, #10"
        # 3. "mov r0, #10"
        # 4. Tab-separated format
        
        instruction = None
        operands = ""
        
        # First, split by tab to separate instruction from operands if tab exists
        if '\t' in line:
            tab_parts = line.split('\t', 1)
            if len(tab_parts) == 2:
                # First part has address and bytes, second part has instruction and operands
                first_part = tab_parts[0].strip()
                second_part = tab_parts[1].strip()
                
                # Parse first part to find instruction
                first_parts = first_part.split()
                instruction_idx = 0
                
                # Skip address if present (format: 0x...:)
                if first_parts and ':' in first_parts[0]:
                    instruction_idx = 1
                
                # Skip hex bytes (2-character hex pairs)
                while instruction_idx < len(first_parts):
                    part = first_parts[instruction_idx]
                    # Check if it's a hex byte (2 hex digits) or address
                    if len(part) == 2 and all(c in '0123456789abcdefABCDEF' for c in part):
                        instruction_idx += 1
                    elif ':' in part or (part.startswith('0x') and len(part) > 2):
                        instruction_idx += 1
                    else:
                        # Found instruction
                        instruction = part
                        break
                
                # If instruction not found in first part, check second part
                if not instruction:
                    second_parts = second_part.split(None, 1)  # Split into max 2 parts
                    if second_parts:
                        instruction = second_parts[0]
                        operands = second_parts[1] if len(second_parts) > 1 else ""
                    else:
                        operands = second_part
                else:
                    # Instruction found in first part, operands are in second part (after tab)
                    operands = second_part
            else:
                # Fallback: treat as space-separated
                parts = line.split()
                instruction, operands = self._parse_instruction_from_parts(parts)
        else:
            # Space-separated format - parse more carefully
            # Split into parts
            parts = line.split()
            if not parts:
                return ""
            
            # Try to find instruction mnemonic
            instruction_idx = 0
            
            # Skip address (0x...:)
            if parts and ':' in parts[0]:
                instruction_idx = 1
            
            # Skip hex bytes (groups of 2-char hex)
            while instruction_idx < len(parts):
                part = parts[instruction_idx]
                # Check if it's a hex byte
                if len(part) == 2 and all(c in '0123456789abcdefABCDEF' for c in part):
                    instruction_idx += 1
                elif ':' in part:
                    instruction_idx += 1
                else:
                    # This should be the instruction
                    break
            
            # Get instruction
            if instruction_idx < len(parts):
                instruction = parts[instruction_idx]
                # Get operands (everything after instruction)
                if instruction_idx + 1 < len(parts):
                    # Join remaining parts, handling commas properly
                    operand_parts = parts[instruction_idx + 1:]
                    operands = ' '.join(operand_parts)
        
        if not instruction:
            return f"    // {line}"
        
        # Convert instruction
        c_code = self.convert_instruction(instruction, operands)
        if c_code:
            return f"    {c_code}"
        else:
            return f"    // {instruction} {operands}  // ARM instruction - manual conversion needed"
    
    def _parse_instruction_from_parts(self, parts: list) -> tuple:
        """Parse instruction and operands from space-separated parts"""
        if not parts:
            return None, ""
        
        instruction = None
        operands = ""
        instruction_idx = 0
        
        # Skip address (format: 0x...:)
        if ':' in parts[0]:
            instruction_idx = 1
        
        # Skip hex bytes (2-character hex pairs or longer hex values)
        while instruction_idx < len(parts):
            part = parts[instruction_idx]
            # Check if it's a hex byte (2 hex digits) or address
            if len(part) == 2 and all(c in '0123456789abcdefABCDEF' for c in part):
                instruction_idx += 1
            elif ':' in part or (part.startswith('0x') and len(part) > 2):
                instruction_idx += 1
            elif len(part) > 2 and all(c in '0123456789abcdefABCDEF' for c in part):
                # Longer hex value, might be address
                instruction_idx += 1
            else:
                # Found instruction
                instruction = part
                instruction_idx += 1
                break
        
        # Get operands
        if instruction and instruction_idx < len(parts):
            operands = ' '.join(parts[instruction_idx:])
        
        return instruction, operands
    
    def convert_instruction(self, instruction: str, operands: str) -> Optional[str]:
        """Convert a specific ARM instruction to C code"""
        instruction_lower = instruction.lower()
        
        # Remove conditional suffix (eq, ne, cs, etc.)
        # But preserve the original instruction for coprocessor instructions
        original_instruction = instruction_lower
        base_instruction = instruction_lower
        conditional_suffixes = ['eq', 'ne', 'cs', 'cc', 'mi', 'pl', 'vs', 'vc', 
                               'hi', 'ls', 'ge', 'lt', 'gt', 'le', 'al', 'hs', 'lo']
        condition = None
        
        # List of known base instructions - check if removing suffix gives a valid base
        known_bases = ['mov', 'mvn', 'add', 'adc', 'sub', 'sbc', 'rsb', 'rsc', 'mul', 'mla',
                      'and', 'orr', 'eor', 'bic', 'cmp', 'cmn', 'tst', 'teq',
                      'ldr', 'str', 'ldm', 'stm', 'ldrb', 'strb', 'ldrh', 'strh',
                      'b', 'bl', 'bx', 'blx', 'push', 'pop',
                      'lsl', 'lsr', 'asr', 'ror', 'rrx']
        
        for suffix in conditional_suffixes:
            if base_instruction.endswith(suffix) and len(base_instruction) > len(suffix):
                potential_base = base_instruction[:-len(suffix)]
                # Only strip suffix if it results in a known instruction
                if potential_base in known_bases:
                    condition = suffix
                    base_instruction = potential_base
                    break
        
        # Data processing instructions
        if base_instruction == 'mov':
            return self.convert_mov(operands, condition)
        elif base_instruction == 'mvn':
            return self.convert_mvn(operands, condition)
        elif base_instruction == 'add':
            return self.convert_add(operands, condition)
        elif base_instruction == 'adc':
            return self.convert_adc(operands, condition)
        elif base_instruction == 'sub':
            return self.convert_sub(operands, condition)
        elif base_instruction == 'sbc':
            return self.convert_sbc(operands, condition)
        elif base_instruction == 'rsb':
            return self.convert_rsb(operands, condition)
        elif base_instruction == 'mul':
            return self.convert_mul(operands, condition)
        elif base_instruction == 'and':
            return self.convert_and(operands, condition)
        elif base_instruction == 'orr':
            return self.convert_or(operands, condition)
        elif base_instruction == 'eor':
            return self.convert_xor(operands, condition)
        elif base_instruction == 'bic':
            return self.convert_bic(operands, condition)
        elif base_instruction == 'cmp':
            return self.convert_cmp(operands, condition)
        elif base_instruction == 'cmn':
            return self.convert_cmn(operands, condition)
        elif base_instruction == 'tst':
            return self.convert_test(operands, condition)
        elif base_instruction == 'teq':
            return self.convert_teq(operands, condition)
        
        # Shift and rotate instructions
        elif base_instruction in ['lsl', 'lsr', 'asr', 'ror']:
            return self.convert_shift(base_instruction, operands, condition)
        
        # Memory instructions
        elif base_instruction in ['ldr', 'str']:
            return self.convert_memory(base_instruction, operands, condition)
        elif base_instruction in ['ldm', 'stm']:
            return self.convert_multiple_memory(base_instruction, operands, condition)
        
        # Branch instructions
        elif base_instruction == 'b':
            return self.convert_branch(operands, condition, link=False)
        elif base_instruction == 'bl':
            return self.convert_branch(operands, condition, link=True)
        elif base_instruction == 'bx':
            return self.convert_branch_exchange(operands, condition)
        
        # Stack instructions
        elif base_instruction == 'push':
            return self.convert_push(operands, condition)
        elif base_instruction == 'pop':
            return self.convert_pop(operands, condition)
        
        # Coprocessor instructions
        # Handle variants like stchs (stc with conditional suffix 'hs'), cdpls, etc.
        # Use original_instruction to preserve conditional suffixes
        elif original_instruction.startswith('stc') or original_instruction.startswith('ldc') or \
             original_instruction.startswith('mcr') or original_instruction.startswith('mrc') or \
             original_instruction.startswith('cdp') or original_instruction.startswith('mcrr'):
            return self.convert_coprocessor(instruction, operands, condition)
        
        return None
    
    def convert_mov(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert MOV instruction"""
        parts = self.parse_operands(operands, 2)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src = parts[1]
        dest_var = self.operand_to_c_var(dest)
        src_expr = self.operand_to_c_expr(src)
        code = f"{dest_var} = {src_expr};"
        return self._apply_condition(code, condition)
    
    def convert_add(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert ADD instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        
        # Use enhanced flag calculation for ADD
        code = f"{{ uint32_t __op1 = {src1_expr}, __op2 = {src2_expr}; {dest_var} = __op1 + __op2; set_flags_add(__op1, __op2, {dest_var}); }}"
        return self._apply_condition(code, condition)
    
    def convert_sub(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert SUB instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        
        # Use enhanced flag calculation for SUB
        code = f"{{ uint32_t __op1 = {src1_expr}, __op2 = {src2_expr}; {dest_var} = __op1 - __op2; set_flags_sub(__op1, __op2, {dest_var}); }}"
        return self._apply_condition(code, condition)
    
    def convert_mul(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert MUL instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else dest
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        code = f"{dest_var} = {src1_expr} * {src2_expr}; set_flags_from_result({dest_var});"
        return self._apply_condition(code, condition)
    
    def convert_and(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert AND instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        code = f"{dest_var} = {src1_expr} & {src2_expr}; set_flags_from_result({dest_var});"
        return self._apply_condition(code, condition)
    
    def convert_or(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert ORR instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        code = f"{dest_var} = {src1_expr} | {src2_expr}; set_flags_from_result({dest_var});"
        return self._apply_condition(code, condition)
    
    def convert_xor(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert EOR (XOR) instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        code = f"{dest_var} = {src1_expr} ^ {src2_expr}; set_flags_from_result({dest_var});"
        return self._apply_condition(code, condition)
    
    def convert_mvn(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert MVN (Move NOT) instruction"""
        parts = self.parse_operands(operands, 2)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src = parts[1]
        dest_var = self.operand_to_c_var(dest)
        src_expr = self.operand_to_c_expr(src)
        code = f"{dest_var} = ~{src_expr};"
        return self._apply_condition(code, condition)
    
    def convert_adc(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert ADC (Add with Carry) instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        code = f"{dest_var} = {src1_expr} + {src2_expr} + cpsr.carry_flag;"
        return self._apply_condition(code, condition)
    
    def convert_sbc(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert SBC (Subtract with Carry) instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        code = f"{dest_var} = {src1_expr} - {src2_expr} - !cpsr.carry_flag;"
        return self._apply_condition(code, condition)
    
    def convert_rsb(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert RSB (Reverse Subtract) instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        code = f"{dest_var} = {src2_expr} - {src1_expr};"
        return self._apply_condition(code, condition)
    
    def convert_bic(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert BIC (Bit Clear) instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        code = f"{dest_var} = {src1_expr} & ~{src2_expr};"
        return self._apply_condition(code, condition)
    
    def convert_cmn(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert CMN (Compare Negative) instruction"""
        parts = self.parse_operands(operands, 2)
        if len(parts) < 2:
            return None
        op1_expr = self.operand_to_c_expr(parts[0])
        op2_expr = self.operand_to_c_expr(parts[1])
        code = f"{{ uint32_t __op1 = {op1_expr}, __op2 = {op2_expr}, __result = __op1 + __op2; set_flags_add(__op1, __op2, __result); }}"
        return self._apply_condition(code, condition)
    
    def convert_teq(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert TEQ (Test Equivalence) instruction"""
        parts = self.parse_operands(operands, 2)
        if len(parts) < 2:
            return None
        op1_expr = self.operand_to_c_expr(parts[0])
        op2_expr = self.operand_to_c_expr(parts[1])
        code = f"set_flags_from_result({op1_expr} ^ {op2_expr});"
        return self._apply_condition(code, condition)
    
    def convert_shift(self, shift_type: str, operands: str, condition: Optional[str] = None) -> str:
        """Convert shift/rotate instructions (LSL, LSR, ASR, ROR)"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src = parts[1]
        amount = parts[2] if len(parts) > 2 else "0"
        
        dest_var = self.operand_to_c_var(dest)
        src_expr = self.operand_to_c_expr(src)
        amount_expr = self.operand_to_c_expr(amount)
        
        shifted = self._apply_shift(src_expr, shift_type, amount_expr)
        code = f"{dest_var} = {shifted};"
        return self._apply_condition(code, condition)
    
    def convert_or(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert ORR instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        return f"{dest_var} = {src1_expr} | {src2_expr}; set_flags_from_result({dest_var});"
    
    def convert_xor(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert EOR instruction"""
        parts = self.parse_operands(operands, 3)
        if len(parts) < 2:
            return None
        dest = parts[0]
        src1 = parts[1]
        src2 = parts[2] if len(parts) > 2 else src1
        
        dest_var = self.operand_to_c_var(dest)
        src1_expr = self.operand_to_c_expr(src1)
        src2_expr = self.operand_to_c_expr(src2)
        return f"{dest_var} = {src1_expr} ^ {src2_expr}; set_flags_from_result({dest_var});"
    
    def convert_cmp(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert CMP instruction"""
        parts = self.parse_operands(operands, 2)
        if len(parts) < 2:
            return None
        op1_expr = self.operand_to_c_expr(parts[0])
        op2_expr = self.operand_to_c_expr(parts[1])
        return f"set_flags_from_result({op1_expr} - {op2_expr});"
    
    def convert_test(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert TST instruction"""
        parts = self.parse_operands(operands, 2)
        if len(parts) < 2:
            return None
        op1_expr = self.operand_to_c_expr(parts[0])
        op2_expr = self.operand_to_c_expr(parts[1])
        return f"set_flags_from_result({op1_expr} & {op2_expr});"
    
    def convert_memory(self, instruction: str, operands: str, condition: Optional[str] = None) -> str:
        """Convert LDR/STR instruction"""
        # Format: ldr r0, [r1, #4] or ldr r0, [r1], #4 or ldr r0, [r1, #4]!
        parts = operands.split(',', 1)
        if len(parts) < 2:
            return None
        
        reg = parts[0].strip()
        addr_expr = parts[1].strip()
        
        reg_var = self.operand_to_c_var(reg)
        
        # Parse address expression
        if addr_expr.startswith('[') and addr_expr.endswith(']'):
            addr_expr = addr_expr[1:-1].strip()
        
        addr_c_expr = self.address_to_c_expr(addr_expr)
        
        if instruction == 'ldr':
            return f"{reg_var} = read_memory({addr_c_expr}, 4);"
        else:  # str
            return f"write_memory({addr_c_expr}, {reg_var}, 4);"
    
    def convert_multiple_memory(self, instruction: str, operands: str, condition: Optional[str] = None) -> str:
        """Convert LDM/STM instruction"""
        # Format: ldm r0, {r1, r2, r3} or stm r0!, {r1, r2, r3}
        parts = operands.split(',', 1)
        if len(parts) < 2:
            return None
        
        base_reg = parts[0].strip().rstrip('!')
        regs_str = parts[1].strip()
        
        # Extract register list
        if regs_str.startswith('{') and regs_str.endswith('}'):
            regs_str = regs_str[1:-1]
        
        regs = [r.strip() for r in regs_str.split(',')]
        
        base_var = self.operand_to_c_var(base_reg)
        lines = []
        
        for reg in regs:
            reg_var = self.operand_to_c_var(reg)
            if instruction == 'ldm':
                lines.append(f"{reg_var} = read_memory({base_var}, 4); {base_var} += 4;")
            else:  # stm
                lines.append(f"write_memory({base_var}, {reg_var}, 4); {base_var} += 4;")
        
        return ' '.join(lines)
    
    def convert_branch(self, operands: str, condition: Optional[str] = None, link: bool = False) -> str:
        """Convert B/BL instruction"""
        target = operands.strip()
        label = self.address_to_label(target)
        if link:
            return f"reg_lr = reg_pc + 4; goto {label};  // Branch with link"
        else:
            return f"goto {label};"
    
    def convert_branch_exchange(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert BX instruction"""
        target = operands.strip()
        target_expr = self.operand_to_c_expr(target)
        return f"reg_pc = {target_expr};  // Branch and exchange"
    
    def convert_push(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert PUSH instruction"""
        # Format: push {r0, r1, r2, lr}
        if operands.startswith('{') and operands.endswith('}'):
            regs_str = operands[1:-1]
            regs = [r.strip() for r in regs_str.split(',')]
            lines = []
            for reg in reversed(regs):  # Push in reverse order
                reg_var = self.operand_to_c_var(reg)
                lines.append(f"reg_sp -= 4; write_memory(reg_sp, {reg_var}, 4);")
            return ' '.join(lines)
        return None
    
    def convert_pop(self, operands: str, condition: Optional[str] = None) -> str:
        """Convert POP instruction"""
        # Format: pop {r0, r1, r2, pc}
        if operands.startswith('{') and operands.endswith('}'):
            regs_str = operands[1:-1]
            regs = [r.strip() for r in regs_str.split(',')]
            lines = []
            for reg in regs:
                reg_var = self.operand_to_c_var(reg)
                lines.append(f"{reg_var} = read_memory(reg_sp, 4); reg_sp += 4;")
            return ' '.join(lines)
        return None
    
    def operand_to_c_var(self, operand: str) -> str:
        """Convert an operand to a C variable name"""
        operand = operand.strip()
        if operand in self.registers:
            return self.reg_to_var.get(operand, f"reg_{operand}")
        if operand.startswith('[') and operand.endswith(']'):
            return f"*(uint32_t*)({self.address_to_c_expr(operand)})"
        return f"/* {operand} */"
    
    def operand_to_c_expr(self, operand: str) -> str:
        """Convert an operand to a C expression"""
        operand = operand.strip()
        if operand in self.registers:
            return self.reg_to_var.get(operand, f"reg_{operand}")
        if operand.startswith('[') and operand.endswith(']'):
            addr_expr = self.address_to_c_expr(operand)
            return f"read_memory({addr_expr}, 4)"
        if operand.startswith('0x') or operand.startswith('#0x'):
            return operand.lstrip('#')
        elif operand.startswith('#') and operand[1:].isdigit():
            return operand[1:]
        elif operand.isdigit() or (operand.startswith('-') and operand[1:].isdigit()):
            return operand
        return self.clean_identifier(operand)
    
    def address_to_c_expr(self, address: str) -> str:
        """Convert a memory address expression to C"""
        if address.startswith('[') and address.endswith(']'):
            inner = address[1:-1].strip()
        else:
            inner = address
        
        # Handle ARM addressing modes: [r0, #4] or [r0, r1] or [r0, r1, lsl #2]
        if '+' in inner:
            parts = inner.split('+')
            expr_parts = []
            for part in parts:
                part = part.strip()
                if part.startswith('#'):
                    expr_parts.append(part[1:])
                elif part in self.registers:
                    expr_parts.append(self.reg_to_var.get(part, f"reg_{part}"))
                else:
                    expr_parts.append(part)
            return ' + '.join(expr_parts)
        elif '-' in inner and not inner.startswith('-'):
            parts = inner.split('-')
            base = parts[0].strip()
            offset = parts[1].strip().lstrip('#')
            if base in self.registers:
                base_var = self.reg_to_var.get(base, f"reg_{base}")
                return f"{base_var} - {offset}"
        elif ',' in inner:
            # Format: [r0, #4] or [r0, r1] or [r0, r1, lsl #2]
            parts = [p.strip() for p in inner.split(',')]
            if len(parts) >= 2:
                base = parts[0]
                base_var = self.reg_to_var.get(base, f"reg_{base}") if base in self.registers else base
                
                # Check for shift operations in offset
                if len(parts) >= 3:
                    # Format: [r0, r1, lsl #2]
                    offset_reg = parts[1]
                    shift_type = parts[2] if len(parts) > 2 else None
                    shift_amount = parts[3].lstrip('#') if len(parts) > 3 else None
                    
                    # Check if parts[2] contains shift type and amount together
                    if shift_type and not shift_amount:
                        # Split "lsl #2" into type and amount
                        shift_parts = shift_type.split()
                        if len(shift_parts) >= 2:
                            shift_type = shift_parts[0]
                            shift_amount = shift_parts[1].lstrip('#')
                    
                    if offset_reg in self.registers and shift_type:
                        offset_var = self.reg_to_var.get(offset_reg, f"reg_{offset_reg}")
                        if shift_amount:
                            shifted_offset = self._apply_shift(offset_var, shift_type, shift_amount)
                            return f"{base_var} + {shifted_offset}"
                        else:
                            return f"{base_var} + {offset_var}"
                    else:
                        # No valid shift, treat as simple offset
                        offset = parts[1].lstrip('#')
                        if offset in self.registers:
                            offset_var = self.reg_to_var.get(offset, f"reg_{offset}")
                            return f"{base_var} + {offset_var}"
                        else:
                            return f"{base_var} + {offset}"
                else:
                    # Simple format: [r0, #4] or [r0, r1]
                    offset = parts[1].lstrip('#')
                    if offset in self.registers:
                        offset_var = self.reg_to_var.get(offset, f"reg_{offset}")
                        return f"{base_var} + {offset_var}"
                    else:
                        return f"{base_var} + {offset}"
        
        if inner in self.registers:
            return self.reg_to_var.get(inner, f"reg_{inner}")
        
        return inner.lstrip('#')
    
    def address_to_label(self, address: str) -> str:
        """Convert an address to a C label"""
        if address.startswith('0x'):
            return f"label_{address[2:]}"
        return self.clean_identifier(address)
    
    def convert_coprocessor(self, instruction: str, operands: str, condition: Optional[str] = None) -> str:
        """Convert ARM coprocessor instructions to C code comments"""
        # ARM coprocessor instructions are hardware-specific and cannot be directly converted
        # Generate meaningful comments instead
        
        # Get base instruction name (remove conditional suffixes)
        base_inst = instruction.lower()
        for suffix in ['hs', 'lo', 'eq', 'ne', 'cs', 'cc', 'mi', 'pl', 'vs', 'vc', 
                       'hi', 'ls', 'ge', 'lt', 'gt', 'le', 'al']:
            if base_inst.endswith(suffix) and len(base_inst) > len(suffix):
                base_inst = base_inst[:-len(suffix)]
                break
        
        coprocessor_map = {
            'stc': 'Store Coprocessor',
            'ldc': 'Load Coprocessor',
            'mcr': 'Move to Coprocessor from ARM Register',
            'mrc': 'Move to ARM Register from Coprocessor',
            'mcrr': 'Move to Coprocessor from two ARM Registers',
            'cdp': 'Coprocessor Data Processing',
        }
        
        description = coprocessor_map.get(base_inst, 'Coprocessor instruction')
        
        # Build comment
        comment = f"// {instruction} {operands}  // {description}"
        if condition:
            comment += f" (conditional: {condition})"
        comment += " (ARM coprocessor - hardware-specific, cannot be converted to C)"
        
        return comment
    
    def _apply_condition(self, code: str, condition: Optional[str] = None) -> str:
        """Apply ARM condition code to generated C code"""
        if not condition or condition == 'al':  # 'al' means always execute
            return code
        
        # ARM condition codes mapping to C expressions
        condition_map = {
            'eq': 'cpsr.zero_flag',                    # Equal (Z set)
            'ne': '!cpsr.zero_flag',                   # Not equal (Z clear)
            'cs': 'cpsr.carry_flag',                   # Carry set / unsigned higher or same
            'hs': 'cpsr.carry_flag',                   # Unsigned higher or same (alias for CS)
            'cc': '!cpsr.carry_flag',                  # Carry clear / unsigned lower
            'lo': '!cpsr.carry_flag',                  # Unsigned lower (alias for CC)
            'mi': 'cpsr.negative_flag',                # Minus / negative (N set)
            'pl': '!cpsr.negative_flag',               # Plus / positive or zero (N clear)
            'vs': 'cpsr.overflow_flag',                # Overflow (V set)
            'vc': '!cpsr.overflow_flag',               # No overflow (V clear)
            'hi': '(cpsr.carry_flag && !cpsr.zero_flag)',  # Unsigned higher
            'ls': '(!cpsr.carry_flag || cpsr.zero_flag)',  # Unsigned lower or same
            'ge': '(cpsr.negative_flag == cpsr.overflow_flag)',  # Signed greater than or equal
            'lt': '(cpsr.negative_flag != cpsr.overflow_flag)',  # Signed less than
            'gt': '(!cpsr.zero_flag && (cpsr.negative_flag == cpsr.overflow_flag))',  # Signed greater than
            'le': '(cpsr.zero_flag || (cpsr.negative_flag != cpsr.overflow_flag))',   # Signed less than or equal
        }
        
        condition_expr = condition_map.get(condition.lower())
        if condition_expr:
            # Wrap the code in an if statement
            return f"if ({condition_expr}) {{ {code} }}"
        else:
            # Unknown condition, execute unconditionally with a comment
            return f"{code}  // Unknown condition: {condition}"
    
    def _parse_shift_operand(self, operand: str) -> str:
        """Parse operand with shift (e.g., 'r1, lsl #2')"""
        # Handle shifted operands: r1, lsl #2
        if ',' in operand:
            parts = [p.strip() for p in operand.split(',')]
            base_reg = parts[0]
            
            # Check if there's a shift operation
            if len(parts) >= 2:
                shift_parts = parts[1:]
                shift_type = None
                shift_amount = None
                
                # Parse shift type and amount
                for part in shift_parts:
                    part = part.strip().lower()
                    if part in ['lsl', 'lsr', 'asr', 'ror', 'rrx']:
                        shift_type = part
                    elif part.startswith('#'):
                        shift_amount = part[1:]
                    elif part in self.registers:
                        shift_amount = self.reg_to_var.get(part, f"reg_{part}")
                
                if shift_type and shift_amount:
                    base_expr = self.operand_to_c_expr(base_reg)
                    return self._apply_shift(base_expr, shift_type, shift_amount)
        
        return self.operand_to_c_expr(operand)
    
    def _apply_shift(self, value_expr: str, shift_type: str, shift_amount: str) -> str:
        """Apply shift operation to a value"""
        shift_map = {
            'lsl': '<<',   # Logical shift left
            'lsr': '>>',   # Logical shift right (unsigned)
            'asr': '>>',   # Arithmetic shift right (signed)
            'ror': None,   # Rotate right (需要特殊处理)
            'rrx': None,   # Rotate right with extend (需要特殊处理)
        }
        
        operator = shift_map.get(shift_type)
        if operator:
            if shift_type == 'asr':
                # Arithmetic shift right - 需要确保是有符号类型
                return f"((int32_t){value_expr} {operator} {shift_amount})"
            else:
                return f"({value_expr} {operator} {shift_amount})"
        elif shift_type == 'ror':
            # Rotate right - 使用位操作模拟
            return f"(({value_expr} >> {shift_amount}) | ({value_expr} << (32 - {shift_amount})))"
        elif shift_type == 'rrx':
            # Rotate right with extend - 包含进位标志
            return f"(({value_expr} >> 1) | (cpsr.carry_flag << 31))"
        else:
            return value_expr

