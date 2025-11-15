#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Windows C++ Name Demangler
==========================

MSVC name demangling for Windows PE files.
Supports Microsoft Visual C++ name mangling conventions.
"""

import logging
from typing import List

from ..base_demangler import BaseDemangler, DemangledFunction
from core.types import DataType

class MsvcDemangler(BaseDemangler):
    """MSVC name demangler for Windows"""
    
    def __init__(self):
        super().__init__()
    
    def demangle(self, mangled_name: str) -> DemangledFunction:
        """Main demangling function for MSVC mangled names"""
        try:
            if mangled_name.startswith('?'):
                return self._demangle_msvc(mangled_name)
            else:
                # Not a mangled name
                result = DemangledFunction()
                result.function_name = mangled_name
                result.full_name = mangled_name
                return result
        except Exception as e:
            self.logger.error(f"Demangling failed for {mangled_name}: {e}")
            result = DemangledFunction()
            result.function_name = mangled_name
            result.full_name = mangled_name
            return result
    
    def _demangle_msvc(self, mangled_name: str) -> DemangledFunction:
        """Demangle MSVC mangled names"""
        result = DemangledFunction()
        
        # Basic MSVC demangling
        if mangled_name.startswith('??'):
            # Handle special operators: ??0 (constructor), ??1 (destructor), ??2 (new), ??3 (delete), etc.
            # Format: ??<operator_code><function_name>@<class_name>@@<calling_convention>@<parameters>@Z
            # Example: ??0Value@Json@@QAE@W4ValueType@1@@Z
            
            if len(mangled_name) < 3:
                result.function_name = mangled_name
                result.full_name = mangled_name
                return result
            
            # Get operator code (0, 1, 2, 3, etc.)
            operator_code = mangled_name[2]
            if operator_code == '0':
                result.is_constructor = True
            elif operator_code == '1':
                result.is_destructor = True
            
            # Remove ??<operator_code> prefix
            name = mangled_name[3:]
            
            # Find the function name part (up to @@)
            end_marker = name.find('@@')
            if end_marker != -1:
                func_part = name[:end_marker]
                
                # Format: function@class or function@namespace@class
                # Split by @ to get all parts
                parts = func_part.split('@')
                if len(parts) >= 2:
                    # First part is function name
                    result.function_name = parts[0]
                    # Remaining parts are class/namespace
                    if len(parts) >= 3:
                        # Has namespace: function@namespace@class
                        result.namespace = parts[2]
                        result.class_name = parts[1]
                    elif len(parts) >= 2:
                        # Just class: function@class
                        result.class_name = parts[1]
                else:
                    result.function_name = func_part
            else:
                # No @@ found, treat entire remaining part as function name
                result.function_name = name
            
        elif mangled_name.startswith('?'):
            # Regular function format: ?function@class@@... or ?function@namespace@class@@...
            # Remove the ? prefix
            name = mangled_name[1:]
            
            # Find the function name part (up to @@)
            end_marker = name.find('@@')
            if end_marker != -1:
                func_part = name[:end_marker]
                
                # MSVC format: ?function@class@@... or ?function@namespace@class@@...
                # Format: ?function@class@@ or ?function@namespace@class@@
                # Split by @ to get all parts
                parts = func_part.split('@')
                if len(parts) >= 2:
                    # First part is function name
                    result.function_name = parts[0]
                    # Remaining parts are class/namespace
                    if len(parts) >= 3:
                        # Has namespace: ?function@namespace@class@@
                        result.namespace = parts[2]
                        result.class_name = parts[1]
                    elif len(parts) >= 2:
                        # Just class: ?function@class@@
                        result.class_name = parts[1]
                else:
                    result.function_name = func_part
            else:
                result.function_name = name
                # No @@ found, can't parse further
                result.full_name = result.function_name
                return result
        else:
            # Not a mangled name
            result.function_name = mangled_name
            result.full_name = mangled_name
            return result
        
        # Build full name (for both ?? and ? cases)
        name_parts = []
        if result.namespace:
            name_parts.append(result.namespace)
        if result.class_name:
            name_parts.append(result.class_name)
        if result.function_name:
            name_parts.append(result.function_name)
        
        if name_parts:
            result.full_name = "::".join(name_parts)
        else:
            result.full_name = result.function_name
        
        # Parse the rest: calling convention, return type, parameters
        # Find the @@ marker again to get param_part
        if mangled_name.startswith('??'):
            # For ?? format, skip ??<operator_code> and find @@
            name = mangled_name[3:]
        else:
            # For ? format, skip ? and find @@
            name = mangled_name[1:]
        
        end_marker = name.find('@@')
        if end_marker != -1:
            param_part = name[end_marker + 2:]
            if param_part:
                # Parse calling convention and attributes
                # Format: QAE?AV...HH@Z or SAPAV...PBD_N@Z
                # Q = public, A = __cdecl, E = member function
                # S = static, A = __cdecl
                # ?A = return type start, V = void/class
                # P = pointer (can be in calling convention or return type)
                # HH = parameters (H = int)
                # @Z = end
                
                # Parse calling convention and attributes
                # Common codes: Q (public), S (static), A (__cdecl), E (member function), etc.
                # Format examples:
                # - QAE = public __cdecl member function
                # - SAP = static __cdecl pointer return type
                # - QBE = public __cdecl const member function
                index = 0
                is_static = False
                
                # Parse access specifier and calling convention
                is_const_member = False
                while index < len(param_part):
                    char = param_part[index]
                    if char == 'S':
                        is_static = True
                        index += 1
                    elif char == 'Q':
                        # Public access
                        index += 1
                    elif char == 'A':
                        # __cdecl calling convention
                        index += 1
                        # After A, we might have return type (P, ?A, V, etc.)
                        break
                    elif char == 'B':
                        # Const member function (B followed by E) or const modifier
                        if index + 1 < len(param_part) and param_part[index + 1] == 'E':
                            # Const member function: BE
                            is_const_member = True
                            index += 2  # Skip both B and E
                            break
                        else:
                            # It's a const modifier for return type
                            break
                    elif char == 'E':
                        # Member function
                        index += 1
                        break
                    elif char in 'CDEFGHIJKLMNOPRSTUVWXYZ?':
                        # Type code, not calling convention
                        break
                    else:
                        break
                
                result.is_static = is_static
                result.is_const = is_const_member
                
                # Parse return type
                # Can start with P (pointer), ?A (qualified type), V (void), or other type codes
                if index < len(param_part):
                    if param_part[index:index+2] == '?A':
                        # ?A means return type, next char is qualifier (V=void/class)
                        index += 2
                        if index < len(param_part):
                            if param_part[index] == 'V':
                                # V means void or class type
                                index += 1
                                return_type, return_data_type, new_index = self._parse_msvc_type(param_part, index)
                                if return_data_type:
                                    result.return_type = return_data_type
                                index = new_index
                            else:
                                # Other qualifier, try to parse type
                                return_type, return_data_type, new_index = self._parse_msvc_type(param_part, index)
                                if return_data_type:
                                    result.return_type = return_data_type
                                index = new_index
                    elif param_part[index] == 'P':
                        # Pointer return type (e.g., PAVTiXmlDocument@@)
                        return_type, return_data_type, new_index = self._parse_msvc_type(param_part, index)
                        if return_data_type:
                            result.return_type = return_data_type
                        index = new_index
                    elif param_part[index] == 'V':
                        # V means void return type
                        result.return_type = DataType.VOID
                        index += 1
                    else:
                        # Try to parse as type
                        return_type, return_data_type, new_index = self._parse_msvc_type(param_part, index)
                        if return_data_type:
                            result.return_type = return_data_type
                            index = new_index
                
                # Parse parameters
                parameters = []
                while index < len(param_part) and param_part[index] != '@':
                    param_type, param_data_type, new_index = self._parse_msvc_type(param_part, index)
                    if param_type:
                        parameters.append(param_type)
                        index = new_index
                    else:
                        # Unknown parameter type code
                        break
                
                result.parameters = parameters
        
        return result
    
    def _parse_msvc_parameters(self, param_str: str) -> List[str]:
        """Parse MSVC parameter encoding"""
        # MSVC parameter encoding is complex and version-dependent
        # This is a simplified implementation
        parameters = []
        index = 0
        
        while index < len(param_str) and param_str[index] != '@':
            param_type, param_data_type, new_index = self._parse_msvc_type(param_str, index)
            if param_data_type:
                parameters.append(param_data_type)
                index = new_index
            else:
                break
        
        return parameters
    
    def _parse_msvc_type(self, name: str, start_index: int) -> tuple:
        """Parse MSVC type encoding
        Returns: (type_string, data_type, new_index)
        - type_string: Full type string (e.g., "const ChatHistory&", "int")
        - data_type: DataType enum value
        - new_index: New index after parsing
        """
                
        if start_index >= len(name):
            return "", DataType.UNKNOWN, start_index
        
        index = start_index
        char = name[index]
        
        # Handle special types starting with _
        if char == '_' and index + 1 < len(name):
            next_char = name[index + 1]
            if next_char == 'N':
                return "bool", DataType.INT, index + 2
            elif next_char == 'K':
                return "unsigned long long", DataType.LONG, index + 2
            elif next_char == 'J':
                return "long long", DataType.LONG, index + 2
        
        # Handle pointer/reference modifiers first (P, Q, A)
        # P = pointer, Q = const pointer, A = reference
        is_pointer = False
        is_const_pointer = False
        is_reference = False
        
        if char == 'P':
            is_pointer = True
            index += 1
        elif char == 'Q':
            is_const_pointer = True
            index += 1
        elif char == 'A':
            is_reference = True
            index += 1
        
        if index >= len(name):
            return "", DataType.UNKNOWN, start_index
        
        # Now check for const modifier (B) - can appear after pointer/reference
        is_const = False
        if name[index] == 'B':
            is_const = True
            index += 1
            if index >= len(name):
                return "", DataType.UNKNOWN, start_index
        char = name[index]
        
        # MSVC type codes mapping to DataType
        type_map = {
            'X': ('void', DataType.VOID),
            'C': ('signed char', DataType.CHAR),
            'D': ('char', DataType.CHAR),
            'E': ('unsigned char', DataType.CHAR),
            'F': ('short', DataType.INT),
            'G': ('unsigned short', DataType.INT),
            'H': ('int', DataType.INT),
            'I': ('unsigned int', DataType.INT),
            'J': ('long', DataType.LONG),
            'K': ('unsigned long', DataType.LONG),
            'M': ('float', DataType.FLOAT),
            'N': ('double', DataType.DOUBLE),
            'O': ('long double', DataType.DOUBLE),
            'P': ('pointer', DataType.POINTER),  # Will be followed by type
            'Q': ('const pointer', DataType.POINTER),
            'A': ('reference', DataType.REFERENCE),  # Will be followed by type
            'V': ('void', DataType.VOID),
        }
        
        # Check for template type (?$)
        if index < len(name) - 1 and name[index:index+2] == '?$':
            # Template type
            index += 2
            template_name, index = self._parse_msvc_template(name, index)
            if template_name:
                const_prefix = "const " if is_const else ""
                type_str = f"{const_prefix}{template_name}"
                # Determine DataType for template (usually CLASS or STRUCT)
                data_type = DataType.CLASS if 'struct' not in template_name.lower() else DataType.STRUCT
                if is_pointer or is_const_pointer:
                    data_type = DataType.POINTER
                elif is_reference:
                    data_type = DataType.REFERENCE
                return type_str, data_type, index
            return "", DataType.UNKNOWN, start_index
        
        # Check for enum type (W)
        if char == 'W':
            # W = enum, followed by size (4, 8) and name
            # Format: W4EnumName@1 (4 = 4 bytes, @1 = substitution reference)
            index += 1
            if index < len(name) and name[index].isdigit():
                # Skip size digit (4, 8, etc.)
                index += 1
            # Parse enum name
            enum_name, index = self._parse_msvc_qualified_name(name, index)
            if enum_name:
                const_prefix = "const " if is_const else ""
                type_str = f"{const_prefix}{enum_name}"
                data_type = DataType.INT  # Enums are typically int-based
                if is_pointer or is_const_pointer:
                    data_type = DataType.POINTER
                elif is_reference:
                    data_type = DataType.REFERENCE
                return type_str, data_type, index
            return "", DataType.UNKNOWN, start_index
        
        # Check for struct/union type (U)
        if char == 'U':
            # U = struct/union, followed by name
            index += 1
            struct_name, index = self._parse_msvc_qualified_name(name, index)
            if struct_name:
                const_prefix = "const " if is_const else ""
                type_str = f"{const_prefix}{struct_name}"
                data_type = DataType.STRUCT
                if is_pointer or is_const_pointer:
                    data_type = DataType.POINTER
                elif is_reference:
                    data_type = DataType.REFERENCE
                return type_str, data_type, index
            return "", DataType.UNKNOWN, start_index
        
        # Check for qualified name (?)
        if char == '?':
            index += 1
            if index < len(name) and name[index] == 'A':
                # Return type marker, skip
                index += 1
            # Parse qualified name
            qualified_name, index = self._parse_msvc_qualified_name(name, index)
            if qualified_name:
                const_prefix = "const " if is_const else ""
                type_str = f"{const_prefix}{qualified_name}"
                # Determine if it's a class or struct based on name
                data_type = DataType.CLASS
                if 'struct' in qualified_name.lower():
                    data_type = DataType.STRUCT
                if is_pointer or is_const_pointer:
                    data_type = DataType.POINTER
                elif is_reference:
                    data_type = DataType.REFERENCE
                return type_str, data_type, index
            return "", DataType.UNKNOWN, start_index
        
        # Basic type
        if char in type_map:
            base_type_str, base_data_type = type_map[char]
            index += 1
            
            # Build the type string
            const_prefix = "const " if is_const else ""
            
            if is_pointer or is_const_pointer:
                # Pointer type: P<type> or Q<type> or PB<type>
                pointed_type, pointed_data_type, new_index = self._parse_msvc_type(name, index)
                if pointed_type:
                    return f"{const_prefix}{pointed_type}*", DataType.POINTER, new_index
                return f"{const_prefix}void*", DataType.POINTER, index
            elif is_reference:
                # Reference type: A<type> or AB<type>
                ref_type, ref_data_type, new_index = self._parse_msvc_type(name, index)
                if ref_type:
                    return f"{const_prefix}{ref_type}&", DataType.REFERENCE, new_index
                return f"{const_prefix}void&", DataType.REFERENCE, index
            else:
                # Regular type
                return f"{const_prefix}{base_type_str}", base_data_type, index
        
        # Unknown type code
        return "", DataType.UNKNOWN, index
    
    def _parse_msvc_template(self, name: str, start_index: int) -> tuple:
        """Parse MSVC template type like ?$basic_string@..."""
        index = start_index
        
        # Skip ?$ prefix
        if index < len(name) - 1 and name[index:index+2] == '?$':
            index += 2
        
        # Parse template name (length-prefixed)
        template_name = ""
        if index < len(name) and name[index].isdigit():
            # Length-prefixed name
            length_str = ""
            while index < len(name) and name[index].isdigit():
                length_str += name[index]
                index += 1
            if length_str:
                length = int(length_str)
                if index + length <= len(name):
                    template_name = name[index:index + length]
                    index += length
        else:
            # Parse until @ or special character
            while index < len(name) and name[index] not in '@?$':
                template_name += name[index]
                index += 1
        
        # Parse template arguments (separated by @)
        template_args = []
        while index < len(name):
            if name[index] == '@':
                # Check if it's the end marker (@@ or @Z)
                if index + 1 < len(name):
                    if name[index + 1] == '@' or name[index + 1] == 'Z':
                        # End of template arguments
                        if name[index + 1] == '@':
                            index += 2
                        else:
                            index += 1
                        break
                # Single @ - argument separator
                index += 1
                if index >= len(name):
                    break
            elif name[index] == '?':
                # Special marker, might be nested template or substitution
                if index + 1 < len(name) and name[index + 1] == '$':
                    # Nested template
                    arg_type, index = self._parse_msvc_template(name, index)
                    if arg_type:
                        template_args.append(arg_type)
                else:
                    # Qualified name or other
                    arg_type, arg_data_type, index = self._parse_msvc_type(name, index)
                    if arg_type:
                        template_args.append(arg_type)
                    else:
                        index += 1
            else:
                # Regular type argument
                arg_type, arg_data_type, new_index = self._parse_msvc_type(name, index)
                if arg_type and new_index > index:
                    template_args.append(arg_type)
                    index = new_index
                else:
                    # Try to parse as basic type code
                    if name[index] in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
                        type_code = name[index]
                        if type_code == 'D':
                            template_args.append('char')
                        elif type_code == 'H':
                            template_args.append('int')
                        index += 1
                    else:
                        break
        
        if template_args:
            return f"{template_name}<{', '.join(template_args)}>", index
        return template_name, index
    
    def _parse_msvc_qualified_name(self, name: str, start_index: int) -> tuple:
        """Parse MSVC qualified name like ?AV?$basic_string@..."""
        index = start_index
        
        # Skip type qualifiers (A=array, V=void/class, etc.)
        # V is already skipped in the caller, but handle it here too
        if index < len(name) and name[index] in 'AV':
            index += 1
        
        # Check for template (?$)
        if index < len(name) - 1 and name[index:index+2] == '?$':
            return self._parse_msvc_template(name, index)
        
        # Check for namespace/class name (length-prefixed)
        parts = []
        while index < len(name):
            if name[index] == '@':
                # Check if it's a substitution reference (@1, @2, etc.) or end marker
                if index + 1 < len(name):
                    if name[index + 1].isdigit():
                        # Substitution reference: @1, @2, etc.
                        # This refers to a previously defined type
                        # For now, we'll skip it and return what we have
                        # TODO: Implement proper substitution table
                        index += 1
                        while index < len(name) and name[index].isdigit():
                            index += 1
                        # Return what we have so far, substitution will be resolved later
                        break
                    elif name[index + 1] == '@':
                        # End marker @@
                        index += 2
                        break
                    else:
                        # Single @ separator, continue
                        index += 1
                else:
                    index += 1
                    break
            elif name[index] == '?':
                # Nested qualified name or template
                if index + 1 < len(name) and name[index + 1] == '$':
                    # Template
                    template_type, index = self._parse_msvc_template(name, index)
                    if template_type:
                        parts.append(template_type)
                else:
                    # Nested qualified name
                    nested_type, index = self._parse_msvc_qualified_name(name, index + 1)
                    if nested_type:
                        parts.append(nested_type)
                    else:
                        index += 1
            elif name[index].isdigit():
                # Length-prefixed identifier
                length_str = ""
                while index < len(name) and name[index].isdigit():
                    length_str += name[index]
                    index += 1
                if length_str:
                    length = int(length_str)
                    if index + length <= len(name):
                        parts.append(name[index:index + length])
                        index += length
                    else:
                        break
            else:
                # Single character or parse until @ or ?
                part = ""
                while index < len(name) and name[index] not in '@?':
                    part += name[index]
                    index += 1
                if part:
                    parts.append(part)
        
        if parts:
            return '::'.join(parts), index
        return "", index
    
    def parse_complex_mangled_name(self, mangled_name: str) -> DemangledFunction:
        """Parse complex MSVC mangled names"""
        # Check cache first
        if mangled_name in self._demangle_cache:
            return self._demangle_cache[mangled_name]
        
        result = self._demangle_msvc(mangled_name)
        
        # Cache the result
        self._demangle_cache[mangled_name] = result
        
        return result


# Alias for backward compatibility
CppDemangler = MsvcDemangler

