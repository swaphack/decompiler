#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Linux C++ Name Demangler
========================

GCC/Clang Itanium ABI name demangling for Linux ELF files.
Supports complex C++ features including templates, namespaces, and overloading.
"""

import logging
from typing import List, Tuple

from ..base_demangler import BaseDemangler, DemangledFunction


class GccDemangler(BaseDemangler):
    """GCC/Clang Itanium ABI name demangler for Linux"""
    
    def __init__(self):
        super().__init__()
        
        # Basic type mappings
        self.basic_types = {
            'v': 'void',
            'b': 'bool',
            'c': 'char',
            'a': 'signed char',
            'h': 'unsigned char',
            's': 'short',
            't': 'unsigned short',
            'i': 'int',
            'j': 'unsigned int',
            'l': 'long',
            'm': 'unsigned long',
            'x': 'long long',
            'y': 'unsigned long long',
            'f': 'float',
            'd': 'double',
            'e': 'long double',
            'w': 'wchar_t',
            'n': '__int128',
            'o': 'unsigned __int128',
        }
    
    def demangle(self, mangled_name: str) -> DemangledFunction:
        """Main demangling function for GCC/Clang Itanium ABI"""
        try:
            # Handle thunk functions first
            if mangled_name.startswith('_ZThn'):
                # Use parse_complex_mangled_name for thunk functions
                return self.parse_complex_mangled_name(mangled_name)
            elif mangled_name.startswith('_Z'):
                return self._demangle_gcc(mangled_name)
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
    
    def _demangle_gcc(self, mangled_name: str) -> DemangledFunction:
        """Demangle GCC/Clang mangled names"""
        result = DemangledFunction()
        
        # Remove the _Z prefix
        name = mangled_name[2:]
        index = 0
        
        try:
            if mangled_name.startswith('_ZN'):
                # Nested name (class::function)
                index = 1  # Skip 'N'
                parts, index = self._parse_nested_name(name, index)
                
                if len(parts) >= 2:
                    # Last part is function name, previous parts are namespace/class
                    result.function_name = parts[-1]
                    if len(parts) >= 2:
                        result.class_name = parts[-2]
                    if len(parts) >= 3:
                        result.namespace = '::'.join(parts[:-2])
                
                # Check for special constructors/destructors
                if result.function_name == result.class_name:
                    result.is_constructor = True
                elif result.function_name.startswith('~') or 'D' in result.function_name:
                    result.is_destructor = True
                    result.function_name = f"~{result.class_name}"
                
                # Parse function signature if present
                # Note: _parse_nested_name already skips 'E', so index points to parameters
                if index < len(name):
                    result.parameters = self._parse_parameters(name, index)
                
            elif mangled_name.startswith('_Z'):
                # Global function
                func_name, index = self._parse_identifier(name, 0)
                result.function_name = func_name
                
                # Parse parameters
                if index < len(name):
                    result.parameters = self._parse_parameters(name, index)
            
            # Build full name
            parts = []
            if result.namespace:
                parts.append(result.namespace)
            if result.class_name:
                parts.append(result.class_name)
            parts.append(result.function_name)
            
            result.full_name = '::'.join(parts)
            
        except Exception as e:
            self.logger.error(f"Error parsing GCC mangled name: {e}")
            result.function_name = mangled_name
            result.full_name = mangled_name
        
        return result
    
    def parse_complex_mangled_name(self, mangled_name: str) -> DemangledFunction:
        """Parse complex mangled names with full support for nested names and templates"""
        # Check cache first
        if mangled_name in self._demangle_cache:
            return self._demangle_cache[mangled_name]
        
        if not mangled_name.startswith('_Z'):
            result = self.demangle(mangled_name)
            # Cache the result
            self._demangle_cache[mangled_name] = result
            return result
        
        result = DemangledFunction()
        
        # Handle thunk functions (_ZThn...)
        if mangled_name.startswith('_ZThn'):
            # Thunk function - extract the actual function name after the offset
            # Format: _ZThn<offset>_<actual_mangled_name>
            name = mangled_name[5:]  # Remove '_ZThn'
            # Find the next underscore which separates offset from actual name
            underscore_pos = name.find('_')
            if underscore_pos > 0:
                # Skip offset and underscore
                actual_name = name[underscore_pos + 1:]
                # If actual_name starts with 'N' but not '_Z', add '_Z' prefix
                # (nested names in thunks may not have the _Z prefix)
                if actual_name.startswith('N') and not actual_name.startswith('_Z'):
                    actual_name = '_Z' + actual_name
                # Recursively parse the actual function/class name
                parsed = self.parse_complex_mangled_name(actual_name)
                # Mark as thunk-related
                parsed.is_virtual = True  # Thunks are usually for virtual functions
                return parsed
            else:
                # Fallback - might be a structure/class type
                # Check if it looks like a type name
                if name and name[0].isdigit():
                    # Try to parse as nested name
                    try:
                        component, _ = self._parse_identifier(name, 0)
                        if component:
                            result.function_name = ""  # No function, it's a type
                            result.class_name = component
                            result.full_name = component
                            return result
                    except Exception as parse_error:
                        self.logger.debug(f"Failed to parse thunk fallback: {parse_error}")
                        pass
                result.function_name = mangled_name
                result.full_name = mangled_name
                return result
        
        if mangled_name.startswith('_ZN'):
            # Nested name (namespace/class::function)
            # Handle const member functions: _ZNK...
            is_const = False
            if mangled_name.startswith('_ZNK'):
                is_const = True
                name = mangled_name[4:]  # Remove '_ZNK'
            else:
                name = mangled_name[3:]  # Remove '_ZN'
            index = 0
            
            try:
                # Parse all nested components until 'E' or constructor/destructor marker
                components = []
                max_iterations = 1000  # Prevent infinite loops
                iterations = 0
                is_constructor = False
                is_destructor = False
                constructor_type = None
                
                while index < len(name) and name[index] != 'E' and iterations < max_iterations:
                    if name[index].isdigit():
                        component, index = self._parse_identifier(name, index)
                        if component:
                            components.append(component)
                        else:
                            # Failed to parse identifier, skip
                            index += 1
                    elif name[index] == 'I':
                        # Template - handle specially
                        template_part, index = self._parse_template_instantiation(name, index)
                        if components and template_part:
                            # Add template to last component
                            components[-1] += template_part
                        elif not template_part:
                            # Failed to parse template, skip
                            index += 1
                    elif name[index] == 'C':
                        # Constructor marker: C1 (default), C2 (copy), C3 (move), etc.
                        is_constructor = True
                        if index + 1 < len(name) and name[index + 1].isdigit():
                            constructor_type = name[index + 1]
                            index += 2  # Skip 'C' and digit
                        else:
                            index += 1  # Skip 'C'
                        # Constructor name is the class name, stop parsing components
                        break
                    elif name[index] == 'D':
                        # Destructor marker: D0 (deleting), D1 (non-deleting), D2 (virtual), etc.
                        is_destructor = True
                        if index + 1 < len(name) and name[index + 1].isdigit():
                            index += 2  # Skip 'D' and digit
                        else:
                            index += 1  # Skip 'D'
                        # Destructor name is ~class_name, stop parsing components
                        # Note: After 'D', there should be 'E' to end nested name, then 'v' for void parameters
                        break
                    else:
                        # Skip unknown characters
                        index += 1
                    iterations += 1
                
                if iterations >= max_iterations:
                    self.logger.warning(f"Max iterations reached while parsing nested name: {mangled_name}")
                
                # Skip 'E' if present (ends nested name)
                if index < len(name) and name[index] == 'E':
                    index += 1
                
                # Assign components based on what we found
                if is_constructor or is_destructor:
                    # For constructors/destructors, the last component is the class name
                    if components:
                        result.class_name = components[-1]
                        if len(components) > 1:
                            result.namespace = '::'.join(components[:-1])
                        if is_constructor:
                            result.function_name = result.class_name
                            result.is_constructor = True
                        elif is_destructor:
                            result.function_name = f"~{result.class_name}"
                            result.is_destructor = True
                elif len(components) >= 2:
                    result.function_name = components[-1]
                    result.class_name = components[-2]
                    if len(components) > 2:
                        result.namespace = '::'.join(components[:-2])
                elif len(components) == 1:
                    result.function_name = components[0]
                
                # Mark as const if detected
                if is_const:
                    result.is_const = True
                
                # Parse parameters
                parameters = []
                # For destructors and constructors, parameters come after 'E'
                # Handle 'v' which means void (no parameters)
                if index < len(name) and name[index] == 'v':
                    # No parameters
                    index += 1
                elif index < len(name):
                    # Parse parameter list - but stop if we hit something that's not a parameter type
                    # (like 'D' for destructor, 'C' for constructor, or end of string)
                    while index < len(name):
                        # Check for special markers that indicate end of parameters
                        if name[index] in 'DC':
                            break
                        # Try to parse parameter type
                        param_type, new_index = self._parse_parameter_type(name, index)
                        if param_type and new_index > index:
                            parameters.append(param_type)
                            index = new_index
                        else:
                            # If we can't parse a parameter type, stop
                            break
                
                result.parameters = parameters
                
                # Parse return type (in Itanium ABI, return type comes AFTER parameters for member functions)
                if index < len(name):
                    # There's more data, try to parse as return type
                    return_type, new_index = self._parse_parameter_type(name, index)
                    if return_type:
                        result.return_type = return_type
                        index = new_index
                
                # Note: Constructor/destructor detection is already done above
                
                # Build full name
                parts = []
                if result.namespace:
                    parts.extend(result.namespace.split('::'))
                if result.class_name:
                    parts.append(result.class_name)
                parts.append(result.function_name)
                result.full_name = '::'.join(parts)
                
            except Exception as e:
                self.logger.error(f"Error parsing nested name: {e}")
                result.function_name = mangled_name
                result.full_name = mangled_name
        
        elif mangled_name.startswith('_Z'):
            # Global function - format: _Z<length><name><parameters>
            name = mangled_name[2:]
            index = 0
            
            # Parse function name
            if index < len(name) and name[index].isdigit():
                result.function_name, index = self._parse_identifier(name, index)
            else:
                # Single character function name or special case
                if index < len(name):
                    result.function_name = name[index]
                    index += 1
                else:
                    result.function_name = mangled_name
                    result.full_name = mangled_name
                    return result
            
            # Parse parameters
            parameters = []
            while index < len(name):
                param_type, index = self._parse_parameter_type(name, index)
                if param_type:
                    parameters.append(param_type)
                else:
                    break
            
            result.parameters = parameters
            result.full_name = result.function_name
        
        # Cache the result
        self._demangle_cache[mangled_name] = result
        return result
    
    def _parse_nested_name(self, name: str, start_index: int) -> Tuple[List[str], int]:
        """Parse nested name components"""
        parts = []
        index = start_index
        
        while index < len(name) and name[index] != 'E':
            if name[index].isdigit():
                # Length-prefixed identifier
                identifier, index = self._parse_identifier(name, index)
                parts.append(identifier)
            elif name[index] in 'CDM':
                # Constructor/Destructor/Member function markers
                index += 1
            else:
                index += 1
        
        if index < len(name) and name[index] == 'E':
            index += 1  # Skip 'E'
        
        return parts, index
    
    def _parse_identifier(self, name: str, start_index: int) -> Tuple[str, int]:
        """Parse a length-prefixed identifier"""
        index = start_index
        
        if index >= len(name):
            return "", index
        
        # Read the length
        length_str = ""
        while index < len(name) and name[index].isdigit():
            length_str += name[index]
            index += 1
        
        if not length_str:
            return "", index
        
        try:
            length = int(length_str)
        except ValueError:
            self.logger.warning(f"Invalid length in identifier: {length_str}")
            return "", index
        
        # Validate length to prevent excessive memory allocation
        if length < 0 or length > 10000:  # Reasonable upper limit
            self.logger.warning(f"Suspicious identifier length: {length}")
            return "", index
        
        # Read the identifier
        if index + length <= len(name):
            identifier = name[index:index + length]
            index += length
            return identifier, index
        else:
            # Length exceeds remaining string
            self.logger.warning(f"Identifier length {length} exceeds remaining string length")
            return "", index
    
    def _parse_parameters(self, name: str, start_index: int) -> List[str]:
        """Parse function parameters"""
        parameters = []
        index = start_index
        
        # Handle 'v' which means void (no parameters)
        if index < len(name) and name[index] == 'v':
            return parameters
        
        while index < len(name):
            param_type, new_index = self._parse_parameter_type(name, index)
            if param_type:
                parameters.append(param_type)
                index = new_index
            else:
                break
        
        return parameters
    
    def _parse_type(self, name: str, start_index: int) -> Tuple[str, int]:
        """Parse a single type"""
        index = start_index
        
        if index >= len(name):
            return "", index
        
        # Handle pointers and references
        modifiers = ""
        while index < len(name) and name[index] in 'PRK':
            if name[index] == 'P':
                modifiers += "*"
            elif name[index] == 'R':
                modifiers += "&"
            elif name[index] == 'K':
                modifiers = "const " + modifiers
            index += 1
        
        # Parse base type
        if index < len(name):
            char = name[index]
            
            # Basic types
            if char in self.basic_types:
                base_type = self.basic_types[char]
                index += 1
                return modifiers + base_type, index
            
            # Class types (length-prefixed)
            elif char.isdigit():
                class_name, index = self._parse_identifier(name, index)
                return modifiers + class_name, index
            
            # Template types
            elif char == 'I':
                # Template instantiation - simplified handling
                template_name = "template"
                index += 1
                # Skip template parameters for now
                depth = 1
                while index < len(name) and depth > 0:
                    if name[index] == 'I':
                        depth += 1
                    elif name[index] == 'E':
                        depth -= 1
                    index += 1
                return modifiers + template_name, index
        
        return "", index
    
    def _parse_template_instantiation(self, name: str, start_index: int) -> Tuple[str, int]:
        """Parse template instantiation like IiE"""
        if start_index >= len(name) or name[start_index] != 'I':
            return "", start_index
        
        index = start_index + 1  # Skip 'I'
        template_args = []
        max_depth = 100  # Prevent infinite loops
        depth = 0
        bracket_depth = 0  # Track nested brackets for complex types
        
        while index < len(name) and name[index] != 'E' and depth < max_depth:
            char = name[index]
            
            if char in self.basic_types:
                template_args.append(self.basic_types[char])
                index += 1
            elif char.isdigit():
                arg_type, index = self._parse_identifier(name, index)
                if arg_type:
                    template_args.append(arg_type)
                else:
                    index += 1
            elif char == 'I':
                # Nested template
                nested_template, index = self._parse_template_instantiation(name, index)
                if nested_template:
                    template_args.append(nested_template.strip('<>'))  # Remove outer brackets
                else:
                    index += 1
            elif char == 'Z':
                # Lambda expression - parse as lambda type
                lambda_type, index = self._parse_lambda_expression(name, index)
                if lambda_type:
                    template_args.append(lambda_type)
                else:
                    template_args.append("lambda")
                    index += 1
            elif char == 'U':
                # Lambda parameter list - skip it (already handled in lambda)
                # Format: Ul<types>E
                index += 1  # Skip 'U'
                if index < len(name) and name[index] == 'l':
                    index += 1  # Skip 'l'
                    # Parse parameter types until 'E'
                    while index < len(name) and name[index] != 'E':
                        param_type, index = self._parse_parameter_type(name, index)
                        if not param_type:
                            index += 1
                    if index < len(name) and name[index] == 'E':
                        index += 1
                else:
                    index += 1
            elif char == 'F':
                # Function type - Format: F<return_type><parameter_types>E
                func_type, index = self._parse_function_type(name, index)
                if func_type:
                    template_args.append(func_type)
                else:
                    index += 1
            elif char == 'S':
                # Substitution reference - Format: S<number>_ or S_
                if index + 1 < len(name):
                    if name[index + 1] == '_':
                        # S_ means first substitution
                        template_args.append("S0")
                        index += 2
                    elif name[index + 1].isdigit():
                        # S<digit> means substitution number
                        sub_num = ""
                        index += 1
                        while index < len(name) and name[index].isdigit():
                            sub_num += name[index]
                            index += 1
                        if index < len(name) and name[index] == '_':
                            index += 1
                        template_args.append(f"S{sub_num}")
                    else:
                        # Try to parse as nested name starting with S
                        index += 1
                else:
                    index += 1
            elif char == 'N':
                # Nested name in template argument
                nested_type, index = self._parse_nested_name_type(name, index)
                if nested_type:
                    template_args.append(nested_type)
                else:
                    index += 1
            elif char in 'PRKV':
                # Modifiers - should be handled by _parse_parameter_type
                # Skip and let parameter type parser handle it
                param_type, index = self._parse_parameter_type(name, index)
                if param_type:
                    template_args.append(param_type)
                else:
                    index += 1
            else:
                # Unknown template argument - try to parse as parameter type
                param_type, new_index = self._parse_parameter_type(name, index)
                if param_type and new_index > index:
                    template_args.append(param_type)
                    index = new_index
                else:
                    # Skip unknown character
                    index += 1
            depth += 1
        
        if index < len(name) and name[index] == 'E':
            index += 1  # Skip 'E'
        
        if template_args:
            return f"<{', '.join(template_args)}>", index
        else:
            return "<>", index
    
    def _parse_lambda_expression(self, name: str, start_index: int) -> Tuple[str, int]:
        """Parse lambda expression - Format: Z<capture><parameter_types>E"""
        if start_index >= len(name) or name[start_index] != 'Z':
            return "", start_index
        
        index = start_index + 1  # Skip 'Z'
        original_index = index
        
        # Lambda can have captures and parameters
        # Track depth to find matching 'E'
        depth = 0
        found_end = False
        
        while index < len(name):
            char = name[index]
            if char == 'E':
                if depth == 0:
                    index += 1
                    found_end = True
                    break
                else:
                    depth -= 1
            elif char in 'IN':
                depth += 1
            elif char == 'Z':
                # Nested lambda
                depth += 1
            index += 1
        
        if found_end:
            # Try to extract meaningful information from lambda
            # For now, return a simplified representation
            return "lambda", index
        else:
            # Didn't find end marker, return empty
            return "", original_index
    
    def _parse_function_type(self, name: str, start_index: int) -> Tuple[str, int]:
        """Parse function type - Format: F<return_type><parameter_types>E"""
        if start_index >= len(name) or name[start_index] != 'F':
            return "", start_index
        
        index = start_index + 1  # Skip 'F'
        
        # Parse return type
        return_type, index = self._parse_parameter_type(name, index)
        if not return_type:
            return_type = "void"
        
        # Parse parameter types
        params = []
        while index < len(name) and name[index] != 'E':
            param_type, new_index = self._parse_parameter_type(name, index)
            if param_type:
                params.append(param_type)
                index = new_index
            else:
                break
        
        if index < len(name) and name[index] == 'E':
            index += 1
        
        if params:
            return f"{return_type}({', '.join(params)})", index
        else:
            return f"{return_type}()", index
    
    def _parse_nested_name_type(self, name: str, start_index: int) -> Tuple[str, int]:
        """Parse nested name type in template argument"""
        if start_index >= len(name) or name[start_index] != 'N':
            return "", start_index
        
        index = start_index + 1  # Skip 'N'
        nested_parts = []
        
        while index < len(name) and name[index] != 'E':
            if name[index].isdigit():
                part, index = self._parse_identifier(name, index)
                if part:
                    nested_parts.append(part)
            elif name[index] == 'I':
                template_part, index = self._parse_template_instantiation(name, index)
                if nested_parts and template_part:
                    nested_parts[-1] += template_part
            else:
                index += 1
        
        if index < len(name) and name[index] == 'E':
            index += 1
        
        if nested_parts:
            return '::'.join(nested_parts), index
        return "", index
    
    def _parse_template_type(self, name: str, start_index: int) -> Tuple[str, int]:
        """Parse a template type like I...E"""
        if start_index >= len(name) or name[start_index] != 'I':
            return "", start_index
        
        index = start_index + 1  # Skip 'I'
        template_args = []
        max_depth = 100  # Prevent infinite loops
        depth = 0
        
        while index < len(name) and name[index] != 'E' and depth < max_depth:
            if name[index] in self.basic_types:
                template_args.append(self.basic_types[name[index]])
                index += 1
            elif name[index].isdigit():
                arg_type, index = self._parse_identifier(name, index)
                if arg_type:
                    template_args.append(arg_type)
                else:
                    # Failed to parse, skip this character
                    index += 1
            elif name[index] == 'I':
                # Nested template
                nested_template, index = self._parse_template_type(name, index)
                if nested_template:
                    template_args.append(nested_template)
                else:
                    index += 1
            else:
                # Unknown template argument - try to skip safely
                template_args.append(f"T{len(template_args)}")
                index += 1
            depth += 1
        
        if index < len(name) and name[index] == 'E':
            index += 1  # Skip 'E'
        
        if template_args:
            return f"template<{', '.join(template_args)}>", index
        else:
            return "template<>", index
    
    def _parse_parameter_type(self, name: str, start_index: int) -> Tuple[str, int]:
        """Parse a parameter type with proper handling of modifiers"""
        index = start_index
        
        if index >= len(name):
            return "", index
        
        # Handle modifiers (const, reference, pointer)
        modifiers = []
        while index < len(name) and name[index] in 'PRKV':
            if name[index] == 'P':
                modifiers.append('*')
            elif name[index] == 'R':
                modifiers.append('&')
            elif name[index] == 'K':
                modifiers.insert(0, 'const ')  # const goes before type
            elif name[index] == 'V':
                modifiers.insert(0, 'volatile ')
            index += 1
        
        # Parse base type
        base_type = ""
        if index < len(name):
            char = name[index]
            
            # Basic types
            if char in self.basic_types:
                base_type = self.basic_types[char]
                index += 1
            # Class/struct types (length-prefixed)
            elif char.isdigit():
                base_type, index = self._parse_identifier(name, index)
                # Try to parse nested names (namespace::class)
                if index < len(name) and name[index] == 'N':
                    # Nested name in type
                    nested_parts = []
                    index += 1  # Skip 'N'
                    while index < len(name) and name[index] != 'E':
                        if name[index].isdigit():
                            part, index = self._parse_identifier(name, index)
                            nested_parts.append(part)
                        elif name[index] == 'I':
                            # Template in nested name
                            template_part, index = self._parse_template_instantiation(name, index)
                            if nested_parts:
                                nested_parts[-1] += template_part
                        else:
                            index += 1
                    if index < len(name) and name[index] == 'E':
                        index += 1
                    if nested_parts:
                        base_type = '::'.join(nested_parts)
            # Template types
            elif char == 'I':
                base_type, index = self._parse_template_type(name, index)
            # Nested name type (starts with N)
            elif char == 'N':
                nested_parts = []
                index += 1  # Skip 'N'
                while index < len(name) and name[index] != 'E':
                    if name[index].isdigit():
                        part, index = self._parse_identifier(name, index)
                        nested_parts.append(part)
                    elif name[index] == 'I':
                        template_part, index = self._parse_template_instantiation(name, index)
                        if nested_parts:
                            nested_parts[-1] += template_part
                    elif name[index] == 'S':
                        # Substitution reference in nested name
                        # For now, just skip it (should be resolved from substitution table)
                        if index + 1 < len(name) and name[index + 1] == '_':
                            index += 2
                        elif index + 1 < len(name) and name[index + 1].isdigit():
                            index += 1
                            while index < len(name) and name[index].isdigit():
                                index += 1
                            if index < len(name) and name[index] == '_':
                                index += 1
                        else:
                            index += 1
                    else:
                        index += 1
                if index < len(name) and name[index] == 'E':
                    index += 1
                if nested_parts:
                    base_type = '::'.join(nested_parts)
            elif char == 'S':
                # Substitution reference - Format: S_ or S<number>_
                # For now, return a placeholder (should be resolved from substitution table)
                if index + 1 < len(name):
                    if name[index + 1] == '_':
                        base_type = "S0"  # First substitution
                        index += 2
                    elif name[index + 1].isdigit():
                        sub_num = ""
                        index += 1
                        while index < len(name) and name[index].isdigit():
                            sub_num += name[index]
                            index += 1
                        if index < len(name) and name[index] == '_':
                            index += 1
                        base_type = f"S{sub_num}"
                    else:
                        # Try to parse as nested name starting with S
                        index += 1
                else:
                    index += 1
            else:
                # Unknown type
                base_type = f"unknown_{char}"
                index += 1
        
        # Combine modifiers and base type
        if base_type:
            # Build the full type string
            type_parts = []
            
            # Add const/volatile first
            const_volatile = ''.join([m for m in modifiers if m in ['const ', 'volatile ']])
            if const_volatile:
                type_parts.append(const_volatile.strip())
            
            # Add base type
            type_parts.append(base_type)
            
            # Add pointer/reference suffix
            ptr_ref = ''.join([m for m in modifiers if m in ['*', '&']])
            
            result = ' '.join(type_parts) + ptr_ref
            return result, index
        
        return "", index


# Alias for backward compatibility
CppDemangler = GccDemangler
