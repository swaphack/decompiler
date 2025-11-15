#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Main Window for Multi-Platform Decompiler Tool
==============================================

The main GUI window that hosts all components and manages the overall interface.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import os
import sys
from pathlib import Path

# Add the current directory to sys.path
sys.path.append(str(Path(__file__).parent.parent))

from core.decompiler import Decompiler
from converter.cpp.converter_factory import AssemblyToCConverterFactory
from converter.cpp import AssemblyToCConverter  # Backward compatibility
from platforms.types import Architecture
from .components import MenuHandler, OperationsHandler, DisplayManager

CORE_MODULES_AVAILABLE = True
PAGINATION_MODULES_AVAILABLE = True


class DecompilerGUI:
    """Main GUI class for the decompiler tool"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Multi-Platform Decompiler Tool")
        self.root.geometry("1500x768")
        self.root.minsize(1024, 768)
        
        # Show startup status
        if not CORE_MODULES_AVAILABLE:
            self.root.title(self.root.title() + " - DEMO MODE")
        
        # Initialize decompiler
        try:
            self.decompiler = Decompiler()
            # Create default converter (will be updated when file is loaded)
            self.c_converter = AssemblyToCConverterFactory.create_default()
        except Exception as e:
            messagebox.showwarning("Warning", f"Failed to initialize decompiler: {e}\nRunning in demo mode.")
            self.decompiler = Decompiler()  # Use mock version
            self.c_converter = AssemblyToCConverterFactory.create_default()
        
        # Initialize state
        self.current_file = None
        self.current_assembly = None
        self.current_functions = []
        self.current_classes = []
        self.current_symbols = []
        
        # Initialize components
        self.menu_handler = MenuHandler(self)
        self.operations_handler = OperationsHandler(self)
        self.display_manager = DisplayManager(self)
        
        # Setup UI
        self.setup_ui()
        self.menu_handler.setup_menu()
    
    def setup_ui(self):
        """Setup the main user interface - IDA-style layout"""
        # Main container
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Top menu bar (will be set up by menu_handler)
        # Operations bar at the top (toolbar style)
        self.setup_operations_bar(main_container)
        
        # Main content area with three panels (IDA style)
        # Left: Functions/Symbols list
        # Center: Disassembly/Code view (main view)
        # Right: Info/Xrefs panel
        
        # Create horizontal paned window for left-center split
        main_horizontal = ttk.PanedWindow(main_container, orient=tk.HORIZONTAL)
        main_horizontal.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        # Left panel - Functions/Symbols/Classes list (like IDA Functions window)
        left_panel = ttk.Frame(main_horizontal)
        main_horizontal.add(left_panel, weight=1)
        
        # Center-Right split
        center_right_paned = ttk.PanedWindow(main_horizontal, orient=tk.HORIZONTAL)
        main_horizontal.add(center_right_paned, weight=4)
        
        # Center panel - Main disassembly/code view (like IDA main view)
        center_panel = ttk.Frame(center_right_paned)
        center_right_paned.add(center_panel, weight=3)
        
        # Right panel - Info/Xrefs (like IDA right panel)
        right_panel = ttk.Frame(center_right_paned)
        center_right_paned.add(right_panel, weight=1)
        
        # Setup panels
        self.setup_left_navigation_panel(left_panel)
        self.setup_center_main_view(center_panel)
        self.setup_right_info_panel(right_panel)
        
        # Status bar at bottom
        self.setup_status_bar(main_container)
    
    def setup_operations_bar(self, parent):
        """Setup operations toolbar at the top - IDA toolbar style"""
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill=tk.X, padx=2, pady=2)
        
        # Toolbar buttons (like IDA toolbar)
        ttk.Button(toolbar, text="Open File", command=self.operations_handler.open_file, width=15).pack(side=tk.LEFT, padx=1)
        ttk.Button(toolbar, text="Analyze File", command=self.operations_handler.analyze_file, width=15).pack(side=tk.LEFT, padx=1)
        ttk.Button(toolbar, text="Disassemble", command=self.operations_handler.disassemble_file, width=15).pack(side=tk.LEFT, padx=1)
        ttk.Button(toolbar, text="Analyze Symbols", command=self.operations_handler.analyze_symbols, width=15).pack(side=tk.LEFT, padx=1)
        
        # Separator
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)        
        
        # Separator
        #ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=5)
        
        # Current file label
        self.file_label = ttk.Label(toolbar, text="No file selected", foreground="gray", font=("Arial", 9))
        self.file_label.pack(side=tk.LEFT, padx=5)
        
        # Progress bar (hidden by default)
        self.progress = ttk.Progressbar(toolbar, mode='indeterminate', length=150)
        # Don't pack by default, will be shown when needed
    
    def setup_left_navigation_panel(self, parent):
        """Setup left navigation panel - IDA Functions window style"""
        # Create notebook for different lists (Functions, Symbols, Classes, Imports, Exports)
        left_notebook = ttk.Notebook(parent)
        left_notebook.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        # Functions tab
        functions_frame = ttk.Frame(left_notebook)
        left_notebook.add(functions_frame, text="Functions")
        self.setup_functions_list(functions_frame)
        
        # Symbols tab
        symbols_frame = ttk.Frame(left_notebook)
        left_notebook.add(symbols_frame, text="Symbols")
        self.setup_symbols_list(symbols_frame)
        
        # Classes tab
        classes_frame = ttk.Frame(left_notebook)
        left_notebook.add(classes_frame, text="Classes")
        self.setup_classes_list(classes_frame)
        
        # Imports tab
        imports_frame = ttk.Frame(left_notebook)
        left_notebook.add(imports_frame, text="Imports")
        self.setup_imports_list(imports_frame)
        
        # Exports tab
        exports_frame = ttk.Frame(left_notebook)
        left_notebook.add(exports_frame, text="Exports")
        self.setup_exports_list(exports_frame)
    
    def setup_functions_list(self, parent):
        """Setup functions list view"""
        # Functions treeview
        if PAGINATION_MODULES_AVAILABLE:
            from gui.components.paginated_display import PaginatedTreeview
            self.functions_list = PaginatedTreeview(
                parent,
                columns=('address', 'type', 'signature'),
                headings=('Address', 'Type', 'Signature'),
                page_size=100
            )
            # Connect search to custom handler if needed
            # PaginatedTreeview has its own search, but we can sync with our search_var
            self.function_search_var = self.functions_list.search_var
        else:
            # Fallback treeview - add search box for non-paginated version
            search_frame = ttk.Frame(parent)
            search_frame.pack(fill=tk.X, padx=2, pady=2)
            ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=2)
            self.function_search_var = tk.StringVar()
            search_entry = ttk.Entry(search_frame, textvariable=self.function_search_var)
            search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
            search_entry.bind('<KeyRelease>', self.on_function_search)
            
            tree_frame = ttk.Frame(parent)
            tree_frame.pack(fill=tk.BOTH, expand=True)
            
            scrollbar = ttk.Scrollbar(tree_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            self.functions_list = ttk.Treeview(tree_frame, 
                                               columns=('address', 'type', 'signature'),
                                               show='tree headings',
                                               yscrollcommand=scrollbar.set)
            scrollbar.config(command=self.functions_list.yview)
            self.functions_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            
            # Configure columns
            self.functions_list.heading('#0', text='Name')
            self.functions_list.heading('address', text='Address')
            self.functions_list.heading('type', text='Type')
            self.functions_list.heading('signature', text='Signature')
            
            self.functions_list.column('#0', width=200)
            self.functions_list.column('address', width=100)
            self.functions_list.column('type', width=80)
            self.functions_list.column('signature', width=300)
        
        # Bind double-click to jump to function
        if hasattr(self.functions_list, 'bind_double_click'):
            self.functions_list.bind_double_click(self.on_function_select)
        else:
            self.functions_list.bind('<Double-1>', lambda e: self.on_function_select_tree(e))
    
    def setup_symbols_list(self, parent):
        """Setup symbols list view"""
        # Symbols treeview
        if PAGINATION_MODULES_AVAILABLE:
            from gui.components.paginated_display import PaginatedTreeview
            self.symbols_list = PaginatedTreeview(
                parent,
                columns=('type', 'address', 'size'),
                headings=('Type', 'Address', 'Size'),
                page_size=100
            )
            # Connect search to custom handler if needed
            self.symbol_search_var = self.symbols_list.search_var
        else:
            # Fallback treeview - add search box for non-paginated version
            search_frame = ttk.Frame(parent)
            search_frame.pack(fill=tk.X, padx=2, pady=2)
            ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=2)
            self.symbol_search_var = tk.StringVar()
            search_entry = ttk.Entry(search_frame, textvariable=self.symbol_search_var)
            search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
            search_entry.bind('<KeyRelease>', self.on_symbol_search)
            
            tree_frame = ttk.Frame(parent)
            tree_frame.pack(fill=tk.BOTH, expand=True)
            
            scrollbar = ttk.Scrollbar(tree_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            self.symbols_list = ttk.Treeview(tree_frame,
                                             columns=('type', 'address', 'size'),
                                             show='tree headings',
                                             yscrollcommand=scrollbar.set)
            scrollbar.config(command=self.symbols_list.yview)
            self.symbols_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            
            self.symbols_list.heading('#0', text='Name')
            self.symbols_list.heading('type', text='Type')
            self.symbols_list.heading('address', text='Address')
            self.symbols_list.heading('size', text='Size')
        
        if hasattr(self.symbols_list, 'bind_double_click'):
            self.symbols_list.bind_double_click(self.on_symbol_select)
        else:
            self.symbols_list.bind('<Double-1>', lambda e: self.on_symbol_select_tree(e))
    
    def setup_classes_list(self, parent):
        """Setup classes list view"""
        # Classes treeview
        if PAGINATION_MODULES_AVAILABLE:
            from gui.components.paginated_display import PaginatedTreeview
            self.classes_list = PaginatedTreeview(
                parent,
                columns=('size', 'methods', 'members'),
                headings=('Size', 'Methods', 'Members'),
                page_size=50
            )
            # Connect search to custom handler if needed
            self.class_search_var = self.classes_list.search_var
        else:
            # Fallback treeview - add search box for non-paginated version
            search_frame = ttk.Frame(parent)
            search_frame.pack(fill=tk.X, padx=2, pady=2)
            ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=2)
            self.class_search_var = tk.StringVar()
            search_entry = ttk.Entry(search_frame, textvariable=self.class_search_var)
            search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2)
            search_entry.bind('<KeyRelease>', self.on_class_search)
            
            tree_frame = ttk.Frame(parent)
            tree_frame.pack(fill=tk.BOTH, expand=True)
            
            scrollbar = ttk.Scrollbar(tree_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            self.classes_list = ttk.Treeview(tree_frame,
                                             columns=('size', 'methods', 'members'),
                                             show='tree headings',
                                             yscrollcommand=scrollbar.set)
            scrollbar.config(command=self.classes_list.yview)
            self.classes_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            
            self.classes_list.heading('#0', text='Name')
            self.classes_list.heading('size', text='Size')
            self.classes_list.heading('methods', text='Methods')
            self.classes_list.heading('members', text='Members')
        
        if hasattr(self.classes_list, 'bind_double_click'):
            self.classes_list.bind_double_click(self.on_class_select)
        else:
            self.classes_list.bind('<Double-1>', lambda e: self.on_class_select_tree(e))
    
    def setup_imports_list(self, parent):
        """Setup imports list view"""
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.imports_list = ttk.Treeview(tree_frame,
                                         columns=('address', 'library'),
                                         show='tree headings',
                                         yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.imports_list.yview)
        self.imports_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.imports_list.heading('#0', text='Function')
        self.imports_list.heading('address', text='Address')
        self.imports_list.heading('library', text='Library')
    
    def setup_exports_list(self, parent):
        """Setup exports list view"""
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.exports_list = ttk.Treeview(tree_frame,
                                         columns=('address', 'ordinal'),
                                         show='tree headings',
                                         yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.exports_list.yview)
        self.exports_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.exports_list.heading('#0', text='Function')
        self.exports_list.heading('address', text='Address')
        self.exports_list.heading('ordinal', text='Ordinal')
    
    def setup_center_main_view(self, parent):
        """Setup center main view - IDA main disassembly view style"""
        # This will be the main disassembly/code view
        self.display_manager.setup_main_view(parent)
    
    def setup_right_info_panel(self, parent):
        """Setup right info panel - IDA right panel style"""
        # Create notebook for different info views
        info_notebook = ttk.Notebook(parent)
        info_notebook.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        # Function Info tab
        func_info_frame = ttk.Frame(info_notebook)
        info_notebook.add(func_info_frame, text="Function Info")
        self.setup_function_info_panel(func_info_frame)
        
        # Xrefs tab
        xrefs_frame = ttk.Frame(info_notebook)
        info_notebook.add(xrefs_frame, text="Xrefs")
        self.setup_xrefs_panel(xrefs_frame)
        
        # Strings tab
        strings_frame = ttk.Frame(info_notebook)
        info_notebook.add(strings_frame, text="Strings")
        self.setup_strings_panel(strings_frame)
        
        # Segments tab
        segments_frame = ttk.Frame(info_notebook)
        info_notebook.add(segments_frame, text="Segments")
        self.setup_segments_panel(segments_frame)
        
        # File Info tab
        file_info_frame = ttk.Frame(info_notebook)
        info_notebook.add(file_info_frame, text="File Info")
        self.setup_file_info_panel(file_info_frame)
    
    def setup_function_info_panel(self, parent):
        """Setup function information panel"""
        from tkinter import scrolledtext
        self.function_info_text = scrolledtext.ScrolledText(parent, 
                                                           font=("Consolas", 9),
                                                           state=tk.DISABLED,
                                                           wrap=tk.WORD)
        self.function_info_text.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
    
    def setup_xrefs_panel(self, parent):
        """Setup cross-references panel"""
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.xrefs_tree = ttk.Treeview(tree_frame,
                                       columns=('address', 'type'),
                                       show='tree headings',
                                       yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.xrefs_tree.yview)
        self.xrefs_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.xrefs_tree.heading('#0', text='Reference')
        self.xrefs_tree.heading('address', text='Address')
        self.xrefs_tree.heading('type', text='Type')
    
    def setup_strings_panel(self, parent):
        """Setup strings panel"""
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.strings_tree = ttk.Treeview(tree_frame,
                                         columns=('address', 'length'),
                                         show='tree headings',
                                         yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.strings_tree.yview)
        self.strings_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.strings_tree.heading('#0', text='String')
        self.strings_tree.heading('address', text='Address')
        self.strings_tree.heading('length', text='Length')
    
    def setup_segments_panel(self, parent):
        """Setup segments/sections panel"""
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.segments_tree = ttk.Treeview(tree_frame,
                                          columns=('address', 'size', 'flags'),
                                          show='tree headings',
                                          yscrollcommand=scrollbar.set)
        scrollbar.config(command=self.segments_tree.yview)
        self.segments_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.segments_tree.heading('#0', text='Name')
        self.segments_tree.heading('address', text='Address')
        self.segments_tree.heading('size', text='Size')
        self.segments_tree.heading('flags', text='Flags')
    
    def setup_file_info_panel(self, parent):
        """Setup file information panel"""
        from tkinter import scrolledtext
        self.file_info_text = scrolledtext.ScrolledText(parent,
                                                        font=("Consolas", 9),
                                                        state=tk.DISABLED,
                                                        wrap=tk.WORD)
        self.file_info_text.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
    
    def setup_status_bar(self, parent):
        """Setup status bar at bottom"""
        self.status_bar = ttk.Frame(parent)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        
        # Left side - status message
        self.status_label = ttk.Label(self.status_bar, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=2, pady=1)
        
        # Right side - file info
        self.status_file_label = ttk.Label(self.status_bar, text="", relief=tk.SUNKEN, anchor=tk.E)
        self.status_file_label.pack(side=tk.RIGHT, padx=2, pady=1)
    
    def update_status(self, message):
        """Update status label"""
        if hasattr(self, 'status_label'):
            self.status_label.config(text=message)
        if hasattr(self, 'status_bar') and hasattr(self.status_bar, 'config'):
            # status_bar is now a frame, update the label inside it
            for widget in self.status_bar.winfo_children():
                if isinstance(widget, ttk.Label):
                    widget.config(text=message)
                    break
        self.root.update_idletasks()
    
    def on_function_search(self, event=None):
        """Handle function search"""
        query = self.function_search_var.get().lower()
        if not query:
            # Show all functions
            if hasattr(self, 'current_functions') and self.current_functions:
                self.update_functions_list(self.current_functions)
        else:
            # Filter functions
            filtered = [f for f in self.current_functions 
                       if query in getattr(f, 'name', '').lower() or 
                          query in getattr(f, 'actual_name', '').lower()]
            self.update_functions_list(filtered)
    
    def on_symbol_search(self, event=None):
        """Handle symbol search"""
        query = self.symbol_search_var.get().lower()
        if not query:
            if hasattr(self, 'current_symbols') and self.current_symbols:
                self.update_symbols_list(self.current_symbols)
        else:
            filtered = [s for s in self.current_symbols
                       if query in (s.get('name', '') if isinstance(s, dict) else getattr(s, 'name', '')).lower()]
            self.update_symbols_list(filtered)
    
    def on_class_search(self, event=None):
        """Handle class search"""
        query = self.class_search_var.get().lower()
        if not query:
            if hasattr(self, 'current_classes') and self.current_classes:
                self.update_classes_list(self.current_classes)
        else:
            filtered = [c for c in self.current_classes
                       if query in getattr(c, 'name', '').lower() or
                          query in getattr(c, 'actual_name', '').lower()]
            self.update_classes_list(filtered)
    
    def update_functions_list(self, functions):
        """Update functions list display"""
        if not hasattr(self, 'functions_list'):
            return
        
        # Check if using PaginatedTreeview
        if hasattr(self.functions_list, 'set_data'):
            # Use paginated treeview's set_data method
            def format_function(func):
                name = getattr(func, 'actual_name', getattr(func, 'name', 'unknown'))
                address = f"0x{func.address:x}" if hasattr(func, 'address') and func.address else "N/A"
                func_type = getattr(func, 'function_type', type('obj', (object,), {'value': 'unknown'})).value
                signature = getattr(func, 'full_signature', '')
                return (name, (address, func_type, signature))
            
            self.functions_list.set_data(functions, format_function)
        else:
            # Fallback for regular treeview
            tree = self.functions_list
            for item in tree.get_children():
                tree.delete(item)
            
            # Add functions
            for func in functions:
                name = getattr(func, 'actual_name', getattr(func, 'name', 'unknown'))
                address = f"0x{func.address:x}" if hasattr(func, 'address') and func.address else "N/A"
                func_type = getattr(func, 'function_type', type('obj', (object,), {'value': 'unknown'})).value
                signature = getattr(func, 'full_signature', '')
                
                tree.insert('', 'end', text=name, values=(address, func_type, signature), tags=(func,))
    
    def update_symbols_list(self, symbols):
        """Update symbols list display"""
        if not hasattr(self, 'symbols_list'):
            return
        
        if not symbols:
            symbols = []
        
        # Check if using PaginatedTreeview
        if hasattr(self.symbols_list, 'set_data'):
            # Use paginated treeview's set_data method
            def format_symbol(symbol):
                try:
                    if isinstance(symbol, dict):
                        name = symbol.get('name', 'unknown')
                        sym_type = symbol.get('type', 'unknown')
                        address = symbol.get('address', 'N/A')
                        if address != 'N/A' and isinstance(address, (int, int)):
                            address = f"0x{address:x}"
                        size = str(symbol.get('size', 0))
                        return (name, (sym_type, address, size))
                    else:
                        # It's a FunctionInfo or ClassInfo object
                        name = getattr(symbol, 'actual_name', getattr(symbol, 'name', 'unknown'))
                        # Determine type
                        from core.types import FunctionInfo, ClassInfo
                        if isinstance(symbol, FunctionInfo):
                            sym_type = 'function'
                        elif isinstance(symbol, ClassInfo):
                            sym_type = 'class'
                        else:
                            sym_type = 'unknown'
                        
                        address = f"0x{symbol.address:x}" if hasattr(symbol, 'address') and symbol.address else 'N/A'
                        size = str(getattr(symbol, 'size', 0))
                        return (name, (sym_type, address, size))
                except Exception as e:
                    import logging
                    logging.debug(f"Error formatting symbol: {e}")
                    return ('unknown', ('unknown', 'N/A', '0'))
            
            self.symbols_list.set_data(symbols, format_symbol)
        else:
            # Fallback for regular treeview
            tree = self.symbols_list
            for item in tree.get_children():
                tree.delete(item)
            
            for symbol in symbols:
                try:
                    if isinstance(symbol, dict):
                        name = symbol.get('name', 'unknown')
                        sym_type = symbol.get('type', 'unknown')
                        address = symbol.get('address', 'N/A')
                        if address != 'N/A' and isinstance(address, (int, int)):
                            address = f"0x{address:x}"
                        size = str(symbol.get('size', 0))
                        obj = symbol.get('object')
                        # Store the object in tags for later use
                        tree.insert('', 'end', text=name, values=(sym_type, address, size), tags=(symbol,))
                    else:
                        # It's a FunctionInfo or ClassInfo object
                        name = getattr(symbol, 'actual_name', getattr(symbol, 'name', 'unknown'))
                        # Determine type
                        from core.types import FunctionInfo, ClassInfo
                        if isinstance(symbol, FunctionInfo):
                            sym_type = 'function'
                        elif isinstance(symbol, ClassInfo):
                            sym_type = 'class'
                        else:
                            sym_type = 'unknown'
                        
                        address = f"0x{symbol.address:x}" if hasattr(symbol, 'address') and symbol.address else 'N/A'
                        size = str(getattr(symbol, 'size', 0))
                        
                        # Create a dict representation for consistency
                        symbol_dict = {
                            'name': name,
                            'type': sym_type,
                            'address': symbol.address if hasattr(symbol, 'address') else None,
                            'size': getattr(symbol, 'size', 0),
                            'object': symbol
                        }
                        tree.insert('', 'end', text=name, values=(sym_type, address, size), tags=(symbol_dict,))
                except Exception as e:
                    # Skip symbols that cause errors
                    import logging
                    logging.debug(f"Error adding symbol to list: {e}")
                    continue
    
    def update_classes_list(self, classes):
        """Update classes list display"""
        if not hasattr(self, 'classes_list'):
            return
        
        # Check if using PaginatedTreeview
        if hasattr(self.classes_list, 'set_data'):
            # Use paginated treeview's set_data method
            def format_class(cls):
                name = getattr(cls, 'actual_name', getattr(cls, 'name', 'unknown'))
                size = str(getattr(cls, 'size', 0))
                methods = str(len(getattr(cls, 'methods', [])))
                members = str(len(getattr(cls, 'member_variables', [])))
                return (name, (size, methods, members))
            
            self.classes_list.set_data(classes, format_class)
        else:
            # Fallback for regular treeview
            tree = self.classes_list
            for item in tree.get_children():
                tree.delete(item)
            
            for cls in classes:
                name = getattr(cls, 'actual_name', getattr(cls, 'name', 'unknown'))
                size = str(getattr(cls, 'size', 0))
                methods = str(len(getattr(cls, 'methods', [])))
                members = str(len(getattr(cls, 'member_variables', [])))
                
                tree.insert('', 'end', text=name, values=(size, methods, members), tags=(cls,))
    
    def on_function_select(self, func):
        """Handle function selection - jump to function in disassembly"""
        # Handle both direct function objects and items from PaginatedTreeview
        if func is None:
            return
        
        # If using PaginatedTreeview, func is already the actual object
        if hasattr(func, 'address') and func.address:
            # Jump to function address in disassembly view
            self.display_manager.jump_to_address(func.address)
            # Update function info panel
            self.update_function_info(func)
    
    def on_function_select_tree(self, event):
        """Handle function selection from treeview"""
        # Check if using PaginatedTreeview
        if hasattr(self.functions_list, 'get_selection'):
            func = self.functions_list.get_selection()
            if func:
                self.on_function_select(func)
        else:
            # Fallback for regular treeview
            selection = self.functions_list.selection()
            if selection:
                item = self.functions_list.item(selection[0])
                tags = item.get('tags', [])
                if tags:
                    self.on_function_select(tags[0])
    
    def on_symbol_select(self, symbol):
        """Handle symbol selection"""
        if symbol is None:
            return
        
        # Handle both dict and object types
        if isinstance(symbol, dict):
            obj = symbol.get('object')
            if obj:
                if symbol.get('type') == 'function':
                    self.on_function_select(obj)
                elif symbol.get('type') == 'class':
                    self.on_class_select(obj)
        else:
            # Direct object from PaginatedTreeview
            if hasattr(symbol, 'address'):
                # It's a function
                self.on_function_select(symbol)
            elif hasattr(symbol, 'name'):
                # It's a class
                self.on_class_select(symbol)
    
    def on_symbol_select_tree(self, event):
        """Handle symbol selection from treeview"""
        # Check if using PaginatedTreeview
        if hasattr(self.symbols_list, 'get_selection'):
            symbol = self.symbols_list.get_selection()
            if symbol:
                self.on_symbol_select(symbol)
        else:
            # Fallback for regular treeview
            selection = self.symbols_list.selection()
            if selection:
                item = self.symbols_list.item(selection[0])
                tags = item.get('tags', [])
                if tags:
                    self.on_symbol_select(tags[0])
    
    def on_class_select(self, cls):
        """Handle class selection"""
        if cls is None:
            return
        
        # Update function info panel with class info
        self.update_class_info(cls)
    
    def on_class_select_tree(self, event):
        """Handle class selection from treeview"""
        # Check if using PaginatedTreeview
        if hasattr(self.classes_list, 'get_selection'):
            cls = self.classes_list.get_selection()
            if cls:
                self.on_class_select(cls)
        else:
            # Fallback for regular treeview
            selection = self.classes_list.selection()
            if selection:
                item = self.classes_list.item(selection[0])
                tags = item.get('tags', [])
                if tags:
                    self.on_class_select(tags[0])
    
    def update_function_info(self, func):
        """Update function info panel"""
        if not hasattr(self, 'function_info_text'):
            return
        
        self.function_info_text.config(state=tk.NORMAL)
        self.function_info_text.delete(1.0, tk.END)
        
        info_lines = []
        info_lines.append(f"Function: {getattr(func, 'actual_name', getattr(func, 'name', 'unknown'))}")
        info_lines.append(f"Address: 0x{func.address:x}" if hasattr(func, 'address') and func.address else "Address: N/A")
        info_lines.append(f"Size: {getattr(func, 'size', 0)} bytes")
        info_lines.append(f"Type: {getattr(func, 'function_type', type('obj', (object,), {'value': 'unknown'})).value}")
        info_lines.append(f"Signature: {getattr(func, 'full_signature', 'N/A')}")
        info_lines.append("")
        
        if hasattr(func, 'class_name') and func.class_name:
            info_lines.append(f"Class: {func.class_name}")
        if hasattr(func, 'namespace') and func.namespace:
            info_lines.append(f"Namespace: {func.namespace}")
        if hasattr(func, 'parameters') and func.parameters:
            info_lines.append(f"Parameters: {len(func.parameters)}")
            for i, param in enumerate(func.parameters):
                param_type = getattr(param, 'data_type', type('obj', (object,), {'value': 'unknown'})).value
                param_name = getattr(param, 'name', f'param{i+1}')
                info_lines.append(f"  {i+1}. {param_type} {param_name}")
        
        self.function_info_text.insert(1.0, '\n'.join(info_lines))
        self.function_info_text.config(state=tk.DISABLED)
    
    def update_class_info(self, cls):
        """Update class info in function info panel"""
        if not hasattr(self, 'function_info_text'):
            return
        
        self.function_info_text.config(state=tk.NORMAL)
        self.function_info_text.delete(1.0, tk.END)
        
        info_lines = []
        info_lines.append(f"Class: {getattr(cls, 'actual_name', getattr(cls, 'name', 'unknown'))}")
        info_lines.append(f"Size: {getattr(cls, 'size', 0)} bytes")
        if hasattr(cls, 'namespace') and cls.namespace:
            info_lines.append(f"Namespace: {cls.namespace}")
        if hasattr(cls, 'base_classes') and cls.base_classes:
            info_lines.append(f"Base Classes: {', '.join(cls.base_classes)}")
        info_lines.append("")
        info_lines.append(f"Methods: {len(getattr(cls, 'methods', []))}")
        info_lines.append(f"Members: {len(getattr(cls, 'member_variables', []))}")
        
        self.function_info_text.insert(1.0, '\n'.join(info_lines))
        self.function_info_text.config(state=tk.DISABLED)
    
    def clear_all_content(self):
        """Clear all displayed content"""
        self.display_manager.clear_all_content()
        
        # Clear file info panel if it exists
        if hasattr(self, 'file_info_text'):
            self.file_info_text.config(state=tk.NORMAL)
            self.file_info_text.delete(1.0, tk.END)
            self.file_info_text.config(state=tk.DISABLED)
        
        # Clear function info panel if it exists
        if hasattr(self, 'function_info_text'):
            self.function_info_text.config(state=tk.NORMAL)
            self.function_info_text.delete(1.0, tk.END)
            self.function_info_text.config(state=tk.DISABLED)
        
        # Clear lists
        if hasattr(self, 'functions_list'):
            tree = self.functions_list.tree if hasattr(self.functions_list, 'tree') else self.functions_list
            for item in tree.get_children():
                tree.delete(item)
        
        if hasattr(self, 'symbols_list'):
            tree = self.symbols_list.tree if hasattr(self.symbols_list, 'tree') else self.symbols_list
            for item in tree.get_children():
                tree.delete(item)
        
        if hasattr(self, 'classes_list'):
            tree = self.classes_list.tree if hasattr(self.classes_list, 'tree') else self.classes_list
            for item in tree.get_children():
                tree.delete(item)
        
        # Reset data
        self.current_assembly = None
        self.current_functions = []
        self.current_classes = []
        self.current_symbols = []


def gui_main():
    """Main entry point for the GUI application"""
    try:
        root = tk.Tk()
        
        # Try to set window icon
        try:
            root.iconbitmap(default="icon.ico")
        except:
            pass
        
        app = DecompilerGUI(root)
        
        # Center the window
        root.update_idletasks()
        x = (root.winfo_screenwidth() // 2) - (root.winfo_width() // 2)
        y = (root.winfo_screenheight() // 2) - (root.winfo_height() // 2)
        root.geometry(f"+{x}+{y}")
        
        # Show startup message
        if not CORE_MODULES_AVAILABLE:
            messagebox.showinfo("Demo Mode", 
                              "GUI is running in demo mode.\n\n"
                              "Install the core decompiler modules for full functionality:\n"
                              "- pip install capstone pefile pyelftools\n\n"
                              "The modular GUI structure is working correctly!")
        
        root.mainloop()
        
    except Exception as e:
        print(f"Failed to start GUI: {e}")
        import traceback
        traceback.print_exc()
        print("Please make sure tkinter is properly installed.")


if __name__ == "__main__":
    gui_main()