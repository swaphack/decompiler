#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ARM/ARM64 Assembly to C/C++ Converter
======================================

Converts ARM and ARM64 assembly instructions to equivalent C/C++ code.
"""

from typing import List, Optional
from .base_converter import BaseAssemblyToCConverter
from ..converters import Register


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
        # Handle tab-separated format: "b5 03 af 2d stchs\tp3, c0, [pc, #0x2d4]!"
        # Also handle space-separated format: "0x1fbc5ad: b5 03 af 2d stchs p3, c0, [pc, #0x2d4]!"
        
        # First, split by tab to separate instruction from operands if tab exists
        if '\t' in line:
            tab_parts = line.split('\t', 1)
            if len(tab_parts) == 2:
                # First part has address and bytes, second part has instruction and operands
                first_part = tab_parts[0].strip()
                second_part = tab_parts[1].strip()
                
                # Parse first part to find instruction
                first_parts = first_part.split()
                instruction = None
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
            # Space-separated format
            parts = line.split()
            instruction, operands = self._parse_instruction_from_parts(parts)
        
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
        for suffix in conditional_suffixes:
            if base_instruction.endswith(suffix) and len(base_instruction) > len(suffix):
                condition = suffix
                base_instruction = base_instruction[:-len(suffix)]
                break
        
        # Data processing instructions
        if base_instruction == 'mov':
            return self.convert_mov(operands, condition)
        elif base_instruction == 'add':
            return self.convert_add(operands, condition)
        elif base_instruction == 'sub':
            return self.convert_sub(operands, condition)
        elif base_instruction == 'mul':
            return self.convert_mul(operands, condition)
        elif base_instruction == 'and':
            return self.convert_and(operands, condition)
        elif base_instruction == 'orr':
            return self.convert_or(operands, condition)
        elif base_instruction == 'eor':
            return self.convert_xor(operands, condition)
        elif base_instruction == 'cmp':
            return self.convert_cmp(operands, condition)
        elif base_instruction == 'tst':
            return self.convert_test(operands, condition)
        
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
        return f"{dest_var} = {src_expr};"
    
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
        return f"{dest_var} = {src1_expr} + {src2_expr}; set_flags_from_result({dest_var});"
    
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
        return f"{dest_var} = {src1_expr} - {src2_expr}; set_flags_from_result({dest_var});"
    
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
        return f"{dest_var} = {src1_expr} * {src2_expr}; set_flags_from_result({dest_var});"
    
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
        return f"{dest_var} = {src1_expr} & {src2_expr}; set_flags_from_result({dest_var});"
    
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
            # Format: [r0, #4] or [r0, r1]
            parts = [p.strip() for p in inner.split(',')]
            if len(parts) >= 2:
                base = parts[0]
                offset = parts[1].lstrip('#')
                if base in self.registers:
                    base_var = self.reg_to_var.get(base, f"reg_{base}")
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

