"""
C++ Converter Package
=====================

Architecture-specific assembly to C/C++ code converters.
"""

from .base_converter import BaseAssemblyToCConverter
from .x86_converter import X86AssemblyToCConverter, X86_64AssemblyToCConverter
from .arm_converter import ARMAssemblyToCConverter, ARM64AssemblyToCConverter
from .converter_factory import AssemblyToCConverterFactory, create_converter

# Backward compatibility: default to x86_64 converter
AssemblyToCConverter = X86_64AssemblyToCConverter

__all__ = [
    'BaseAssemblyToCConverter',
    'X86AssemblyToCConverter',
    'X86_64AssemblyToCConverter',
    'ARMAssemblyToCConverter',
    'ARM64AssemblyToCConverter',
    'AssemblyToCConverterFactory',
    'create_converter',
    'AssemblyToCConverter',  # Backward compatibility
]

