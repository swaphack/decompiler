#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Symbol Extractor Factory
========================

Factory for creating platform-specific symbol extractors.
"""

from typing import Optional
from .base_symbol_extractor import BaseSymbolExtractor
from .types import FileFormat

try:
    from .linux.symbol_extractor import LinuxSymbolExtractor
    LINUX_EXTRACTOR_AVAILABLE = True
except ImportError:
    LINUX_EXTRACTOR_AVAILABLE = False

try:
    from .windows.symbol_extractor import WindowsSymbolExtractor
    WINDOWS_EXTRACTOR_AVAILABLE = True
except ImportError:
    WINDOWS_EXTRACTOR_AVAILABLE = False

try:
    from .mac.symbol_extractor import MacOSSymbolExtractor
    MACOS_EXTRACTOR_AVAILABLE = True
except ImportError:
    MACOS_EXTRACTOR_AVAILABLE = False


class SymbolExtractorFactory:
    """Factory for creating platform-specific symbol extractors"""
    
    @staticmethod
    def create(file_format: FileFormat) -> Optional[BaseSymbolExtractor]:
        """Create a symbol extractor for the given file format"""
        if file_format == FileFormat.ELF:
            if LINUX_EXTRACTOR_AVAILABLE:
                return LinuxSymbolExtractor()
        elif file_format == FileFormat.PE:
            if WINDOWS_EXTRACTOR_AVAILABLE:
                return WindowsSymbolExtractor()
        elif file_format == FileFormat.MACH_O:
            if MACOS_EXTRACTOR_AVAILABLE:
                return MacOSSymbolExtractor()
        
        return None

