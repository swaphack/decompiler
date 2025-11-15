#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Class Details Dialog
===================

Enhanced dialog for displaying detailed class information including C++ class definition generation.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
from .function_details import FunctionDetailsDialog


class ClassDetailsDialog:
    """Enhanced class details dialog with C++ class definition generation"""
    
    def __init__(self, parent, cls, details, decompiler):
        self.parent = parent
        self.cls = cls
        self.details = details
        self.decompiler = decompiler
        self.popup = None
    
    def show(self):
        """Show the class details dialog"""
        self.popup = tk.Toplevel(self.parent)
        self.popup.title(f"Class Details: {self.cls.actual_name}")
        self.popup.geometry("1200x900")
        self.popup.minsize(800, 600)
        
        # Create notebook for different sections
        notebook = ttk.Notebook(self.popup)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Basic info tab
        self._create_basic_info_tab(notebook)
        
        # Member Variables tab
        self._create_member_variables_tab(notebook)
        
        # Methods tab
        self._create_methods_tab(notebook)
        
        # Class Definition tab - Generate C++ class definition
        self._create_cpp_definition_tab(notebook)
        
        # Inheritance Tree tab
        self._create_inheritance_tab(notebook)
    
    def _create_basic_info_tab(self, notebook):
        """Create the basic information tab"""
        basic_frame = ttk.Frame(notebook)
        notebook.add(basic_frame, text="Basic Info")
        
        basic_text = scrolledtext.ScrolledText(basic_frame, wrap=tk.WORD, font=("Consolas", 10))
        basic_text.pack(fill=tk.BOTH, expand=True)
        
        basic_info = f"""Class Details
=============

Name: {self.cls.name}
Actual Name: {self.cls.actual_name}
Full Name: {self.cls.full_name}
Mangled Name: {self.cls.mangled_name}

Location:
  Namespace: {self.cls.namespace or 'Global'}

Properties:
  Size: {self.cls.size} bytes
  Template Class: {self.cls.is_template}
  Abstract Class: {self.cls.is_abstract}
  Access Level: {self.cls.access_level}

Statistics:
  Methods: {len(self.cls.methods)} total
  - Constructors: {self.cls.constructor_count}
  - Destructors: {self.cls.destructor_count}
  - Virtual Methods: {self.cls.virtual_method_count}
  Member Variables: {len(self.cls.member_variables)}

Inheritance:
  Base Classes: {', '.join(self.cls.base_classes) if self.cls.base_classes else 'None'}
  Derived Classes: {', '.join(self.cls.derived_classes) if self.cls.derived_classes else 'None'}

Template Information:
  Is Template: {self.cls.is_template}
  Template Parameters: {', '.join(self.cls.template_parameters) if self.cls.template_parameters else 'None'}

Virtual Table:
  Address: {f'0x{self.cls.virtual_table_address:x}' if self.cls.virtual_table_address else 'Not available'}
"""
        
        basic_text.insert(1.0, basic_info)
        basic_text.config(state=tk.DISABLED)
    
    def _create_member_variables_tab(self, notebook):
        """Create the member variables tab"""
        members_frame = ttk.Frame(notebook)
        notebook.add(members_frame, text="Member Variables")
        
        # Create treeview for member variables
        members_tree_frame = ttk.Frame(members_frame)
        members_tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        members_tree = ttk.Treeview(members_tree_frame, 
                                   columns=('type', 'offset', 'size', 'access', 'properties'),
                                   show='tree headings')
        
        # Configure columns
        members_tree.heading('#0', text='Name')
        members_tree.heading('type', text='Type')
        members_tree.heading('offset', text='Offset')
        members_tree.heading('size', text='Size')
        members_tree.heading('access', text='Access')
        members_tree.heading('properties', text='Properties')
        
        members_tree.column('#0', width=150)
        members_tree.column('type', width=120)
        members_tree.column('offset', width=80)
        members_tree.column('size', width=60)
        members_tree.column('access', width=80)
        members_tree.column('properties', width=100)
        
        # Add member variables
        for member in self.cls.member_variables:
            properties = []
            if member.is_static:
                properties.append('static')
            if member.is_const:
                properties.append('const')
            
            members_tree.insert('', 'end',
                              text=member.name,
                              values=(member.data_type.value,
                                    f'0x{member.offset:x}' if member.offset else 'N/A',
                                    f'{member.size}B' if member.size else 'N/A',
                                    member.access_level,
                                    ', '.join(properties) if properties else '-'))
        
        # Add scrollbars
        members_v_scroll = ttk.Scrollbar(members_tree_frame, orient=tk.VERTICAL, command=members_tree.yview)
        members_h_scroll = ttk.Scrollbar(members_tree_frame, orient=tk.HORIZONTAL, command=members_tree.xview)
        members_tree.configure(yscrollcommand=members_v_scroll.set, xscrollcommand=members_h_scroll.set)
        
        members_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        members_v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        members_h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
    
    def _create_methods_tab(self, notebook):
        """Create the methods tab"""
        methods_frame = ttk.Frame(notebook)
        notebook.add(methods_frame, text="Methods")
        
        # Create treeview for methods
        methods_tree_frame = ttk.Frame(methods_frame)
        methods_tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        methods_tree = ttk.Treeview(methods_tree_frame,
                                   columns=('signature', 'address', 'type', 'params'),
                                   show='tree headings')
        
        # Configure columns
        methods_tree.heading('#0', text='Method Name')
        methods_tree.heading('signature', text='Return Type')
        methods_tree.heading('address', text='Address')
        methods_tree.heading('type', text='Type')
        methods_tree.heading('params', text='Parameters')
        
        methods_tree.column('#0', width=200)
        methods_tree.column('signature', width=120)
        methods_tree.column('address', width=100)
        methods_tree.column('type', width=100)
        methods_tree.column('params', width=200)
        
        # Add methods
        for method in self.cls.methods:
            param_str = ', '.join([f"{p.type_string or p.data_type.value} {p.name}" for p in method.parameters[:3]])
            if len(method.parameters) > 3:
                param_str += "..."
            
            methods_tree.insert('', 'end',
                              text=method.actual_name,
                              values=(method.return_type.value,
                                    f'0x{method.address:x}' if method.address else 'N/A',
                                    method.function_type.value,
                                    param_str if param_str else 'void'))
        
        # Add scrollbars for methods
        methods_v_scroll = ttk.Scrollbar(methods_tree_frame, orient=tk.VERTICAL, command=methods_tree.yview)
        methods_h_scroll = ttk.Scrollbar(methods_tree_frame, orient=tk.HORIZONTAL, command=methods_tree.xview)
        methods_tree.configure(yscrollcommand=methods_v_scroll.set, xscrollcommand=methods_h_scroll.set)
        
        methods_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        methods_v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        methods_h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Double-click to view method details
        def on_method_double_click(event):
            selection = methods_tree.selection()
            if selection:
                item = methods_tree.item(selection[0])
                method_name = item['text']
                # Find the method object
                for method in self.cls.methods:
                    if method.actual_name == method_name:
                        details = self.decompiler.get_function_details(method.name)
                        dialog = FunctionDetailsDialog(self.popup, method, details, self.decompiler)
                        dialog.show()
                        break
        
        methods_tree.bind('<Double-1>', on_method_double_click)
    
    def _create_cpp_definition_tab(self, notebook):
        """Create the C++ class definition tab"""
        definition_frame = ttk.Frame(notebook)
        notebook.add(definition_frame, text="C++ Definition")
        
        definition_text = scrolledtext.ScrolledText(definition_frame, wrap=tk.NONE, font=("Consolas", 10))
        definition_text.pack(fill=tk.BOTH, expand=True)
        
        # Generate C++ class definition
        cpp_definition = self._generate_class_cpp_definition()
        definition_text.insert(1.0, cpp_definition)
        definition_text.config(state=tk.DISABLED)
    
    def _create_inheritance_tab(self, notebook):
        """Create the inheritance tree tab"""
        inheritance_frame = ttk.Frame(notebook)
        notebook.add(inheritance_frame, text="Inheritance Tree")
        
        inheritance_text = scrolledtext.ScrolledText(inheritance_frame, wrap=tk.WORD, font=("Consolas", 10))
        inheritance_text.pack(fill=tk.BOTH, expand=True)
        
        inheritance_info = self._generate_inheritance_tree_display()
        inheritance_text.insert(1.0, inheritance_info)
        inheritance_text.config(state=tk.DISABLED)
    
    def _generate_class_cpp_definition(self):
        """Generate C++ class definition"""
        try:
            lines = []
            
            # Header comment
            lines.append("/*")
            lines.append(f" * Class: {self.cls.actual_name}")
            lines.append(f" * Full Name: {self.cls.full_name}")
            lines.append(f" * Size: {self.cls.size} bytes")
            lines.append(f" * Namespace: {self.cls.namespace or 'Global'}")
            lines.append(" */")
            lines.append("")
            
            # Namespace
            if self.cls.namespace:
                lines.append(f"namespace {self.cls.namespace} {{")
                lines.append("")
            
            # Class declaration
            class_line = "class"
            if self.cls.is_template and self.cls.template_parameters:
                template_params = ", ".join([f"typename {param}" for param in self.cls.template_parameters])
                lines.append(f"template<{template_params}>")
            
            class_line += f" {self.cls.actual_name}"
            
            # Inheritance
            if self.cls.base_classes:
                inheritance = ", ".join([f"public {base}" for base in self.cls.base_classes])
                class_line += f" : {inheritance}"
            
            lines.append(class_line)
            lines.append("{")
            
            # Access levels and members
            access_sections = {'public': [], 'protected': [], 'private': []}
            
            # Add member variables
            for member in self.cls.member_variables:
                member_line = ""
                if member.is_static:
                    member_line += "static "
                if member.is_const:
                    member_line += "const "
                
                member_type = member.data_type.value
                member_line += f"{member_type} {member.name};"
                
                if member.offset:
                    member_line += f"  // Offset: 0x{member.offset:x}"
                
                access_sections[member.access_level].append(member_line)
            
            # Add methods by access level
            for method in self.cls.methods:
                method_line = ""
                
                if method.function_type.value == 'virtual':
                    method_line += "virtual "
                elif method.function_type.value == 'static':
                    method_line += "static "
                
                if method.function_type.value == 'constructor':
                    method_line += method.actual_name
                elif method.function_type.value == 'destructor':
                    virtual_prefix = "virtual " if self.cls.virtual_method_count > 0 else ""
                    method_line = f"{virtual_prefix}~{self.cls.actual_name}"
                else:
                    return_type = method.return_type.value if method.return_type.value != 'unknown' else 'void'
                    method_line += f"{return_type} {method.actual_name}"
                
                # Parameters
                params = []
                for param in method.parameters:
                    params.append(f"{param.data_type_string()} {param.name}")
                
                param_str = ", ".join(params) if params else ""
                method_line += f"({param_str});"
                
                if method.address:
                    method_line += f"  // @ 0x{method.address:x}"
                
                # Assume public for now (could be enhanced with access level detection)
                access_sections['public'].append(method_line)
            
            # Output sections
            for access_level in ['public', 'protected', 'private']:
                if access_sections[access_level]:
                    lines.append(f"{access_level}:")
                    for item in access_sections[access_level]:
                        lines.append(f"    {item}")
                    lines.append("")
            
            lines.append("};")
            
            # Close namespace
            if self.cls.namespace:
                lines.append("")
                lines.append(f"}} // namespace {self.cls.namespace}")
            
            return "\n".join(lines)
            
        except Exception as e:
            return f"Error generating class definition: {e}"
    
    def _generate_inheritance_tree_display(self):
        """Generate inheritance tree display"""
        try:
            lines = []
            lines.append(f"Inheritance Tree for {self.cls.actual_name}")
            lines.append("=" * 50)
            lines.append("")
            
            # Base classes (parents)
            if self.cls.base_classes:
                lines.append("Base Classes (inherits from):")
                for base in self.cls.base_classes:
                    lines.append(f"   {base}")
                lines.append("")
            
            # Current class
            lines.append("Current Class:")
            lines.append(f"   {self.cls.actual_name}")
            if self.cls.is_template:
                lines.append(f"    Template: {', '.join(self.cls.template_parameters)}")
            if self.cls.is_abstract:
                lines.append("    Abstract: Yes")
            lines.append("")
            
            # Derived classes (children)
            if self.cls.derived_classes:
                lines.append("Derived Classes (children):")
                for derived in self.cls.derived_classes:
                    lines.append(f"   {derived}")
                lines.append("")
            
            # Virtual table information
            if self.cls.virtual_table_address:
                lines.append("Virtual Table:")
                lines.append(f"  Address: 0x{self.cls.virtual_table_address:x}")
                lines.append(f"  Virtual Methods: {self.cls.virtual_method_count}")
                lines.append("")
            
            # Summary
            lines.append("Summary:")
            lines.append(f"  Total Methods: {len(self.cls.methods)}")
            lines.append(f"  Constructor Count: {self.cls.constructor_count}")
            lines.append(f"  Destructor Count: {self.cls.destructor_count}")
            lines.append(f"  Virtual Methods: {self.cls.virtual_method_count}")
            lines.append(f"  Member Variables: {len(self.cls.member_variables)}")
            lines.append(f"  Class Size: {self.cls.size} bytes")
            
            return "\n".join(lines)
            
        except Exception as e:
            return f"Error generating inheritance tree: {e}"