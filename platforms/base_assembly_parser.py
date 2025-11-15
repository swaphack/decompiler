#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Base Assembly Parser
====================

Base class for platform-specific assembly parsers.
Contains common functionality shared across all platforms.
"""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple, Set
from enum import Enum


class InstructionType(Enum):
    """Types of assembly instructions"""
    DATA_MOVEMENT = "data_movement"
    ARITHMETIC = "arithmetic"
    LOGICAL = "logical"
    CONTROL_FLOW = "control_flow"
    FUNCTION_CALL = "function_call"
    STACK_OPERATION = "stack_operation"
    COMPARISON = "comparison"
    MEMORY_ACCESS = "memory_access"
    UNKNOWN = "unknown"


class RegisterType(Enum):
    """CPU register types"""
    GENERAL_PURPOSE = "general_purpose"
    STACK_POINTER = "stack_pointer"
    BASE_POINTER = "base_pointer"
    INDEX = "index"
    FLAGS = "flags"
    SEGMENT = "segment"
    UNKNOWN = "unknown"


@dataclass
class AssemblyInstruction:
    """Represents a parsed assembly instruction"""
    address: int
    bytes_data: str
    mnemonic: str
    operands: List[str]
    instruction_type: InstructionType
    comment: Optional[str] = None
    
    def __str__(self):
        operands_str = ", ".join(self.operands) if self.operands else ""
        return f"{self.address:08x}: {self.mnemonic} {operands_str}"


@dataclass
class CodeBlock:
    """Represents a block of code with control flow"""
    start_address: int
    end_address: int
    instructions: List[AssemblyInstruction]
    block_type: str  # "linear", "conditional", "loop", "function_call"
    targets: List[int] = None  # Jump/call targets
    
    def __post_init__(self):
        if self.targets is None:
            self.targets = []


class BaseAssemblyParser(ABC):
    """Base class for platform-specific assembly parsers"""
    
    def __init__(self):
        # Common instruction type mappings (can be overridden by subclasses)
        self.instruction_types = self._get_instruction_types()
        
        # C++ type mappings
        self.cpp_type_mappings = {
            'byte': 'uint8_t',
            'word': 'uint16_t',
            'dword': 'uint32_t',
            'qword': 'uint64_t',
            'ptr': 'void*',
        }
    
    @abstractmethod
    def _get_instruction_types(self) -> Dict[str, InstructionType]:
        """Get platform-specific instruction type mappings"""
        pass
    
    @abstractmethod
    def _get_registers(self) -> Set[str]:
        """Get platform-specific register set"""
        pass
    
    def parse_assembly_text(self, assembly_text: str) -> List[AssemblyInstruction]:
        """Parse assembly text into structured instructions"""
        instructions = []
        lines = assembly_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith(';') or line.startswith('//'):
                continue
            
            instruction = self._parse_instruction_line(line)
            if instruction:
                instructions.append(instruction)
        
        return instructions
    
    def _parse_instruction_line(self, line: str) -> Optional[AssemblyInstruction]:
        """Parse a single assembly instruction line"""
        try:
            address = 0
            bytes_data = ""
            mnemonic = ""
            operands = []
            
            line = line.strip()
            
            # Check if line contains address (starts with hex digits and has colon)
            if ':' in line and re.match(r'^(0x)?[0-9a-fA-F]+:', line):
                colon_pos = line.index(':')
                address_str = line[:colon_pos].strip()
                rest = line[colon_pos+1:].strip()
                
                try:
                    if address_str.startswith('0x'):
                        address = int(address_str, 16)
                    else:
                        address = int(address_str, 16)
                except ValueError:
                    address = 0
                
                parts = rest.split()
                mnemonic_index = 0
                for i, part in enumerate(parts):
                    if part.lower() in self.instruction_types or any(
                        part.lower().startswith(prefix) for prefix in 
                        ['mov', 'add', 'sub', 'push', 'pop', 'call', 'ret', 'jmp', 'j', 'cmp', 'test', 'lea', 'mul', 'div', 'and', 'or', 'xor', 'shl', 'shr']
                    ):
                        mnemonic_index = i
                        break
                    elif not re.match(r'^[0-9a-fA-F]+$', part):
                        mnemonic_index = i
                        break
                
                if mnemonic_index > 0:
                    bytes_data = " ".join(parts[:mnemonic_index])
                
                if mnemonic_index < len(parts):
                    mnemonic = parts[mnemonic_index]
                    
                    if mnemonic_index + 1 < len(parts):
                        operand_str = " ".join(parts[mnemonic_index + 1:])
                        operands = self._parse_operands(operand_str)
            
            else:
                parts = line.split(None, 1)
                if parts:
                    mnemonic = parts[0]
                    if len(parts) > 1:
                        operands = self._parse_operands(parts[1])
            
            if mnemonic:
                mnemonic = mnemonic.lower().strip()
                instruction_type = self.instruction_types.get(
                    mnemonic, InstructionType.UNKNOWN
                )
                
                return AssemblyInstruction(
                    address=address,
                    bytes_data=bytes_data,
                    mnemonic=mnemonic,
                    operands=operands,
                    instruction_type=instruction_type
                )
        
        except Exception as e:
            return AssemblyInstruction(
                address=0,
                bytes_data="",
                mnemonic="unknown",
                operands=[line],
                instruction_type=InstructionType.UNKNOWN,
                comment=f"Parse error: {e}"
            )
        
        return None
    
    def _parse_operands(self, operand_str: str) -> List[str]:
        """Parse operands string into individual operands"""
        operands = []
        current = ""
        bracket_level = 0
        
        for char in operand_str:
            if char == '[':
                bracket_level += 1
                current += char
            elif char == ']':
                bracket_level -= 1
                current += char
            elif char == ',' and bracket_level == 0:
                if current.strip():
                    operands.append(current.strip())
                current = ""
            else:
                current += char
        
        if current.strip():
            operands.append(current.strip())
        
        return operands
    
    def analyze_control_flow(self, instructions: List[AssemblyInstruction]) -> List[CodeBlock]:
        """Analyze control flow and create code blocks"""
        blocks = []
        current_block_start = 0
        jump_targets = set()
        
        # First pass: identify jump targets
        for i, instruction in enumerate(instructions):
            if instruction.instruction_type == InstructionType.CONTROL_FLOW:
                if instruction.mnemonic != 'ret' and instruction.operands:
                    target_str = instruction.operands[0]
                    target_addr = self._parse_address(target_str)
                    if target_addr:
                        jump_targets.add(target_addr)
        
        # Second pass: create blocks
        for i, instruction in enumerate(instructions):
            is_block_start = (
                i == 0 or
                instruction.address in jump_targets or
                (i > 0 and instructions[i-1].instruction_type == InstructionType.CONTROL_FLOW)
            )
            
            if is_block_start and i > current_block_start:
                block_instructions = instructions[current_block_start:i]
                if block_instructions:
                    block = CodeBlock(
                        start_address=block_instructions[0].address,
                        end_address=block_instructions[-1].address,
                        instructions=block_instructions,
                        block_type=self._determine_block_type(block_instructions)
                    )
                    blocks.append(block)
                current_block_start = i
        
        # Add final block
        if current_block_start < len(instructions):
            block_instructions = instructions[current_block_start:]
            if block_instructions:
                block = CodeBlock(
                    start_address=block_instructions[0].address,
                    end_address=block_instructions[-1].address,
                    instructions=block_instructions,
                    block_type=self._determine_block_type(block_instructions)
                )
                blocks.append(block)
        
        return blocks
    
    def _parse_address(self, addr_str: str) -> Optional[int]:
        """Parse address from string"""
        try:
            addr_str = addr_str.strip()
            if addr_str.startswith('0x'):
                return int(addr_str, 16)
            elif addr_str.isdigit():
                return int(addr_str)
            elif all(c in '0123456789abcdefABCDEF' for c in addr_str):
                return int(addr_str, 16)
        except ValueError:
            pass
        return None
    
    def _determine_block_type(self, instructions: List[AssemblyInstruction]) -> str:
        """Determine the type of code block"""
        if not instructions:
            return "empty"
        
        last_instruction = instructions[-1]
        
        if last_instruction.instruction_type == InstructionType.FUNCTION_CALL:
            return "function_call"
        elif last_instruction.instruction_type == InstructionType.CONTROL_FLOW:
            if last_instruction.mnemonic == 'ret':
                return "return"
            elif last_instruction.mnemonic.startswith('j'):
                return "conditional"
            else:
                return "jump"
        else:
            return "linear"
    
    def generate_cpp_from_instructions(self, instructions: List[AssemblyInstruction], 
                                     function_info=None) -> List[str]:
        """Generate C++ code from assembly instructions"""
        cpp_lines = []
        blocks = self.analyze_control_flow(instructions)
        variables = {}
        var_counter = 1
        
        for block in blocks:
            cpp_lines.extend(self._generate_cpp_for_block(block, variables, var_counter))
            var_counter += len([v for v in variables.values() if v.startswith('var')])
        
        return cpp_lines
    
    def _generate_cpp_for_block(self, block: CodeBlock, variables: Dict, var_counter: int) -> List[str]:
        """Generate C++ code for a single code block"""
        lines = []
        
        if block.block_type == "conditional":
            lines.append("// Conditional block")
        elif block.block_type == "function_call":
            lines.append("// Function call block")
        elif block.block_type == "return":
            lines.append("// Return block")
        
        for instruction in block.instructions:
            cpp_line = self._convert_instruction_to_cpp(instruction, variables, var_counter)
            if cpp_line:
                lines.append(cpp_line)
        
        return lines
    
    @abstractmethod
    def _convert_instruction_to_cpp(self, instruction: AssemblyInstruction, 
                                  variables: Dict, var_counter: int) -> str:
        """Convert a single assembly instruction to C++ code (platform-specific)"""
        pass
    
    def _parse_memory_operand(self, operand: str) -> str:
        """Parse memory operand like [ebp+8] into C++ expression"""
        if not operand.startswith('[') or not operand.endswith(']'):
            return operand
        
        inner = operand[1:-1]
        
        if '+' in inner:
            parts = inner.split('+')
            if len(parts) == 2:
                base = parts[0].strip()
                offset = parts[1].strip()
                if offset.endswith('h'):
                    offset = '0x' + offset[:-1]
                return f"({base} + {offset})"
        elif '-' in inner:
            parts = inner.split('-')
            if len(parts) == 2:
                base = parts[0].strip()
                offset = parts[1].strip()
                if offset.endswith('h'):
                    offset = '0x' + offset[:-1]
                return f"({base} - {offset})"
        
        return inner
    
    def _is_register(self, operand: str) -> bool:
        """Check if operand is a register"""
        operand = operand.strip()
        if 'ptr' in operand:
            return False
        return operand.lower() in self._get_registers()
    
    def _is_immediate(self, operand: str) -> bool:
        """Check if operand is an immediate value"""
        operand = operand.strip()
        return (operand.startswith('0x') or 
                operand.isdigit() or 
                operand.endswith('h') or
                (operand.startswith('-') and operand[1:].isdigit()))
    
    def _parse_immediate_value(self, operand: str) -> str:
        """Parse immediate value to appropriate C++ representation"""
        operand = operand.strip()
        try:
            if operand.startswith('0x'):
                value = int(operand, 16)
                return f"0x{value:x}"
            elif operand.endswith('h'):
                value = int(operand[:-1], 16)
                return f"0x{value:x}"
            elif operand.isdigit():
                return operand
            elif operand.startswith('-') and operand[1:].isdigit():
                return operand
            else:
                return f'"{operand}"'
        except ValueError:
            return f'"{operand}"'
    
    def _get_variable_name(self, register: str, variables: Dict, var_counter: int) -> str:
        """Get or create a variable name for a register"""
        if register not in variables:
            variables[register] = f"var{var_counter}"
        return variables[register]
    
    def _get_jump_condition(self, jump_mnemonic: str) -> str:
        """Get the C++ condition for a jump instruction"""
        conditions = {
            'je': 'equal',
            'jz': 'zero',
            'jne': '!equal',
            'jnz': '!zero',
            'jg': 'greater',
            'jge': 'greater_or_equal',
            'jl': 'less',
            'jle': 'less_or_equal',
            'ja': 'above',
            'jae': 'above_or_equal',
            'jb': 'below',
            'jbe': 'below_or_equal',
            'js': 'sign',
            'jns': '!sign',
            'jo': 'overflow',
            'jno': '!overflow',
            'jc': 'carry',
            'jnc': '!carry',
        }
        return conditions.get(jump_mnemonic, 'condition')

