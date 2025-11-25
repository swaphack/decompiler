#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File Analyzer
=============

Analyzes binary files to determine format and architecture.
This is a legacy wrapper around PlatformManager.
"""

from platforms import PlatformManager, FileFormat, Architecture


class FileAnalyzer:
    """Analyzes binary files to determine format and architecture (Legacy wrapper)"""
    
    def __init__(self):
        self.platform_manager = PlatformManager.instance()
    
    @staticmethod
    def detect_file_format(file_path: str) -> FileFormat:
        """Detect the file format based on magic bytes"""
        platform_manager = PlatformManager.instance()
        return platform_manager.detect_file_format(file_path)
    
    @staticmethod
    def detect_architecture(file_path: str, file_format: FileFormat) -> Architecture:
        """Detect the architecture of the binary"""
        platform_manager = PlatformManager.instance()
        return platform_manager.detect_architecture(file_path, file_format)
    
    # Legacy methods for backward compatibility - these methods are deprecated
    @staticmethod
    def _detect_elf_arch(file_path: str) -> Architecture:
        """Detect ELF architecture (Legacy method - use platform handlers instead)"""
        platform_manager = PlatformManager.instance()
        handler = platform_manager.get_handler(FileFormat.ELF)
        if handler:
            return handler.detect_architecture(file_path)
        return Architecture.UNKNOWN
    
    @staticmethod
    def _detect_pe_arch(file_path: str) -> Architecture:
        """Detect PE architecture (Legacy method - use platform handlers instead)"""
        platform_manager = PlatformManager.instance()
        handler = platform_manager.get_handler(FileFormat.PE)
        if handler:
            return handler.detect_architecture(file_path)
        return Architecture.UNKNOWN
    
    @staticmethod
    def _detect_mach_o_arch(file_path: str) -> Architecture:
        """Detect Mach-O architecture (Legacy method - use platform handlers instead)"""
        platform_manager = PlatformManager.instance()
        handler = platform_manager.get_handler(FileFormat.MACH_O)
        if handler:
            return handler.detect_architecture(file_path)
        return Architecture.UNKNOWN

