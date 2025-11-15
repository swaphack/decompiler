#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Operations Handler for Decompiler GUI
====================================

Handles file operations, analysis, and background processing.
"""

import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import os
from converter.cpp.converter_factory import AssemblyToCConverterFactory


class OperationsHandler:
    """Handles file operations and analysis tasks"""
    
    def __init__(self, main_window):
        self.main_window = main_window
        self.root = main_window.root
    
    def open_file(self):
        """Open and select a binary file"""
        file_path = filedialog.askopenfilename(
            title="Select Binary File",
            filetypes=[
                ("Executable files", "*.exe;*.dll;*.so;*.dylib"),
                ("ELF files", "*"),
                ("PE files", "*.exe;*.dll"),
                ("All files", "*.*")
            ]
        )
        
        if file_path:
            self.main_window.current_file = file_path
            filename = os.path.basename(file_path)
            self.main_window.file_label.config(text=f"File: {filename}", foreground="black")
            self.main_window.update_status(f"Selected file: {filename}")
            
            # Clear previous content
            self.main_window.clear_all_content()
            
            # Auto-analyze the file
            #self.analyze_file()
    
    def analyze_file(self):
        """Analyze the selected file"""
        if not self.main_window.current_file:
            messagebox.showwarning("Warning", "Please select a file first")
            return
        
        def analyze_thread():
            try:
                self.main_window.progress.start()
                self.main_window.update_status("Analyzing file...")
                
                # Get file information
                file_info = self.main_window.decompiler.get_file_info(self.main_window.current_file)
                
                # Update converter based on architecture
                self._update_converter_for_architecture(file_info.get('architecture'))
                
                # Display file information and hex dump on main thread
                self.root.after(0, lambda: self.display_file_info(file_info))
                self.root.after(0, lambda: self.display_hex_dump())
                self.root.after(0, lambda: self.main_window.update_status("File analysis complete"))
                
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"File analysis failed: {e}"))
                self.root.after(0, lambda: self.main_window.update_status("Analysis failed"))
            finally:
                self.root.after(0, lambda: self.main_window.progress.stop())
        
        threading.Thread(target=analyze_thread, daemon=True).start()
    
    def disassemble_file(self):
        """Disassemble the selected file"""
        if not self.main_window.current_file:
            messagebox.showwarning("Warning", "Please select a file first")
            return
        
        def disassemble_thread():
            try:
                self.main_window.progress.start()
                self.main_window.update_status("Disassembling...")
                
                # Disassemble to assembly
                assembly_code = self.main_window.decompiler.decompile_to_assembly(self.main_window.current_file)
                self.main_window.current_assembly = assembly_code
                
                # Display assembly code on main thread
                self.root.after(0, lambda: self.main_window.display_manager.display_assembly_code(assembly_code))
                self.root.after(0, lambda: self.main_window.update_status("Disassembly complete"))
                
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Disassembly failed: {e}"))
                self.root.after(0, lambda: self.main_window.update_status("Disassembly failed"))
            finally:
                self.root.after(0, lambda: self.main_window.progress.stop())
        
        threading.Thread(target=disassemble_thread, daemon=True).start()
    
    def convert_to_c(self):
        """Convert assembly to C/C++ code"""
        assembly_content = self.main_window.display_manager.assembly_display.get_all_content()
        if not assembly_content.strip():
            messagebox.showwarning("Warning", "Please disassemble first")
            return
        
        def convert_thread():
            try:
                self.main_window.progress.start()
                self.main_window.update_status("Converting to C/C++...")
                
                # Convert assembly to C
                c_code = self.main_window.c_converter.convert_assembly_to_c(assembly_content)
                
                # Display C code on main thread
                self.root.after(0, lambda: self.main_window.display_manager.display_c_code(c_code))
                self.root.after(0, lambda: self.main_window.update_status("Conversion complete"))
                
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Conversion failed: {e}"))
                self.root.after(0, lambda: self.main_window.update_status("Conversion failed"))
            finally:
                self.root.after(0, lambda: self.main_window.progress.stop())
        
        threading.Thread(target=convert_thread, daemon=True).start()
    
    def analyze_symbols(self):
        """Analyze functions and classes in the file"""
        if not self.main_window.current_file:
            messagebox.showwarning("Warning", "Please select a file first")
            return
        
        def analyze_thread():
            try:
                self.main_window.progress.start()
                self.main_window.update_status("Analyzing functions and classes...")
                
                # Analyze functions and classes
                functions, classes = self.main_window.decompiler.analyze_functions_and_classes(self.main_window.current_file)
                
                # Get all symbols for the symbols list (reuse analyzed data)
                symbols = self.main_window.decompiler.get_all_symbols(
                    file_path=self.main_window.current_file,
                    functions=functions, 
                    classes=classes
                )
                
                # Update GUI with results on main thread
                self.root.after(0, lambda: self.main_window.display_manager.update_functions_display(functions))
                self.root.after(0, lambda: self.main_window.display_manager.update_classes_display(classes))
                self.root.after(0, lambda: self.main_window.display_manager.update_symbols_display(symbols))
                
                # Update left panel lists
                self.root.after(0, lambda: self.main_window.update_functions_list(functions))
                self.root.after(0, lambda: self.main_window.update_symbols_list(symbols))
                self.root.after(0, lambda: self.main_window.update_classes_list(classes))
                
                # Update imports and exports
                self.root.after(0, lambda: self.update_imports_exports(functions))
                
                self.root.after(0, lambda: self.main_window.update_status(f"Analysis complete: {len(functions)} functions, {len(classes)} classes, {len(symbols)} total symbols"))
                
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", f"Symbol analysis failed: {e}"))
                self.root.after(0, lambda: self.main_window.update_status("Symbol analysis failed"))
            finally:
                self.root.after(0, lambda: self.main_window.progress.stop())
        
        threading.Thread(target=analyze_thread, daemon=True).start()
    
    def update_imports_exports(self, functions):
        """Update imports and exports lists"""
        if not hasattr(self.main_window, 'imports_list') or not hasattr(self.main_window, 'exports_list'):
            return
        
        # Clear existing
        for item in self.main_window.imports_list.get_children():
            self.main_window.imports_list.delete(item)
        for item in self.main_window.exports_list.get_children():
            self.main_window.exports_list.delete(item)
        
        # Add imports and exports
        for func in functions:
            if getattr(func, 'is_imported', False):
                name = getattr(func, 'actual_name', getattr(func, 'name', 'unknown'))
                address = f"0x{func.address:x}" if hasattr(func, 'address') and func.address else "N/A"
                library = getattr(func, 'library', 'Unknown')
                self.main_window.imports_list.insert('', 'end', text=name, values=(address, library))
            
            if getattr(func, 'is_exported', False):
                name = getattr(func, 'actual_name', getattr(func, 'name', 'unknown'))
                address = f"0x{func.address:x}" if hasattr(func, 'address') and func.address else "N/A"
                ordinal = getattr(func, 'ordinal', 'N/A')
                self.main_window.exports_list.insert('', 'end', text=name, values=(address, ordinal))
    
    def display_file_info(self, file_info):
        """Display file information in the info panel"""
        info_str = "File Analysis Results\n" + "="*50 + "\n\n"
        
        # Basic info
        info_str += f"File: {file_info['path']}\n"
        info_str += f"Size: {file_info['size']:,} bytes\n"
        info_str += f"Format: {file_info['format'].upper()}\n"
        info_str += f"Architecture: {file_info['architecture']}\n"
        
        if 'entry_point' in file_info:
            info_str += f"Entry Point: {file_info['entry_point']}\n"
        
        # Symbol statistics
        if 'functions_count' in file_info:
            info_str += f"Functions: {file_info['functions_count']}\n"
        if 'classes_count' in file_info:
            info_str += f"Classes: {file_info['classes_count']}\n"
        if 'has_symbols' in file_info:
            info_str += f"Has Symbols: {file_info['has_symbols']}\n"
        
        # Sections
        if 'sections' in file_info and isinstance(file_info['sections'], list):
            info_str += f"\nSections ({len(file_info['sections'])}):\n" + "-"*30 + "\n"
            for i, section in enumerate(file_info['sections']):  # Show first 10 sections
                if isinstance(section, dict):
                    name = section.get('name', f'Section {i+1}')
                    addr = section.get('address', section.get('virtual_address', 'N/A'))
                    size = section.get('size', section.get('virtual_size', 'N/A'))
                    info_str += f"{i+1:2}. {name} {addr} {size}\n"
                else:
                    info_str += f"{i+1:2}. {section}\n"
        
        # Update file info panel if it exists
        if hasattr(self.main_window, 'file_info_text'):
            self.main_window.file_info_text.config(state=tk.NORMAL)
            self.main_window.file_info_text.delete(1.0, tk.END)
            self.main_window.file_info_text.insert(1.0, info_str)
            self.main_window.file_info_text.config(state=tk.DISABLED)
        
        # Also update segments panel
        if hasattr(self.main_window, 'segments_tree') and 'sections' in file_info:
            for item in self.main_window.segments_tree.get_children():
                self.main_window.segments_tree.delete(item)
            
            if isinstance(file_info.get('sections'), list):
                for section in file_info['sections']:
                    if isinstance(section, dict):
                        name = section.get('name', 'Unknown')
                        addr = section.get('address', section.get('virtual_address', 'N/A'))
                        size = section.get('size', section.get('virtual_size', 'N/A'))
                        flags = section.get('flags', 'N/A')
                        self.main_window.segments_tree.insert('', 'end', text=name, values=(addr, size, flags))
    
    def display_hex_dump(self):
        """Display hex dump of the file with pagination"""
        try:
            with open(self.main_window.current_file, 'rb') as f:
                data = f.read()  # Read entire file for pagination
            
            self.main_window.display_manager.hex_display.set_hex_data(data)
            
        except Exception as e:
            # Create error message as hex data
            error_msg = f"Cannot read hex data: {e}"
            self.main_window.display_manager.hex_display.set_content([error_msg])
    
    def _update_converter_for_architecture(self, architecture_str: str):
        """Update the C converter based on the file's architecture"""
        try:
            if architecture_str:
                # Factory now accepts string directly
                self.main_window.c_converter = AssemblyToCConverterFactory.create(architecture_str)
            else:
                # Use default converter if architecture is unknown
                self.main_window.c_converter = AssemblyToCConverterFactory.create_default()
        except Exception as e:
            # If conversion fails, keep default converter
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Failed to update converter for architecture {architecture_str}: {e}")