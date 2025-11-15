#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Base Platform Handler
=====================

Abstract base class for platform-specific binary file handlers.
"""

from abc import ABC, abstractmethod
from typing import List, Tuple, Dict, Any
from .types import FileFormat, Architecture


class BasePlatformHandler(ABC):
    """Base class for platform-specific binary file handlers"""
    
    def __init__(self):
        self.supported_formats = []
        self.supported_architectures = []
    
    @abstractmethod
    def detect_file_format(self, file_path: str) -> FileFormat:
        """Detect the file format based on magic bytes"""
        pass
    
    @abstractmethod
    def detect_architecture(self, file_path: str) -> Architecture:
        """Detect the architecture of the binary"""
        pass
    
    @abstractmethod
    def extract_code_sections(self, file_path: str) -> List[Tuple[bytes, int]]:
        """Extract executable code sections from the binary"""
        pass
    
    @abstractmethod
    def get_detailed_info(self, file_path: str) -> Dict[str, Any]:
        """Get detailed platform-specific information about the binary file"""
        pass
    
    def is_format_supported(self, file_format: FileFormat) -> bool:
        """Check if the file format is supported by this handler"""
        return file_format in self.supported_formats
    
    def is_architecture_supported(self, architecture: Architecture) -> bool:
        """Check if the architecture is supported by this handler"""
        return architecture in self.supported_architectures