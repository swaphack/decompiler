#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Function and Class Analyzer Package
===================================

Modular function and class analysis for binary files.
This package has been refactored into smaller, maintainable modules.

Structure:
- types.py: Data classes and enums
- analyzers/: Platform-specific analyzers 
- searchers.py: Search and filter functionality
- symbol_analyzer.py: Main symbol analysis
"""

# Import main classes for backward compatibility
import warnings
from core.types import (
    FunctionType, DataType, Parameter, 
    FunctionInfo, MemberVariable, ClassInfo
)
from platforms.types import Platform
from .searchers import FunctionSearcher
from core.classes.searchers import ClassSearcher
try:
    from platforms.analyzer import PlatformAnalyzer
    from platforms.linux.file_analyzer import LinuxAnalyzer
    from platforms.windows.file_analyzer import WindowsAnalyzer
    from platforms.mac.file_analyzer import MacOSAnalyzer
except ImportError:
    PlatformAnalyzer = None
    LinuxAnalyzer = None
    WindowsAnalyzer = None
    MacOSAnalyzer = None

warnings.warn(
    "core.functions module is deprecated. "
    "Use platforms.SymbolAnalyzerFactory for symbol analysis, "
    "and core.classes.searchers / core.functions.searchers for searching.",
    DeprecationWarning,
    stacklevel=2
)

# For backward compatibility - SymbolAnalyzer is now in platforms
try:
    from platforms.symbol_analyzer_factory import SymbolAnalyzerFactory
    # Create a compatibility alias
    SymbolAnalyzer = SymbolAnalyzerFactory
except ImportError:
    SymbolAnalyzer = None

__all__ = [
    # Types
    'Platform', 'FunctionType', 'DataType', 'Parameter', 
    'FunctionInfo', 'MemberVariable', 'ClassInfo',
    
    # Main functionality
    'SymbolAnalyzer', 'FunctionSearcher', 'ClassSearcher',
    
    # Platform analyzers
    'PlatformAnalyzer', 'LinuxAnalyzer', 'WindowsAnalyzer', 'MacOSAnalyzer'
]