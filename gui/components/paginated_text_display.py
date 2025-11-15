#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Paginated Text Display Components
=================================

Provides paginated text display functionality for large text content.
"""

import tkinter as tk
from tkinter import ttk, scrolledtext
from typing import List, Optional, Callable
import math


class PaginatedTextDisplay:
    """A text display with pagination support for large content"""
    
    def __init__(self, parent, lines_per_page=100, font=("Consolas", 10)):
        self.parent = parent
        self.lines_per_page = lines_per_page
        self.font = font
        self.current_page = 0
        self.total_pages = 0
        self.all_lines = []
        self.filtered_lines = []
        self.search_term = ""
        
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the paginated text display UI"""
        # Main frame
        self.main_frame = ttk.Frame(self.parent)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Control frame at top
        self.control_frame = ttk.Frame(self.main_frame)
        self.control_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Search frame
        search_frame = ttk.Frame(self.control_frame)
        search_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        ttk.Label(search_frame, text="Search:").pack(side=tk.LEFT, padx=2)
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        self.search_entry.pack(side=tk.LEFT, padx=2)
        self.search_entry.bind('<KeyRelease>', self.on_search)
        
        ttk.Button(search_frame, text="Clear", command=self.clear_search).pack(side=tk.LEFT, padx=2)
        
        # Lines per page frame
        page_frame = ttk.Frame(self.control_frame)
        page_frame.pack(side=tk.RIGHT)
        
        ttk.Label(page_frame, text="Lines per page:").pack(side=tk.LEFT, padx=2)
        self.lines_var = tk.StringVar(value=str(self.lines_per_page))
        lines_combo = ttk.Combobox(page_frame, textvariable=self.lines_var, 
                                  values=['50', '100', '200', '500', '1000'], width=8)
        lines_combo.pack(side=tk.LEFT, padx=2)
        lines_combo.bind('<<ComboboxSelected>>', self.on_lines_change)
        
        # Text frame
        text_frame = ttk.Frame(self.main_frame)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create text widget with scrollbars
        self.text_widget = scrolledtext.ScrolledText(text_frame, 
                                                    font=self.font,
                                                    state=tk.DISABLED,
                                                    wrap=tk.NONE)
        self.text_widget.pack(fill=tk.BOTH, expand=True)
        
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
    
    def set_content(self, content: str):
        """Set the content to display"""
        if isinstance(content, str):
            self.all_lines = content.split('\n')
        else:
            self.all_lines = content if content else []
        
        self.apply_filter()
    
    def apply_filter(self):
        """Apply current search filter to content"""
        if self.search_term:
            self.filtered_lines = [line for line in self.all_lines 
                                 if self.search_term.lower() in line.lower()]
        else:
            self.filtered_lines = self.all_lines.copy()
        
        self.update_pagination()
        self.display_current_page()
    
    def on_search(self, event):
        """Handle search input"""
        self.search_term = self.search_var.get()
        self.current_page = 0
        self.apply_filter()
    
    def clear_search(self):
        """Clear the search filter"""
        self.search_var.set("")
        self.search_term = ""
        self.apply_filter()
    
    def on_lines_change(self, event):
        """Handle lines per page change"""
        try:
            new_lines = int(self.lines_var.get())
            self.lines_per_page = new_lines
            self.current_page = 0
            self.update_pagination()
            self.display_current_page()
        except ValueError:
            self.lines_var.set(str(self.lines_per_page))
    
    def update_pagination(self):
        """Update pagination information"""
        total_lines = len(self.filtered_lines)
        self.total_pages = max(1, math.ceil(total_lines / self.lines_per_page))
        
        if self.current_page >= self.total_pages:
            self.current_page = max(0, self.total_pages - 1)
        
        # Update page info
        start_line = self.current_page * self.lines_per_page + 1
        end_line = min((self.current_page + 1) * self.lines_per_page, total_lines)
        
        if total_lines > 0:
            self.page_info_var.set(f"Showing lines {start_line}-{end_line} of {total_lines}")
            self.page_entry_var.set(f"{self.current_page + 1} / {self.total_pages}")
        else:
            self.page_info_var.set("No content to display")
            self.page_entry_var.set("0 / 0")
        
        # Update button states
        self.first_btn.config(state=tk.NORMAL if self.current_page > 0 else tk.DISABLED)
        self.prev_btn.config(state=tk.NORMAL if self.current_page > 0 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_page < self.total_pages - 1 else tk.DISABLED)
        self.last_btn.config(state=tk.NORMAL if self.current_page < self.total_pages - 1 else tk.DISABLED)
        
        # Update status
        filter_status = " (filtered)" if len(self.filtered_lines) < len(self.all_lines) else ""
        self.status_var.set(f"Total: {len(self.all_lines)} lines{filter_status}")
    
    def display_current_page(self):
        """Display the current page content"""
        # Clear existing content
        self.text_widget.config(state=tk.NORMAL)
        self.text_widget.delete(1.0, tk.END)
        
        # Calculate start and end indices
        start_idx = self.current_page * self.lines_per_page
        end_idx = min(start_idx + self.lines_per_page, len(self.filtered_lines))
        
        # Add lines for current page
        if start_idx < len(self.filtered_lines):
            page_content = '\n'.join(self.filtered_lines[start_idx:end_idx])
            self.text_widget.insert(1.0, page_content)
        
        self.text_widget.config(state=tk.DISABLED)
    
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
    
    def get_all_content(self) -> str:
        """Get all content as a single string"""
        return '\n'.join(self.all_lines)
    
    def get_filtered_content(self) -> str:
        """Get filtered content as a single string"""
        return '\n'.join(self.filtered_lines)


class PaginatedHexDisplay(PaginatedTextDisplay):
    """Specialized paginated display for hex content"""
    
    def __init__(self, parent, bytes_per_page=2048):
        # Calculate lines per page (16 bytes per line)
        lines_per_page = bytes_per_page // 16
        super().__init__(parent, lines_per_page, ("Consolas", 10))
        self.bytes_per_page = bytes_per_page
        self.raw_data = b''
    
    def set_hex_data(self, data: bytes):
        """Set hex data to display"""
        self.raw_data = data
        hex_lines = self.format_hex_data(data)
        self.set_content(hex_lines)
    
    def format_hex_data(self, data: bytes) -> List[str]:
        """Format binary data as hex dump lines"""
        lines = []
        for i in range(0, len(data), 16):
            chunk = data[i:i+16]
            hex_part = ' '.join(f'{b:02x}' for b in chunk)
            ascii_part = ''.join(chr(b) if 32 <= b <= 126 else '.' for b in chunk)
            lines.append(f'{i:08x}  {hex_part} |{ascii_part}|')
        return lines
    
    def on_lines_change(self, event):
        """Handle bytes per page change for hex display"""
        try:
            new_lines = int(self.lines_var.get())
            self.lines_per_page = new_lines
            self.bytes_per_page = new_lines * 16  # 16 bytes per line
            self.current_page = 0
            self.update_pagination()
            self.display_current_page()
        except ValueError:
            self.lines_var.set(str(self.lines_per_page))


def test_paginated_text():
    """Test the paginated text display"""
    root = tk.Tk()
    root.title("Paginated Text Display Test")
    root.geometry("800x600")
    
    # Create test content
    test_content = '\n'.join([f"Line {i+1}: This is a test line with some content" for i in range(1000)])
    
    # Create paginated display
    display = PaginatedTextDisplay(root, lines_per_page=50)
    display.set_content(test_content)
    
    root.mainloop()


if __name__ == "__main__":
    test_paginated_text()