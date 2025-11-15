"""
GUI Configuration
================

Configuration settings for the decompiler GUI.
"""

# Window settings
DEFAULT_WINDOW_SIZE = "1500x1000"
MIN_WINDOW_SIZE = (1200, 800)

# Font settings
DEFAULT_FONT_FAMILY = "Consolas"
DEFAULT_FONT_SIZE = 10
CODE_FONT_SIZE = 9

# Pagination settings
ASSEMBLY_LINES_PER_PAGE = 100
C_CODE_LINES_PER_PAGE = 100
HEX_BYTES_PER_PAGE = 2048
FUNCTIONS_PAGE_SIZE = 50
CLASSES_PAGE_SIZE = 30

# Color scheme - IDA Pro style
COLORS = {
    'background': '#f0f0f0',  # Light gray background like IDA
    'foreground': '#000000',
    'selected': '#0078d4',  # Blue selection
    'error': '#ff0000',
    'warning': '#ffa500',
    'success': '#008000',
    'info': '#0000ff',
    'code_background': '#ffffff',  # White for code views
    'address': '#008000',  # Green for addresses
    'mnemonic': '#0000ff',  # Blue for mnemonics
    'register': '#800080',  # Purple for registers
    'comment': '#808080',  # Gray for comments
    'string': '#008000',  # Green for strings
    'highlight': '#ffff00'  # Yellow highlight
}

# File type associations
SUPPORTED_FILE_TYPES = [
    ("Executable files", "*.exe;*.dll;*.so;*.dylib"),
    ("ELF files", "*"),
    ("PE files", "*.exe;*.dll"),
    ("All files", "*.*")
]

# Export file types
EXPORT_TYPES = {
    'assembly': [("Assembly files", "*.asm"), ("Text files", "*.txt"), ("All files", "*.*")],
    'c_code': [("C files", "*.c"), ("C++ files", "*.cpp;*.cc"), ("All files", "*.*")],
    'csv': [("CSV files", "*.csv"), ("Text files", "*.txt"), ("All files", "*.*")]
}

# UI Layout
LAYOUT = {
    'operations_bar_height': 100,
    'info_panel_width': 400,
    'status_bar_height': 25,
    'tab_padding': 5
}

# Analysis settings
ANALYSIS = {
    'auto_analyze_on_open': True,
    'max_disassembly_size': 10 * 1024 * 1024,  # 10MB
    'thread_timeout': 30,  # seconds
    'progress_update_interval': 100  # milliseconds
}