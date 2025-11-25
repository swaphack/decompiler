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
                self.assembly_parser = create_assembly_parser(func.platform)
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
        
        # Function Call tab (NEW)
        self._create_function_call_tab(notebook)
    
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
    
    def _create_function_call_tab(self, notebook):
        """Create the function call tab with parameter input and result display"""
        call_frame = ttk.Frame(notebook)
        notebook.add(call_frame, text="Function Call")
        
        # Main container with paned window for input/output
        paned = ttk.PanedWindow(call_frame, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Top frame: Parameters input
        input_frame = ttk.LabelFrame(paned, text="Function Parameters", padding=10)
        paned.add(input_frame, weight=1)
        
        # Create canvas and scrollbar for parameters
        canvas = tk.Canvas(input_frame, height=200)
        scrollbar = ttk.Scrollbar(input_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Store parameter entry widgets
        self.param_entries = []
        
        # Function info
        info_frame = ttk.Frame(scrollable_frame)
        info_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(info_frame, text=f"Function: {self.func.actual_name}", 
                 font=("Consolas", 10, "bold")).pack(anchor=tk.W)
        ttk.Label(info_frame, text=f"Return Type: {self.func.return_type.value}", 
                 font=("Consolas", 9)).pack(anchor=tk.W)
        
        if not self.func.is_imported and not self.func.is_exported:
            ttk.Label(info_frame, text="Note: This function is internal (not exported)", 
                     font=("Consolas", 8), foreground="orange").pack(anchor=tk.W)
        
        # Parameter input fields
        if self.func.parameters:
            params_label_frame = ttk.LabelFrame(scrollable_frame, text=f"Parameters ({len(self.func.parameters)})", 
                                               padding=5)
            params_label_frame.pack(fill=tk.X, pady=5)
            
            for i, param in enumerate(self.func.parameters):
                param_frame = ttk.Frame(params_label_frame)
                param_frame.pack(fill=tk.X, pady=2)
                
                # Parameter label
                param_type = param.data_type_string()
                param_name = param.name if param.name else f"param{i}"
                label_text = f"{i+1}. {param_type} {param_name}"
                
                ttk.Label(param_frame, text=label_text, width=30, anchor=tk.W).pack(side=tk.LEFT, padx=5)
                
                # Parameter input field
                entry = ttk.Entry(param_frame, width=40)
                entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
                
                # Set default value if available
                if param.default_value:
                    entry.insert(0, param.default_value)
                else:
                    # Suggest default based on type
                    default_val = self._get_default_value_for_type(param.data_type)
                    entry.insert(0, default_val)
                
                # Store reference
                self.param_entries.append({
                    'param': param,
                    'entry': entry,
                    'index': i
                })
                
                # Add hint
                hint_text = self._get_type_hint(param.data_type)
                if hint_text:
                    ttk.Label(param_frame, text=hint_text, font=("Consolas", 7), 
                             foreground="gray").pack(side=tk.LEFT, padx=5)
        else:
            ttk.Label(scrollable_frame, text="This function takes no parameters", 
                     font=("Consolas", 9), foreground="gray").pack(pady=20)
        
        # Call button frame
        button_frame = ttk.Frame(scrollable_frame)
        button_frame.pack(fill=tk.X, pady=10)
        
        self.call_button = ttk.Button(button_frame, text="Call Function", 
                                      command=self._execute_function_call)
        self.call_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Reset Parameters", 
                  command=self._reset_parameters).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Load Example", 
                  command=self._load_example_parameters).pack(side=tk.LEFT, padx=5)
        
        # Bottom frame: Results
        result_frame = ttk.LabelFrame(paned, text="Execution Results", padding=10)
        paned.add(result_frame, weight=2)
        
        # Result text area
        self.result_text = scrolledtext.ScrolledText(result_frame, wrap=tk.WORD, 
                                                     font=("Consolas", 9), height=15)
        self.result_text.pack(fill=tk.BOTH, expand=True)
        
        # Initial message
        welcome_text = """Welcome to Function Call Interface
=====================================

This interface allows you to:
1. Set input parameters for the function
2. Execute the function (if it's exported and available)
3. View the return value and any output

Instructions:
- Fill in the parameter values above
- Click "Call Function" to execute
- Results will appear here

Note: Function calling requires:
  • The library to be loaded in memory
  • The function to be exported
  • Compatible calling conventions
"""
        self.result_text.insert(1.0, welcome_text)
        self.result_text.config(state=tk.DISABLED)
    
    def _get_default_value_for_type(self, data_type):
        """Get a sensible default value for a parameter type"""
        if hasattr(data_type, 'value'):
            type_val = data_type.value.lower()
        else:
            type_val = str(data_type).lower()
        
        if 'int' in type_val:
            return "0"
        elif 'float' in type_val or 'double' in type_val:
            return "0.0"
        elif 'char' in type_val:
            if '*' in type_val or 'pointer' in type_val:
                return '""'  # String
            else:
                return "'\\0'"
        elif 'bool' in type_val:
            return "false"
        elif 'pointer' in type_val or '*' in type_val:
            return "NULL"
        else:
            return "0"
    
    def _get_type_hint(self, data_type):
        """Get a hint for the parameter type"""
        if hasattr(data_type, 'value'):
            type_val = data_type.value.lower()
        else:
            type_val = str(data_type).lower()
        
        if 'int' in type_val:
            return "(integer)"
        elif 'float' in type_val or 'double' in type_val:
            return "(decimal)"
        elif 'char' in type_val and ('*' in type_val or 'pointer' in type_val):
            return "(string)"
        elif 'bool' in type_val:
            return "(true/false)"
        elif 'pointer' in type_val:
            return "(address/NULL)"
        return ""
    
    def _reset_parameters(self):
        """Reset all parameter entries to default values"""
        for entry_info in self.param_entries:
            entry = entry_info['entry']
            param = entry_info['param']
            
            entry.delete(0, tk.END)
            if param.default_value:
                entry.insert(0, param.default_value)
            else:
                default_val = self._get_default_value_for_type(param.data_type)
                entry.insert(0, default_val)
    
    def _load_example_parameters(self):
        """Load example parameter values"""
        for entry_info in self.param_entries:
            entry = entry_info['entry']
            param = entry_info['param']
            index = entry_info['index']
            
            entry.delete(0, tk.END)
            
            # Generate example values
            if hasattr(param.data_type, 'value'):
                type_val = param.data_type.value.lower()
            else:
                type_val = str(param.data_type).lower()
            
            if 'int' in type_val:
                entry.insert(0, str(index + 1))
            elif 'float' in type_val or 'double' in type_val:
                entry.insert(0, str((index + 1) * 1.5))
            elif 'char' in type_val and ('*' in type_val or 'pointer' in type_val):
                entry.insert(0, f'"Example string {index + 1}"')
            elif 'bool' in type_val:
                entry.insert(0, "true" if index % 2 == 0 else "false")
            else:
                entry.insert(0, str(index + 1))
    
    def _execute_function_call(self):
        """Execute the function with the provided parameters"""
        self.result_text.config(state=tk.NORMAL)
        self.result_text.delete(1.0, tk.END)
        
        # Collect parameters
        params_values = []
        for entry_info in self.param_entries:
            value = entry_info['entry'].get()
            param = entry_info['param']
            params_values.append({
                'name': param.name,
                'type': param.data_type_string(),
                'value': value
            })
        
        # Display execution header
        result_lines = []
        result_lines.append("=" * 70)
        result_lines.append(f"Function Call: {self.func.actual_name}")
        result_lines.append("=" * 70)
        result_lines.append("")
        
        # Display parameters
        result_lines.append("Input Parameters:")
        if params_values:
            for i, pv in enumerate(params_values):
                result_lines.append(f"  {i+1}. {pv['type']} {pv['name']} = {pv['value']}")
        else:
            result_lines.append("  (no parameters)")
        result_lines.append("")
        
        # Try to call the function
        result_lines.append("-" * 70)
        result_lines.append("Execution:")
        result_lines.append("-" * 70)
        result_lines.append("")

        is_exported = self.func.is_exported
        is_exported = True
        
        try:
            # Import function caller
            from core.functions.functions_call import FunctionCallerManager
            from platforms.types import Platform
            
            if not hasattr(self.decompiler, 'current_file') or not self.decompiler.current_file:
                result_lines.append("[ERROR] No file loaded")
                result_lines.append("")
                result_lines.append("Please load a binary file first.")
            elif not is_exported:
                result_lines.append("[INFO] Function is not exported")
                result_lines.append("")
                result_lines.append("This function is internal and cannot be called directly.")
                result_lines.append("Only exported functions can be called dynamically.")
                result_lines.append("")
                result_lines.append("Simulation mode:")
                result_lines.append(f"  Function: {self.func.actual_name}")
                result_lines.append(f"  Address: 0x{self.func.address:x}")
                result_lines.append(f"  Parameters: {len(params_values)}")
                result_lines.append("")
                result_lines.append("  [Simulated execution - no actual call made]")
                
                # Simulate result based on return type
                if self.func.return_type.value != 'void':
                    result_lines.append("")
                    result_lines.append(f"Simulated Return Value: <{self.func.return_type.value}>")
            else:
                # Try to actually call the function
                result_lines.append(f"[INFO] Attempting to call function at 0x{self.func.address:x}")
                result_lines.append("")
                
                # Get platform
                file_info = self.decompiler.analyze_file(self.decompiler.current_file)
                platform = Platform(file_info['platform'])
                
                # Create caller manager
                caller_manager = FunctionCallerManager()
                
                # Load library
                result_lines.append(f"Loading library: {self.decompiler.current_file}")
                caller = caller_manager.get_caller(
                    self.decompiler.current_file,
                    platform
                )
                
                if caller:
                    result_lines.append("[OK] Library loaded successfully")
                    result_lines.append("")
                    
                    # Convert parameter values
                    converted_params = []
                    for pv in params_values:
                        value_str = pv['value'].strip()
                        # Basic type conversion
                        if 'int' in pv['type'].lower():
                            try:
                                converted_params.append(int(value_str))
                            except:
                                converted_params.append(0)
                        elif 'float' in pv['type'].lower() or 'double' in pv['type'].lower():
                            try:
                                converted_params.append(float(value_str))
                            except:
                                converted_params.append(0.0)
                        elif 'char' in pv['type'].lower() and '*' in pv['type']:
                            # String - remove quotes if present
                            if value_str.startswith('"') and value_str.endswith('"'):
                                value_str = value_str[1:-1]
                            converted_params.append(value_str.encode('utf-8'))
                        else:
                            # Try as integer
                            try:
                                converted_params.append(int(value_str))
                            except:
                                converted_params.append(0)
                    
                    # Call function
                    result_lines.append("Calling function...")
                    return_value = caller.call_function(
                        self.func.name,
                        self.func.return_type,
                        converted_params
                    )
                    
                    result_lines.append("[OK] Function executed successfully")
                    result_lines.append("")
                    result_lines.append("-" * 70)
                    result_lines.append("Return Value:")
                    result_lines.append("-" * 70)
                    result_lines.append(f"  Type: {self.func.return_type.value}")
                    result_lines.append(f"  Value: {return_value}")
                else:
                    result_lines.append("[ERROR] Failed to load library")
                    result_lines.append("")
                    result_lines.append("The library could not be loaded for dynamic calling.")
                    result_lines.append("This may be due to:")
                    result_lines.append("  - Missing dependencies")
                    result_lines.append("  - Incompatible platform")
                    result_lines.append("  - File format issues")
        
        except ImportError as e:
            result_lines.append("[ERROR] Function calling module not available")
            result_lines.append("")
            result_lines.append(f"Import error: {e}")
            result_lines.append("")
            result_lines.append("The function calling feature requires the functions_call module.")
        
        except Exception as e:
            result_lines.append(f"[ERROR] {type(e).__name__}: {e}")
            result_lines.append("")
            result_lines.append("Function call failed. Details:")
            import traceback
            result_lines.append(traceback.format_exc())
        
        # Display results
        result_lines.append("")
        result_lines.append("=" * 70)
        result_lines.append("Execution Complete")
        result_lines.append("=" * 70)
        
        self.result_text.insert(1.0, "\n".join(result_lines))
        self.result_text.config(state=tk.DISABLED)