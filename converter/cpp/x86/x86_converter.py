#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
x86/x86_64 Assembly to C/C++ Converter
=======================================

Converts x86 and x86_64 assembly instructions to equivalent C/C++ code.
"""

from typing import List, Optional
from ..base_converter import BaseAssemblyToCConverter
from ...converters import Register


class X86AssemblyToCConverter(BaseAssemblyToCConverter):
    """Converts x86/x86_64 assembly code to C/C++ code"""
    
    def setup_registers(self):
        """Setup register mappings for x86/x86_64"""
        # x86_64 registers
        self.registers = {
            # 64-bit registers
            'rax': Register('rax', 8), 'rbx': Register('rbx', 8), 
            'rcx': Register('rcx', 8), 'rdx': Register('rdx', 8),
            'rsi': Register('rsi', 8), 'rdi': Register('rdi', 8),
            'rbp': Register('rbp', 8), 'rsp': Register('rsp', 8),
            'r8': Register('r8', 8), 'r9': Register('r9', 8),
            'r10': Register('r10', 8), 'r11': Register('r11', 8),
            'r12': Register('r12', 8), 'r13': Register('r13', 8),
            'r14': Register('r14', 8), 'r15': Register('r15', 8),
            
            # 32-bit registers
            'eax': Register('eax', 4, 'rax'), 'ebx': Register('ebx', 4, 'rbx'),
            'ecx': Register('ecx', 4, 'rcx'), 'edx': Register('edx', 4, 'rdx'),
            'esi': Register('esi', 4, 'rsi'), 'edi': Register('edi', 4, 'rdi'),
            'ebp': Register('ebp', 4, 'rbp'), 'esp': Register('esp', 4, 'rsp'),
            
            # 16-bit registers
            'ax': Register('ax', 2, 'rax'), 'bx': Register('bx', 2, 'rbx'),
            'cx': Register('cx', 2, 'rcx'), 'dx': Register('dx', 2, 'rdx'),
            
            # 8-bit registers
            'al': Register('al', 1, 'rax'), 'ah': Register('ah', 1, 'rax'),
            'bl': Register('bl', 1, 'rbx'), 'bh': Register('bh', 1, 'rbx'),
            'cl': Register('cl', 1, 'rcx'), 'ch': Register('ch', 1, 'rcx'),
            'dl': Register('dl', 1, 'rdx'), 'dh': Register('dh', 1, 'rdx'),
        }
        
        # Register to C variable mapping
        self.reg_to_var = {
            'rax': 'reg_rax', 'rbx': 'reg_rbx', 'rcx': 'reg_rcx', 'rdx': 'reg_rdx',
            'rsi': 'reg_rsi', 'rdi': 'reg_rdi', 'rbp': 'reg_rbp', 'rsp': 'reg_rsp',
            'r8': 'reg_r8', 'r9': 'reg_r9', 'r10': 'reg_r10', 'r11': 'reg_r11',
            'r12': 'reg_r12', 'r13': 'reg_r13', 'r14': 'reg_r14', 'r15': 'reg_r15'
        }
    
    def generate_c_headers(self) -> List[str]:
        """Generate C/C++ headers and variable declarations"""
        headers = [
            "// Generated C code from x86/x86_64 assembly disassembly",
            "// Note: This is a best-effort conversion and may not be completely accurate",
            "",
            "#include <stdint.h>",
            "#include <stdio.h>",
            "#include <stdlib.h>",
            "#include <string.h>",
            "",
            "// Register variables",
            "uint64_t reg_rax = 0, reg_rbx = 0, reg_rcx = 0, reg_rdx = 0;",
            "uint64_t reg_rsi = 0, reg_rdi = 0, reg_rbp = 0, reg_rsp = 0;",
            "uint64_t reg_r8 = 0, reg_r9 = 0, reg_r10 = 0, reg_r11 = 0;",
            "uint64_t reg_r12 = 0, reg_r13 = 0, reg_r14 = 0, reg_r15 = 0;",
            "",
            "// Flags register",
            "struct {",
            "    int zero_flag;",
            "    int carry_flag;",
            "    int sign_flag;",
            "    int overflow_flag;",
            "} flags = {0};",
            "",
            "// Memory simulation",
            "uint8_t memory[0x100000];  // 1MB of simulated memory",
            "",
            "// Helper functions",
            "void set_flags_from_result(uint64_t result) {",
            "    flags.zero_flag = (result == 0);",
            "    flags.sign_flag = (result & 0x8000000000000000ULL) != 0;",
            "}",
            "",
            "uint64_t read_memory(uint64_t address, int size) {",
            "    if (address >= sizeof(memory)) return 0;",
            "    uint64_t value = 0;",
            "    for (int i = 0; i < size && (address + i) < sizeof(memory); i++) {",
            "        value |= (uint64_t)memory[address + i] << (i * 8);",
            "    }",
            "    return value;",
            "}",
            "",
            "void write_memory(uint64_t address, uint64_t value, int size) {",
            "    if (address >= sizeof(memory)) return;",
            "    for (int i = 0; i < size && (address + i) < sizeof(memory); i++) {",
            "        memory[address + i] = (value >> (i * 8)) & 0xFF;",
            "    }",
            "}",
            "",
            "int main() {",
            "    // Initialize stack pointer",
            "    reg_rsp = 0x80000;",
            "",
            "    // Assembly code conversion begins here"
        ]
        return headers
    
    def convert_assembly_line(self, line: str) -> Optional[str]:
        """Convert a single assembly line to C code"""
        if not line or line.startswith(';'):
            # Comment or empty line
            if line.startswith(';'):
                return f"    // {line[1:].strip()}"
            return ""
        
        # Remove address and bytes columns
        parts = line.split('\t')
        if len(parts) < 2:
            return f"    // {line}"
        
        # Extract instruction and operands
        if len(parts) >= 3:
            instruction = parts[1].strip()
            operands = parts[2].strip() if len(parts) > 2 else ""
        else:
            # Try to parse differently
            instruction_part = parts[-1].strip()
            if ' ' in instruction_part:
                instruction, operands = instruction_part.split(' ', 1)
            else:
                instruction = instruction_part
                operands = ""
        
        # Convert instruction to C
        c_code = self.convert_instruction(instruction, operands)
        
        if c_code:
            return f"    {c_code}"
        else:
            return f"    // {instruction} {operands}  // TODO: Not implemented"
    
    def convert_instruction(self, instruction: str, operands: str) -> Optional[str]:
        """Convert a specific instruction to C code"""
        instruction = instruction.lower()
        
        # Data movement instructions
        if instruction == 'mov':
            return self.convert_mov(operands)
        elif instruction == 'lea':
            return self.convert_lea(operands)
        elif instruction == 'push':
            return self.convert_push(operands)
        elif instruction == 'pop':
            return self.convert_pop(operands)
        
        # Arithmetic instructions
        elif instruction == 'add':
            return self.convert_add(operands)
        elif instruction == 'sub':
            return self.convert_sub(operands)
        elif instruction == 'mul':
            return self.convert_mul(operands)
        elif instruction == 'div':
            return self.convert_div(operands)
        elif instruction == 'inc':
            return self.convert_inc(operands)
        elif instruction == 'dec':
            return self.convert_dec(operands)
        
        # Logical instructions
        elif instruction == 'and':
            return self.convert_and(operands)
        elif instruction == 'or':
            return self.convert_or(operands)
        elif instruction == 'xor':
            return self.convert_xor(operands)
        elif instruction == 'not':
            return self.convert_not(operands)
        
        # Comparison instructions
        elif instruction == 'cmp':
            return self.convert_cmp(operands)
        elif instruction == 'test':
            return self.convert_test(operands)
        
        # Jump instructions
        elif instruction.startswith('j'):
            return self.convert_jump(instruction, operands)
        
        # Call and return
        elif instruction == 'call':
            return self.convert_call(operands)
        elif instruction == 'ret':
            return "return 0;"
        
        # System calls
        elif instruction == 'syscall' or instruction == 'int':
            return self.convert_syscall(instruction, operands)
        
        # NOP instruction
        elif instruction == 'nop':
            return "// nop"
        
        # Unknown instruction
        return None
    
    def convert_mov(self, operands: str) -> str:
        """Convert MOV instruction"""
        dest, src = self.parse_operands(operands, 2)
        dest_var = self.operand_to_c_var(dest)
        src_expr = self.operand_to_c_expr(src)
        return f"{dest_var} = {src_expr};"
    
    def convert_lea(self, operands: str) -> str:
        """Convert LEA (Load Effective Address) instruction"""
        dest, src = self.parse_operands(operands, 2)
        dest_var = self.operand_to_c_var(dest)
        src_addr = self.address_to_c_expr(src)
        return f"{dest_var} = (uint64_t)({src_addr});"
    
    def convert_push(self, operands: str) -> str:
        """Convert PUSH instruction"""
        src = operands.strip()
        src_expr = self.operand_to_c_expr(src)
        return f"reg_rsp -= 8; write_memory(reg_rsp, {src_expr}, 8);"
    
    def convert_pop(self, operands: str) -> str:
        """Convert POP instruction"""
        dest = operands.strip()
        dest_var = self.operand_to_c_var(dest)
        return f"{dest_var} = read_memory(reg_rsp, 8); reg_rsp += 8;"
    
    def convert_add(self, operands: str) -> str:
        """Convert ADD instruction"""
        dest, src = self.parse_operands(operands, 2)
        dest_var = self.operand_to_c_var(dest)
        src_expr = self.operand_to_c_expr(src)
        return f"{dest_var} += {src_expr}; set_flags_from_result({dest_var});"
    
    def convert_sub(self, operands: str) -> str:
        """Convert SUB instruction"""
        dest, src = self.parse_operands(operands, 2)
        dest_var = self.operand_to_c_var(dest)
        src_expr = self.operand_to_c_expr(src)
        return f"{dest_var} -= {src_expr}; set_flags_from_result({dest_var});"
    
    def convert_mul(self, operands: str) -> str:
        """Convert MUL instruction"""
        src = operands.strip()
        src_expr = self.operand_to_c_expr(src)
        return f"reg_rax *= {src_expr}; set_flags_from_result(reg_rax);"
    
    def convert_div(self, operands: str) -> str:
        """Convert DIV instruction"""
        src = operands.strip()
        src_expr = self.operand_to_c_expr(src)
        return f"reg_rdx = reg_rax % {src_expr}; reg_rax /= {src_expr};"
    
    def convert_inc(self, operands: str) -> str:
        """Convert INC instruction"""
        dest = operands.strip()
        dest_var = self.operand_to_c_var(dest)
        return f"{dest_var}++; set_flags_from_result({dest_var});"
    
    def convert_dec(self, operands: str) -> str:
        """Convert DEC instruction"""
        dest = operands.strip()
        dest_var = self.operand_to_c_var(dest)
        return f"{dest_var}--; set_flags_from_result({dest_var});"
    
    def convert_and(self, operands: str) -> str:
        """Convert AND instruction"""
        dest, src = self.parse_operands(operands, 2)
        dest_var = self.operand_to_c_var(dest)
        src_expr = self.operand_to_c_expr(src)
        return f"{dest_var} &= {src_expr}; set_flags_from_result({dest_var});"
    
    def convert_or(self, operands: str) -> str:
        """Convert OR instruction"""
        dest, src = self.parse_operands(operands, 2)
        dest_var = self.operand_to_c_var(dest)
        src_expr = self.operand_to_c_expr(src)
        return f"{dest_var} |= {src_expr}; set_flags_from_result({dest_var});"
    
    def convert_xor(self, operands: str) -> str:
        """Convert XOR instruction"""
        dest, src = self.parse_operands(operands, 2)
        dest_var = self.operand_to_c_var(dest)
        src_expr = self.operand_to_c_expr(src)
        return f"{dest_var} ^= {src_expr}; set_flags_from_result({dest_var});"
    
    def convert_not(self, operands: str) -> str:
        """Convert NOT instruction"""
        dest = operands.strip()
        dest_var = self.operand_to_c_var(dest)
        return f"{dest_var} = ~{dest_var};"
    
    def convert_cmp(self, operands: str) -> str:
        """Convert CMP instruction"""
        op1, op2 = self.parse_operands(operands, 2)
        op1_expr = self.operand_to_c_expr(op1)
        op2_expr = self.operand_to_c_expr(op2)
        return f"set_flags_from_result({op1_expr} - {op2_expr});"
    
    def convert_test(self, operands: str) -> str:
        """Convert TEST instruction"""
        op1, op2 = self.parse_operands(operands, 2)
        op1_expr = self.operand_to_c_expr(op1)
        op2_expr = self.operand_to_c_expr(op2)
        return f"set_flags_from_result({op1_expr} & {op2_expr});"
    
    def convert_jump(self, instruction: str, operands: str) -> str:
        """Convert jump instructions"""
        target = operands.strip()
        jump_map = {
            'jmp': 'goto',
            'je': 'if (flags.zero_flag) goto',
            'jz': 'if (flags.zero_flag) goto',
            'jne': 'if (!flags.zero_flag) goto',
            'jnz': 'if (!flags.zero_flag) goto',
            'jl': 'if (flags.sign_flag != flags.overflow_flag) goto',
            'jg': 'if (!flags.zero_flag && flags.sign_flag == flags.overflow_flag) goto',
            'jle': 'if (flags.zero_flag || flags.sign_flag != flags.overflow_flag) goto',
            'jge': 'if (flags.sign_flag == flags.overflow_flag) goto',
        }
        jump_type = jump_map.get(instruction, f'// {instruction}')
        label = self.address_to_label(target)
        return f"{jump_type} {label};"
    
    def convert_call(self, operands: str) -> str:
        """Convert CALL instruction"""
        target = operands.strip()
        if target.startswith('0x'):
            return f"// Call to address {target}"
        else:
            func_name = self.clean_identifier(target)
            return f"{func_name}();"
    
    def convert_syscall(self, instruction: str, operands: str) -> str:
        """Convert system call instructions"""
        if instruction == 'syscall':
            return "// System call (rax contains syscall number)"
        elif instruction == 'int':
            if operands.strip() == '0x80':
                return "// Linux system call interrupt"
            else:
                return f"// Interrupt {operands}"
        return f"// {instruction} {operands}"
    
    def operand_to_c_var(self, operand: str) -> str:
        """Convert an operand to a C variable name"""
        operand = operand.strip()
        if operand in self.registers:
            base_reg = self.registers[operand].base_reg
            return self.reg_to_var.get(base_reg, f"reg_{base_reg}")
        if operand.startswith('[') and operand.endswith(']'):
            return f"*(uint64_t*)({self.address_to_c_expr(operand)})"
        return f"/* {operand} */"
    
    def operand_to_c_expr(self, operand: str) -> str:
        """Convert an operand to a C expression"""
        operand = operand.strip()
        if operand in self.registers:
            base_reg = self.registers[operand].base_reg
            var_name = self.reg_to_var.get(base_reg, f"reg_{base_reg}")
            reg_size = self.registers[operand].size
            if reg_size == 8:
                return var_name
            elif reg_size == 4:
                return f"({var_name} & 0xFFFFFFFF)"
            elif reg_size == 2:
                return f"({var_name} & 0xFFFF)"
            elif reg_size == 1:
                if operand.endswith('h'):
                    return f"(({var_name} >> 8) & 0xFF)"
                else:
                    return f"({var_name} & 0xFF)"
            return var_name
        if operand.startswith('[') and operand.endswith(']'):
            addr_expr = self.address_to_c_expr(operand)
            return f"read_memory({addr_expr}, 8)"
        if operand.startswith('0x'):
            return operand
        elif operand.isdigit() or (operand.startswith('-') and operand[1:].isdigit()):
            return operand
        return self.clean_identifier(operand)
    
    def address_to_c_expr(self, address: str) -> str:
        """Convert a memory address expression to C"""
        if address.startswith('[') and address.endswith(']'):
            inner = address[1:-1].strip()
        else:
            inner = address
        if '+' in inner:
            parts = inner.split('+')
            expr_parts = []
            for part in parts:
                part = part.strip()
                if part in self.registers:
                    base_reg = self.registers[part].base_reg
                    expr_parts.append(self.reg_to_var.get(base_reg, f"reg_{base_reg}"))
                else:
                    expr_parts.append(part)
            return ' + '.join(expr_parts)
        elif '-' in inner and not inner.startswith('-'):
            parts = inner.split('-')
            base = parts[0].strip()
            offset = parts[1].strip()
            if base in self.registers:
                base_reg = self.registers[base].base_reg
                base_expr = self.reg_to_var.get(base_reg, f"reg_{base_reg}")
                return f"{base_expr} - {offset}"
        if inner in self.registers:
            base_reg = self.registers[inner].base_reg
            return self.reg_to_var.get(base_reg, f"reg_{base_reg}")
        return inner
    
    def address_to_label(self, address: str) -> str:
        """Convert an address to a C label"""
        if address.startswith('0x'):
            return f"label_{address[2:]}"
        return self.clean_identifier(address)


# Alias for backward compatibility
X86_64AssemblyToCConverter = X86AssemblyToCConverter

