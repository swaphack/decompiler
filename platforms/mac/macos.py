#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
macOS Platform Handler
=======================

Handles Mach-O (Mach Object) files for macOS systems.
Supports architectures: x86, x86_64, ARM64
"""

import os
import struct
import logging
from typing import List, Tuple, Dict, Any

from ..base import BasePlatformHandler, FileFormat, Architecture


class MacOSHandler(BasePlatformHandler):
    """Handler for macOS Mach-O files"""
    
    def __init__(self):
        super().__init__()
        self.supported_formats = [FileFormat.MACH_O]
        self.supported_architectures = [
            Architecture.X86,
            Architecture.X86_64,
            Architecture.ARM64
        ]
        self.logger = logging.getLogger(__name__)
    
    def detect_file_format(self, file_path: str) -> FileFormat:
        """Detect Mach-O file format based on magic bytes"""
        try:
            with open(file_path, 'rb') as f:
                magic = f.read(4)
                
                # Mach-O magic numbers
                if magic in [b'\xfe\xed\xfa\xce', b'\xce\xfa\xed\xfe',  # 32-bit
                           b'\xfe\xed\xfa\xcf', b'\xcf\xfa\xed\xfe']:  # 64-bit
                    return FileFormat.MACH_O
                
                # Universal binary (fat binary)
                if magic in [b'\xca\xfe\xba\xbe', b'\xbe\xba\xfe\xca']:
                    return FileFormat.MACH_O
                    
        except IOError as e:
            self.logger.error(f"Error reading file {file_path}: {e}")
            
        return FileFormat.UNKNOWN
    
    def detect_architecture(self, file_path: str) -> Architecture:
        """Detect Mach-O architecture"""
        try:
            with open(file_path, 'rb') as f:
                magic = struct.unpack('<I', f.read(4))[0]
                
                if magic in [0xfeedface, 0xcefaedfe]:  # 32-bit
                    f.seek(4)
                    cputype = struct.unpack('<I', f.read(4))[0]
                elif magic in [0xfeedfacf, 0xcffaedfe]:  # 64-bit
                    f.seek(4)
                    cputype = struct.unpack('<I', f.read(4))[0]
                elif magic in [0xcafebabe, 0xbebafeca]:  # Universal binary
                    # Handle fat binary - return the first architecture for now
                    f.seek(4)
                    nfat_arch = struct.unpack('>I', f.read(4))[0]
                    if nfat_arch > 0:
                        # Read first fat_arch structure
                        cputype = struct.unpack('>I', f.read(4))[0]
                    else:
                        return Architecture.UNKNOWN
                else:
                    return Architecture.UNKNOWN
                
                arch_map = {
                    7: Architecture.X86,           # CPU_TYPE_X86
                    0x01000007: Architecture.X86_64,    # CPU_TYPE_X86_64
                    12: Architecture.ARM,          # CPU_TYPE_ARM
                    0x0100000c: Architecture.ARM64,     # CPU_TYPE_ARM64
                }
                
                return arch_map.get(cputype, Architecture.UNKNOWN)
        except Exception as e:
            self.logger.error(f"Error detecting Mach-O architecture: {e}")
            return Architecture.UNKNOWN
    
    def extract_code_sections(self, file_path: str) -> List[Tuple[bytes, int]]:
        """Extract code sections from Mach-O file (basic implementation)"""
        # This is a simplified implementation
        # For full Mach-O support, consider using libraries like macholib
        self.logger.warning("Mach-O code extraction is limited. Consider using specialized tools like otool or macholib.")
        
        code_sections = []
        
        try:
            with open(file_path, 'rb') as f:
                magic = struct.unpack('<I', f.read(4))[0]
                
                if magic in [0xfeedfacf, 0xcffaedfe]:  # 64-bit
                    # Basic 64-bit Mach-O parsing
                    f.seek(0)
                    # This is a very basic implementation
                    # A full implementation would parse the load commands
                    # to find __TEXT segments with executable sections
                    
                    # For now, just read a portion as placeholder
                    f.seek(0x1000)  # Common offset for code
                    code = f.read(0x1000)  # Read 4KB as example
                    if code:
                        code_sections.append((code, 0x1000))
                        self.logger.info("Found potential code section at 0x1000 (basic implementation)")
                
        except Exception as e:
            self.logger.error(f"Error extracting Mach-O code sections: {e}")
        
        return code_sections
    
    def get_detailed_info(self, file_path: str) -> Dict[str, Any]:
        """Get detailed Mach-O information"""
        info = {}
        
        try:
            with open(file_path, 'rb') as f:
                magic = struct.unpack('<I', f.read(4))[0]
                
                info['magic'] = f"0x{magic:x}"
                
                if magic in [0xfeedface, 0xcefaedfe]:  # 32-bit
                    info['architecture'] = "32-bit"
                    cputype = struct.unpack('<I', f.read(4))[0]
                    cpusubtype = struct.unpack('<I', f.read(4))[0]
                    filetype = struct.unpack('<I', f.read(4))[0]
                    ncmds = struct.unpack('<I', f.read(4))[0]
                    sizeofcmds = struct.unpack('<I', f.read(4))[0]
                    flags = struct.unpack('<I', f.read(4))[0]
                elif magic in [0xfeedfacf, 0xcffaedfe]:  # 64-bit
                    info['architecture'] = "64-bit"
                    cputype = struct.unpack('<I', f.read(4))[0]
                    cpusubtype = struct.unpack('<I', f.read(4))[0]
                    filetype = struct.unpack('<I', f.read(4))[0]
                    ncmds = struct.unpack('<I', f.read(4))[0]
                    sizeofcmds = struct.unpack('<I', f.read(4))[0]
                    flags = struct.unpack('<I', f.read(4))[0]
                    reserved = struct.unpack('<I', f.read(4))[0]
                elif magic in [0xcafebabe, 0xbebafeca]:  # Universal binary
                    info['architecture'] = "Universal Binary"
                    nfat_arch = struct.unpack('>I', f.read(4))[0]
                    info['architectures_count'] = nfat_arch
                    return info
                else:
                    info['error'] = "Unknown Mach-O format"
                    return info
                
                info['cpu_type'] = cputype
                info['cpu_subtype'] = cpusubtype
                info['file_type'] = filetype
                info['load_commands_count'] = ncmds
                info['load_commands_size'] = sizeofcmds
                info['flags'] = flags
                
                # Map CPU types to readable names
                cpu_type_map = {
                    1: "VAX",
                    6: "MC680x0",
                    7: "X86",
                    10: "MC98000",
                    11: "HPPA",
                    12: "ARM",
                    13: "MC88000",
                    14: "SPARC",
                    15: "I860",
                    16: "Alpha",
                    18: "PowerPC",
                    0x01000007: "X86_64",
                    0x0100000c: "ARM64",
                    0x01000012: "PowerPC64"
                }
                
                info['cpu_type_name'] = cpu_type_map.get(cputype, f"Unknown ({cputype})")
                
                # Map file types to readable names
                file_type_map = {
                    1: "Object file",
                    2: "Executable",
                    3: "Fixed VM library",
                    4: "Core file",
                    5: "Preloaded executable",
                    6: "Dynamic library",
                    7: "Dynamic linker",
                    8: "Bundle",
                    9: "Dynamic library stub",
                    10: "Companion file",
                    11: "Dynamic library stub for static linking"
                }
                
                info['file_type_name'] = file_type_map.get(filetype, f"Unknown ({filetype})")
                
        except Exception as e:
            self.logger.error(f"Error getting Mach-O detailed info: {e}")
            info['error'] = str(e)
        
        return info
    
    def analyze_macho_symbols(self, file_path: str):
        """Analyze Mach-O symbols for functions and classes"""
        try:
            # Use the new architecture: extract symbols then analyze them
            from .symbol_extractor import MacOSSymbolExtractor
            from ..symbol_analyzer_factory import SymbolAnalyzerFactory
            from ..types import Platform
            
            # Extract raw symbols
            symbol_extractor = MacOSSymbolExtractor()
            raw_symbols = symbol_extractor.extract_symbols(file_path)
            
            if not raw_symbols:
                return [], []
            
            # Detect platform
            architecture = self.detect_architecture(file_path)
            platform = Platform.MACOS_X86_64  # Default
            if architecture == Architecture.ARM64:
                platform = Platform.MACOS_ARM64
            
            # Create platform-specific analyzer and analyze
            analyzer = SymbolAnalyzerFactory.create(platform)
            if analyzer:
                return analyzer.analyze_symbols(raw_symbols)
            
            return [], []
        except Exception as e:
            self.logger.error(f"Error analyzing Mach-O symbols: {e}")
            return [], []