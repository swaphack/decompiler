"""
Utility functions for the GUI components
========================================

Common utility functions used across the GUI components.
"""

import tkinter as tk
from tkinter import messagebox


def center_window(window, width=None, height=None):
    """Center a window on the screen"""
    window.update_idletasks()
    
    if width is None:
        width = window.winfo_width()
    if height is None:
        height = window.winfo_height()
    
    x = (window.winfo_screenwidth() // 2) - (width // 2)
    y = (window.winfo_screenheight() // 2) - (height // 2)
    
    window.geometry(f"{width}x{height}+{x}+{y}")


def show_error(title, message):
    """Show an error message"""
    messagebox.showerror(title, message)


def show_warning(title, message):
    """Show a warning message"""
    messagebox.showwarning(title, message)


def show_info(title, message):
    """Show an information message"""
    messagebox.showinfo(title, message)


def ask_yes_no(title, message):
    """Ask a yes/no question"""
    return messagebox.askyesno(title, message)


def format_bytes(size):
    """Format byte size in human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"


def format_address(address):
    """Format memory address"""
    if address is None:
        return "N/A"
    return f"0x{address:x}"


def safe_get_attribute(obj, attr, default="Unknown"):
    """Safely get an attribute from an object"""
    try:
        value = getattr(obj, attr)
        return value if value is not None else default
    except AttributeError:
        return default