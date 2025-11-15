#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Linux Symbol Extractor
======================

Extracts raw symbol table data from ELF files.
"""

import logging
from typing import List, Optional, Any

try:
    from elftools.elf.elffile import ELFFile
    from elftools.elf.sections import SymbolTableSection
    from elftools.dwarf.dwarfinfo import DWARFInfo
    ELFTOOLS_AVAILABLE = True
except ImportError:
    ELFTOOLS_AVAILABLE = False

from ..base_symbol_extractor import BaseSymbolExtractor, RawSymbol


class LinuxSymbolExtractor(BaseSymbolExtractor):
    """Extracts raw symbol table data from ELF files"""
    
    def extract_symbols(self, file_path: str) -> List[RawSymbol]:
        """Extract symbols from ELF file"""
        symbols = []
        
        if not ELFTOOLS_AVAILABLE:
            self.logger.warning("ELF tools not available")
            return symbols
        
        try:
            with open(file_path, 'rb') as f:
                elf_file = ELFFile(f)
                
                # Extract symbol tables
                for section in elf_file.iter_sections():
                    if isinstance(section, SymbolTableSection):
                        for symbol in section.iter_symbols():
                            try:
                                if symbol.name and symbol.name.strip():
                                    raw_symbol = self._parse_elf_symbol(symbol)
                                    if raw_symbol:
                                        symbols.append(raw_symbol)
                            except Exception as e:
                                self.logger.warning(f"Error processing ELF symbol: {e}")
                                continue
        except Exception as e:
            self.logger.error(f"Error extracting ELF symbols: {e}")
        
        return symbols
    
    def _parse_elf_symbol(self, symbol) -> Optional[RawSymbol]:
        """Parse ELF symbol into RawSymbol"""
        try:
            name = symbol.name
            if not name or name.startswith('.'):
                return None
            
            entry = symbol.entry
            address = entry.get('st_value', 0)
            size = entry.get('st_size', 0)
            st_info = entry.get('st_info', {})
            
            if isinstance(st_info, dict):
                symbol_type = st_info.get('type', ' ')
                binding = st_info.get('bind', ' ')
            else:
                symbol_type = str(st_info) if st_info else ' '
                binding = ''
            
            section_index = entry.get('st_shndx', 0)
            
            return RawSymbol(
                name=name,
                address=address,
                size=size,
                symbol_type=symbol_type,
                binding=binding,
                section_index=section_index,
                mangled_name=name
            )
        except Exception as e:
            self.logger.warning(f"Error parsing ELF symbol: {e}")
            return None
    
    def get_dwarf_info(self, file_path: str) -> Optional[Any]:
        """Get DWARF debug information if available"""
        if not ELFTOOLS_AVAILABLE:
            return None
        
        try:
            with open(file_path, 'rb') as f:
                elf_file = ELFFile(f)
                if elf_file.has_dwarf_info():
                    return elf_file.get_dwarf_info()
        except Exception as e:
            self.logger.warning(f"Error getting DWARF info: {e}")
        
        return None

