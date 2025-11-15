#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Base Symbol Analyzer
====================

Abstract base class for platform-specific symbol analyzers.
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Tuple, Optional, Any

from .base_symbol_extractor import RawSymbol
from .types import Platform
from core.types import FunctionInfo, ClassInfo, FunctionType, DataType, Parameter, MemberVariable, GlobalConstant


class BaseSymbolAnalyzer(ABC):
    """Base class for platform-specific symbol analyzers"""
    
    def __init__(self, platform: Platform):
        self.platform = platform
        self.logger = logging.getLogger(__name__)
        self._demangle_cache = {}
    
    @abstractmethod
    def analyze_symbols(self, raw_symbols: List[RawSymbol]) -> Tuple[List[FunctionInfo], List[ClassInfo], List[GlobalConstant]]:
        """Analyze raw symbols to extract functions, classes, and constants"""
        pass
    
    @abstractmethod
    def _analyze_symbol(self, raw_symbol: RawSymbol) -> Optional[Any]:
        """Analyze individual raw symbol"""
        pass
    
    @abstractmethod
    def _is_class_symbol(self, name: str) -> bool:
        """Check if symbol is class mangled"""
        pass
    
    def _create_function_info_basic(self, name: str, address: int, size: int, mangled_name: str, 
                                   raw_symbol: RawSymbol) -> FunctionInfo:
        """Create basic function info"""
        func = FunctionInfo(
            name=name,
            mangled_name=mangled_name or name,
            address=address,
            size=size,
            function_type=FunctionType.REGULAR,
            return_type=DataType.UNKNOWN,
            parameters=[],
            calling_convention=self._get_calling_convention(),
            platform=self.platform
        )
        func.is_exported = raw_symbol.is_exported
        func.is_imported = raw_symbol.is_imported
        return func
    
    def _create_class_info_basic(self, name: str, mangled_name: str, address: int) -> ClassInfo:
        """Create basic class info"""
        return ClassInfo(
            name=name,
            mangled_name=mangled_name,
            size=0,
            platform=self.platform
        )
    
    @abstractmethod
    def _get_calling_convention(self) -> str:
        """Get platform-specific calling convention"""
        pass

