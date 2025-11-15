#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Linux Platform Handler
=======================

Handles ELF (Executable and Linkable Format) files for Linux systems.
Supports architectures: x86, x86_64, ARM, ARM64, MIPS, PowerPC
"""

import os
import logging
from typing import List, Tuple, Dict, Any

try:
    from elftools.elf.elffile import ELFFile
    from elftools.elf.sections import SymbolTableSection
    ELFTOOLS_AVAILABLE = True
except ImportError:
    ELFTOOLS_AVAILABLE = False

from ..base import BasePlatformHandler, FileFormat, Architecture
from ..types import Platform


class LinuxHandler(BasePlatformHandler):
    """Handler for Linux ELF files"""
    
    def __init__(self):
        super().__init__()
        self.supported_formats = [FileFormat.ELF]
        self.supported_architectures = [
            Architecture.X86,
            Architecture.X86_64,
            Architecture.ARM,
            Architecture.ARM64,
            Architecture.MIPS,
            Architecture.PPC
        ]
        self.logger = logging.getLogger(__name__)
    
    def detect_file_format(self, file_path: str) -> FileFormat:
        """Detect ELF file format based on magic bytes"""
        try:
            with open(file_path, 'rb') as f:
                magic = f.read(4)
                
                # ELF magic: 0x7f 'E' 'L' 'F'
                if magic == b'\x7fELF':
                    return FileFormat.ELF
                    
        except IOError as e:
            self.logger.error(f"Error reading file {file_path}: {e}")
            
        return FileFormat.UNKNOWN
    
    def detect_architecture(self, file_path: str) -> Architecture:
        """Detect ELF architecture"""
        if not ELFTOOLS_AVAILABLE:
            self.logger.error("pyelftools library not available")
            return Architecture.UNKNOWN
        
        try:
            with open(file_path, 'rb') as f:
                elf_file = ELFFile(f)
                machine = elf_file.header['e_machine']
                
                arch_map = {
                    'EM_386': Architecture.X86,
                    'EM_X86_64': Architecture.X86_64,
                    'EM_ARM': Architecture.ARM,
                    'EM_AARCH64': Architecture.ARM64,
                    'EM_MIPS': Architecture.MIPS,
                    'EM_PPC': Architecture.PPC,
                    'EM_PPC64': Architecture.PPC
                }
                
                return arch_map.get(machine, Architecture.UNKNOWN)
        except Exception as e:
            self.logger.error(f"Error detecting ELF architecture: {e}")
            return Architecture.UNKNOWN
    
    def extract_code_sections(self, file_path: str) -> List[Tuple[bytes, int]]:
        """Extract code sections from ELF file"""
        if not ELFTOOLS_AVAILABLE:
            self.logger.error("pyelftools library not available")
            return []
        
        code_sections = []
        
        try:
            with open(file_path, 'rb') as f:
                elf_file = ELFFile(f)
                
                for section in elf_file.iter_sections():
                    if section['sh_flags'] & 0x4:  # SHF_EXECINSTR
                        code = section.data()
                        address = section['sh_addr']
                        code_sections.append((code, address))
                        self.logger.info(f"Found executable section: {section.name} at 0x{address:x}")
        except Exception as e:
            self.logger.error(f"Error extracting ELF code sections: {e}")
        
        return code_sections
    
    def get_detailed_info(self, file_path: str) -> Dict[str, Any]:
        """Get detailed ELF information"""
        if not ELFTOOLS_AVAILABLE:
            self.logger.error("pyelftools library not available")
            return {}
        
        info = {}
        
        try:
            with open(file_path, 'rb') as f:
                elf_file = ELFFile(f)
                header = elf_file.header
                
                info['entry_point'] = f"0x{header['e_entry']:x}"
                info['elf_class'] = header['e_ident']['EI_CLASS']
                info['data_encoding'] = header['e_ident']['EI_DATA']
                info['elf_version'] = header['e_ident']['EI_VERSION']
                info['os_abi'] = header['e_ident']['EI_OSABI']
                info['machine_type'] = header['e_machine']
                info['sections'] = []
                
                for section in elf_file.iter_sections():
                    section_info = {
                        'name': section.name,
                        'type': section['sh_type'],
                        'address': f"0x{section['sh_addr']:x}",
                        'size': section['sh_size'],
                        'flags': section['sh_flags']
                    }
                    info['sections'].append(section_info)
                
                # Get symbol information
                info['symbols'] = []
                for section in elf_file.iter_sections():
                    if isinstance(section, SymbolTableSection):
                        for symbol in section.iter_symbols():
                            if symbol.name:
                                symbol_info = {
                                    'name': symbol.name,
                                    'address': f"0x{symbol['st_value']:x}",
                                    'size': symbol['st_size'],
                                    'type': symbol['st_info']['type'],
                                    'binding': symbol['st_info']['bind']
                                }
                                info['symbols'].append(symbol_info)
                
        except Exception as e:
            self.logger.error(f"Error getting ELF detailed info: {e}")
        
        return info
    
    def analyze_elf_symbols(self, file_path: str):
        """Analyze ELF symbols for functions and classes"""
        try:
            # Use the new architecture: extract symbols then analyze them
            from .symbol_extractor import LinuxSymbolExtractor
            from ..symbol_analyzer_factory import SymbolAnalyzerFactory
            from ..types import Platform
            
            # Extract raw symbols
            symbol_extractor = LinuxSymbolExtractor()
            raw_symbols = symbol_extractor.extract_symbols(file_path)
            
            if not raw_symbols:
                return [], [], []
            
            # Detect platform
            architecture = self.detect_architecture(file_path)
            platform = Platform.LINUX_X86_64  # Default
            if architecture == Architecture.X86:
                platform = Platform.LINUX_X86
            elif architecture == Architecture.ARM64:
                platform = Platform.LINUX_ARM64
            elif architecture == Architecture.ARM:
                platform = Platform.LINUX_ARM
            
            # Create platform-specific analyzer and analyze
            analyzer = SymbolAnalyzerFactory.create(platform)
            if analyzer:
                return analyzer.analyze_symbols(raw_symbols)
            
            return [], [], [], []
        except Exception as e:
            self.logger.error(f"Error analyzing ELF symbols: {e}")
            return [], [], []