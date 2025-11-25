#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Platform Manager
================

Manages platform-specific handlers for different binary file formats.
"""

import logging
import os
from typing import Optional, Dict, Any, List, Tuple

from .base import BasePlatformHandler, FileFormat, Architecture
from .types import Platform
from .linux import LinuxHandler
from .windows import WindowsHandler
from .mac import MacOSHandler


class PlatformManager:
    """Manages platform-specific binary file handlers"""

    _instance = None

    @staticmethod
    def instance():
        """Singleton instance of PlatformManager"""
        if PlatformManager._instance is None:
            PlatformManager._instance = PlatformManager()
        return PlatformManager._instance
    
    def __init__(self):
        self.handlers = {
            FileFormat.ELF: LinuxHandler(),
            FileFormat.PE: WindowsHandler(),
            FileFormat.MACH_O: MacOSHandler()
        }
        self.logger = logging.getLogger(__name__)
        
        # Cache for file analysis results
        # Key: (file_path, file_mtime, file_size), Value: cached result
        self._file_format_cache: Dict[Tuple[str, float, int], FileFormat] = {}
        self._architecture_cache: Dict[Tuple[str, float, int], Architecture] = {}
        self._detailed_info_cache: Dict[Tuple[str, float, int], Dict[str, Any]] = {}
        self._code_sections_cache: Dict[Tuple[str, float, int], List[Tuple[bytes, int]]] = {}
        self._symbols_cache: Dict[Tuple[str, float, int], Tuple] = {}
        
        # Cache size limits (to prevent memory issues)
        self._max_cache_size = 100
    
    def _get_file_key(self, file_path: str) -> Optional[Tuple[str, float, int]]:
        """Get cache key for a file (path, mtime, size)"""
        try:
            if not os.path.exists(file_path):
                return None
            stat = os.stat(file_path)
            return (file_path, stat.st_mtime, stat.st_size)
        except Exception:
            return None
    
    def _clean_cache_if_needed(self, cache: Dict):
        """Clean cache if it exceeds max size"""
        if len(cache) > self._max_cache_size:
            # Remove oldest entries (simple FIFO)
            keys_to_remove = list(cache.keys())[:len(cache) - self._max_cache_size + 10]
            for key in keys_to_remove:
                cache.pop(key, None)
    
    def detect_file_format(self, file_path: str) -> FileFormat:
        """Detect file format by trying all handlers"""
        # Check cache first
        file_key = self._get_file_key(file_path)
        if file_key and file_key in self._file_format_cache:
            return self._file_format_cache[file_key]
        
        # Try each handler to detect the format
        detected_format = FileFormat.UNKNOWN
        for format_type, handler in self.handlers.items():
            detected_format = handler.detect_file_format(file_path)
            if detected_format != FileFormat.UNKNOWN:
                break
        
        # Cache the result
        if file_key:
            self._clean_cache_if_needed(self._file_format_cache)
            self._file_format_cache[file_key] = detected_format
        
        return detected_format
    
    def get_handler(self, file_format: FileFormat) -> Optional[BasePlatformHandler]:
        """Get the appropriate handler for a file format"""
        return self.handlers.get(file_format)
    
    def detect_architecture(self, file_path: str, file_format: FileFormat = None) -> Architecture:
        """Detect architecture using the appropriate handler"""
        # Check cache first
        file_key = self._get_file_key(file_path)
        if file_key and file_key in self._architecture_cache:
            return self._architecture_cache[file_key]
        
        if file_format is None:
            file_format = self.detect_file_format(file_path)
        
        detected_architecture = Architecture.UNKNOWN
        handler = self.get_handler(file_format)
        if handler:
            detected_architecture = handler.detect_architecture(file_path)
        
        # Cache the result
        if file_key:
            self._clean_cache_if_needed(self._architecture_cache)
            self._architecture_cache[file_key] = detected_architecture
        
        return detected_architecture
    
    def extract_code_sections(self, file_path: str, file_format: FileFormat = None) -> List[Tuple[bytes, int]]:
        """Extract code sections using the appropriate handler"""
        # Check cache first
        file_key = self._get_file_key(file_path)
        if file_key and file_key in self._code_sections_cache:
            return self._code_sections_cache[file_key]
        
        if file_format is None:
            file_format = self.detect_file_format(file_path)
        
        code_sections = []
        handler = self.get_handler(file_format)
        if handler:
            code_sections = handler.extract_code_sections(file_path)
        
        # Cache the result
        if file_key:
            self._clean_cache_if_needed(self._code_sections_cache)
            self._code_sections_cache[file_key] = code_sections
        
        return code_sections
    
    def get_detailed_info(self, file_path: str, file_format: FileFormat = None) -> Dict[str, Any]:
        """Get detailed file information using the appropriate handler"""
        # Check cache first
        file_key = self._get_file_key(file_path)
        if file_key and file_key in self._detailed_info_cache:
            return self._detailed_info_cache[file_key]
        
        if file_format is None:
            file_format = self.detect_file_format(file_path)
        
        detailed_info = {}
        handler = self.get_handler(file_format)
        if handler:
            detailed_info = handler.get_detailed_info(file_path)
        
        # Cache the result
        if file_key:
            self._clean_cache_if_needed(self._detailed_info_cache)
            self._detailed_info_cache[file_key] = detailed_info
        
        return detailed_info
    
    def get_supported_formats(self) -> List[FileFormat]:
        """Get list of supported file formats"""
        return list(self.handlers.keys())
    
    def get_supported_architectures(self, file_format: FileFormat) -> List[Architecture]:
        """Get list of supported architectures for a specific format"""
        handler = self.get_handler(file_format)
        if handler:
            return handler.supported_architectures
        return []
    
    def is_format_supported(self, file_format: FileFormat) -> bool:
        """Check if a file format is supported"""
        return file_format in self.handlers
    
    def analyze_symbols(self, file_path: str, file_format: FileFormat = None):
        """Analyze symbols using the appropriate handler"""
        # Check cache first
        file_key = self._get_file_key(file_path)
        if file_key and file_key in self._symbols_cache:
            return self._symbols_cache[file_key]
        
        if file_format is None:
            file_format = self.detect_file_format(file_path)
        
        result = None
        handler = self.get_handler(file_format)
        if handler:
            if hasattr(handler, 'analyze_elf_symbols') and file_format == FileFormat.ELF:
                result = handler.analyze_elf_symbols(file_path)
            elif hasattr(handler, 'analyze_pe_symbols') and file_format == FileFormat.PE:
                result = handler.analyze_pe_symbols(file_path)
            elif hasattr(handler, 'analyze_macho_symbols') and file_format == FileFormat.MACH_O:
                result = handler.analyze_macho_symbols(file_path)
        
        # Fallback: use new architecture directly
        if result is None:
            try:
                from .symbol_extractor_factory import SymbolExtractorFactory
                from .symbol_analyzer_factory import SymbolAnalyzerFactory
                from .types import Platform
                
                # Extract raw symbols using platform-specific extractor
                if file_format is None:
                    file_format = self.detect_file_format(file_path)
                symbol_extractor = SymbolExtractorFactory.create(file_format)
                if not symbol_extractor:
                    result = ([], [], [])
                else:
                    raw_symbols = symbol_extractor.extract_symbols(file_path)
                
                if not raw_symbols:
                    result = ([], [], [])
                else:
                    # Detect platform
                    architecture = self.detect_architecture(file_path, file_format)
                    platform = PlatformManager.map_to_platform(file_format, architecture)
                    
                    # Create platform-specific analyzer and analyze
                    analyzer = SymbolAnalyzerFactory.create(platform)
                    if analyzer:
                        result = analyzer.analyze_symbols(raw_symbols)
                    else:
                        result = ([], [], [])
            except Exception as e:
                self.logger.warning(f"Error analyzing symbols with new architecture: {e}")
                result = ([], [], [])
        
        # Cache the result
        if file_key and result is not None:
            self._clean_cache_if_needed(self._symbols_cache)
            self._symbols_cache[file_key] = result
        
        return result if result is not None else ([], [], [])
    
    def map_to_platform(file_format: FileFormat, architecture: Architecture):
        """Map file format and architecture to Platform enum"""
        from .types import Platform
        
        if file_format == FileFormat.ELF:
            if architecture == Architecture.X86_64:
                return Platform.LINUX_X86_64
            elif architecture == Architecture.X86:
                return Platform.LINUX_X86
            elif architecture == Architecture.ARM64:
                return Platform.LINUX_ARM64
            elif architecture == Architecture.ARM:
                return Platform.LINUX_ARM
        elif file_format == FileFormat.PE:
            if architecture == Architecture.X86_64:
                return Platform.WINDOWS_X86_64
            elif architecture == Architecture.X86:
                return Platform.WINDOWS_X86
        elif file_format == FileFormat.MACH_O:
            if architecture == Architecture.X86_64:
                return Platform.MACOS_X86_64
            elif architecture == Architecture.ARM64:
                return Platform.MACOS_ARM64
        
        return Platform.UNKNOWN
    
    def clear_cache(self, cache_type: str = "all"):
        """Clear cache(s) for file analysis results
        
        Args:
            cache_type: Type of cache to clear. Options: "all", "format", "architecture", 
                       "detailed_info", "code_sections", "symbols"
        """
        if cache_type == "all" or cache_type == "format":
            self._file_format_cache.clear()
        if cache_type == "all" or cache_type == "architecture":
            self._architecture_cache.clear()
        if cache_type == "all" or cache_type == "detailed_info":
            self._detailed_info_cache.clear()
        if cache_type == "all" or cache_type == "code_sections":
            self._code_sections_cache.clear()
        if cache_type == "all" or cache_type == "symbols":
            self._symbols_cache.clear()
    
    def get_cache_stats(self) -> Dict[str, int]:
        """Get cache statistics"""
        return {
            "file_format": len(self._file_format_cache),
            "architecture": len(self._architecture_cache),
            "detailed_info": len(self._detailed_info_cache),
            "code_sections": len(self._code_sections_cache),
            "symbols": len(self._symbols_cache),
            "total": (len(self._file_format_cache) + 
                     len(self._architecture_cache) + 
                     len(self._detailed_info_cache) + 
                     len(self._code_sections_cache) + 
                     len(self._symbols_cache))
        }
    
    def set_max_cache_size(self, size: int):
        """Set maximum cache size for each cache type"""
        self._max_cache_size = max(10, size)  # Minimum 10 entries