#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Type Definitions
================

Enums and data classes for function and class analysis.
"""

from typing import List, Set, Optional
from dataclasses import dataclass
from enum import Enum
from platforms.types import Platform


class FunctionType(Enum):
    """Function types"""
    UNKNOWN = "unknown"
    REGULAR = "regular"
    CONSTRUCTOR = "constructor"
    DESTRUCTOR = "destructor"
    VIRTUAL = "virtual"
    STATIC = "static"
    INLINE = "inline"
    THUNK = "thunk"
    IMPORTED = "imported"
    EXPORTED = "exported"


class DataType(Enum):
    """Data types for parameters and return values"""
    VOID = "void"
    CHAR = "char"
    INT = "int"
    LONG = "long"
    FLOAT = "float"
    DOUBLE = "double"
    POINTER = "pointer"
    REFERENCE = "reference"
    CLASS = "class"
    STRUCT = "struct"
    UNKNOWN = "unknown"


@dataclass
class Parameter:
    """Function parameter information"""
    name: str
    data_type: DataType
    size: int = 0
    is_pointer: bool = False
    is_reference: bool = False
    default_value: Optional[str] = None
    type_string: str = ""  # Full type string (e.g., "const ChatHistory&", "bool")

    def data_type_string(self):
        str = ""
        if self.type_string:
            str = self.type_string
        else:
            str = self.data_type.value
            if self.is_pointer:
                str += "*"
            if self.is_reference:
                str += "&"
        # Simplify STL types
        return self._simplify_stl_type(str)
    
    def _simplify_stl_type(self, type_str: str) -> str:
        """Simplify STL type names for better readability"""
        if not type_str:
            return type_str
        
        import re
        
        # Replace std::__ndk1:: with std::
        type_str = type_str.replace('std::__ndk1::', 'std::')
        type_str = type_str.replace('__ndk1::', 'std::')
        
        # Helper function to match balanced angle brackets for nested templates
        def find_template_args(s, start):
            """Find the end of template arguments, handling nested brackets"""
            if start >= len(s) or s[start] != '<':
                return start
            depth = 0
            i = start
            while i < len(s):
                if s[i] == '<':
                    depth += 1
                elif s[i] == '>':
                    depth -= 1
                    if depth == 0:
                        return i + 1
                i += 1
            return start
        
        # STL type mappings - common STL types that can be simplified
        # We'll use a more robust approach that handles nested templates
        
        # First, simplify basic_string (most common)
        while True:
            old_str = type_str
            # Match: basic_string<char, char_traits<char>, allocator<char>>
            pattern1 = r'basic_string\s*<\s*char\s*,\s*char_traits<char>\s*,\s*allocator<char>\s*>'
            type_str = re.sub(pattern1, 'string', type_str)
            # Match: std::basic_string<...>
            pattern2 = r'std::basic_string\s*<\s*char\s*,\s*char_traits<char>\s*,\s*allocator<char>\s*>'
            type_str = re.sub(pattern2, 'std::string', type_str)
            # Match: wstring
            pattern3 = r'basic_string\s*<\s*wchar_t\s*,\s*char_traits<wchar_t>\s*,\s*allocator<wchar_t>\s*>'
            type_str = re.sub(pattern3, 'wstring', type_str)
            pattern4 = r'std::basic_string\s*<\s*wchar_t\s*,\s*char_traits<wchar_t>\s*,\s*allocator<wchar_t>\s*>'
            type_str = re.sub(pattern4, 'std::wstring', type_str)
            if old_str == type_str:
                break
        
        # STL container types - use a more flexible approach
        # Match patterns like: container<T, allocator<T>> or container<T, less<T>, allocator<T>>
        stl_containers = [
            ('vector', 1),  # vector<T, allocator<T>>
            ('list', 1),
            ('deque', 1),
            ('forward_list', 1),
            ('set', 2),  # set<T, less<T>, allocator<T>>
            ('multiset', 2),
            ('map', 2),  # map<K, V, less<K>, allocator<pair<const K, V>>>
            ('multimap', 2),
            ('unordered_set', 3),  # unordered_set<T, hash<T>, equal_to<T>, allocator<T>>
            ('unordered_multiset', 3),
            ('unordered_map', 3),  # unordered_map<K, V, hash<K>, equal_to<K>, allocator<pair<const K, V>>>
            ('unordered_multimap', 3),
            ('stack', 1),  # stack<T, container<T>>
            ('queue', 1),  # queue<T, container<T>>
            ('priority_queue', 2),  # priority_queue<T, container<T>, less<T>>
        ]
        
        # Apply container simplifications iteratively
        max_iterations = 10
        for iteration in range(max_iterations):
            old_str = type_str
            for container, param_count in stl_containers:
                # Pattern for containers with default allocator
                # This is a simplified pattern - for full accuracy, we'd need to parse nested templates
                if param_count == 1:
                    # container<T, allocator<T>> -> container<T>
                    pattern = rf'(std::)?{container}\s*<\s*([^,>]+(?:<[^>]*>)?)\s*,\s*allocator<\2\s*>\s*>'
                    type_str = re.sub(pattern, rf'\1{container}<\2>', type_str)
                elif param_count == 2:
                    # container<T, less<T>, allocator<T>> -> container<T>
                    pattern = rf'(std::)?{container}\s*<\s*([^,>]+(?:<[^>]*>)?)\s*,\s*less<\2\s*>\s*,\s*allocator<\2\s*>\s*>'
                    type_str = re.sub(pattern, rf'\1{container}<\2>', type_str)
                    # For map types: map<K, V, less<K>, allocator<pair<const K, V>>> -> map<K, V>
                    if container in ['map', 'multimap']:
                        pattern2 = rf'(std::)?{container}\s*<\s*([^,>]+(?:<[^>]*>)?)\s*,\s*([^,>]+(?:<[^>]*>)?)\s*,\s*less<\2\s*>\s*,\s*allocator<pair<const\s+\2\s*,\s*\3\s*>>\s*>'
                        type_str = re.sub(pattern2, rf'\1{container}<\2, \3>', type_str)
                elif param_count == 3:
                    # container<T, hash<T>, equal_to<T>, allocator<T>> -> container<T>
                    pattern = rf'(std::)?{container}\s*<\s*([^,>]+(?:<[^>]*>)?)\s*,\s*hash<\2\s*>\s*,\s*equal_to<\2\s*>\s*,\s*allocator<\2\s*>\s*>'
                    type_str = re.sub(pattern, rf'\1{container}<\2>', type_str)
                    # For unordered_map types
                    if container in ['unordered_map', 'unordered_multimap']:
                        pattern2 = rf'(std::)?{container}\s*<\s*([^,>]+(?:<[^>]*>)?)\s*,\s*([^,>]+(?:<[^>]*>)?)\s*,\s*hash<\2\s*>\s*,\s*equal_to<\2\s*>\s*,\s*allocator<pair<const\s+\2\s*,\s*\3\s*>>\s*>'
                        type_str = re.sub(pattern2, rf'\1{container}<\2, \3>', type_str)
            if old_str == type_str:
                break
        
        # Smart pointers
        smart_ptr_patterns = [
            # shared_ptr<T, default_delete<T>> -> shared_ptr<T>
            (r'(std::)?shared_ptr\s*<\s*([^,>]+(?:<[^>]*>)?)\s*,\s*default_delete<\2\s*>\s*>', r'\1shared_ptr<\2>'),
            # unique_ptr<T, default_delete<T>> -> unique_ptr<T>
            (r'(std::)?unique_ptr\s*<\s*([^,>]+(?:<[^>]*>)?)\s*,\s*default_delete<\2\s*>\s*>', r'\1unique_ptr<\2>'),
            # weak_ptr<T> (usually no extra template params)
            (r'(std::)?weak_ptr\s*<\s*([^,>]+(?:<[^>]*>)?)\s*>', r'\1weak_ptr<\2>'),
        ]
        
        for pattern, replacement in smart_ptr_patterns:
            type_str = re.sub(pattern, replacement, type_str)
        
        # Other STL types
        other_stl_patterns = [
            # array<T, N> (keep as is, but ensure std:: prefix)
            (r'(std::)?array\s*<\s*([^,>]+(?:<[^>]*>)?)\s*,\s*(\d+)\s*>', r'\1array<\2, \3>'),
            # tuple (keep as is, but ensure std:: prefix)
            (r'(std::)?tuple\s*<', r'\1tuple<'),
            # optional<T> -> optional<T>
            (r'(std::)?optional\s*<\s*([^,>]+(?:<[^>]*>)?)\s*>', r'\1optional<\2>'),
            # variant<Ts...> -> variant<Ts...>
            (r'(std::)?variant\s*<', r'\1variant<'),
            # any -> any
            (r'(std::)?any\s*', r'\1any'),
        ]
        
        for pattern, replacement in other_stl_patterns:
            type_str = re.sub(pattern, replacement, type_str)
        
        # Handle substitution references like S6 (should be resolved, but if not, try to simplify)
        # S6 in the context of pair<..., S6> where S6 refers to basic_string
        # This is a heuristic - ideally substitution should be resolved during parsing
        # Match: pair<..., S6> where S6 likely refers to string
        # Handle both std::pair and ::pair
        pattern3 = r'(std::|::)?pair\s*<\s*([^,>]+)\s*,\s*S\d+\s*>'
        def replace_s_in_pair(match):
            ns_prefix = match.group(1) or 'std::'
            first_arg = match.group(2).strip()
            # If S6 appears in a pair, it's likely referring to string
            # Simplify first_arg if it's unsigned long long
            if 'unsigned long long' in first_arg:
                first_arg = first_arg.replace('unsigned long long', 'uint64_t')
            # Ensure std:: prefix
            if not ns_prefix or ns_prefix == '::':
                ns_prefix = 'std::'
            return f'{ns_prefix}pair<{first_arg}, std::string>'
        type_str = re.sub(pattern3, replace_s_in_pair, type_str)
        
        # Also handle nested templates with S references
        # Match: pair<unsigned long long, S6> -> pair<uint64_t, std::string>
        pattern4 = r'(std::|::)?pair\s*<\s*unsigned\s+long\s+long\s*,\s*S\d+\s*>'
        type_str = re.sub(pattern4, r'std::pair<uint64_t, std::string>', type_str)
        
        # Fix ::pair to std::pair
        type_str = re.sub(r'::pair\s*<', 'std::pair<', type_str)
        
        # Ensure std:: prefix for common STL types without namespace
        # This handles cases where STL types appear without std:: prefix
        stl_types = [
            # Containers
            'vector', 'list', 'deque', 'forward_list',
            'set', 'map', 'multiset', 'multimap',
            'unordered_set', 'unordered_map', 'unordered_multiset', 'unordered_multimap',
            'stack', 'queue', 'priority_queue',
            # Smart pointers
            'shared_ptr', 'unique_ptr', 'weak_ptr',
            # Other types
            'array', 'tuple', 'pair', 'string', 'wstring',
            'optional', 'variant', 'any', 'function',
            # Iterators
            'iterator', 'const_iterator', 'reverse_iterator', 'const_reverse_iterator',
            # Algorithms and utilities
            'move', 'forward', 'ref', 'cref',
        ]
        
        for stl_type in stl_types:
            # Match ::type< or type< (not already std::type< or in a word)
            # Be careful not to match if it's part of another word
            pattern = rf'(?<!std::)(?<!::)(?<!\w)({re.escape(stl_type)})\s*<'
            type_str = re.sub(pattern, rf'std::\1<', type_str)
            # Also handle cases without < (like 'string' as a type)
            if stl_type in ['string', 'wstring', 'any']:
                pattern2 = rf'(?<!std::)(?<!::)(?<!\w)({re.escape(stl_type)})(?![<>\w])'
                type_str = re.sub(pattern2, rf'std::\1', type_str)
        
        # Simplify unsigned long long to uint64_t (optional, can be disabled)
        # type_str = type_str.replace('unsigned long long', 'uint64_t')
        # type_str = type_str.replace('unsigned long', 'uint32_t')
        
        # Simplify long long to int64_t (optional)
        # type_str = type_str.replace('long long', 'int64_t')
        
        return type_str


@dataclass
class FunctionInfo:
    """Complete function information"""
    name: str
    mangled_name: str
    address: int
    size: int
    function_type: FunctionType
    return_type: DataType
    parameters: List[Parameter]
    calling_convention: str
    is_exported: bool = False
    is_imported: bool = False
    calls: Set[str] = None  # Functions this function calls
    called_by: Set[str] = None  # Functions that call this function
    assembly_code: str = ""
    c_code: str = ""
    
    # Enhanced fields
    class_name: str = ""  
    namespace: str = ""   
    actual_name: str = "" 
    full_signature: str = "" 
    source_file: str = ""     
    line_number: int = 0
    platform: Platform = Platform.UNKNOWN  # Target platform
    
    def __post_init__(self):
        if self.calls is None:
            self.calls = set()
        if self.called_by is None:
            self.called_by = set()
        if not self.actual_name:
            self.actual_name = self.name



@dataclass
class MemberVariable:
    """Class member variable"""
    name: str
    data_type: DataType
    offset: int
    size: int
    is_static: bool = False
    is_const: bool = False
    access_level: str = "private"  # private, protected, public


@dataclass
class GlobalConstant:
    """Global constant or macro"""
    name: str
    mangled_name: str
    address: int
    size: int
    data_type: DataType = DataType.UNKNOWN
    namespace: str = ""
    is_const: bool = True
    is_macro: bool = False
    value: Optional[str] = None  # Optional value if known
    platform: Platform = Platform.UNKNOWN



@dataclass
class ClassInfo:
    """Complete class information"""
    name: str
    mangled_name: str
    size: int
    base_classes: List[str] = None
    member_variables: List[MemberVariable] = None
    methods: List[FunctionInfo] = None
    virtual_table_address: Optional[int] = None
    is_abstract: bool = False
    namespace: str = ""
    
    # Enhanced fields
    actual_name: str = ""     
    full_name: str = ""       
    access_level: str = "public"  
    is_template: bool = False    
    template_parameters: List[str] = None  
    derived_classes: List[str] = None      
    source_file: str = ""         
    line_number: int = 0          
    constructor_count: int = 0    
    destructor_count: int = 0     
    virtual_method_count: int = 0 
    platform: Platform = Platform.UNKNOWN  # Target platform
    
    def __post_init__(self):
        if self.base_classes is None:
            self.base_classes = []
        if self.member_variables is None:
            self.member_variables = []
        if self.methods is None:
            self.methods = []
        if self.template_parameters is None:
            self.template_parameters = []
        if self.derived_classes is None:
            self.derived_classes = []
        if not self.actual_name:
            self.actual_name = self.name
        if not self.full_name:
            self.full_name = f"{self.namespace}::{self.name}" if self.namespace else self.name
            
        self._update_statistics()
    
    def _update_statistics(self):
        """Update class statistics after adding methods"""
        # Reset counts
        self.constructor_count = 0
        self.destructor_count = 0
        self.virtual_method_count = 0
        
        # Recalculate from methods
        for method in self.methods:
            if method.function_type == FunctionType.CONSTRUCTOR:
                self.constructor_count += 1
            elif method.function_type == FunctionType.DESTRUCTOR:
                self.destructor_count += 1
            elif method.function_type == FunctionType.VIRTUAL:
                self.virtual_method_count += 1




