#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Class Analysis Module
==============================

Improves class analysis for binaries with limited debug information.
Attempts to reconstruct class structures from available symbols.
"""

import re
import logging
from typing import List, Dict, Set, Optional, Tuple
from collections import defaultdict

from core.types import ClassInfo, FunctionInfo, MemberVariable, FunctionType, DataType


class ClassAnalyzer:
    """class analyzer that reconstructs class info from symbols"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # C++ symbol patterns for method detection
        self.method_patterns = {
            'constructor': re.compile(r'(\w+)::(\1)(?:\(|@@)'),  # ClassName::ClassName
            'destructor': re.compile(r'(\w+)::~(\1)(?:\(|@@)'),   # ClassName::~ClassName
            'method': re.compile(r'(\w+)::(\w+)(?:\(|@@)'),       # ClassName::methodName
            'virtual': re.compile(r'_ZTV\d+(\w+)'),               # Virtual table
            'typeinfo': re.compile(r'_ZTI\d+(\w+)'),              # Type info
        }
        
        # Common member variable patterns (from constants and accessors)
        self.member_patterns = {
            'getter': re.compile(r'(\w+)::get(\w+)(?:\(|@@)'),     # getProperty
            'setter': re.compile(r'(\w+)::set(\w+)(?:\(|@@)'),     # setProperty  
            'member_access': re.compile(r'(\w+)::(\w+)_(?:get|set)'), # member_get/set
            'constant': re.compile(r'(\w+)::(\w+)$'),              # Class constants
        }
    
    def enhance_class_analysis(self, functions: List[FunctionInfo], classes: List[ClassInfo]) -> List[ClassInfo]:
        """Enhance class analysis by reconstructing methods and members from function symbols"""
        
        self.logger.debug(f"Starting class analysis: {len(classes)} existing classes, {len(functions)} functions")
        
        # Group functions by class
        class_functions = defaultdict(list)
        class_info_map = {cls.name: cls for cls in classes}
        # Also create a map by full name (namespace::class) for better matching
        class_fullname_map = {cls.full_name: cls for cls in classes if cls.full_name}
        
        self.logger.debug(f"Class names in map: {list(class_info_map.keys())[:10]}...")  # Show first 10
        
        # Categorize functions by their class association
        for func in functions:
            if func.class_name:
                # Verify the class exists
                if func.class_name in class_info_map:
                    cls = class_info_map[func.class_name]
                    # Check namespace match: allow if either doesn't have namespace, or they match
                    # Also allow if function namespace is empty (common case)
                    if (not cls.namespace or not func.namespace or 
                        cls.namespace == func.namespace or
                        (func.namespace and cls.namespace and cls.namespace.endswith(func.namespace))):
                        class_functions[func.class_name].append(func)
                elif func.namespace:
                    # Try matching with namespace
                    full_name = f"{func.namespace}::{func.class_name}"
                    if full_name in class_fullname_map:
                        class_functions[func.class_name].append(func)
                else:
                    # Class name set but class doesn't exist - still add to allow creating from functions
                    class_functions[func.class_name].append(func)
            else:
                # Try to extract class name from function name
                class_name = self._extract_class_from_function(func)
                if class_name:
                    # Prefer existing classes
                    if class_name in class_info_map:
                        cls = class_info_map[class_name]
                        # Check namespace match: allow if either doesn't have namespace, or they match
                        if (not cls.namespace or not func.namespace or 
                            cls.namespace == func.namespace or
                            (func.namespace and cls.namespace and cls.namespace.endswith(func.namespace))):
                            class_functions[class_name].append(func)
                            func.class_name = class_name  # Update function info
                    elif func.namespace:
                        # Try matching with namespace
                        full_name = f"{func.namespace}::{class_name}"
                        if full_name in class_fullname_map:
                            class_functions[class_name].append(func)
                            func.class_name = class_name
                        else:
                            # No exact match, but allow creating from functions if we have a good pattern match
                            class_functions[class_name].append(func)
                            func.class_name = class_name
                    else:
                        # No namespace, but we extracted a class name - allow creating from functions
                        class_functions[class_name].append(func)
                        func.class_name = class_name
        
        # Enhance existing classes
        enhanced_classes = []
        processed_class_names = set()
        
        for class_name, funcs in class_functions.items():
            if class_name in class_info_map:
                # Enhance existing class
                cls = class_info_map[class_name]
                enhanced_cls = self._enhance_existing_class(cls, funcs)
                enhanced_classes.append(enhanced_cls)
                processed_class_names.add(class_name)
            else:
                # Create new class from functions, but only if we have enough evidence
                # Require at least 2 functions to avoid creating classes from single ambiguous matches
                if len(funcs) >= 2:
                    new_cls = self._create_class_from_functions(class_name, funcs)
                    if new_cls:
                        enhanced_classes.append(new_cls)
                        processed_class_names.add(class_name)
                else:
                    # Single function - only create if it's clearly a constructor/destructor
                    from core.types import FunctionType
                    has_constructor_or_destructor = False
                    for f in funcs:
                        if hasattr(f, 'function_type'):
                            if f.function_type == FunctionType.CONSTRUCTOR or f.function_type == FunctionType.DESTRUCTOR:
                                has_constructor_or_destructor = True
                                break
                    
                    if has_constructor_or_destructor:
                        new_cls = self._create_class_from_functions(class_name, funcs)
                        if new_cls:
                            enhanced_classes.append(new_cls)
                            processed_class_names.add(class_name)
        
        # Add classes that had no associated functions (CRITICAL: always preserve original classes)
        for cls in classes:
            if cls.name not in processed_class_names:
                enhanced_classes.append(cls)
        
        self.logger.info(f"Enhanced {len(enhanced_classes)} classes with method/member analysis")
        self.logger.debug(f"Classes breakdown: {len([c for c in enhanced_classes if c.name in class_info_map])} existing, "
                         f"{len([c for c in enhanced_classes if c.name not in class_info_map])} new, "
                         f"{len([c for c in classes if c.name not in class_functions])} without functions")
        
        # If we have no classes at all, something is wrong - log it
        if len(enhanced_classes) == 0 and len(classes) > 0:
            self.logger.warning(f"All {len(classes)} classes were lost during enhancement!")
        elif len(enhanced_classes) == 0 and len(classes) == 0:
            self.logger.warning("No classes found in input, and no classes could be created from functions")
        
        return enhanced_classes
    
    def _extract_class_from_function(self, func: FunctionInfo) -> Optional[str]:
        """Extract class name from function name patterns"""
        name = func.name
        
        # Check for C++ method patterns (most reliable)
        for pattern_name, pattern in self.method_patterns.items():
            match = pattern.search(name)
            if match:
                return match.group(1)
        
        # Check for namespace/class separator
        if '::' in name:
            parts = name.split('::')
            if len(parts) >= 2:
                # More careful extraction: only extract if it looks like a method call
                # Pattern: Namespace::ClassName::methodName or Namespace::ClassName::ClassName (constructor)
                last_part = parts[-1]
                second_last = parts[-2]
                
                # If the last part looks like a function name (contains parentheses or is a valid identifier)
                # and the second-to-last part is capitalized (likely a class name)
                if (last_part and second_last and 
                    second_last[0].isupper() and  # Class names typically start with uppercase
                    (last_part[0].islower() or last_part == second_last)):  # Method names or constructor
                    return second_last
        
        return None
    
    def _enhance_existing_class(self, cls: ClassInfo, functions: List[FunctionInfo]) -> ClassInfo:
        """Enhance existing class with methods and inferred members"""
        
        # Copy the original class
        enhanced = ClassInfo(
            name=cls.name,
            mangled_name=cls.mangled_name,
            size=cls.size,
            base_classes=cls.base_classes.copy(),
            member_variables=cls.member_variables.copy(),
            methods=cls.methods.copy(),
            virtual_table_address=cls.virtual_table_address,
            is_abstract=cls.is_abstract,
            namespace=cls.namespace,
            actual_name=cls.actual_name,
            full_name=cls.full_name,
            access_level=cls.access_level,
            is_template=cls.is_template,
            template_parameters=cls.template_parameters.copy(),
            derived_classes=cls.derived_classes.copy(),
            source_file=cls.source_file,
            line_number=cls.line_number
        )
        
        # Add functions as methods
        for func in functions:
            if not any(m.name == func.name for m in enhanced.methods):
                enhanced.methods.append(func)
        
        # Infer member variables from function patterns
        inferred_members = self._infer_members_from_functions(functions)
        for member in inferred_members:
            if not any(m.name == member.name for m in enhanced.member_variables):
                enhanced.member_variables.append(member)
        
        # Update class statistics
        enhanced._update_statistics()
        
        return enhanced
    
    def _create_class_from_functions(self, class_name: str, functions: List[FunctionInfo]) -> Optional[ClassInfo]:
        """Create a new class from associated functions"""
        
        if not functions:
            return None
        
        # Determine namespace from function names
        namespace = ""
        for func in functions:
            if func.namespace:
                namespace = func.namespace
                break
        
        # Create base class info
        cls = ClassInfo(
            name=class_name,
            mangled_name=f"_generated_{class_name}",
            size=0,  # Size unknown without debug info
            namespace=namespace,
            actual_name=class_name,
            full_name=f"{namespace}::{class_name}" if namespace else class_name
        )
        
        # Add all functions as methods
        cls.methods = functions.copy()
        
        # Infer member variables
        cls.member_variables = self._infer_members_from_functions(functions)
        
        # Update statistics
        cls._update_statistics()
        
        return cls
    
    def _infer_members_from_functions(self, functions: List[FunctionInfo]) -> List[MemberVariable]:
        """Infer member variables from function patterns"""
        members = []
        member_names = set()
        
        for func in functions:
            # Look for getter/setter patterns
            getter_match = self.member_patterns['getter'].search(func.name)
            if getter_match:
                member_name = getter_match.group(2).lower()
                if member_name not in member_names:
                    # Infer type from function return type
                    data_type = func.return_type if func.return_type != DataType.UNKNOWN else DataType.UNKNOWN
                    members.append(MemberVariable(
                        name=member_name,
                        data_type=data_type,
                        offset=len(members) * 8,  # Estimated offset
                        size=self._estimate_type_size(data_type),
                        access_level="private"  # Assume private by default
                    ))
                    member_names.add(member_name)
            
            setter_match = self.member_patterns['setter'].search(func.name)
            if setter_match:
                member_name = setter_match.group(2).lower()
                if member_name not in member_names:
                    # Infer type from function parameter
                    data_type = DataType.UNKNOWN
                    if func.parameters:
                        data_type = func.parameters[0].data_type
                    members.append(MemberVariable(
                        name=member_name,
                        data_type=data_type,
                        offset=len(members) * 8,  # Estimated offset
                        size=self._estimate_type_size(data_type),
                        access_level="private"
                    ))
                    member_names.add(member_name)
        
        return members
    
    def _estimate_type_size(self, data_type: DataType) -> int:
        """Estimate size of data type"""
        size_map = {
            DataType.VOID: 0,
            DataType.CHAR: 1,
            DataType.INT: 4,
            DataType.LONG: 8,
            DataType.FLOAT: 4,
            DataType.DOUBLE: 8,
            DataType.POINTER: 8,  # Assume 64-bit
            DataType.REFERENCE: 8,
            DataType.CLASS: 8,    # Estimated
            DataType.STRUCT: 8,   # Estimated
            DataType.UNKNOWN: 4,  # Default estimate
        }
        return size_map.get(data_type, 4)
    
    def analyze_inheritance(self, classes: List[ClassInfo], functions: List[FunctionInfo]) -> List[ClassInfo]:
        """Analyze inheritance relationships from virtual tables and type info"""
        
        inheritance_map = defaultdict(list)
        
        # Look for virtual table symbols
        for func in functions:
            vtable_match = self.method_patterns['virtual'].search(func.name)
            if vtable_match:
                class_name = vtable_match.group(1)
                # Virtual table indicates inheritance
                self.logger.debug(f"Found virtual table for {class_name}")
        
        # Look for typeinfo symbols (RTTI)
        for func in functions:
            typeinfo_match = self.method_patterns['typeinfo'].search(func.name)
            if typeinfo_match:
                class_name = typeinfo_match.group(1)
                self.logger.debug(f"Found typeinfo for {class_name}")
        
        return classes


def enhance_classes_with_symbols(functions: List[FunctionInfo], classes: List[ClassInfo]) -> List[ClassInfo]:
    """Main function to enhance class analysis"""
    analyzer = ClassAnalyzer()
    
    # Enhance classes with method and member analysis
    enhanced_classes = analyzer.enhance_class_analysis(functions, classes)
    
    # Analyze inheritance relationships
    enhanced_classes = analyzer.analyze_inheritance(enhanced_classes, functions)
    
    return enhanced_classes


def test_enhanced_analysis():
    """Test the enhanced class analysis"""
    print("?? Testing Enhanced Class Analysis")
    print("=" * 50)
    
    try:
        from Decompiler import Decompiler
        import os
        
        # Test files
        test_files = [
            r"I:\Tools\PythonTools\lib\armeabi-v7a\libgame.so",
            r"C:\Windows\System32\notepad.exe",
        ]
        
        test_file = None
        for file_path in test_files:
            if os.path.exists(file_path):
                test_file = file_path
                break
        
        if not test_file:
            print("? No test file found")
            return
        
        print(f"?? Testing with: {os.path.basename(test_file)}")
        
        decompiler = Decompiler()
        functions, classes = decompiler.analyze_functions_and_classes(test_file)
        
        print(f"?? Original: {len(functions)} functions, {len(classes)} classes")
        
        # Apply enhanced analysis
        enhanced_classes = enhance_classes_with_symbols(functions, classes)
        
        print(f"?? Enhanced: {len(enhanced_classes)} classes")
        
        # Show improvement
        classes_with_methods = sum(1 for cls in enhanced_classes if len(cls.methods) > 0)
        classes_with_members = sum(1 for cls in enhanced_classes if len(cls.member_variables) > 0)
        
        print(f"? Classes with methods: {classes_with_methods}")
        print(f"? Classes with members: {classes_with_members}")
        
        # Show sample enhanced classes
        enhanced_samples = [cls for cls in enhanced_classes if len(cls.methods) > 0 or len(cls.member_variables) > 0]
        if enhanced_samples:
            print(f"\n?? Enhanced class samples (first 3):")
            for cls in enhanced_samples[:3]:
                print(f"  - {cls.name}: {len(cls.methods)} methods, {len(cls.member_variables)} members")
                if cls.methods:
                    print(f"    Methods: {[m.actual_name for m in cls.methods[:3]]}")
                if cls.member_variables:
                    print(f"    Members: {[m.name for m in cls.member_variables[:3]]}")
        
    except Exception as e:
        print(f"? Enhanced analysis test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_enhanced_analysis()