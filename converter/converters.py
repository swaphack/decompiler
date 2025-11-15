#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Assembly to C/C++ Code Converter
================================

Converts x86/x86_64 assembly instructions to equivalent C/C++ code.
This is a best-effort conversion that generates readable C code structure.
"""

import re
import logging
from typing import List, Dict, Set, Tuple, Optional
from enum import Enum


class DataType(Enum):
    """Data types for variables"""
    INT8 = "int8_t"
    INT16 = "int16_t"
    INT32 = "int32_t"
    INT64 = "int64_t"
    UINT8 = "uint8_t"
    UINT16 = "uint16_t"
    UINT32 = "uint32_t"
    UINT64 = "uint64_t"
    POINTER = "void*"
    UNKNOWN = "int"


class Register:
    """Represents a CPU register"""
    def __init__(self, name: str, size: int, base_reg: str = None):
        self.name = name
        self.size = size  # Size in bytes
        self.base_reg = base_reg or name
        
    def get_c_type(self) -> DataType:
        """Get the appropriate C data type for this register"""
        if self.size == 1:
            return DataType.UINT8
        elif self.size == 2:
            return DataType.UINT16
        elif self.size == 4:
            return DataType.UINT32
        elif self.size == 8:
            return DataType.UINT64
        else:
            return DataType.UNKNOWN