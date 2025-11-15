#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Paginated Display Components
===========================

Provides paginated display functionality for large datasets in the GUI.
"""

import tkinter as tk
from tkinter import ttk
from typing import List, Callable, Any, Optional
import math


class PaginatedTreeview:
    """A treeview with pagination support"""
    
    def __init__(self, parent, columns, headings, page_size=50):
        self.parent = parent
        self.columns = columns
        self.headings = headings
        self.page_size = page_size
        self.current_page = 0
        self.total_pages = 0
        self.all_data = []
        self.filtered_data = []
        self.filter_func = None
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the paginated treeview UI"""
        # Main frame
        self.main_frame = ttk.Frame(self.parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Control frame at top
        self.control_frame = ttk.Frame(self.main_frame)
        self.control_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Search frame
        search_frame = ttk.Frame(self.control_frame)
        search_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        ttk.Label(search_frame, text="Filter:").pack(side=tk.LEFT, padx=2)
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=2)
        self.search_entry.bind('<KeyRelease>', self.on_search)
        
        ttk.Button(search_frame, text="Clear", command=self.clear_filter).pack(side=tk.LEFT, padx=2)
        
        # Page size frame
        page_frame = ttk.Frame(self.control_frame)
        page_frame.pack(side=tk.RIGHT)
        
        ttk.Label(page_frame, text="Per page:").pack(side=tk.LEFT, padx=2)
        self.page_size_var = tk.StringVar(value=str(self.page_size))
        page_size_combo = ttk.Combobox(page_frame, textvariable=self.page_size_var, 
                                      values=['25', '50', '100', '200'], width=8)
        page_size_combo.pack(side=tk.LEFT, padx=2)
        page_size_combo.bind('<<ComboboxSelected>>', self.on_page_size_change)
        
        # Treeview frame
        tree_frame = ttk.Frame(self.main_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create treeview
        self.tree = ttk.Treeview(tree_frame, columns=self.columns, show='tree headings')
        
        # Setup columns
        self.tree.heading('#0', text='Name')
        self.tree.column('#0', width=250)
        
        for i, (col, heading) in enumerate(zip(self.columns, self.headings)):
            self.tree.heading(col, text=heading)
            # Auto-adjust column widths
            if 'address' in col.lower():
                self.tree.column(col, width=120)
            elif 'size' in col.lower():
                self.tree.column(col, width=80)
            elif 'type' in col.lower():
                self.tree.column(col, width=100)
            else:
                self.tree.column(col, width=150)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview and scrollbars
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Pagination frame
        self.pagination_frame = ttk.Frame(self.main_frame)
        self.pagination_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Page info
        self.page_info_var = tk.StringVar()
        self.page_info_label = ttk.Label(self.pagination_frame, textvariable=self.page_info_var)
        self.page_info_label.pack(side=tk.LEFT)
        
        # Page buttons
        button_frame = ttk.Frame(self.pagination_frame)
        button_frame.pack(side=tk.RIGHT)
        
        self.first_btn = ttk.Button(button_frame, text="<<", command=self.first_page, width=4)
        self.first_btn.pack(side=tk.LEFT, padx=1)
        
        self.prev_btn = ttk.Button(button_frame, text="<", command=self.prev_page, width=4)
        self.prev_btn.pack(side=tk.LEFT, padx=1)
        
        self.page_entry_var = tk.StringVar()
        self.page_entry = ttk.Entry(button_frame, textvariable=self.page_entry_var, width=8)
        self.page_entry.pack(side=tk.LEFT, padx=2)
        self.page_entry.bind('<Return>', self.goto_page)
        
        self.next_btn = ttk.Button(button_frame, text=">", command=self.next_page, width=4)
        self.next_btn.pack(side=tk.LEFT, padx=1)
        
        self.last_btn = ttk.Button(button_frame, text=">>", command=self.last_page, width=4)
        self.last_btn.pack(side=tk.LEFT, padx=1)
        
        # Status label
        self.status_var = tk.StringVar()
        self.status_label = ttk.Label(self.pagination_frame, textvariable=self.status_var)
        self.status_label.pack(side=tk.RIGHT, padx=10)
    
    def set_data(self, data: List[Any], data_formatter: Callable[[Any], tuple] = None):
        """Set the data to display"""
        self.all_data = data
        self.data_formatter = data_formatter or self._default_formatter
        self.apply_filter()
    
    def _default_formatter(self, item: Any) -> tuple:
        """Default data formatter"""
        if hasattr(item, 'name'):
            return (item.name, str(item))
        return (str(item), "")
    
    def apply_filter(self):
        """Apply current filter to data"""
        if self.filter_func:
            self.filtered_data = [item for item in self.all_data if self.filter_func(item)]
        else:
            search_term = self.search_var.get().lower()
            if search_term:
                self.filtered_data = [item for item in self.all_data 
                                    if search_term in str(item).lower()]
            else:
                self.filtered_data = self.all_data.copy()
        
        self.update_pagination()
        self.display_current_page()
    
    def on_search(self, event):
        """Handle search input"""
        self.current_page = 0
        self.apply_filter()
    
    def clear_filter(self):
        """Clear the search filter"""
        self.search_var.set("")
        self.apply_filter()
    
    def on_page_size_change(self, event):
        """Handle page size change"""
        try:
            new_size = int(self.page_size_var.get())
            self.page_size = new_size
            self.current_page = 0
            self.update_pagination()
            self.display_current_page()
        except ValueError:
            self.page_size_var.set(str(self.page_size))
    
    def update_pagination(self):
        """Update pagination information"""
        total_items = len(self.filtered_data)
        self.total_pages = max(1, math.ceil(total_items / self.page_size))
        
        if self.current_page >= self.total_pages:
            self.current_page = max(0, self.total_pages - 1)
        
        # Update page info
        start_item = self.current_page * self.page_size + 1
        end_item = min((self.current_page + 1) * self.page_size, total_items)
        
        if total_items > 0:
            self.page_info_var.set(f"Showing {start_item}-{end_item} of {total_items}")
            self.page_entry_var.set(f"{self.current_page + 1} / {self.total_pages}")
        else:
            self.page_info_var.set("No items to display")
            self.page_entry_var.set("0 / 0")
        
        # Update button states
        self.first_btn.config(state=tk.NORMAL if self.current_page > 0 else tk.DISABLED)
        self.prev_btn.config(state=tk.NORMAL if self.current_page > 0 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_page < self.total_pages - 1 else tk.DISABLED)
        self.last_btn.config(state=tk.NORMAL if self.current_page < self.total_pages - 1 else tk.DISABLED)
        
        # Update status
        filter_status = " (filtered)" if len(self.filtered_data) < len(self.all_data) else ""
        self.status_var.set(f"Total: {len(self.all_data)} items{filter_status}")
    
    def display_current_page(self):
        """Display the current page data"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Calculate start and end indices
        start_idx = self.current_page * self.page_size
        end_idx = min(start_idx + self.page_size, len(self.filtered_data))
        
        # Add items for current page
        for i in range(start_idx, end_idx):
            item = self.filtered_data[i]
            name, values = self.data_formatter(item)
            # Store the actual index in filtered_data as tag
            self.tree.insert('', 'end', text=name, values=values, tags=(str(i),))
    
    def first_page(self):
        """Go to first page"""
        self.current_page = 0
        self.update_pagination()
        self.display_current_page()
    
    def prev_page(self):
        """Go to previous page"""
        if self.current_page > 0:
            self.current_page -= 1
            self.update_pagination()
            self.display_current_page()
    
    def next_page(self):
        """Go to next page"""
        if self.current_page < self.total_pages - 1:
            self.current_page += 1
            self.update_pagination()
            self.display_current_page()
    
    def last_page(self):
        """Go to last page"""
        self.current_page = max(0, self.total_pages - 1)
        self.update_pagination()
        self.display_current_page()
    
    def goto_page(self, event):
        """Go to specific page"""
        try:
            page_text = self.page_entry_var.get().split('/')[0].strip()
            page_num = int(page_text) - 1  # Convert to 0-based
            if 0 <= page_num < self.total_pages:
                self.current_page = page_num
                self.update_pagination()
                self.display_current_page()
            else:
                # Reset to current page
                self.page_entry_var.set(f"{self.current_page + 1} / {self.total_pages}")
        except ValueError:
            # Reset to current page
            self.page_entry_var.set(f"{self.current_page + 1} / {self.total_pages}")
    
    def set_filter_function(self, filter_func: Optional[Callable[[Any], bool]]):
        """Set a custom filter function"""
        self.filter_func = filter_func
        self.apply_filter()
    
    def get_selection(self):
        """Get the currently selected item"""
        selection = self.tree.selection()
        if selection:
            item_id = selection[0]
            tags = self.tree.item(item_id, 'tags')
            if tags:
                try:
                    # The tag represents the index in filtered_data
                    index = int(tags[0])
                    if 0 <= index < len(self.filtered_data):
                        return self.filtered_data[index]
                except (ValueError, IndexError):
                    pass
        return None
    
    def bind_double_click(self, callback):
        """Bind double-click event"""
        def on_double_click(event):
            selected_item = self.get_selection()
            if selected_item:
                callback(selected_item)
        
        self.tree.bind('<Double-1>', on_double_click)