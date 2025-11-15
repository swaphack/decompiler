#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Function Details Dialog
======================

Enhanced dialog for displaying detailed function information including C/C++ code generation.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext

# Import the new assembly parser
try:
    # Try new location first
    from platforms.assembly_parser_factory import create_assembly_parser
    from platforms.base_assembly_parser import BaseAssemblyParser as AssemblyParser
except ImportError:
    # Fallback if import fails
    AssemblyParser = None
    create_assembly_parser = None


class FunctionDetailsDialog:
    """Enhanced function details dialog with C/C++ code generation"""
    
    def __init__(self, parent, func, details, decompiler):
        self.parent = parent
        self.func = func
        self.details = details
        self.decompiler = decompiler
        self.popup = None
        
        # Initialize assembly parser
        self.assembly_parser = None
        if create_assembly_parser:
            try:
                self.assembly_parser = create_assembly_parser()
            except Exception:
                self.assembly_parser = None
    
    def show(self):
        """Show the function details dialog"""
        self.popup = tk.Toplevel(self.parent)
        self.popup.title(f"Function Details: {self.func.actual_name}")
        self.popup.geometry("1200x800")
        self.popup.minsize(800, 600)
        
        # Create notebook for different sections
        notebook = ttk.Notebook(self.popup)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Basic info tab
        self._create_basic_info_tab(notebook)
        
        # Assembly Code tab
        self._create_assembly_tab(notebook)
        
        # C/C++ Code tab (main feature)
        self._create_cpp_tab(notebook)
        
        # Call Graph tab
        self._create_call_graph_tab(notebook)
    
    def _create_basic_info_tab(self, notebook):
        """Create the basic information tab"""
        basic_frame = ttk.Frame(notebook)
        notebook.add(basic_frame, text="Basic Info")
        
        basic_text = scrolledtext.ScrolledText(basic_frame, wrap=tk.WORD, font=("Consolas", 10))
        basic_text.pack(fill=tk.BOTH, expand=True)
        
        basic_info = f"""Function Details
================

Name: {self.func.name}
Actual Name: {self.func.actual_name}
Mangled Name: {self.func.mangled_name}
Full Signature: {self.func.full_signature}

Location:
  Address: 0x{self.func.address:x} ({self.func.address})
  Size: {self.func.size} bytes
  Class: {self.func.class_name or 'None'}
  Namespace: {self.func.namespace or 'Global'}

Properties:
  Type: {self.func.function_type.value}
  Return Type: {self.func.return_type.value}
  Calling Convention: {self.func.calling_convention}
  Exported: {self.func.is_exported}
  Imported: {self.func.is_imported}

Parameters ({len(self.func.parameters)}):
"""
        
        for i, param in enumerate(self.func.parameters):
            # Use full type string if available, otherwise construct from data_type
            param_type = param.data_type_string()
            default = f" = {param.default_value}" if param.default_value else ""
            basic_info += f"  {i+1}. {param_type} {param.name}{default}\n"
        
        basic_text.insert(1.0, basic_info)
        basic_text.config(state=tk.DISABLED)
    
    def _create_assembly_tab(self, notebook):
        """Create the assembly code tab"""
        assembly_frame = ttk.Frame(notebook)
        notebook.add(assembly_frame, text="Assembly Code")
        
        assembly_text = scrolledtext.ScrolledText(assembly_frame, wrap=tk.NONE, font=("Consolas", 9))
        assembly_text.pack(fill=tk.BOTH, expand=True)
        
        # Get assembly code for this function
        assembly_code = self._get_function_assembly()
        assembly_text.insert(1.0, assembly_code)
        assembly_text.config(state=tk.DISABLED)
    
    def _create_cpp_tab(self, notebook):
        """Create the C/C++ code tab"""
        cpp_frame = ttk.Frame(notebook)
        notebook.add(cpp_frame, text="C/C++ Code")
        
        cpp_text = scrolledtext.ScrolledText(cpp_frame, wrap=tk.NONE, font=("Consolas", 10))
        cpp_text.pack(fill=tk.BOTH, expand=True)
        
        # Generate/get C++ code for this function
        cpp_code = self._generate_function_cpp_code()
        cpp_text.insert(1.0, cpp_code)
        cpp_text.config(state=tk.DISABLED)
    
    def _create_call_graph_tab(self, notebook):
        """Create the call graph tab"""
        calls_frame = ttk.Frame(notebook)
        notebook.add(calls_frame, text="Call Graph")
        
        calls_text = scrolledtext.ScrolledText(calls_frame, wrap=tk.WORD, font=("Consolas", 10))
        calls_text.pack(fill=tk.BOTH, expand=True)
        
        call_info = f"""Call Graph for {self.func.actual_name}
{'='*50}

Functions called by this function ({len(self.func.calls)}):
"""
        for call in sorted(self.func.calls):
            call_info += f"  -> {call}\n"
        
        call_info += f"\nFunctions that call this function ({len(self.func.called_by)}):\n"
        for caller in sorted(self.func.called_by):
            call_info += f"  <- {caller}\n"
        
        calls_text.insert(1.0, call_info)
        calls_text.config(state=tk.DISABLED)
    
    def _get_function_assembly(self):
        """Get assembly code for a specific function"""
        try:
            if not hasattr(self.decompiler, 'current_file') or not self.decompiler.current_file:
                return "No file loaded"
            
            # Try to disassemble the function at its specific address
            if self.func.address and self.func.size:
                # Extract code section for this function
                code_sections = self.decompiler.extract_code_sections(self.decompiler.current_file)
                
                # Find the section containing this function
                for code, base_addr in code_sections:
                    if base_addr <= self.func.address < base_addr + len(code):
                        # Calculate offset within the section
                        offset = self.func.address - base_addr
                        if offset + self.func.size <= len(code):
                            func_code = code[offset:offset + self.func.size]
                            
                            # Get file architecture
                            file_info = self.decompiler.analyze_file(self.decompiler.current_file)
                            from core.decompiler import Architecture
                            arch = Architecture(file_info['architecture'])
                            
                            # Disassemble function code
                            if self.decompiler.disassembler:
                                instructions = self.decompiler.disassembler.disassemble(func_code, arch, self.func.address)
                                
                                assembly_output = []
                                assembly_output.append(f"; Function: {self.func.actual_name}")
                                assembly_output.append(f"; Address: 0x{self.func.address:x}")
                                assembly_output.append(f"; Size: {self.func.size} bytes")
                                assembly_output.append("")
                                
                                for insn in instructions:
                                    line = f"{insn['address']}:\t{insn['bytes']} {insn['mnemonic']}\t{insn['operands']}"
                                    assembly_output.append(line)
                                
                                return "\n".join(assembly_output)
            
            return f"Assembly code not available for {self.func.actual_name}\n\nReasons:\n- Function address/size not known\n- Code section not found\n- Disassembler not available"
        
        except Exception as e:
            return f"Error getting assembly code: {e}"
    
    def _generate_function_cpp_code(self):
        """Generate C++ code representation for a function"""
        try:
            cpp_lines = []
            
            # Add header comment
            cpp_lines.append("/*")
            cpp_lines.append(f" * Function: {self.func.actual_name}")
            cpp_lines.append(f" * Address: 0x{self.func.address:x}")
            cpp_lines.append(f" * Size: {self.func.size} bytes")
            cpp_lines.append(f" * Type: {self.func.function_type.value}")
            cpp_lines.append(" */")
            cpp_lines.append("")
            
            # Generate function signature
            signature_parts = []
            
            # Add access modifiers for class methods
            if self.func.class_name:
                if self.func.function_type.value == 'constructor':
                    signature_parts.append("public:")  # Assume public constructor
                elif self.func.function_type.value == 'destructor':
                    signature_parts.append("public:")
                elif self.func.function_type.value == 'virtual':
                    signature_parts.append("virtual")
            
            # Return type
            return_type = self.func.return_type.value if self.func.return_type.value != 'unknown' else 'void'
            
            # Function name - use full signature if available, otherwise construct
            if self.func.full_signature and '::' in self.func.full_signature:
                # Extract function name from full signature
                function_name = self.func.full_signature.split('::')[-1]
                # Remove template parameters if present
                if '<' in function_name:
                    function_name = function_name.split('<')[0]
            else:
                function_name = self.func.actual_name
            
            # Parameters - use type_string if available
            params = []
            for i, param in enumerate(self.func.parameters):
                # Use full type string if available, otherwise construct from data_type
                param_type = param.data_type_string()                
                param_name = param.name if param.name else f"param{i+1}"
                param_str = f"{param_type} {param_name}"
                
                if param.default_value:
                    param_str += f" = {param.default_value}"
                
                params.append(param_str)
            
            param_str = ", ".join(params) if params else "void"
            
            # Build function declaration
            if self.func.class_name:
                # Class method - use ClassName::functionName format
                if self.func.function_type.value == 'constructor':
                    signature = f"{self.func.class_name}::{function_name}({param_str})"
                elif self.func.function_type.value == 'destructor':
                    signature = f"{self.func.class_name}::~{function_name}({param_str})"
                else:
                    virtual_prefix = "virtual " if self.func.function_type.value == 'virtual' else ""
                    signature = f"{virtual_prefix}{return_type} {self.func.class_name}::{function_name}({param_str})"
            else:
                # Global function
                signature = f"{return_type} {function_name}({param_str})"
            
            cpp_lines.append(signature)
            cpp_lines.append("{")
            
            # Try to generate function body from assembly using advanced parser
            assembly_code = self._get_function_assembly()
            if "Error" not in assembly_code and "not available" not in assembly_code:
                if self.assembly_parser:
                    # Use advanced assembly parser
                    cpp_lines.append("    // Generated using advanced assembly analysis")
                    cpp_lines.append("")
                    
                    body = self._convert_assembly_to_cpp_advanced(assembly_code)
                    cpp_lines.extend([f"    {line}" for line in body])
                else:
                    # Fallback to basic heuristic method
                    cpp_lines.append("    // Generated from basic assembly analysis")
                    cpp_lines.append("")
                    
                    body = self._convert_assembly_to_cpp_heuristic(assembly_code)
                    cpp_lines.extend([f"    {line}" for line in body])
            else:
                # Generate template body
                cpp_lines.append("    // Function body reconstruction not available")
                cpp_lines.append("    // This would require more advanced static analysis")
                cpp_lines.append("")
                
                if self.func.return_type.value != 'void' and self.func.return_type.value != 'unknown':
                    if self.func.return_type.value in ['int', 'long']:
                        cpp_lines.append("    return 0;")
                    elif self.func.return_type.value in ['float', 'double']:
                        cpp_lines.append("    return 0.0;")
                    elif self.func.return_type.value == 'char':
                        cpp_lines.append("    return '\\0';")
                    else:
                        cpp_lines.append(f"    // return {self.func.return_type.value}();")
            
            cpp_lines.append("}")
            cpp_lines.append("")
            
            # Add call information
            if self.func.calls:
                cpp_lines.append("/* Functions called by this function:")
                for call in sorted(self.func.calls):
                    cpp_lines.append(f" * - {call}")
                cpp_lines.append(" */")
            
            return "\n".join(cpp_lines)
        
        except Exception as e:
            return f"Error generating C++ code: {e}"
    
    def _convert_assembly_to_cpp_advanced(self, assembly_code):
        """Convert assembly code to C++ using the advanced assembly parser"""
        try:
            if not self.assembly_parser:
                return self._convert_assembly_to_cpp_heuristic(assembly_code)
            
            # Parse assembly instructions
            instructions = self.assembly_parser.parse_assembly_text(assembly_code)
            
            if not instructions:
                return ["// No instructions parsed from assembly"]
            
            # Generate C++ code from parsed instructions
            cpp_lines = self.assembly_parser.generate_cpp_from_instructions(
                instructions, self.func
            )
            
            if not cpp_lines:
                return ["// No C++ code generated from assembly analysis"]
            
            # Add summary information
            summary_lines = [
                f"// Parsed {len(instructions)} assembly instructions",
                f"// Generated {len(cpp_lines)} C++ statements",
                ""
            ]
            
            return summary_lines + cpp_lines
            
        except Exception as e:
            # Fallback to basic method on error
            return [
                f"// Advanced parsing failed: {e}",
                "// Falling back to basic analysis",
                ""
            ] + self._convert_assembly_to_cpp_heuristic(assembly_code)
    
    def _convert_assembly_to_cpp_heuristic(self, assembly_code):
        """Convert assembly code to C++ using heuristics"""
        lines = []
        asm_lines = assembly_code.split('\n')
        
        # Track function calls
        calls = []
        has_return = False
        local_vars = set()
        
        # Simple pattern matching for common assembly patterns
        for line in asm_lines:
            line = line.strip()
            if not line or line.startswith(';') or line.startswith('//'):
                continue
            
            # Try different assembly formats
            # Format 1: address: instruction operands
            if ':' in line:
                parts = line.split(':', 1)
                if len(parts) == 2:
                    addr = parts[0].strip()
                    rest = parts[1].strip()
                    # Split by tab or multiple spaces
                    if '\t' in rest:
                        instruction_parts = rest.split('\t')
                    else:
                        instruction_parts = rest.split(None, 1)
                    
                    if len(instruction_parts) >= 1:
                        mnemonic = instruction_parts[0].strip()
                        operands = instruction_parts[1].strip() if len(instruction_parts) > 1 else ""
                        
                        # Basic instruction translation
                        if mnemonic.startswith('mov'):
                            # Try to identify variable assignments
                            if ',' in operands:
                                dest, src = [x.strip() for x in operands.split(',', 1)]
                                if dest in ['eax', 'rax', 'ebx', 'rbx', 'ecx', 'rcx', 'edx', 'rdx']:
                                    if src.startswith('[') or src.startswith('0x'):
                                        lines.append(f"// Load value into {dest}")
                                    else:
                                        lines.append(f"// {dest} = {src}")
                                elif dest.startswith('['):
                                    lines.append(f"// Store {src} to memory")
                        elif mnemonic.startswith('call') or mnemonic == 'call':
                            # Function call
                            if operands:
                                if operands.startswith('0x'):
                                    lines.append(f"// Call function at {operands}")
                                else:
                                    lines.append(f"// Call {operands}")
                                    calls.append(operands)
                            else:
                                lines.append("// Call function")
                        elif mnemonic in ['ret', 'retn', 'return']:
                            has_return = True
                            if self.func.return_type and hasattr(self.func.return_type, 'value'):
                                if self.func.return_type.value != 'void' and self.func.return_type.value != 'unknown':
                                    lines.append("    return result;")
                                else:
                                    lines.append("    return;")
                            else:
                                lines.append("    return;")
                        elif mnemonic.startswith('push'):
                            lines.append("// Push parameter/register to stack")
                        elif mnemonic.startswith('pop'):
                            lines.append("// Pop value from stack")
                        elif mnemonic.startswith('cmp') or mnemonic.startswith('test'):
                            lines.append("// Compare/test values")
                        elif mnemonic.startswith('j'):
                            # Jump instruction
                            if operands:
                                lines.append(f"// Jump to {operands}")
                            else:
                                lines.append("// Conditional jump")
                        elif mnemonic.startswith('lea'):
                            lines.append("// Load effective address")
                        elif mnemonic.startswith('add'):
                            if ',' in operands:
                                dest, src = [x.strip() for x in operands.split(',', 1)]
                                lines.append(f"// {dest} += {src}")
                        elif mnemonic.startswith('sub'):
                            if ',' in operands:
                                dest, src = [x.strip() for x in operands.split(',', 1)]
                                lines.append(f"// {dest} -= {src}")
                        elif mnemonic.startswith('mul') or mnemonic.startswith('imul'):
                            lines.append("// Multiply")
                        elif mnemonic.startswith('div') or mnemonic.startswith('idiv'):
                            lines.append("// Divide")
            else:
                # Try to parse without address prefix
                parts = line.split(None, 1)
                if len(parts) >= 1:
                    mnemonic = parts[0].strip()
                    operands = parts[1].strip() if len(parts) > 1 else ""
                    
                    if mnemonic.startswith('call'):
                        if operands:
                            lines.append(f"// Call {operands}")
                            calls.append(operands)
                    elif mnemonic in ['ret', 'retn']:
                        has_return = True
                        if self.func.return_type and hasattr(self.func.return_type, 'value'):
                            if self.func.return_type.value != 'void' and self.func.return_type.value != 'unknown':
                                lines.append("    return result;")
                            else:
                                lines.append("    return;")
        
        # If we found function calls, add them as comments
        if calls:
            lines.append("")
            lines.append("    // Functions called:")
            for call in set(calls):
                lines.append(f"    // - {call}")
        
        # If no meaningful translation found, provide assembly as comments
        if not lines or (len(lines) == 1 and lines[0].startswith('//')):
            lines = []
            lines.append("    // Assembly code analysis:")
            lines.append("    // (Detailed translation requires advanced analysis)")
            # Add a few key assembly lines as comments
            key_lines = [l.strip() for l in asm_lines[:10] if l.strip() and not l.strip().startswith(';')]
            for asm_line in key_lines[:5]:
                lines.append(f"    // {asm_line}")
            if len(key_lines) > 5:
                lines.append(f"    // ... ({len(asm_lines)} total assembly lines)")
        
        # Ensure we have a return statement if function has return type
        if not has_return and self.func.return_type and hasattr(self.func.return_type, 'value'):
            if self.func.return_type.value != 'void' and self.func.return_type.value != 'unknown':
                lines.append("    return 0;  // Default return value")
        
        return lines