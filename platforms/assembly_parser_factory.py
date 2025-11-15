#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Assembly Parser Factory
=======================

Factory for creating platform-specific assembly parsers.
"""

from typing import Optional
from .types import Platform
from .base_assembly_parser import BaseAssemblyParser


class AssemblyParserFactory:
    """Factory for creating platform-specific assembly parsers"""
    
    @staticmethod
    def create(platform: Platform) -> Optional[BaseAssemblyParser]:
        """Create an assembly parser for the specified platform"""
        if platform in [Platform.LINUX_X86, Platform.LINUX_X86_64, 
                        Platform.LINUX_ARM, Platform.LINUX_ARM64]:
            from .linux.assembly_parser import LinuxAssemblyParser
            return LinuxAssemblyParser()
        elif platform in [Platform.WINDOWS_X86, Platform.WINDOWS_X86_64]:
            from .windows.assembly_parser import WindowsAssemblyParser
            return WindowsAssemblyParser()
        elif platform in [Platform.MACOS_X86_64, Platform.MACOS_ARM64]:
            from .mac.assembly_parser import MacOSAssemblyParser
            return MacOSAssemblyParser()
        else:
            # Default to Linux parser
            from .linux.assembly_parser import LinuxAssemblyParser
            return LinuxAssemblyParser()
    
    @staticmethod
    def create_default() -> BaseAssemblyParser:
        """Create a default assembly parser (Linux x86_64)"""
        from .linux.assembly_parser import LinuxAssemblyParser
        return LinuxAssemblyParser()


def create_assembly_parser(platform: Platform = None) -> BaseAssemblyParser:
    """Factory function to create an assembly parser instance
    
    Args:
        platform: Optional platform enum. If None, creates default parser.
    
    Returns:
        BaseAssemblyParser instance
    """
    if platform:
        return AssemblyParserFactory.create(platform)
    else:
        return AssemblyParserFactory.create_default()

