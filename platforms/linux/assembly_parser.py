#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Linux Assembly Parser
=====================

Platform-specific assembly parser for Linux (x86/x86_64/ARM/ARM64).
"""

from typing import Dict, Set
from ..base_assembly_parser import BaseAssemblyParser, AssemblyInstruction, InstructionType


class LinuxAssemblyParser(BaseAssemblyParser):
    """Assembly parser for Linux platforms"""
    
    def _get_instruction_types(self) -> Dict[str, InstructionType]:
        """Get Linux/x86 instruction type mappings"""
        return {
            # Data movement
            'mov': InstructionType.DATA_MOVEMENT,
            'lea': InstructionType.DATA_MOVEMENT,
            'xchg': InstructionType.DATA_MOVEMENT,
            'movzx': InstructionType.DATA_MOVEMENT,
            'movsx': InstructionType.DATA_MOVEMENT,
            'movsxd': InstructionType.DATA_MOVEMENT,
            
            # Arithmetic
            'add': InstructionType.ARITHMETIC,
            'sub': InstructionType.ARITHMETIC,
            'mul': InstructionType.ARITHMETIC,
            'imul': InstructionType.ARITHMETIC,
            'div': InstructionType.ARITHMETIC,
            'idiv': InstructionType.ARITHMETIC,
            'inc': InstructionType.ARITHMETIC,
            'dec': InstructionType.ARITHMETIC,
            'neg': InstructionType.ARITHMETIC,
            
            # Logical
            'and': InstructionType.LOGICAL,
            'or': InstructionType.LOGICAL,
            'xor': InstructionType.LOGICAL,
            'not': InstructionType.LOGICAL,
            'shl': InstructionType.LOGICAL,
            'shr': InstructionType.LOGICAL,
            'sal': InstructionType.LOGICAL,
            'sar': InstructionType.LOGICAL,
            'rol': InstructionType.LOGICAL,
            'ror': InstructionType.LOGICAL,
            
            # Control flow
            'jmp': InstructionType.CONTROL_FLOW,
            'je': InstructionType.CONTROL_FLOW,
            'jne': InstructionType.CONTROL_FLOW,
            'jz': InstructionType.CONTROL_FLOW,
            'jnz': InstructionType.CONTROL_FLOW,
            'jg': InstructionType.CONTROL_FLOW,
            'jge': InstructionType.CONTROL_FLOW,
            'jl': InstructionType.CONTROL_FLOW,
            'jle': InstructionType.CONTROL_FLOW,
            'ja': InstructionType.CONTROL_FLOW,
            'jae': InstructionType.CONTROL_FLOW,
            'jb': InstructionType.CONTROL_FLOW,
            'jbe': InstructionType.CONTROL_FLOW,
            'js': InstructionType.CONTROL_FLOW,
            'jns': InstructionType.CONTROL_FLOW,
            'jo': InstructionType.CONTROL_FLOW,
            'jno': InstructionType.CONTROL_FLOW,
            'jc': InstructionType.CONTROL_FLOW,
            'jnc': InstructionType.CONTROL_FLOW,
            'ret': InstructionType.CONTROL_FLOW,
            'retn': InstructionType.CONTROL_FLOW,
            'retf': InstructionType.CONTROL_FLOW,
            
            # Function calls
            'call': InstructionType.FUNCTION_CALL,
            
            # Stack operations
            'push': InstructionType.STACK_OPERATION,
            'pop': InstructionType.STACK_OPERATION,
            'pushad': InstructionType.STACK_OPERATION,
            'popad': InstructionType.STACK_OPERATION,
            'pushfd': InstructionType.STACK_OPERATION,
            'popfd': InstructionType.STACK_OPERATION,
            
            # Comparison
            'cmp': InstructionType.COMPARISON,
            'test': InstructionType.COMPARISON,
        }
    
    def _get_registers(self) -> Set[str]:
        """Get Linux/x86 register set"""
        return {
            # 32-bit general purpose
            'eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp',
            # 64-bit general purpose
            'rax', 'rbx', 'rcx', 'rdx', 'rsi', 'rdi', 'rsp', 'rbp',
            'r8', 'r9', 'r10', 'r11', 'r12', 'r13', 'r14', 'r15',
            # 16-bit
            'ax', 'bx', 'cx', 'dx', 'si', 'di', 'sp', 'bp',
            # 8-bit
            'al', 'ah', 'bl', 'bh', 'cl', 'ch', 'dl', 'dh',
            # Segment registers
            'cs', 'ds', 'es', 'fs', 'gs', 'ss',
            # XMM registers
            'xmm0', 'xmm1', 'xmm2', 'xmm3', 'xmm4', 'xmm5', 'xmm6', 'xmm7',
            'xmm8', 'xmm9', 'xmm10', 'xmm11', 'xmm12', 'xmm13', 'xmm14', 'xmm15',
            # ARM registers (for ARM/ARM64 support)
            'r0', 'r1', 'r2', 'r3', 'r4', 'r5', 'r6', 'r7',
            'r8', 'r9', 'r10', 'r11', 'r12', 'r13', 'r14', 'r15',
            'x0', 'x1', 'x2', 'x3', 'x4', 'x5', 'x6', 'x7',
            'x8', 'x9', 'x10', 'x11', 'x12', 'x13', 'x14', 'x15',
            'x16', 'x17', 'x18', 'x19', 'x20', 'x21', 'x22', 'x23',
            'x24', 'x25', 'x26', 'x27', 'x28', 'x29', 'x30', 'sp', 'lr', 'pc'
        }
    
    def _convert_instruction_to_cpp(self, instruction: AssemblyInstruction, 
                                  variables: Dict, var_counter: int) -> str:
        """Convert a single assembly instruction to C++ code (Linux-specific)"""
        mnemonic = instruction.mnemonic
        operands = instruction.operands
        
        try:
            if instruction.instruction_type == InstructionType.DATA_MOVEMENT:
                if mnemonic == 'mov' and len(operands) >= 2:
                    dest = operands[0]
                    src = operands[1]
                    
                    if self._is_register(dest) and self._is_register(src):
                        return f"{dest} = {src};"
                    elif self._is_register(dest) and self._is_immediate(src):
                        value = self._parse_immediate_value(src)
                        return f"{dest} = {value};"
                    elif '[' in dest or '[' in src:
                        if '[' in dest:
                            return f"*({self._parse_memory_operand(dest)}) = {src};"
                        else:
                            return f"{dest} = *({self._parse_memory_operand(src)});"
                    return f"{dest} = {src};"
                
                elif mnemonic == 'lea' and len(operands) >= 2:
                    dest = operands[0]
                    src = operands[1]
                    return f"{dest} = &({self._parse_memory_operand(src)});"
            
            elif instruction.instruction_type == InstructionType.ARITHMETIC:
                if len(operands) >= 2:
                    dest = operands[0]
                    src = operands[1]
                    
                    if mnemonic == 'add':
                        return f"{dest} += {src};"
                    elif mnemonic == 'sub':
                        return f"{dest} -= {src};"
                    elif mnemonic in ['mul', 'imul']:
                        return f"{dest} *= {src};"
                elif len(operands) == 1:
                    operand = operands[0]
                    if mnemonic == 'inc':
                        return f"{operand}++;"
                    elif mnemonic == 'dec':
                        return f"{operand}--;"
                    elif mnemonic == 'neg':
                        return f"{operand} = -{operand};"
            
            elif instruction.instruction_type == InstructionType.LOGICAL:
                if len(operands) >= 2:
                    dest = operands[0]
                    src = operands[1]
                    
                    if mnemonic == 'and':
                        return f"{dest} &= {src};"
                    elif mnemonic == 'or':
                        return f"{dest} |= {src};"
                    elif mnemonic == 'xor':
                        if dest == src:
                            return f"{dest} = 0;  // xor with self"
                        return f"{dest} ^= {src};"
                    elif mnemonic in ['shl', 'sal']:
                        return f"{dest} <<= {src};"
                    elif mnemonic in ['shr', 'sar']:
                        return f"{dest} >>= {src};"
            
            elif instruction.instruction_type == InstructionType.COMPARISON:
                if len(operands) >= 2:
                    left = operands[0]
                    right = operands[1]
                    if mnemonic == 'cmp':
                        return f"// Compare {left} with {right}"
                    elif mnemonic == 'test':
                        return f"// Test {left} & {right}"
            
            elif instruction.instruction_type == InstructionType.CONTROL_FLOW:
                if mnemonic == 'ret':
                    return "return;"
                elif mnemonic.startswith('j'):
                    condition = self._get_jump_condition(mnemonic)
                    if len(operands) > 0:
                        target = operands[0]
                        return f"if ({condition}) goto label_{target.replace('h', '').replace('0x', '')};"
                    return f"if ({condition}) jump;"
                elif mnemonic == 'jmp':
                    if len(operands) > 0:
                        target = operands[0]
                        return f"goto label_{target.replace('h', '').replace('0x', '')};"
                    return "goto;"
            
            elif instruction.instruction_type == InstructionType.FUNCTION_CALL:
                if len(operands) > 0:
                    function = operands[0]
                    if function.startswith('0x'):
                        return f"function_{function.replace('0x', '')}();"
                    else:
                        return f"{function}();"
                return "function_call();"
            
            elif instruction.instruction_type == InstructionType.STACK_OPERATION:
                if len(operands) > 0:
                    operand = operands[0]
                    if mnemonic == 'push':
                        return f"// Push {operand} onto stack"
                    elif mnemonic == 'pop':
                        return f"// Pop from stack to {operand}"
            
            # Default case
            operands_str = ", ".join(operands) if operands else ""
            return f"// {mnemonic} {operands_str}"
        
        except Exception as e:
            return f"// {instruction} (conversion error: {e})"

