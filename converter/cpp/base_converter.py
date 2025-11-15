#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Base Assembly to C/C++ Converter
=================================

Abstract base class for architecture-specific assembly to C/C++ converters.
"""

import re
import logging
from abc import ABC, abstractmethod
from typing import List, Optional

from ..converters import Register, DataType


class BaseAssemblyToCConverter(ABC):
    """Base class for converting assembly code to C/C++ code"""
    
    def __init__(self):
        self.setup_logging()
        self.setup_registers()
        self.variables = {}  # Variable name -> DataType
        self.functions = set()  # Function names
        self.labels = set()  # Label names
        self.current_function = None
    
    def setup_logging(self):
        """Setup logging for the converter"""
        self.logger = logging.getLogger(__name__)
    
    @abstractmethod
    def setup_registers(self):
        """Setup register mappings for the architecture"""
        pass
    
    def convert_assembly_to_c(self, assembly_code: str) -> str:
        """Convert assembly code to C/C++ code"""
        lines = assembly_code.split('\n')
        c_code_lines = []
        
        # Add C headers and initial setup
        c_code_lines.extend(self.generate_c_headers())
        c_code_lines.append("")
        
        # Parse assembly instructions
        for line in lines:
            c_line = self.convert_assembly_line(line.strip())
            if c_line:
                c_code_lines.append(c_line)
        
        # Add function footer
        c_code_lines.extend(self.generate_c_footer())
        
        return '\n'.join(c_code_lines)
    
    @abstractmethod
    def generate_c_headers(self) -> List[str]:
        """Generate C/C++ headers and variable declarations"""
        pass
    
    def generate_c_footer(self) -> List[str]:
        """Generate C/C++ footer"""
        return [
            "",
            "    return 0;",
            "}"
        ]
    
    @abstractmethod
    def convert_assembly_line(self, line: str) -> Optional[str]:
        """Convert a single assembly line to C code"""
        pass
    
    @abstractmethod
    def convert_instruction(self, instruction: str, operands: str) -> Optional[str]:
        """Convert a specific instruction to C code"""
        pass
    
    def parse_operands(self, operands: str, expected_count: int) -> List[str]:
        """Parse comma-separated operands"""
        if not operands:
            return [''] * expected_count
        
        # Split by comma but handle complex expressions
        parts = []
        current = ""
        bracket_depth = 0
        
        for char in operands:
            if char == '[':
                bracket_depth += 1
            elif char == ']':
                bracket_depth -= 1
            elif char == ',' and bracket_depth == 0:
                parts.append(current.strip())
                current = ""
                continue
            current += char
        
        if current:
            parts.append(current.strip())
        
        # Pad with empty strings if needed
        while len(parts) < expected_count:
            parts.append("")
        
        return parts
    
    def clean_identifier(self, identifier: str) -> str:
        """Clean an identifier to be valid C"""
        # Remove invalid characters and replace with underscores
        clean = re.sub(r'[^a-zA-Z0-9_]', '_', identifier)
        
        # Ensure it doesn't start with a number
        if clean and clean[0].isdigit():
            clean = f"sym_{clean}"
        
        return clean or "unknown"

