#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Symbol Analyzer Factory
=======================

Factory for creating platform-specific symbol analyzers.
"""

import logging
from typing import Optional

from .base_symbol_analyzer import BaseSymbolAnalyzer
from .types import Platform
from .linux.symbol_analyzer import LinuxSymbolAnalyzer
from .windows.symbol_analyzer import WindowsSymbolAnalyzer
from .mac.symbol_analyzer import MacOSSymbolAnalyzer


class SymbolAnalyzerFactory:
    """Factory for creating platform-specific symbol analyzers"""
    
    @staticmethod
    def create(platform: Platform) -> Optional[BaseSymbolAnalyzer]:
        """Create a symbol analyzer for the given platform"""
        if platform in [Platform.LINUX_X86_64, Platform.LINUX_X86, Platform.LINUX_ARM64, Platform.LINUX_ARM]:
            return LinuxSymbolAnalyzer(platform)
        elif platform in [Platform.WINDOWS_X86_64, Platform.WINDOWS_X86]:
            return WindowsSymbolAnalyzer(platform)
        elif platform in [Platform.MACOS_X86_64, Platform.MACOS_ARM64]:
            return MacOSSymbolAnalyzer(platform)
        else:
            logger = logging.getLogger(__name__)
            logger.warning(f"Unknown platform: {platform}, using Linux analyzer as fallback")
            return LinuxSymbolAnalyzer(Platform.LINUX_X86_64)

