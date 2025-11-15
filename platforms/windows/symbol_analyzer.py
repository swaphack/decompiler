#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Windows Symbol Analyzer
=======================

Platform-specific symbol analyzer for Windows PE files.
Uses MSVC name mangling conventions.
"""

import re
import logging
from typing import List, Tuple, Optional, Any

from ..base_symbol_analyzer import BaseSymbolAnalyzer
from ..base_symbol_extractor import RawSymbol
from ..types import Platform
from core.types import FunctionInfo, ClassInfo, FunctionType, DataType, GlobalConstant, MemberVariable, Parameter


class WindowsSymbolAnalyzer(BaseSymbolAnalyzer):
    """Windows PE symbol analyzer"""
    
    def __init__(self, platform: Platform):
        super().__init__(platform)
        
        # Import MSVC demangler
        try:
            from .demangler import MsvcDemangler
            self.demangler = MsvcDemangler()
        except ImportError:
            self.demangler = None
        
        # MSVC mangling patterns
        self.msvc_patterns = {
            'function': re.compile(r'\?\w+@@'),
            'class': re.compile(r'\?\w+@@\w+'),
            'constructor': re.compile(r'\?\?\d+\w+@@'),
            'destructor': re.compile(r'\?\?\d+\w+@@'),
        }
    
    def analyze_symbols(self, raw_symbols: List[RawSymbol]) -> Tuple[List[FunctionInfo], List[ClassInfo], List]:
        """Analyze raw symbols to extract functions and classes"""
        functions = []
        constants = []  # Windows platform doesn't support constants yet
        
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
            
            # Check if it's a C++ mangled symbol
            if not self._is_class_symbol(name):
                # Not a C++ symbol, handle as basic symbol
                if raw_symbol.symbol_type == 'STT_FUNC' or raw_symbol.is_exported or raw_symbol.is_imported:
                    return self._create_function_info_basic(name, raw_symbol.address, raw_symbol.size, 
                                                           name, raw_symbol)
                return None
            
            # It's a C++ mangled symbol, use demangler to parse
            if not self.demangler:
                return None
            
            try:
                demangled = self.demangler.parse_complex_mangled_name(name)
            except Exception as e:
                self.logger.debug(f"Failed to demangle {name}: {e}")
                return None
            
            # Determine if it's a function or class based on demangled info and symbol type
            # Functions typically have function_name and may have parameters
            # Classes are typically STT_OBJECT without function_name or with only class_name
            is_function = (
                raw_symbol.symbol_type == 'STT_FUNC' or
                raw_symbol.is_exported or
                raw_symbol.is_imported or
                (demangled.function_name and not demangled.function_name.startswith('?')) or
                demangled.parameters is not None or
                demangled.is_constructor or
                demangled.is_destructor
            )
            
            is_class = (
                raw_symbol.symbol_type == 'STT_OBJECT' and
                demangled.class_name and
                not demangled.function_name and
                not demangled.parameters
            )
            
            # Always return as function - classes will be extracted from functions later
            # If it has a function name or looks like a function, return as function
            if demangled.function_name or is_function:
                return self._create_function_from_demangled(demangled, raw_symbol)
            
            # Fallback: try to determine from symbol type
            if raw_symbol.symbol_type == 'STT_FUNC':
                return self._create_function_from_demangled(demangled, raw_symbol)
            elif raw_symbol.symbol_type == 'STT_OBJECT' and demangled.class_name:
                # Even if it's an object, if it has a class name, create a function
                # (it might be a static member or constructor/destructor)
                return self._create_function_from_demangled(demangled, raw_symbol)
            
        except Exception as e:
            self.logger.error(f"Error analyzing symbol {raw_symbol.name}: {e}")
            return None
        
        return None
    
    def _create_function_from_symbol(self, raw_symbol: RawSymbol) -> FunctionInfo:
        """Create function info from symbol"""
        if self._is_class_symbol(raw_symbol.name) and self.demangler:
            try:
                demangled = self.demangler.parse_complex_mangled_name(raw_symbol.name)
                return self._create_function_from_demangled(demangled, raw_symbol)
            except Exception as e:
                self.logger.debug(f"Failed to demangle {raw_symbol.name}: {e}")
        
        return self._create_function_info_basic(raw_symbol.name, raw_symbol.address, 
                                               raw_symbol.size, raw_symbol.mangled_name, raw_symbol)
    
    def _create_function_from_demangled(self, demangled, raw_symbol: RawSymbol) -> FunctionInfo:
        """Create function info from demangled information"""
        func = self._create_function_info_basic(
            demangled.full_name or demangled.function_name or raw_symbol.name,
            raw_symbol.address,
            raw_symbol.size,
            raw_symbol.mangled_name,
            raw_symbol
        )
            
        # Set additional properties
        if demangled.class_name:
            func.class_name = demangled.class_name
        if demangled.namespace:
            func.namespace = demangled.namespace
        if demangled.is_constructor:
            func.function_type = FunctionType.CONSTRUCTOR
        elif demangled.is_destructor:
            func.function_type = FunctionType.DESTRUCTOR
        elif demangled.is_virtual:
            func.function_type = FunctionType.VIRTUAL
        if demangled.is_static:
            func.function_type = FunctionType.STATIC
        if demangled.return_type:
            func.return_type = demangled.return_type
        
        func.actual_name = demangled.function_name or raw_symbol.name
        func.full_signature = demangled.full_name or raw_symbol.name
        
        # Convert parameter strings to Parameter objects
        if demangled.parameters:
            parameters = []
            for i, param_type_str in enumerate(demangled.parameters):
                # Map type string to DataType enum
                data_type = self._map_type_string_to_datatype(param_type_str)
                # Determine if it's a pointer or reference
                is_pointer = '*' in param_type_str
                is_reference = '&' in param_type_str
                
                param = Parameter(
                    name=f"param_{i}",
                    data_type=data_type,
                    is_pointer=is_pointer,
                    is_reference=is_reference,
                    type_string=param_type_str  # Store full type string
                )
                parameters.append(param)
            func.parameters = parameters
            
            return func
        
    def _map_type_string_to_datatype(self, type_str: str) -> DataType:
        """Map a type string to DataType enum"""
        type_lower = type_str.lower()
        
        # Basic types
        if 'void' in type_lower:
            return DataType.VOID
        elif type_lower.strip() == 'bool':
            return DataType.INT  # Use INT as fallback for bool
        elif 'char' in type_lower and 'unsigned' not in type_lower and 'signed' not in type_lower:
            return DataType.CHAR
        elif 'int' in type_lower and 'long' not in type_lower and 'unsigned' not in type_lower:
            return DataType.INT
        elif 'long' in type_lower:
            return DataType.LONG
        elif 'float' in type_lower:
            return DataType.FLOAT
        elif 'double' in type_lower:
            return DataType.DOUBLE
        elif 'pointer' in type_lower or '*' in type_str:
            return DataType.POINTER
        elif 'reference' in type_lower or '&' in type_str:
            return DataType.REFERENCE
        elif 'class' in type_lower or 'struct' in type_lower or '::' in type_str:
            if '&' in type_str:
                return DataType.REFERENCE
            elif '*' in type_str:
                return DataType.POINTER
            else:
                return DataType.CLASS
        else:
            return DataType.UNKNOWN
    
    def _analyze_cpp_symbol(self, raw_symbol: RawSymbol) -> Optional[Any]:
        """Analyze C++ symbol (MSVC mangling)"""
        demangled = self._demangle_msvc_name(raw_symbol.name)
        
        # Check if it looks like a class name
        if raw_symbol.symbol_type == 'STT_OBJECT' and demangled and '::' in demangled and '(' not in demangled:
            return self._create_class_info_from_symbol(raw_symbol.name, demangled, raw_symbol.address)
        
        # It's a function
        return self._create_function_from_symbol(raw_symbol)
    
    def _create_class_info_from_symbol(self, mangled_name: str, demangled_name: str, address: int) -> ClassInfo:
        """Create ClassInfo from symbol data"""
        # Fix class name format if it contains @ (should be ::)
        class_name = demangled_name.replace('@', '::')
        
        # If using demangler, try to get namespace and class name separately
        if self.demangler and mangled_name.startswith('?'):
            try:
                demangled = self.demangler.parse_complex_mangled_name(mangled_name)
                if demangled.namespace and demangled.class_name:
                    class_name = f"{demangled.namespace}::{demangled.class_name}"
                elif demangled.class_name:
                    class_name = demangled.class_name
            except Exception:
                pass
        
        return ClassInfo(
            name=class_name,
            mangled_name=mangled_name,
            size=0,
            platform=self.platform
        )
    
    def _create_class_info_from_demangled(self, demangled, raw_symbol: RawSymbol) -> ClassInfo:
        """Create ClassInfo from demangled information"""
        # Build class name from namespace and class_name
        class_name_parts = []
        if demangled.namespace:
            class_name_parts.append(demangled.namespace)
        if demangled.class_name:
            class_name_parts.append(demangled.class_name)
        
        if class_name_parts:
            class_name = "::".join(class_name_parts)
        elif demangled.full_name:
            # Use full_name if available
            class_name = demangled.full_name
        else:
            # Fallback to mangled name
            class_name = raw_symbol.name
        
        return ClassInfo(
            name=class_name,
            mangled_name=raw_symbol.mangled_name or raw_symbol.name,
            size=raw_symbol.size,
            platform=self.platform
        )
    
    def _demangle_msvc_name(self, name: str) -> str:
        """Basic MSVC name demangling"""
        if name.startswith('?'):
            # MSVC format: ?function@class@...
            end = name.find('@@')
            if end != -1:
                func_part = name[1:end]
                # Reverse the order: class::function
                parts = func_part.split('@')
                if len(parts) >= 2:
                    # Last part is function, previous parts are class/namespace
                    function_name = parts[-1]
                    class_name = parts[-2] if len(parts) >= 2 else ""
                    if class_name:
                        return f"{class_name}::{function_name}"
                    return function_name
                return func_part
        return name
    
    def _is_class_symbol(self, name: str) -> bool:
        """Check if symbol is a C++ mangled symbol (MSVC)
        
        Note: This method checks if a symbol is a C++ mangled symbol.
        - Symbols starting with '??' are class-related (constructors, destructors, operators, RTTI, etc.)
        - Symbols starting with '?' are regular functions
        
        The actual distinction between function and class is done in _analyze_symbol 
        based on demangled information and symbol type.
        """
        if not name:
            return False
        
        # MSVC mangled symbols start with '?' or '??'
        # Both are C++ mangled symbols, but ?? indicates class-related symbols
        if not name.startswith('?'):
            return False
        
        # Check for valid MSVC mangling pattern
        # Must have at least 2 characters
        if len(name) < 2:
            return False
        
        # Check if it follows MSVC mangling pattern
        # Should have @@ somewhere (at least for function/class names)
        # Or be a special operator (??0, ??1, ??2, ??3, etc.)
        if name.startswith('??'):
            # Special operators: ??0 (constructor), ??1 (destructor), ??2 (new), ??3 (delete), etc.
            if len(name) >= 3 and name[2].isdigit():
                return True
            # RTTI: ??_R0, ??_R1, ??_R2, ??_R3, ??_R4
            if name.startswith('??_R'):
                return True
            # VTable: ??_7
            if name.startswith('??_7'):
                return True
            # TypeInfo: ??_R0?AU, ??_R1?AU, etc.
            if name.startswith('??_R') and '?AU' in name:
                return True
            # String literals: ??_C@
            if name.startswith('??_C@'):
                return True
            # If it starts with ?? and has @@, it's a valid mangled name
            if '@@' in name:
                return True
        
        # Regular mangled name starting with ?: ?identifier@@...
        # Must have @@ to be a valid mangled name
        if name.startswith('?') and '@@' in name:
            return True
        
        # Fallback: if it starts with ? but doesn't match patterns above, might still be mangled
        return True
    
    def _get_calling_convention(self) -> str:
        """Get Windows calling convention"""
        if self.platform == Platform.WINDOWS_X86_64:
            return "Microsoft x64"
        elif self.platform == Platform.WINDOWS_X86:
            return "cdecl"
        return "unknown"

