#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Windows Platform Handler
=========================

Handles PE (Portable Executable) files for Windows systems.
Supports architectures: x86, x86_64, ARM, ARM64
"""

import os
import logging
from typing import List, Tuple, Dict, Any

try:
    import pefile
    PEFILE_AVAILABLE = True
except ImportError:
    PEFILE_AVAILABLE = False

from ..base import BasePlatformHandler, FileFormat, Architecture
from .symbol_extractor import WindowsSymbolExtractor


class WindowsHandler(BasePlatformHandler):
    """Handler for Windows PE files"""
    
    def __init__(self):
        super().__init__()
        self.supported_formats = [FileFormat.PE]
        self.supported_architectures = [
            Architecture.X86,
            Architecture.X86_64,
            Architecture.ARM,
            Architecture.ARM64
        ]
        self.logger = logging.getLogger(__name__)
    
    def detect_file_format(self, file_path: str) -> FileFormat:
        """Detect PE file format based on magic bytes"""
        try:
            with open(file_path, 'rb') as f:
                magic = f.read(2)
                
                # PE magic: 'MZ'
                if magic == b'MZ':
                    return FileFormat.PE
                    
        except IOError as e:
            self.logger.error(f"Error reading file {file_path}: {e}")
            
        return FileFormat.UNKNOWN
    
    def detect_architecture(self, file_path: str) -> Architecture:
        """Detect PE architecture"""
        if not PEFILE_AVAILABLE:
            self.logger.error("pefile library not available")
            return Architecture.UNKNOWN
        
        try:
            pe = WindowsSymbolExtractor._get_pe_object(file_path)
            if not pe:
                return Architecture.UNKNOWN
            
            machine = pe.FILE_HEADER.Machine
            
            arch_map = {
                0x14c: Architecture.X86,      # IMAGE_FILE_MACHINE_I386
                0x8664: Architecture.X86_64,  # IMAGE_FILE_MACHINE_AMD64
                0x1c0: Architecture.ARM,      # IMAGE_FILE_MACHINE_ARM
                0xaa64: Architecture.ARM64,   # IMAGE_FILE_MACHINE_ARM64
            }
            
            return arch_map.get(machine, Architecture.UNKNOWN)
        except Exception as e:
            self.logger.error(f"Error detecting PE architecture: {e}")
            return Architecture.UNKNOWN
    
    def extract_code_sections(self, file_path: str) -> List[Tuple[bytes, int]]:
        """Extract code sections from PE file"""
        if not PEFILE_AVAILABLE:
            self.logger.error("pefile library not available")
            return []
        
        code_sections = []
        
        try:
            pe = WindowsSymbolExtractor._get_pe_object(file_path)
            if not pe:
                return code_sections
            
            for section in pe.sections:
                if section.Characteristics & 0x20000000:  # IMAGE_SCN_MEM_EXECUTE
                    code = section.get_data()
                    address = pe.OPTIONAL_HEADER.ImageBase + section.VirtualAddress
                    code_sections.append((code, address))
                    section_name = section.Name.decode().rstrip('\x00')
                    self.logger.info(f"Found executable section: {section_name} at 0x{address:x}")
        except Exception as e:
            self.logger.error(f"Error extracting PE code sections: {e}")
        
        return code_sections
    
    def get_detailed_info(self, file_path: str) -> Dict[str, Any]:
        """Get detailed PE information"""
        if not PEFILE_AVAILABLE:
            self.logger.error("pefile library not available")
            return {}
        
        info = {}
        
        try:
            pe = WindowsSymbolExtractor._get_pe_object(file_path)
            if not pe:
                return info
            
            info['entry_point'] = f"0x{pe.OPTIONAL_HEADER.AddressOfEntryPoint + pe.OPTIONAL_HEADER.ImageBase:x}"
            info['image_base'] = f"0x{pe.OPTIONAL_HEADER.ImageBase:x}"
            info['size_of_image'] = pe.OPTIONAL_HEADER.SizeOfImage
            info['size_of_headers'] = pe.OPTIONAL_HEADER.SizeOfHeaders
            info['subsystem'] = pe.OPTIONAL_HEADER.Subsystem
            info['dll_characteristics'] = pe.OPTIONAL_HEADER.DllCharacteristics
            info['machine_type'] = pe.FILE_HEADER.Machine
            info['number_of_sections'] = pe.FILE_HEADER.NumberOfSections
            info['time_date_stamp'] = pe.FILE_HEADER.TimeDateStamp
            info['sections'] = []
            
            for section in pe.sections:
                section_info = {
                    'name': section.Name.decode().rstrip('\x00'),
                    'virtual_address': f"0x{section.VirtualAddress:x}",
                    'virtual_size': section.Misc_VirtualSize,
                    'raw_size': section.SizeOfRawData,
                    'characteristics': section.Characteristics
                }
                info['sections'].append(section_info)
            
            # Get import information
            info['imports'] = []
            if hasattr(pe, 'DIRECTORY_ENTRY_IMPORT'):
                for entry in pe.DIRECTORY_ENTRY_IMPORT:
                    dll_info = {
                        'dll_name': entry.dll.decode(),
                        'functions': []
                    }
                    for imp in entry.imports:
                        if imp.name:
                            dll_info['functions'].append({
                                'name': imp.name.decode(),
                                'address': f"0x{imp.address:x}" if imp.address else "Unknown",
                                'ordinal': imp.ordinal
                            })
                    info['imports'].append(dll_info)
            
            # Get export information
            info['exports'] = []
            if hasattr(pe, 'DIRECTORY_ENTRY_EXPORT'):
                for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
                    export_info = {
                        'name': exp.name.decode() if exp.name else f"Ordinal_{exp.ordinal}",
                        'address': f"0x{pe.OPTIONAL_HEADER.ImageBase + exp.address:x}",
                        'ordinal': exp.ordinal
                    }
                    info['exports'].append(export_info)
            
        except Exception as e:
            self.logger.error(f"Error getting PE detailed info: {e}")
        
        return info
    
    def analyze_pe_symbols(self, file_path: str):
        """Analyze PE symbols for functions and classes"""
        try:
            # Use the new architecture: extract symbols then analyze them
            from .symbol_extractor import WindowsSymbolExtractor
            from ..symbol_analyzer_factory import SymbolAnalyzerFactory
            from ..types import Platform
            
            # Extract raw symbols
            symbol_extractor = WindowsSymbolExtractor()
            raw_symbols = symbol_extractor.extract_symbols(file_path)
            
            if not raw_symbols:
                return [], []
            
            # Detect platform
            architecture = self.detect_architecture(file_path)
            platform = Platform.WINDOWS_X86_64  # Default
            if architecture == Architecture.X86:
                platform = Platform.WINDOWS_X86
            
            # Create platform-specific analyzer and analyze
            analyzer = SymbolAnalyzerFactory.create(platform)
            if analyzer:
                return analyzer.analyze_symbols(raw_symbols)
            
            return [], []
        except Exception as e:
            self.logger.error(f"Error analyzing PE symbols: {e}")
            return [], []