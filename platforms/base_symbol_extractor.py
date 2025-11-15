#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Base Symbol Extractor
=====================

Abstract base class for platform-specific symbol extractors.
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Optional, Any
from dataclasses import dataclass


@dataclass
class RawSymbol:
    """Raw symbol data extracted from binary file"""
    name: str
    address: int
    size: int
    symbol_type: str  # STT_FUNC, STT_OBJECT, etc.
    binding: str = ""  # STB_GLOBAL, STB_LOCAL, etc.
    section_index: int = 0
    mangled_name: str = ""
    is_exported: bool = False
    is_imported: bool = False


class BaseSymbolExtractor(ABC):
    """Base class for platform-specific symbol extractors"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    @abstractmethod
    def extract_symbols(self, file_path: str) -> List[RawSymbol]:
        """Extract raw symbols from binary file"""
        pass
    
    def get_dwarf_info(self, file_path: str) -> Optional[Any]:
        """Get DWARF debug information if available (default implementation returns None)"""
        return None

