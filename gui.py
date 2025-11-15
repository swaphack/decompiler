#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Multi-Platform Decompiler Tool - Enhanced GUI v2.2
=================================================

This is the main entry point for the GUI application.
The GUI has been refactored into a modular structure:

- gui/main_window.py - Main GUI window
- gui/components/ - Reusable GUI components
  - menu_handler.py - Menu bar and operations
  - operations_handler.py - File operations and analysis
  - display_manager.py - Display components management
- gui/dialogs/ - Popup dialogs
  - function_details.py - Function details dialog
  - class_details.py - Class details dialog

This modular structure provides:
- Better code organization and maintainability
- Separation of concerns
- Easier testing and debugging
- Reusable components
"""

import sys
from pathlib import Path

# Add the parent directory to sys.path so we can import from Decompiler package
decompiler_dir = Path(__file__).parent
if str(decompiler_dir) not in sys.path:
    sys.path.insert(0, str(decompiler_dir))

try:
    from gui.main_window import gui_main
except ImportError as e:
    print(f"Error importing GUI modules: {e}")
    print("Please ensure all GUI components are properly installed.")
    sys.exit(1)


if __name__ == "__main__":
    gui_main()