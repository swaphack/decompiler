#! /usr/bin/env python3
# -*- coding: utf-8 -*-

from .arm_converter import ARMAssemblyToCConverter
from typing import List, Optional
from ...converters import Register

class ARM64AssemblyToCConverter(ARMAssemblyToCConverter):
    """Converts ARM64 assembly code to C/C++ code"""
    
    def setup_registers(self):
        """Setup register mappings for ARM64"""
        # ARM64 registers (x0-x31 for 64-bit, w0-w31 for 32-bit)
        self.registers = {}
        for i in range(32):
            x_reg = f'x{i}'
            w_reg = f'w{i}'
            self.registers[x_reg] = Register(x_reg, 8)
            self.registers[w_reg] = Register(w_reg, 4, x_reg)
        
        # Special ARM64 registers
        self.registers['sp'] = Register('sp', 8)  # Stack pointer (64-bit)
        self.registers['lr'] = Register('lr', 8, 'x30')  # Link register
        self.registers['pc'] = Register('pc', 8)  # Program counter
        
        # Register to C variable mapping
        self.reg_to_var = {}
        for i in range(32):
            self.reg_to_var[f'x{i}'] = f'reg_x{i}'
            self.reg_to_var[f'w{i}'] = f'reg_x{i}'  # w registers map to lower 32 bits of x registers
        self.reg_to_var['sp'] = 'reg_sp'
        self.reg_to_var['lr'] = 'reg_lr'
        self.reg_to_var['pc'] = 'reg_pc'
    
    def generate_c_headers(self) -> List[str]:
        """Generate C/C++ headers and variable declarations"""
        headers = [
            "// Generated C code from ARM64 assembly disassembly",
            "// Note: This is a best-effort conversion and may not be completely accurate",
            "",
            "#include <stdint.h>",
            "#include <stdio.h>",
            "#include <stdlib.h>",
            "#include <string.h>",
            "",
            "// ARM64 Register variables",
        ]
        
        # Add register declarations (x0-x31, sp, lr, pc)
        reg_decls = [f"reg_x{i}" for i in range(32)]
        reg_decls.extend(["reg_sp", "reg_lr", "reg_pc"])
        
        headers.append(f"uint64_t {', '.join(reg_decls)} = 0;")
        headers.extend([
            "",
            "// Flags register (NZCV)",
            "struct {",
            "    int negative_flag;",
            "    int zero_flag;",
            "    int carry_flag;",
            "    int overflow_flag;",
            "} nzcv = {0};",
            "",
            "// Memory simulation",
            "uint8_t memory[0x100000];  // 1MB of simulated memory",
            "",
            "// Helper functions",
            "void set_flags_from_result(uint64_t result) {",
            "    nzcv.zero_flag = (result == 0);",
            "    nzcv.negative_flag = (result & 0x8000000000000000ULL) != 0;",
            "}",
            "",
            "void set_flags_add(uint64_t op1, uint64_t op2, uint64_t result) {",
            "    nzcv.zero_flag = (result == 0);",
            "    nzcv.negative_flag = (result & 0x8000000000000000ULL) != 0;",
            "    // Carry: unsigned overflow",
            "    nzcv.carry_flag = (result < op1);",
            "    // Overflow: signed overflow",
            "    nzcv.overflow_flag = ((op1 ^ result) & (op2 ^ result) & 0x8000000000000000ULL) != 0;",
            "}",
            "",
            "void set_flags_sub(uint64_t op1, uint64_t op2, uint64_t result) {",
            "    nzcv.zero_flag = (result == 0);",
            "    nzcv.negative_flag = (result & 0x8000000000000000ULL) != 0;",
            "    // Carry: NOT borrow",
            "    nzcv.carry_flag = (op1 >= op2);",
            "    // Overflow: signed overflow",
            "    nzcv.overflow_flag = ((op1 ^ op2) & (op1 ^ result) & 0x8000000000000000ULL) != 0;",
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
            "    reg_sp = 0x80000;",
            "",
            "    // Assembly code conversion begins here"
        ])
        return headers
    
    def operand_to_c_expr(self, operand: str) -> str:
        """Convert an operand to a C expression (ARM64 version)"""
        operand = operand.strip()
        if operand in self.registers:
            reg_var = self.reg_to_var.get(operand, f"reg_{operand}")
            reg_size = self.registers[operand].size
            if reg_size == 8:
                return reg_var
            elif reg_size == 4:
                # w register - return lower 32 bits
                return f"({reg_var} & 0xFFFFFFFF)"
            return reg_var
        if operand.startswith('[') and operand.endswith(']'):
            addr_expr = self.address_to_c_expr(operand)
            return f"read_memory({addr_expr}, 8)"
        if operand.startswith('0x') or operand.startswith('#0x'):
            return operand.lstrip('#')
        elif operand.startswith('#') and operand[1:].isdigit():
            return operand[1:]
        elif operand.isdigit() or (operand.startswith('-') and operand[1:].isdigit()):
            return operand
        return self.clean_identifier(operand)
    
    def convert_memory(self, instruction: str, operands: str, condition: Optional[str] = None) -> str:
        """Convert LDR/STR instruction (ARM64 version - 64-bit)"""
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
            return f"{reg_var} = read_memory({addr_c_expr}, 8);"
        else:  # str
            return f"write_memory({addr_c_expr}, {reg_var}, 8);"




