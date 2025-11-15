#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Platforms Module
================

This module handles platform-specific binary file analysis, including:
- File format detection
- Platform identification
- Symbol table extraction
- Disassembly
"""

from .platform_manager import PlatformManager
from .base_symbol_extractor import BaseSymbolExtractor, RawSymbol
from .symbol_extractor_factory import SymbolExtractorFactory

# Backward compatibility
SymbolExtractor = BaseSymbolExtractor
from .symbol_analyzer_factory import SymbolAnalyzerFactory
from .base_symbol_analyzer import BaseSymbolAnalyzer
from .assembly_parser_factory import AssemblyParserFactory, create_assembly_parser
from .base_assembly_parser import (
    BaseAssemblyParser,
    AssemblyInstruction,
    CodeBlock,
    InstructionType,
    RegisterType
)
from .types import FileFormat, Architecture, Platform
from .base import BasePlatformHandler
from .base_demangler import BaseDemangler, DemangledFunction

__all__ = [
    'PlatformManager',
    'SymbolExtractor',
    'RawSymbol',
    'SymbolAnalyzerFactory',
    'BaseSymbolAnalyzer',
    'AssemblyParserFactory',
    'create_assembly_parser',
    'BaseAssemblyParser',
    'AssemblyInstruction',
    'CodeBlock',
    'InstructionType',
    'RegisterType',
    'FileFormat',
    'Architecture',
    'Platform',
    'BasePlatformHandler',
    'BaseDemangler',
    'DemangledFunction'
]

