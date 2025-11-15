#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Base Demangler
==============

Base classes and data structures for C++ name demangling.
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Optional
from dataclasses import dataclass
from core.types import DataType

@dataclass
class DemangledFunction:
    """Represents a demangled C++ function"""
    class_name: str = ""
    namespace: str = ""
    function_name: str = ""
    return_type: DataType = DataType.UNKNOWN
    parameters: List[DataType] = None
    is_const: bool = False
    is_virtual: bool = False
    is_static: bool = False
    is_constructor: bool = False
    is_destructor: bool = False
    full_name: str = ""
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = []


class BaseDemangler(ABC):
    """Abstract base class for platform-specific C++ name demanglers"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        # Cache for demangled results to avoid repeated parsing
        self._demangle_cache: dict = {}
    
    @abstractmethod
    def demangle(self, mangled_name: str) -> DemangledFunction:
        """Main demangling function"""
        pass
    
    def parse_complex_mangled_name(self, mangled_name: str) -> DemangledFunction:
        """Parse complex mangled names with full support for nested names and templates"""
        # Check cache first
        if mangled_name in self._demangle_cache:
            return self._demangle_cache[mangled_name]
        
        # Default implementation delegates to demangle
        # Subclasses can override for more complex parsing
        result = self.demangle(mangled_name)
        
        # Cache the result
        self._demangle_cache[mangled_name] = result
        
        return result
    
    def clear_cache(self):
        """Clear the demangle cache"""
        self._demangle_cache.clear()
    
    def get_cache_size(self) -> int:
        """Get the current cache size"""
        return len(self._demangle_cache)

