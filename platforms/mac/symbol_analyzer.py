#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
macOS Symbol Analyzer
=====================

Platform-specific symbol analyzer for macOS Mach-O files.
Uses GCC/Clang name mangling conventions (similar to Linux).
"""

import re
import logging
from typing import List, Tuple, Optional, Any

from ..base_symbol_analyzer import BaseSymbolAnalyzer
from ..base_symbol_extractor import RawSymbol
from ..types import Platform
from core.types import FunctionInfo, ClassInfo, FunctionType, DataType


class MacOSSymbolAnalyzer(BaseSymbolAnalyzer):
    """macOS Mach-O symbol analyzer"""
    
    def __init__(self, platform: Platform):
        super().__init__(platform)
        
        # GCC/Clang mangling patterns (same as Linux)
        self.cpp_patterns = {
            'function': re.compile(r'_Z\d+\w+'),
            'class': re.compile(r'_ZN\d+\w+'),
            'namespace': re.compile(r'_ZN\d+\w+\d+\w+'),
            'virtual': re.compile(r'_ZTV\d+\w+'),  # Virtual table
            'typeinfo': re.compile(r'_ZTI\d+\w+'),  # Type info
        }
    
    def analyze_symbols(self, raw_symbols: List[RawSymbol]) -> Tuple[List[FunctionInfo], List[ClassInfo], List]:
        """Analyze raw symbols to extract functions and classes"""
        functions = []
        constants = []  # Mac platform doesn't support constants yet
        
        # First pass: analyze all symbols as functions
        for raw_symbol in raw_symbols:
            try:
                result = self._analyze_symbol(raw_symbol)
                if result:
                    if isinstance(result, FunctionInfo):
                        functions.append(result)
                    # Ignore ClassInfo from _analyze_symbol, we'll extract classes from functions
            except Exception as e:
                self.logger.warning(f"Error analyzing symbol {raw_symbol.name}: {e}")
                continue
        
        # Second pass: extract classes from functions
        classes = self._extract_classes_from_functions(functions)
        
        return functions, classes, constants
    
    def _extract_classes_from_functions(self, functions: List[FunctionInfo]) -> List[ClassInfo]:
        """Extract class information from function list"""
        # Dictionary to store classes: key = (namespace, class_name), value = ClassInfo
        classes_dict = {}
        
        for func in functions:
            # Only process functions that belong to a class
            if not func.class_name:
                continue
            
            # Create a unique key for the class
            class_key = (func.namespace or "", func.class_name)
            
            # Get or create ClassInfo for this class
            if class_key not in classes_dict:
                # Build full class name
                if func.namespace:
                    full_name = f"{func.namespace}::{func.class_name}"
                else:
                    full_name = func.class_name
                
                class_info = ClassInfo(
                    name=func.class_name,
                    mangled_name="",  # We don't have a single mangled name for the class
                    size=0,
                    namespace=func.namespace or "",
                    actual_name=func.class_name,
                    full_name=full_name,
                    platform=self.platform
                )
                class_info.methods = []
                classes_dict[class_key] = class_info
            
            # Add function to class methods
            class_info = classes_dict[class_key]
            if class_info.methods is None:
                class_info.methods = []
            class_info.methods.append(func)
            
            # Update class statistics
            if func.function_type == FunctionType.CONSTRUCTOR:
                class_info.constructor_count += 1
            elif func.function_type == FunctionType.DESTRUCTOR:
                class_info.destructor_count += 1
            elif func.function_type == FunctionType.VIRTUAL:
                class_info.virtual_method_count += 1
        
        return list(classes_dict.values())
    
    def _analyze_symbol(self, raw_symbol: RawSymbol) -> Optional[Any]:
        """Analyze individual raw symbol"""
        try:
            name = raw_symbol.name
            if not name or name.startswith('.'):
                return None
            
            # Handle function symbols
            if raw_symbol.symbol_type == 'STT_FUNC':
                return self._create_function_from_symbol(raw_symbol)
            
            # Check if it's a class symbol
            if self._is_class_symbol(name):
                return self._analyze_cpp_symbol(raw_symbol)
            
            # Handle object symbols
            if raw_symbol.symbol_type in ['STT_OBJECT', 'STT_NOTYPE'] and name and not name.startswith('.'):
                if self._is_class_symbol(name):
                    demangled = self._demangle_cpp_name(name)
                    if demangled and '::' in demangled and '(' not in demangled:
                        return self._create_class_info_from_symbol(name, demangled, raw_symbol.address)
                return self._create_function_info_basic(name, raw_symbol.address, raw_symbol.size, 
                                                       name, raw_symbol)
            
        except Exception as e:
            self.logger.error(f"Error analyzing symbol: {e}")
            return None
        
        return None
    
    def _create_function_from_symbol(self, raw_symbol: RawSymbol) -> FunctionInfo:
        """Create function info from symbol"""
        if self._is_class_symbol(raw_symbol.name):
            demangled = self._demangle_cpp_name(raw_symbol.name)
            func = self._create_function_info_basic(
                demangled or raw_symbol.name,
                raw_symbol.address,
                raw_symbol.size,
                raw_symbol.mangled_name,
                raw_symbol
            )
            func.actual_name = demangled or raw_symbol.name
            return func
        
        return self._create_function_info_basic(raw_symbol.name, raw_symbol.address, 
                                               raw_symbol.size, raw_symbol.mangled_name, raw_symbol)
    
    def _analyze_cpp_symbol(self, raw_symbol: RawSymbol) -> Optional[Any]:
        """Analyze C++ symbol"""
        demangled = self._demangle_cpp_name(raw_symbol.name)
        
        # Check if it looks like a class name
        if raw_symbol.symbol_type == 'STT_OBJECT' and demangled and '::' in demangled and '(' not in demangled:
            return self._create_class_info_from_symbol(raw_symbol.name, demangled, raw_symbol.address)
        
        # It's a function
        return self._create_function_from_symbol(raw_symbol)
    
    def _create_class_info_from_symbol(self, mangled_name: str, demangled_name: str, address: int) -> ClassInfo:
        """Create ClassInfo from symbol data"""
        return ClassInfo(
            name=demangled_name,
            mangled_name=mangled_name,
            size=0,
            platform=self.platform
        )
    
    def _demangle_cpp_name(self, mangled_name: str) -> str:
        """Simple C++ name demangling (GCC/Clang)"""
        if mangled_name.startswith('_ZN'):
            parts = []
            i = 3
            while i < len(mangled_name) and mangled_name[i] != 'E':
                length = ""
                while i < len(mangled_name) and mangled_name[i].isdigit():
                    length += mangled_name[i]
                    i += 1
                if length:
                    part_len = int(length)
                    if i + part_len <= len(mangled_name):
                        parts.append(mangled_name[i:i+part_len])
                        i += part_len
                    else:
                        break
            return '::'.join(parts)
        return mangled_name
    
    def _is_class_symbol(self, name: str) -> bool:
        """Check if symbol is a class symbol (C++ mangled)"""
        if not name:
            return False
        # Check GCC/Clang mangling patterns (same as Linux)
        return '::' in name            # Already demangled with namespace
    
    def _get_calling_convention(self) -> str:
        """Get macOS calling convention"""
        if self.platform == Platform.MACOS_X86_64:
            return "System V ABI"
        elif self.platform == Platform.MACOS_ARM64:
            return "AAPCS64"
        return "unknown"

