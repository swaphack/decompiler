#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Assembly to C Converter Factory
================================

Factory for creating architecture-specific assembly to C/C++ converters.
"""

from typing import Optional, Union
from .base_converter import BaseAssemblyToCConverter
from .x86_converter import X86AssemblyToCConverter, X86_64AssemblyToCConverter
from .arm_converter import ARMAssemblyToCConverter, ARM64AssemblyToCConverter

# Lazy import to avoid circular dependencies
try:
    from platforms.types import Architecture
except ImportError:
    # Fallback: define Architecture enum locally if import fails
    from enum import Enum
    class Architecture(Enum):
        UNKNOWN = "unknown"
        X86 = "x86"
        X86_64 = "x86_64"
        ARM = "arm"
        ARM64 = "arm64"
        MIPS = "mips"
        PPC = "powerpc"


class AssemblyToCConverterFactory:
    """Factory for creating architecture-specific converters"""
    
    @staticmethod
    def create(architecture: Union[Architecture, str]) -> BaseAssemblyToCConverter:
        """Create a converter for the specified architecture"""
        # Handle string input
        if isinstance(architecture, str):
            arch_map = {
                'x86': Architecture.X86,
                'x86_64': Architecture.X86_64,
                'amd64': Architecture.X86_64,
                'arm': Architecture.ARM,
                'arm64': Architecture.ARM64,
                'aarch64': Architecture.ARM64,
                'mips': Architecture.MIPS,
                'powerpc': Architecture.PPC,
                'ppc': Architecture.PPC,
            }
            architecture = arch_map.get(architecture.lower(), Architecture.UNKNOWN)
        
        if architecture == Architecture.X86:
            return X86AssemblyToCConverter()
        elif architecture == Architecture.X86_64:
            return X86_64AssemblyToCConverter()
        elif architecture == Architecture.ARM:
            return ARMAssemblyToCConverter()
        elif architecture == Architecture.ARM64:
            return ARM64AssemblyToCConverter()
        else:
            # Default to x86_64 for unknown architectures
            return X86_64AssemblyToCConverter()
    
    @staticmethod
    def create_default() -> BaseAssemblyToCConverter:
        """Create a default converter (x86_64)"""
        return X86_64AssemblyToCConverter()


# Backward compatibility alias
def create_converter(architecture: Optional[Union[Architecture, str]] = None) -> BaseAssemblyToCConverter:
    """Create a converter for the specified architecture (backward compatibility)"""
    if architecture:
        return AssemblyToCConverterFactory.create(architecture)
    else:
        return AssemblyToCConverterFactory.create_default()

