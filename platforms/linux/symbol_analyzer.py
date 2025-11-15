#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Linux Symbol Analyzer
=====================

Platform-specific symbol analyzer for Linux ELF files.
Uses GCC/Clang name mangling conventions.
"""

import re
import logging
from typing import List, Tuple, Optional, Any

from ..base_symbol_analyzer import BaseSymbolAnalyzer
from ..base_symbol_extractor import RawSymbol
from ..types import Platform
from core.types import FunctionInfo, ClassInfo, FunctionType, DataType, GlobalConstant, MemberVariable

try:
    from .demangler import GccDemangler, DemangledFunction
    # Alias for backward compatibility
    CppDemangler = GccDemangler
    DEMANGLER_AVAILABLE = True
except ImportError:
    DEMANGLER_AVAILABLE = False
    CppDemangler = None


class LinuxSymbolAnalyzer(BaseSymbolAnalyzer):
    """Linux ELF symbol analyzer"""
    
    def __init__(self, platform: Platform):
        super().__init__(platform)
        self.demangler = GccDemangler() if DEMANGLER_AVAILABLE else None
        
        # GCC/Clang mangling patterns
        self.cpp_patterns = {
            'function': re.compile(r'_Z\d+\w+'),
            'class': re.compile(r'_ZN\d+\w+'),
            'namespace': re.compile(r'_ZN\d+\w+\d+\w+'),
            'virtual': re.compile(r'_ZTV\d+\w+'),  # Virtual table
            'typeinfo': re.compile(r'_ZTI\d+\w+'),  # Type info
        }
    
    def analyze_symbols(self, raw_symbols: List[RawSymbol]) -> Tuple[List[FunctionInfo], List[ClassInfo], List[GlobalConstant]]:
        """Analyze raw symbols to extract functions, classes, and constants"""
        functions = []
        constants = []
        class_constants = {}  # Map class_name -> list of MemberVariable
        
        # First pass: analyze all symbols
        for raw_symbol in raw_symbols:
            try:
                result = self._analyze_symbol(raw_symbol)
                if result:
                    if isinstance(result, FunctionInfo):
                        functions.append(result)
                    elif isinstance(result, GlobalConstant):
                        constants.append(result)
                    elif isinstance(result, tuple) and len(result) == 2:
                        # (class_name, MemberVariable) for class constants
                        class_name, member_var = result
                        if class_name not in class_constants:
                            class_constants[class_name] = []
                        class_constants[class_name].append(member_var)
                    # Ignore ClassInfo from _analyze_symbol, we'll extract classes from functions
            except Exception as e:
                self.logger.warning(f"Error analyzing symbol {raw_symbol.name}: {e}")
                continue
        
        # Second pass: extract classes from functions
        classes = self._extract_classes_from_functions(functions)
        
        # Add class constants to their respective classes
        for class_name, members in class_constants.items():
            for cls in classes:
                if cls.name == class_name or cls.actual_name == class_name:
                    if cls.member_variables is None:
                        cls.member_variables = []
                    cls.member_variables.extend(members)
                    break
        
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
            
            # Handle object symbols (variables, classes, etc.)
            if raw_symbol.symbol_type in ['STT_OBJECT', 'STT_NOTYPE'] and name and not name.startswith('.'):
                # Try to demangle and create as function if it has class info
                if self._is_class_symbol(name):
                    try:
                        demangled = self.demangler.parse_complex_mangled_name(name)
                        if demangled and (demangled.class_name or demangled.function_name):
                            return self._create_function_from_demangled(demangled, raw_symbol)
                    except:
                        pass
                return self._create_function_info_basic(name, raw_symbol.address, raw_symbol.size, 
                                                       name, raw_symbol)
            
        except Exception as e:
            self.logger.error(f"Error analyzing symbol: {e}")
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
    
    def _analyze_cpp_symbol(self, raw_symbol: RawSymbol) -> Optional[Any]:
        """Analyze C++ symbol"""
        if not self.demangler:
            return self._create_function_info_basic(raw_symbol.name, raw_symbol.address, 
                                                   raw_symbol.size, raw_symbol.mangled_name, raw_symbol)
        
        try:
            demangled = self.demangler.parse_complex_mangled_name(raw_symbol.name)
            
            # Even if it's a class/struct type, create as function - classes will be extracted from functions later
            # This ensures we capture all class-related information
            if raw_symbol.symbol_type == 'STT_OBJECT' and demangled.class_name and not demangled.function_name:
                # Create a function with class_name but no function_name - this will be used to create the class
                return self._create_function_from_demangled(demangled, raw_symbol)
            
            # Check if it's a constant (STT_OBJECT with no parameters, ends with E or no function signature)
            is_constant = (
                raw_symbol.symbol_type == 'STT_OBJECT' and
                (not demangled.parameters or len(demangled.parameters) == 0) and
                (raw_symbol.name.endswith('E') or '(' not in (demangled.full_name or ''))
            )
            
            if is_constant:
                # Check if it's a class constant (has class_name and function_name)
                # For _ZN<length><class><length><constant>E, demangler sets class_name and function_name
                # For _ZN<length><namespace><length><constant>E, demangler also sets class_name and function_name
                # We need to distinguish: if class_name looks like a namespace (lowercase, common patterns), treat as namespace
                if demangled.class_name and demangled.function_name:
                    # Check if class_name is actually a namespace (common patterns: lowercase, common namespace names)
                    class_name_lower = demangled.class_name.lower()
                    is_likely_namespace = (
                        class_name_lower == demangled.class_name or  # All lowercase
                        class_name_lower in ['cocos2d', 'std', 'boost', 'android', 'ios', 'linux', 'windows'] or
                        '_' in demangled.class_name  # Namespaces often have underscores
                    )
                    
                    if is_likely_namespace:
                        # This is a namespace constant, not a class constant
                        # Reconstruct: namespace = class_name, function_name = function_name
                        demangled.namespace = demangled.class_name
                        demangled.class_name = None
                        return self._create_global_constant(demangled, raw_symbol)
                    else:
                        # Class constant/static member: _ZN<length><class><length><constant>E
                        return self._create_class_constant(demangled, raw_symbol)
                # Check if it's a global constant in namespace (has namespace and function_name, no class_name)
                elif demangled.namespace and demangled.function_name and not demangled.class_name:
                    # Global constant in namespace: _ZN<length><namespace><length><constant>E
                    return self._create_global_constant(demangled, raw_symbol)
                # Check if it's a simple global constant (just function_name, no class/namespace)
                elif demangled.function_name and not demangled.class_name and not demangled.namespace:
                    # Simple global constant
                    return self._create_global_constant(demangled, raw_symbol)
            
            # It's a function/method (STT_FUNC or has parameters)
            if demangled.function_name:
                # Only treat as function if it's STT_FUNC or has parameters
                if raw_symbol.symbol_type == 'STT_FUNC' or (demangled.parameters and len(demangled.parameters) > 0):
                    return self._create_function_from_demangled(demangled, raw_symbol)
                # If it's STT_OBJECT with function_name but no parameters, it's a constant (already handled above)
                elif raw_symbol.symbol_type == 'STT_OBJECT':
                    # Fallback: treat as global constant
                    return self._create_global_constant(demangled, raw_symbol)
            
            # Fallback: if it has class name, create as function - classes will be extracted from functions later
            if demangled.class_name:
                return self._create_function_from_demangled(demangled, raw_symbol)
            
        except Exception as e:
            self.logger.warning(f"Failed to analyze C++ symbol {raw_symbol.name}: {e}")
        
        return self._create_function_info_basic(raw_symbol.name, raw_symbol.address, 
                                               raw_symbol.size, raw_symbol.mangled_name, raw_symbol)
    
    def _create_function_from_demangled(self, demangled: DemangledFunction, raw_symbol: RawSymbol) -> FunctionInfo:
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
        
        func.actual_name = demangled.function_name or raw_symbol.name
        func.full_signature = demangled.full_name or raw_symbol.name
        
        # Convert parameter strings to Parameter objects
        if demangled.parameters:
            from core.types import Parameter, DataType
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
        from core.types import DataType
        type_lower = type_str.lower()
        
        # Basic types
        if 'void' in type_lower:
            return DataType.VOID
        elif type_lower.strip() == 'bool':
            # Check if it's exactly 'bool', not 'boolean' or other variations
            return DataType.INT  # Use INT as fallback for bool (DataType doesn't have BOOL)
        elif 'bool' in type_lower and not any(x in type_lower for x in ['boolean', 'bool*', 'bool&']):
            # Check for 'bool' but not as part of another word
            return DataType.INT
        elif 'char' in type_lower and 'unsigned' not in type_lower and 'signed' not in type_lower:
            return DataType.CHAR
        elif 'unsigned char' in type_lower or 'uint8' in type_lower:
            return DataType.CHAR  # Use CHAR as fallback
        elif 'signed char' in type_lower or 'int8' in type_lower:
            return DataType.CHAR  # Use CHAR as fallback
        elif 'short' in type_lower and 'unsigned' not in type_lower:
            return DataType.INT  # Use INT as fallback
        elif 'unsigned short' in type_lower or 'uint16' in type_lower:
            return DataType.INT  # Use INT as fallback
        elif 'int' in type_lower and 'long' not in type_lower and 'unsigned' not in type_lower:
            return DataType.INT
        elif 'unsigned int' in type_lower or 'uint32' in type_lower:
            return DataType.INT  # Use INT as fallback
        elif 'long long' in type_lower and 'unsigned' not in type_lower:
            return DataType.LONG  # Use LONG as fallback
        elif 'unsigned long long' in type_lower or 'uint64' in type_lower:
            return DataType.LONG  # Use LONG as fallback
        elif 'float' in type_lower:
            return DataType.FLOAT
        elif 'double' in type_lower:
            return DataType.DOUBLE
        elif 'pointer' in type_lower or '*' in type_str:
            return DataType.POINTER
        elif 'reference' in type_lower or '&' in type_str:
            return DataType.REFERENCE
        elif 'class' in type_lower or 'struct' in type_lower or '::' in type_str:
            # For class types, check if it's a reference or pointer
            if '&' in type_str:
                return DataType.REFERENCE
            elif '*' in type_str:
                return DataType.POINTER
            else:
                return DataType.CLASS
        else:
            # For unknown types, use UNKNOWN
            return DataType.UNKNOWN
    
    def _create_class_info_from_demangled(self, mangled_name: str, demangled: DemangledFunction, address: int) -> ClassInfo:
        """Create ClassInfo from demangled information"""
        class_name = demangled.class_name or demangled.full_name or mangled_name
        return ClassInfo(
            name=class_name,
            mangled_name=mangled_name,
            size=0,
            namespace=demangled.namespace,
            platform=self.platform
        )
    
    def _create_class_constant(self, demangled: DemangledFunction, raw_symbol: RawSymbol) -> tuple:
        """Create class constant/static member variable"""
        # Return (class_name, MemberVariable) tuple
        member_var = MemberVariable(
            name=demangled.function_name,
            data_type=self._infer_data_type_from_name(demangled.function_name, raw_symbol.size),
            offset=0,  # Static members don't have offset
            size=raw_symbol.size,
            is_static=True,
            is_const=True,
            access_level="public"  # Default to public for constants
        )
        return (demangled.class_name, member_var)
    
    def _create_global_constant(self, demangled: DemangledFunction, raw_symbol: RawSymbol) -> GlobalConstant:
        """Create global constant"""
        constant_name = demangled.function_name or demangled.full_name or raw_symbol.name
        return GlobalConstant(
            name=constant_name,
            mangled_name=raw_symbol.name,
            address=raw_symbol.address,
            size=raw_symbol.size,
            data_type=self._infer_data_type_from_name(constant_name, raw_symbol.size),
            namespace=demangled.namespace or "",
            is_const=True,
            is_macro=False,
            platform=self.platform
        )
    
    def _infer_data_type_from_name(self, name: str, size: int) -> DataType:
        """Infer data type from constant name and size"""
        name_lower = name.lower()
        
        # Check for common type indicators in name
        if 'char' in name_lower or 'string' in name_lower or 'str' in name_lower:
            return DataType.CHAR
        elif 'int' in name_lower:
            if size == 8:
                return DataType.LONG
            else:
                return DataType.INT
        elif 'float' in name_lower:
            return DataType.FLOAT
        elif 'double' in name_lower:
            return DataType.DOUBLE
        elif 'ptr' in name_lower or 'pointer' in name_lower or '*' in name:
            return DataType.POINTER
        
        # Infer from size
        if size == 1:
            return DataType.CHAR
        elif size == 2:
            return DataType.INT  # short
        elif size == 4:
            return DataType.INT
        elif size == 8:
            return DataType.LONG
        elif size == 4 and 'float' not in name_lower:
            return DataType.INT
        
        return DataType.UNKNOWN
    
    def _create_class_info_from_symbol(self, mangled_name: str, demangled_name: str, address: int) -> ClassInfo:
        """Create ClassInfo from symbol data"""
        return ClassInfo(
            name=demangled_name,
            mangled_name=mangled_name,
            size=0,
            platform=self.platform
        )
    
    def _demangle_cpp_name(self, mangled_name: str) -> str:
        """Simple C++ name demangling"""
        if self.demangler:
            try:
                demangled = self.demangler.demangle(mangled_name)
                return demangled.full_name or demangled.function_name or mangled_name
            except Exception:
                pass
        
        # Fallback to basic demangling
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
        # Check GCC/Clang mangling patterns
        return name.startswith('_Z')  # GCC/Clang mangling
    
    def _get_calling_convention(self) -> str:
        """Get Linux calling convention"""
        if self.platform in [Platform.LINUX_X86_64, Platform.LINUX_ARM64]:
            return "System V ABI"
        elif self.platform == Platform.LINUX_X86:
            return "cdecl"
        elif self.platform == Platform.LINUX_ARM:
            return "AAPCS"
        return "unknown"

