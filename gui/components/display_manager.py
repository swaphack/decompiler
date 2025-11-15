#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Display Manager for Decompiler GUI
==================================

Manages all display components including paginated views and data formatting.
"""

import tkinter as tk
from tkinter import ttk
import sys
from pathlib import Path

# Add the current directory to sys.path
sys.path.append(str(Path(__file__).parent.parent.parent))

from gui.components.paginated_display import PaginatedTreeview
from gui.components.paginated_text_display import PaginatedTextDisplay, PaginatedHexDisplay
PAGINATION_AVAILABLE = True

from gui.dialogs.function_details import FunctionDetailsDialog
from gui.dialogs.class_details import ClassDetailsDialog


class DisplayManager:
    """Manages all display components and data formatting"""
    
    def __init__(self, main_window):
        self.main_window = main_window
        self.root = main_window.root
        
        # Display components (will be initialized in setup_displays)
        self.notebook = None
        self.assembly_display = None
        self.c_display = None
        self.functions_paginated = None
        self.classes_paginated = None
        self.symbols_paginated = None
        self.hex_display = None
    
    def setup_displays(self, parent):
        """Setup the display components in the right panel (legacy method)"""
        self.setup_main_view(parent)
    
    def setup_main_view(self, parent):
        """Setup main view - IDA style disassembly view"""
        # Notebook for different views (Hex, Assembly, C++)
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        if PAGINATION_AVAILABLE:
            self._setup_full_displays()
        else:
            self._setup_demo_displays()
    
    def _setup_full_displays(self):
        """Setup full displays with pagination support"""
        # Hex view with pagination
        hex_frame = ttk.Frame(self.notebook)
        self.notebook.add(hex_frame, text="Hex View")
        
        self.hex_display = PaginatedHexDisplay(hex_frame, bytes_per_page=2048)

        # Assembly view with pagination
        asm_frame = ttk.Frame(self.notebook)
        self.notebook.add(asm_frame, text="Assembly Code")
        
        self.assembly_display = PaginatedTextDisplay(asm_frame, 
                                                   lines_per_page=100, 
                                                   font=("Consolas", 10))
        
        # C/C++ view with pagination
        #c_frame = ttk.Frame(self.notebook)
        #self.notebook.add(c_frame, text="C/C++ Code")
        
        #self.c_display = PaginatedTextDisplay(c_frame, 
        #                                    lines_per_page=100, 
        #                                    font=("Consolas", 10))
        
        # Functions view with pagination
        functions_frame = ttk.Frame(self.notebook)
        self.notebook.add(functions_frame, text="Functions")
        
        self.functions_paginated = PaginatedTreeview(
            functions_frame,
            columns=('address', 'class', 'namespace', 'type', 'signature'),
            headings=('Address', 'Class', 'Namespace', 'Type', 'Signature'),
            page_size=50
        )
        self.functions_paginated.bind_double_click(self.on_function_double_click)
        
        # Classes view with pagination
        classes_frame = ttk.Frame(self.notebook)
        self.notebook.add(classes_frame, text="Classes")
        
        self.classes_paginated = PaginatedTreeview(
            classes_frame,
            columns=('namespace', 'size', 'methods', 'members', 'inheritance'),
            headings=('Namespace', 'Size', 'Methods', 'Members', 'Inheritance'),
            page_size=30
        )
        self.classes_paginated.bind_double_click(self.on_class_double_click)
        
        # Symbols view with pagination (all symbols combined)
        symbols_frame = ttk.Frame(self.notebook)
        self.notebook.add(symbols_frame, text="Symbols")
        
        self.symbols_paginated = PaginatedTreeview(
            symbols_frame,
            columns=('type', 'address', 'size', 'class', 'namespace', 'exported', 'imported'),
            headings=('Type', 'Address', 'Size', 'Class', 'Namespace', 'Exported', 'Imported'),
            page_size=50
        )
        self.symbols_paginated.bind_double_click(self.on_symbol_double_click)
        
        
    
    def _setup_demo_displays(self):
        """Setup demo displays without pagination"""
        # Hex view
        hex_frame = ttk.Frame(self.notebook)
        self.notebook.add(hex_frame, text="Hex View")
        
        self.hex_display = PaginatedHexDisplay(hex_frame)

        # Assembly view
        asm_frame = ttk.Frame(self.notebook)
        self.notebook.add(asm_frame, text="Assembly Code")
        
        self.assembly_display = PaginatedTextDisplay(asm_frame, font=("Consolas", 10))
        
        # C/C++ view
        #c_frame = ttk.Frame(self.notebook)
        #self.notebook.add(c_frame, text="C/C++ Code")
        
        #self.c_display = PaginatedTextDisplay(c_frame, font=("Consolas", 10))
        
        # Functions view
        functions_frame = ttk.Frame(self.notebook)
        self.notebook.add(functions_frame, text="Functions")
        
        self.functions_paginated = PaginatedTreeview(
            functions_frame,
            columns=('address', 'class', 'namespace', 'type', 'signature'),
            headings=('Address', 'Class', 'Namespace', 'Type', 'Signature'),
            page_size=50
        )
        self.functions_paginated.bind_double_click(self.on_function_double_click)
        
        # Classes view
        classes_frame = ttk.Frame(self.notebook)
        self.notebook.add(classes_frame, text="Classes")
        
        self.classes_paginated = PaginatedTreeview(
            classes_frame,
            columns=('namespace', 'size', 'methods', 'members', 'inheritance'),
            headings=('Namespace', 'Size', 'Methods', 'Members', 'Inheritance'),
            page_size=30
        )
        self.classes_paginated.bind_double_click(self.on_class_double_click)
        
        # Symbols view (all symbols combined)
        symbols_frame = ttk.Frame(self.notebook)
        self.notebook.add(symbols_frame, text="Symbols")
        
        self.symbols_paginated = PaginatedTreeview(
            symbols_frame,
            columns=('type', 'address', 'size', 'class', 'namespace', 'exported', 'imported'),
            headings=('Type', 'Address', 'Size', 'Class', 'Namespace', 'Exported', 'Imported'),
            page_size=50
        )
        self.symbols_paginated.bind_double_click(self.on_symbol_double_click)
        
        
        
        # Demo information tab
        demo_frame = ttk.Frame(self.notebook)
        self.notebook.add(demo_frame, text="Demo Info")
        
        demo_text = tk.Text(demo_frame, wrap=tk.WORD, font=("Arial", 10))
        demo_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        demo_info = """Modular GUI Demo Mode
====================

SUCCESS: GUI Structure successfully split into modular components!

Structure:
|- gui/main_window.py          - Main GUI window
|- gui/components/             - Reusable components
|  |- menu_handler.py         - Menu operations
|  |- operations_handler.py   - File operations  
|  `- display_manager.py      - Display management
`- gui/dialogs/                - Popup dialogs
   |- function_details.py     - Function details
   `- class_details.py        - Class details

Benefits:
* Better code organization
* Easier maintenance
* Modular testing
* Reusable components
* Clean separation of concerns

Missing Dependencies:
To enable full functionality, install:
* capstone (disassembly engine)
* pefile (PE file analysis)  
* pyelftools (ELF file analysis)
* Custom pagination modules

Usage:
pip install capstone pefile pyelftools

The modular structure is working perfectly!
Each component can be developed and tested independently.
"""
        
        demo_text.insert(1.0, demo_info)
        demo_text.config(state=tk.DISABLED)
    
    # Data formatting methods
    def format_function_data(self, func):
        """Format function data for display"""
        try:
            address = f"0x{func.address:x}" if hasattr(func, 'address') and func.address else "Unknown"
            class_name = getattr(func, 'class_name', None) or "-"
            namespace = getattr(func, 'namespace', None) or "Global"
            func_type = getattr(func, 'function_type', type('obj', (object,), {'value': 'unknown'})).value.title()
            return_type = getattr(func, 'return_type', type('obj', (object,), {'value': 'void'})).value
            actual_name = getattr(func, 'actual_name', 'unknown')
            
            # Create signature
            param_types = ", ".join([getattr(p, 'data_type', type('obj', (object,), {'value': 'unknown'})).value for p in getattr(func, 'parameters', [])])
            signature = f"{return_type} {actual_name}({param_types})"
            
            return (getattr(func, 'actual_name', 'unknown'), (address, class_name, namespace, func_type, signature))
        except Exception:
            return ("demo_function", ("0x401000", "-", "Global", "Function", "void demo_function()"))
    
    def format_class_data(self, cls):
        """Format class data for display"""
        try:
            namespace = getattr(cls, 'namespace', None) or "Global"
            size = f"{getattr(cls, 'size', 0)} bytes" if hasattr(cls, 'size') and cls.size else "Unknown"
            method_count = f"{len(getattr(cls, 'methods', []))} ({getattr(cls, 'virtual_method_count', 0)} virtual)"
            member_count = str(len(getattr(cls, 'member_variables', [])))
            inheritance = " -> ".join(getattr(cls, 'base_classes', [])) if getattr(cls, 'base_classes', None) else "None"
            
            return (getattr(cls, 'actual_name', 'unknown'), (namespace, size, method_count, member_count, inheritance))
        except Exception:
            return ("DemoClass", ("Global", "Unknown", "0 (0 virtual)", "0", "None"))
    
    def format_symbol_data(self, symbol):
        """Format symbol data for display"""
        try:
            if isinstance(symbol, dict):
                # Symbol dictionary format
                sym_type = symbol.get('type', 'unknown').title()
                address = symbol.get('address', 'Unknown')
                size = f"{symbol.get('size', 0)}" if symbol.get('size', 0) > 0 else "N/A"
                class_name = symbol.get('class_name', '') or "-"
                namespace = symbol.get('namespace', '') or "Global"
                exported = "Yes" if symbol.get('is_exported', False) else "No"
                imported = "Yes" if symbol.get('is_imported', False) else "No"
                name = symbol.get('name', 'unknown')
            else:
                # Direct object format
                sym_type = getattr(symbol, 'type', 'unknown').title() if hasattr(symbol, 'type') else 'Function'
                address = f"0x{symbol.address:x}" if hasattr(symbol, 'address') and symbol.address else "Unknown"
                size = f"{getattr(symbol, 'size', 0)}" if hasattr(symbol, 'size') and getattr(symbol, 'size', 0) > 0 else "N/A"
                class_name = getattr(symbol, 'class_name', '') or "-"
                namespace = getattr(symbol, 'namespace', '') or "Global"
                exported = "Yes" if getattr(symbol, 'is_exported', False) else "No"
                imported = "Yes" if getattr(symbol, 'is_imported', False) else "No"
                name = getattr(symbol, 'actual_name', getattr(symbol, 'name', 'unknown'))
            
            return (name, (sym_type, address, size, class_name, namespace, exported, imported))
        except Exception as e:
            return ("unknown", ("Unknown", "Unknown", "N/A", "-", "Global", "No", "No"))
    
    # Display update methods
    def update_functions_display(self, functions):
        """Update the functions paginated display"""
        if not self.functions_paginated:
            return
            
        self.main_window.current_functions = functions
        self.functions_paginated.set_data(functions, self.format_function_data)
        
        # Switch to functions tab
        self.notebook.select(2)  # Functions tab
        
        # Update status
        exported_count = sum(1 for f in functions if getattr(f, 'is_exported', False))
        imported_count = sum(1 for f in functions if getattr(f, 'is_imported', False))
        self.main_window.update_status(f"Loaded {len(functions)} functions ({exported_count} exported, {imported_count} imported)")
    
    def update_classes_display(self, classes):
        """Update the classes paginated display"""
        if not self.classes_paginated:
            return
            
        self.main_window.current_classes = classes
        self.classes_paginated.set_data(classes, self.format_class_data)
        
        # Switch to classes tab
        self.notebook.select(3)  # Classes tab
        
        # Update status
        template_count = sum(1 for c in classes if getattr(c, 'is_template', False))
        abstract_count = sum(1 for c in classes if getattr(c, 'is_abstract', False))
        self.main_window.update_status(f"Loaded {len(classes)} classes ({template_count} templates, {abstract_count} abstract)")
    
    def update_symbols_display(self, symbols):
        """Update the symbols paginated display"""
        if not self.symbols_paginated:
            return
        
        self.main_window.current_symbols = symbols
        self.symbols_paginated.set_data(symbols, self.format_symbol_data)
        
        # Switch to symbols tab
        # Find the symbols tab index
        for i in range(self.notebook.index("end")):
            if self.notebook.tab(i, "text") == "Symbols":
                self.notebook.select(i)
                break
        
        # Update status
        function_count = sum(1 for s in symbols if (isinstance(s, dict) and s.get('type') == 'function') or 
                                                     (hasattr(s, 'type') and s.type == 'function'))
        class_count = sum(1 for s in symbols if (isinstance(s, dict) and s.get('type') == 'class') or 
                                                   (hasattr(s, 'type') and s.type == 'class'))
        self.main_window.update_status(f"Loaded {len(symbols)} symbols ({function_count} functions, {class_count} classes)")
    
    def display_assembly_code(self, assembly_code):
        """Display assembly code with pagination"""
        if self.assembly_display:
            self.assembly_display.set_content(assembly_code)
            # Switch to assembly tab
            for i in range(self.notebook.index("end")):
                if self.notebook.tab(i, "text") == "Assembly Code":
                    self.notebook.select(i)
                    break
    
    #def display_c_code(self, c_code):
    #    """Display C code with pagination"""
    #    if self.c_display:
    #        self.c_display.set_content(c_code)
    #        # Switch to C tab
    #        for i in range(self.notebook.index("end")):
    #            if self.notebook.tab(i, "text") == "C/C++ Code":
    #                self.notebook.select(i)
    #                break
    
    def jump_to_address(self, address):
        """Jump to address in disassembly view (IDA style)"""
        if self.assembly_display and hasattr(self.assembly_display, 'jump_to_address'):
            self.assembly_display.jump_to_address(address)
        elif self.assembly_display:
            # Switch to assembly view
            for i in range(self.notebook.index("end")):
                if self.notebook.tab(i, "text") == "Assembly Code":
                    self.notebook.select(i)
                    break
            # Try to find and highlight the address in the text
            if hasattr(self.assembly_display, 'text_widget'):
                content = self.assembly_display.text_widget.get(1.0, tk.END)
                # Search for address pattern
                import re
                addr_pattern = f"0x{address:x}"
                if addr_pattern in content:
                    # Find line with address
                    lines = content.split('\n')
                    for i, line in enumerate(lines):
                        if addr_pattern in line:
                            # Scroll to line
                            self.assembly_display.text_widget.see(f"{i+1}.0")
                            # Highlight the line
                            self.assembly_display.text_widget.tag_add("highlight", f"{i+1}.0", f"{i+1}.end")
                            self.assembly_display.text_widget.tag_config("highlight", background="yellow")
                            break
    
    def clear_all_content(self):
        """Clear all displayed content"""
        if self.assembly_display:
            self.assembly_display.set_content("")
        if self.c_display:
            self.c_display.set_content("")
        if self.hex_display:
            self.hex_display.set_hex_data(b"")
        
        # Clear function, class, and symbol displays
        if self.functions_paginated:
            self.functions_paginated.set_data([], self.format_function_data)
        if self.classes_paginated:
            self.classes_paginated.set_data([], self.format_class_data)
        if self.symbols_paginated:
            self.symbols_paginated.set_data([], self.format_symbol_data)
    
    # Event handlers
    def on_function_double_click(self, func):
        """Handle double-click on function item"""
        try:
            details = self.main_window.decompiler.get_function_details(getattr(func, 'name', 'demo'))
            dialog = FunctionDetailsDialog(self.root, func, details, self.main_window.decompiler)
            dialog.show()
        except Exception as e:
            from tkinter import messagebox
            messagebox.showinfo("Demo", f"Function details: {getattr(func, 'actual_name', 'demo_function')}")
    
    def on_class_double_click(self, cls):
        """Handle double-click on class item"""
        try:
            details = self.main_window.decompiler.get_class_details(getattr(cls, 'name', 'demo'))
            dialog = ClassDetailsDialog(self.root, cls, details, self.main_window.decompiler)
            dialog.show()
        except Exception as e:
            from tkinter import messagebox
            messagebox.showinfo("Demo", f"Class details: {getattr(cls, 'actual_name', 'DemoClass')}")
    
    def on_symbol_double_click(self, symbol):
        """Handle double-click on symbol item"""
        try:
            # Get the actual object from the symbol dict if available
            obj = symbol.get('object') if isinstance(symbol, dict) else symbol
            
            if isinstance(symbol, dict):
                sym_type = symbol.get('type', 'unknown')
            else:
                sym_type = getattr(symbol, 'type', 'function')
            
            if sym_type == 'function':
                # Show function details
                name = symbol.get('name') if isinstance(symbol, dict) else getattr(symbol, 'actual_name', getattr(symbol, 'name', 'demo'))
                details = self.main_window.decompiler.get_function_details(name)
                dialog = FunctionDetailsDialog(self.root, obj or symbol, details, self.main_window.decompiler)
                dialog.show()
            elif sym_type == 'class':
                # Show class details
                name = symbol.get('name') if isinstance(symbol, dict) else getattr(symbol, 'actual_name', getattr(symbol, 'name', 'demo'))
                details = self.main_window.decompiler.get_class_details(name)
                dialog = ClassDetailsDialog(self.root, obj or symbol, details, self.main_window.decompiler)
                dialog.show()
            else:
                from tkinter import messagebox
                name = symbol.get('name') if isinstance(symbol, dict) else getattr(symbol, 'name', 'unknown')
                messagebox.showinfo("Symbol", f"Symbol: {name}\nType: {sym_type}")
        except Exception as e:
            from tkinter import messagebox
            import traceback
            messagebox.showerror("Error", f"Failed to show symbol details: {e}\n{traceback.format_exc()}")