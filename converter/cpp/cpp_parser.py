#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
C++ Code Parser and Analyzer
============================

Parses C++ code (from disassembled or source files) to extract:
- Function signatures, implementations, and call relationships
- Class definitions, inheritance, and member information
- Templates and namespaces
"""

import re
import ast
import logging
from typing import List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from core.types import FunctionInfo, DataType, Parameter, AccessLevel, FunctionType, ClassInfo, MemberVariable

class AccessLevel(Enum):
    """C++ access levels"""
    PRIVATE = "private"
    PROTECTED = "protected"
    PUBLIC = "public"


class StorageClass(Enum):
    """C++ storage classes"""
    AUTO = "auto"
    STATIC = "static"
    EXTERN = "extern"
    MUTABLE = "mutable"
    CONST = "const"
    VOLATILE = "volatile"


@dataclass
class CppFunction(FunctionInfo):
    """Extended C++ function information"""
    is_virtual: bool = False
    is_pure_virtual: bool = False
    is_override: bool = False
    is_final: bool = False
    is_constexpr: bool = False
    is_noexcept: bool = False
    template_parameters: List[str] = None
    access_level: AccessLevel = AccessLevel.PRIVATE
    
    def __post_init__(self):
        super().__post_init__()
        if self.template_parameters is None:
            self.template_parameters = []


@dataclass
class CppClass(ClassInfo):
    """Extended C++ class information"""
    is_template: bool = False
    template_parameters: List[str] = None
    access_level: AccessLevel = AccessLevel.PUBLIC
    is_final: bool = False
    is_polymorphic: bool = False
    vtable_functions: List[str] = None
    
    def __post_init__(self):
        super().__post_init__()
        if self.template_parameters is None:
            self.template_parameters = []
        if self.vtable_functions is None:
            self.vtable_functions = []


class CppParser:
    """C++ code parser"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._setup_patterns()
    
    def _setup_patterns(self):
        """Setup regex patterns for C++ parsing"""
        # Function patterns
        self.function_pattern = re.compile(
            r'(?P<template>template\s*<[^>]*>)?\s*'
            r'(?P<virtual>virtual\s+)?'
            r'(?P<static>static\s+)?'
            r'(?P<inline>inline\s+)?'
            r'(?P<constexpr>constexpr\s+)?'
            r'(?P<return_type>[\w:]+(?:\s*\*|\s*&)?)\s+'
            r'(?P<name>[\w:~]+)\s*'
            r'\((?P<parameters>[^)]*)\)\s*'
            r'(?P<const>const\s+)?'
            r'(?P<noexcept>noexcept\s*(?:\([^)]*\))?)?'
            r'(?P<override>override\s+)?'
            r'(?P<final>final\s+)?'
            r'(?P<pure>=\s*0)?'
            r'\s*(?P<body>\{[^}]*\}|\;)',
            re.MULTILINE | re.DOTALL
        )
        
        # Class patterns
        self.class_pattern = re.compile(
            r'(?P<template>template\s*<[^>]*>)?\s*'
            r'(?P<class_type>class|struct)\s+'
            r'(?P<name>[\w:]+)\s*'
            r'(?P<inheritance>:\s*(?:public|protected|private)\s+[\w:,\s]+)?'
            r'\s*\{(?P<body>[^}]*)\}',
            re.MULTILINE | re.DOTALL
        )
        
        # Member variable patterns
        self.member_pattern = re.compile(
            r'(?P<access>public|protected|private):\s*'
            r'(?P<static>static\s+)?'
            r'(?P<const>const\s+)?'
            r'(?P<mutable>mutable\s+)?'
            r'(?P<type>[\w:]+(?:\s*\*|\s*&)?)\s+'
            r'(?P<name>\w+)'
            r'(?P<array>\[[^\]]*\])?'
            r'(?P<init>\s*=\s*[^;]+)?'
            r'\s*;',
            re.MULTILINE
        )
        
        # Constructor/Destructor patterns
        self.constructor_pattern = re.compile(
            r'(?P<explicit>explicit\s+)?'
            r'(?P<name>\w+)\s*'
            r'\((?P<parameters>[^)]*)\)'
            r'(?P<initializer>\s*:\s*[^{]+)?'
            r'\s*\{',
            re.MULTILINE
        )
        
        self.destructor_pattern = re.compile(
            r'(?P<virtual>virtual\s+)?'
            r'~(?P<name>\w+)\s*'
            r'\(\s*\)'
            r'(?P<noexcept>noexcept\s*(?:\([^)]*\))?)?'
            r'\s*(?P<body>\{[^}]*\}|\s*=\s*(?:default|delete))',
            re.MULTILINE
        )
        
        # Template patterns
        self.template_pattern = re.compile(
            r'template\s*<\s*(?P<params>[^>]+)\s*>',
            re.MULTILINE
        )
        
        # Namespace patterns
        self.namespace_pattern = re.compile(
            r'namespace\s+(?P<name>\w+)\s*\{',
            re.MULTILINE
        )
        
        # Include patterns
        self.include_pattern = re.compile(
            r'#include\s*[<"]([^>"]+)[>"]',
            re.MULTILINE
        )
    
    def parse_cpp_code(self, code: str) -> Tuple[List[CppFunction], List[CppClass]]:
        """Parse C++ code and extract functions and classes"""
        functions = []
        classes = []
        
        # Remove comments
        code = self._remove_comments(code)
        
        # Parse classes first
        classes = self._parse_classes(code)
        
        # Parse functions
        functions = self._parse_functions(code)
        
        # Analyze call relationships
        self._analyze_call_relationships(functions, code)
        
        return functions, classes
    
    def _remove_comments(self, code: str) -> str:
        """Remove C++ comments"""
        # Remove single-line comments
        code = re.sub(r'//.*$', '', code, flags=re.MULTILINE)
        
        # Remove multi-line comments
        code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
        
        return code
    
    def _parse_classes(self, code: str) -> List[CppClass]:
        """Parse class definitions"""
        classes = []
        
        for match in self.class_pattern.finditer(code):
            class_info = self._extract_class_info(match)
            if class_info:
                classes.append(class_info)
        
        return classes
    
    def _extract_class_info(self, match) -> Optional[CppClass]:
        """Extract class information from regex match"""
        groups = match.groupdict()
        
        name = groups['name']
        class_type = groups['class_type']
        body = groups['body'] or ""
        template = groups.get('template', '')
        inheritance = groups.get('inheritance', '')
        
        # Parse template parameters
        template_params = []
        if template:
            template_match = self.template_pattern.search(template)
            if template_match:
                params_str = template_match.group('params')
                template_params = [p.strip() for p in params_str.split(',')]
        
        # Parse inheritance
        base_classes = []
        if inheritance:
            # Extract base class names
            inheritance_clean = inheritance.replace(':', '').strip()
            for part in inheritance_clean.split(','):
                # Remove access specifiers
                base_name = re.sub(r'(public|protected|private)\s+', '', part.strip())
                if base_name:
                    base_classes.append(base_name)
        
        # Parse class body
        member_variables, methods = self._parse_class_body(body, name)
        
        # Determine if class is polymorphic (has virtual functions)
        is_polymorphic = any(method.is_virtual for method in methods)
        
        return CppClass(
            name=name,
            mangled_name=name,  # Will be updated if needed
            size=0,  # Size estimation would require more analysis
            base_classes=base_classes,
            member_variables=member_variables,
            methods=methods,
            is_template=bool(template_params),
            template_parameters=template_params,
            is_polymorphic=is_polymorphic,
            access_level=AccessLevel.PUBLIC if class_type == 'struct' else AccessLevel.PRIVATE
        )
    
    def _parse_class_body(self, body: str, class_name: str) -> Tuple[List[MemberVariable], List[CppFunction]]:
        """Parse class body to extract members and methods"""
        members = []
        methods = []
        
        current_access = AccessLevel.PRIVATE
        
        # Split by access specifiers
        sections = re.split(r'(public|protected|private)\s*:', body)
        
        for i, section in enumerate(sections):
            if section.strip() in ['public', 'protected', 'private']:
                current_access = AccessLevel(section.strip())
                continue
            
            # Parse members in this section
            section_members = self._parse_member_variables(section, current_access)
            members.extend(section_members)
            
            # Parse methods in this section
            section_methods = self._parse_member_functions(section, class_name, current_access)
            methods.extend(section_methods)
        
        return members, methods
    
    def _parse_member_variables(self, section: str, access_level: AccessLevel) -> List[MemberVariable]:
        """Parse member variables from a class section"""
        members = []
        
        # Simple pattern for member variables
        var_pattern = re.compile(
            r'(?P<static>static\s+)?'
            r'(?P<const>const\s+)?'
            r'(?P<mutable>mutable\s+)?'
            r'(?P<type>[\w:]+(?:\s*[*&])*)\s+'
            r'(?P<name>\w+)'
            r'(?P<array>\[[^\]]*\])?'
            r'(?P<init>\s*=\s*[^;]+)?'
            r'\s*;',
            re.MULTILINE
        )
        
        for match in var_pattern.finditer(section):
            groups = match.groupdict()
            
            data_type = self._parse_data_type(groups['type'])
            
            member = MemberVariable(
                name=groups['name'],
                data_type=data_type,
                offset=0,  # Would need more analysis
                size=0,    # Would need more analysis
                is_static=bool(groups['static']),
                is_const=bool(groups['const']),
                access_level=access_level.value
            )
            members.append(member)
        
        return members
    
    def _parse_member_functions(self, section: str, class_name: str, access_level: AccessLevel) -> List[CppFunction]:
        """Parse member functions from a class section"""
        methods = []
        
        # Parse constructors
        for match in self.constructor_pattern.finditer(section):
            if match.group('name') == class_name:
                method = self._extract_constructor_info(match, class_name, access_level)
                if method:
                    methods.append(method)
        
        # Parse destructors
        for match in self.destructor_pattern.finditer(section):
            if match.group('name') == class_name:
                method = self._extract_destructor_info(match, class_name, access_level)
                if method:
                    methods.append(method)
        
        # Parse regular methods
        for match in self.function_pattern.finditer(section):
            method = self._extract_method_info(match, class_name, access_level)
            if method and not method.name.startswith(class_name):  # Avoid constructors
                methods.append(method)
        
        return methods
    
    def _extract_constructor_info(self, match, class_name: str, access_level: AccessLevel) -> CppFunction:
        """Extract constructor information"""
        groups = match.groupdict()
        
        parameters = self._parse_parameters(groups.get('parameters', ''))
        
        return CppFunction(
            name=class_name,
            mangled_name=class_name,
            address=0,
            size=0,
            function_type=FunctionType.CONSTRUCTOR,
            return_type=DataType.VOID,
            parameters=parameters,
            calling_convention="__thiscall",
            access_level=access_level
        )
    
    def _extract_destructor_info(self, match, class_name: str, access_level: AccessLevel) -> CppFunction:
        """Extract destructor information"""
        groups = match.groupdict()
        
        return CppFunction(
            name=f"~{class_name}",
            mangled_name=f"~{class_name}",
            address=0,
            size=0,
            function_type=FunctionType.DESTRUCTOR,
            return_type=DataType.VOID,
            parameters=[],
            calling_convention="__thiscall",
            is_virtual=bool(groups.get('virtual')),
            access_level=access_level
        )
    
    def _extract_method_info(self, match, class_name: str, access_level: AccessLevel) -> Optional[CppFunction]:
        """Extract method information"""
        groups = match.groupdict()
        
        name = groups['name']
        return_type_str = groups.get('return_type', '')
        parameters_str = groups.get('parameters', '')
        
        return_type = self._parse_data_type(return_type_str)
        parameters = self._parse_parameters(parameters_str)
        
        # Determine function type
        func_type = FunctionType.REGULAR
        if groups.get('static'):
            func_type = FunctionType.STATIC
        elif groups.get('virtual'):
            func_type = FunctionType.VIRTUAL
        
        return CppFunction(
            name=name,
            mangled_name=f"{class_name}::{name}",
            address=0,
            size=0,
            function_type=func_type,
            return_type=return_type,
            parameters=parameters,
            calling_convention="__thiscall" if not groups.get('static') else "__cdecl",
            is_virtual=bool(groups.get('virtual')),
            is_pure_virtual=bool(groups.get('pure')),
            is_override=bool(groups.get('override')),
            is_final=bool(groups.get('final')),
            is_constexpr=bool(groups.get('constexpr')),
            is_noexcept=bool(groups.get('noexcept')),
            access_level=access_level
        )
    
    def _parse_functions(self, code: str) -> List[CppFunction]:
        """Parse global functions"""
        functions = []
        
        for match in self.function_pattern.finditer(code):
            func_info = self._extract_function_info(match)
            if func_info:
                functions.append(func_info)
        
        return functions
    
    def _extract_function_info(self, match) -> Optional[CppFunction]:
        """Extract function information from regex match"""
        groups = match.groupdict()
        
        name = groups['name']
        return_type_str = groups.get('return_type', '')
        parameters_str = groups.get('parameters', '')
        body = groups.get('body', '')
        
        # Skip if this looks like a class member (contains ::)
        if '::' in name and not name.startswith('::'):
            return None
        
        return_type = self._parse_data_type(return_type_str)
        parameters = self._parse_parameters(parameters_str)
        
        # Parse template parameters
        template_params = []
        if groups.get('template'):
            template_match = self.template_pattern.search(groups['template'])
            if template_match:
                params_str = template_match.group('params')
                template_params = [p.strip() for p in params_str.split(',')]
        
        # Extract function body for analysis
        implementation = body if body and not body.strip() == ';' else ""
        
        return CppFunction(
            name=name,
            mangled_name=name,
            address=0,
            size=0,
            function_type=FunctionType.STATIC if groups.get('static') else FunctionType.REGULAR,
            return_type=return_type,
            parameters=parameters,
            calling_convention="__cdecl",
            is_virtual=bool(groups.get('virtual')),
            is_constexpr=bool(groups.get('constexpr')),
            is_noexcept=bool(groups.get('noexcept')),
            template_parameters=template_params,
            c_code=implementation,
            access_level=AccessLevel.PUBLIC
        )
    
    def _parse_data_type(self, type_str: str) -> DataType:
        """Parse C++ data type string"""
        type_str = type_str.strip()
        
        if not type_str or type_str == 'void':
            return DataType.VOID
        elif 'char' in type_str:
            return DataType.CHAR
        elif 'int' in type_str or type_str in ['short', 'long', 'size_t']:
            return DataType.INT
        elif 'float' in type_str:
            return DataType.FLOAT
        elif 'double' in type_str:
            return DataType.DOUBLE
        elif '*' in type_str or type_str.endswith('*'):
            return DataType.POINTER
        elif '&' in type_str or type_str.endswith('&'):
            return DataType.REFERENCE
        elif type_str.startswith('class ') or type_str.startswith('struct '):
            return DataType.CLASS
        else:
            return DataType.UNKNOWN
    
    def _parse_parameters(self, params_str: str) -> List[Parameter]:
        """Parse function parameters"""
        parameters = []
        
        if not params_str.strip():
            return parameters
        
        # Split parameters, being careful about nested templates
        param_parts = self._split_parameters(params_str)
        
        for i, param in enumerate(param_parts):
            param = param.strip()
            if not param or param == 'void':
                continue
            
            # Parse individual parameter
            param_info = self._parse_single_parameter(param, i)
            if param_info:
                parameters.append(param_info)
        
        return parameters
    
    def _split_parameters(self, params_str: str) -> List[str]:
        """Split parameter string, handling nested templates"""
        params = []
        current_param = ""
        paren_depth = 0
        angle_depth = 0
        
        for char in params_str:
            if char == '<':
                angle_depth += 1
            elif char == '>':
                angle_depth -= 1
            elif char == '(':
                paren_depth += 1
            elif char == ')':
                paren_depth -= 1
            elif char == ',' and angle_depth == 0 and paren_depth == 0:
                params.append(current_param.strip())
                current_param = ""
                continue
            
            current_param += char
        
        if current_param.strip():
            params.append(current_param.strip())
        
        return params
    
    def _parse_single_parameter(self, param_str: str, index: int) -> Optional[Parameter]:
        """Parse a single parameter"""
        # Pattern for parameter: [const] type [*&] [name] [= default]
        param_pattern = re.compile(
            r'(?P<const>const\s+)?'
            r'(?P<type>[\w:]+(?:\s*<[^>]*>)?)\s*'
            r'(?P<pointer>[*&]*)\s*'
            r'(?P<name>\w+)?'
            r'(?P<default>\s*=\s*[^,)]+)?'
        )
        
        match = param_pattern.match(param_str)
        if not match:
            # Fallback: just treat the whole thing as type
            return Parameter(
                name=f"param{index+1}",
                data_type=self._parse_data_type(param_str),
                size=0
            )
        
        groups = match.groupdict()
        type_str = groups['type'] + (groups['pointer'] or '')
        name = groups['name'] or f"param{index+1}"
        default = groups['default']
        
        data_type = self._parse_data_type(type_str)
        
        return Parameter(
            name=name,
            data_type=data_type,
            size=0,
            is_pointer='*' in (groups['pointer'] or ''),
            is_reference='&' in (groups['pointer'] or ''),
            default_value=default.replace('=', '').strip() if default else None
        )
    
    def _analyze_call_relationships(self, functions: List[CppFunction], code: str):
        """Analyze function call relationships"""
        # Build function name index
        func_names = {func.name for func in functions}
        
        for func in functions:
            if func.c_code:
                # Find function calls in the implementation
                for other_name in func_names:
                    if other_name != func.name and other_name in func.c_code:
                        # Simple check for function calls
                        call_pattern = rf'\b{re.escape(other_name)}\s*\('
                        if re.search(call_pattern, func.c_code):
                            func.calls.add(other_name)


def test_cpp_parser():
    """Test the C++ parser"""
    sample_code = """
    #include <iostream>
    #include <string>
    
    namespace MyNamespace {
        template<typename T>
        class MyClass : public BaseClass {
        private:
            int private_member;
            static const std::string static_member;
            
        public:
            MyClass(int value);
            virtual ~MyClass();
            
            virtual void virtual_method() = 0;
            static int static_method(const std::string& param);
            
        protected:
            mutable bool protected_flag;
        };
        
        template<typename T>
        int global_function(T value, int* pointer) {
            MyClass<T> obj(value);
            return obj.static_method("test");
        }
    }
    """
    
    parser = CppParser()
    functions, classes = parser.parse_cpp_code(sample_code)
    
    print(f"Found {len(functions)} functions and {len(classes)} classes")
    
    for cls in classes:
        print(f"\nClass: {cls.name}")
        print(f"  Base classes: {cls.base_classes}")
        print(f"  Template: {cls.is_template}")
        print(f"  Members: {len(cls.member_variables)}")
        print(f"  Methods: {len(cls.methods)}")
        
        for method in cls.methods:
            print(f"    {method.access_level.value} {method.name}({len(method.parameters)} params)")
    
    for func in functions:
        print(f"\nFunction: {func.name}")
        print(f"  Return type: {func.return_type}")
        print(f"  Parameters: {len(func.parameters)}")
        if func.calls:
            print(f"  Calls: {func.calls}")


if __name__ == "__main__":
    test_cpp_parser()