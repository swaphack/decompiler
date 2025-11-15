#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Windows Symbol Extractor
========================

Extracts raw symbol table data from PE files.
Includes caching for pefile.PE objects.
"""

import os
import logging
from typing import List, Optional, Any
from collections import OrderedDict

try:
    import pefile
    PEFILE_AVAILABLE = True
except ImportError:
    PEFILE_AVAILABLE = False

from ..base_symbol_extractor import BaseSymbolExtractor, RawSymbol


class WindowsSymbolExtractor(BaseSymbolExtractor):
    """Extracts raw symbol table data from PE files"""
    
    # Class-level cache for pefile.PE objects
    _pe_cache: OrderedDict[str, Any] = OrderedDict()
    _pe_cache_max_size = 10  # Maximum number of cached PE objects
    
    def __init__(self):
        super().__init__()
    
    @classmethod
    def _get_pe_object(cls, file_path: str) -> Optional[Any]:
        """Get pefile.PE object with caching"""
        if not PEFILE_AVAILABLE:
            return None
        
        # Generate cache key based on file path, modification time, and size
        try:
            stat = os.stat(file_path)
            cache_key = f"{file_path}:{stat.st_mtime}:{stat.st_size}"
        except OSError:
            # If we can't stat the file, use path only
            cache_key = file_path
        
        # Check cache
        if cache_key in cls._pe_cache:
            # Move to end (most recently used)
            cls._pe_cache.move_to_end(cache_key)
            return cls._pe_cache[cache_key]
        
        # Create new PE object
        try:
            pe = pefile.PE(file_path)
            
            # Add to cache
            cls._pe_cache[cache_key] = pe
            cls._pe_cache.move_to_end(cache_key)
            
            # Clean cache if needed (FIFO eviction)
            if len(cls._pe_cache) > cls._pe_cache_max_size:
                oldest_key = next(iter(cls._pe_cache))
                old_pe = cls._pe_cache.pop(oldest_key)
                # Clean up old PE object if needed
                try:
                    old_pe.close()
                except:
                    pass
            
            return pe
        except Exception as e:
            logging.getLogger(__name__).error(f"Error creating PE object for {file_path}: {e}")
            return None
    
    @classmethod
    def clear_pe_cache(cls):
        """Clear the PE cache"""
        for pe in cls._pe_cache.values():
            try:
                pe.close()
            except:
                pass
        cls._pe_cache.clear()
    
    @classmethod
    def get_cache_stats(cls) -> dict:
        """Get cache statistics"""
        return {
            'size': len(cls._pe_cache),
            'max_size': cls._pe_cache_max_size,
            'keys': list(cls._pe_cache.keys())
        }
    
    def extract_symbols(self, file_path: str) -> List[RawSymbol]:
        """Extract symbols from PE file"""
        symbols = []
        symbol_names = set()  # Track unique symbol names to avoid duplicates
        
        if not PEFILE_AVAILABLE:
            self.logger.warning("PE tools not available")
            return symbols
        
        pe = self._get_pe_object(file_path)
        if not pe:
            return symbols
        
        try:
            # Extract exports
            if hasattr(pe, 'DIRECTORY_ENTRY_EXPORT') and pe.DIRECTORY_ENTRY_EXPORT:
                for export in pe.DIRECTORY_ENTRY_EXPORT.symbols:
                    try:
                        if export.name:
                            name = export.name.decode('utf-8', errors='ignore')
                            if name and name.strip() and name not in symbol_names:
                                # Calculate actual address (RVA + ImageBase)
                                address = export.address if hasattr(export, 'address') else 0
                                if address and hasattr(pe, 'OPTIONAL_HEADER'):
                                    address = pe.OPTIONAL_HEADER.ImageBase + address
                                
                                symbols.append(RawSymbol(
                                    name=name,
                                    address=address,
                                    size=0,
                                    symbol_type='STT_FUNC',
                                    binding='STB_GLOBAL',
                                    mangled_name=name,
                                    is_exported=True
                                ))
                                symbol_names.add(name)
                    except Exception as e:
                        self.logger.warning(f"Error processing PE export: {e}")
                        continue
            
            # Extract imports
            if hasattr(pe, 'DIRECTORY_ENTRY_IMPORT') and pe.DIRECTORY_ENTRY_IMPORT:
                for entry in pe.DIRECTORY_ENTRY_IMPORT:
                    try:
                        for imp in entry.imports:
                            try:
                                if imp.name:
                                    name = imp.name.decode('utf-8', errors='ignore')
                                    if name and name.strip() and name not in symbol_names:
                                        address = imp.address if hasattr(imp, 'address') else 0
                                        symbols.append(RawSymbol(
                                            name=name,
                                            address=address,
                                            size=0,
                                            symbol_type='STT_FUNC',
                                            binding='STB_GLOBAL',
                                            mangled_name=name,
                                            is_imported=True
                                        ))
                                        symbol_names.add(name)
                            except Exception as e:
                                self.logger.warning(f"Error processing PE import: {e}")
                                continue
                    except Exception as e:
                        self.logger.warning(f"Error processing PE import entry: {e}")
                        continue
            
            # Extract delay-loaded imports
            if hasattr(pe, 'DIRECTORY_ENTRY_DELAY_IMPORT') and pe.DIRECTORY_ENTRY_DELAY_IMPORT:
                for entry in pe.DIRECTORY_ENTRY_DELAY_IMPORT:
                    try:
                        dll_name = entry.dll.decode('utf-8', errors='ignore') if entry.dll else ""
                        for imp in entry.imports:
                            try:
                                if imp.name:
                                    name = imp.name.decode('utf-8', errors='ignore')
                                    if name and name.strip() and name not in symbol_names:
                                        address = imp.address if hasattr(imp, 'address') else 0
                                        symbols.append(RawSymbol(
                                            name=name,
                                            address=address,
                                            size=0,
                                            symbol_type='STT_FUNC',
                                            binding='STB_GLOBAL',
                                            mangled_name=name,
                                            is_imported=True
                                        ))
                                        symbol_names.add(name)
                            except Exception as e:
                                self.logger.warning(f"Error processing delay import: {e}")
                                continue
                    except Exception as e:
                        self.logger.warning(f"Error processing delay import entry: {e}")
                        continue
            
            # Extract COFF symbol table if available
            if hasattr(pe, 'FILE_HEADER') and hasattr(pe.FILE_HEADER, 'NumberOfSymbols'):
                if pe.FILE_HEADER.NumberOfSymbols > 0 and hasattr(pe, 'Symbols'):
                    try:
                        for symbol in pe.Symbols:
                            try:
                                if symbol.Name:
                                    name = symbol.Name.decode('utf-8', errors='ignore')
                                    if name and name.strip() and name not in symbol_names:
                                        # Get symbol value (address)
                                        value = symbol.Value if hasattr(symbol, 'Value') else 0
                                        if value and hasattr(pe, 'OPTIONAL_HEADER'):
                                            # Add section base address if section number is valid
                                            section_num = symbol.SectionNumber if hasattr(symbol, 'SectionNumber') else 0
                                            if 1 <= section_num <= len(pe.sections):
                                                section = pe.sections[section_num - 1]
                                                value = pe.OPTIONAL_HEADER.ImageBase + section.VirtualAddress + value
                                        
                                        # Determine symbol type
                                        symbol_type = 'STT_FUNC'
                                        if hasattr(symbol, 'Type'):
                                            # Check if it's a function (0x20) or data (0x0)
                                            if symbol.Type == 0x20:
                                                symbol_type = 'STT_FUNC'
                                            else:
                                                symbol_type = 'STT_OBJECT'
                                        
                                        symbols.append(RawSymbol(
                                            name=name,
                                            address=value,
                                            size=0,
                                            symbol_type=symbol_type,
                                            binding='STB_GLOBAL' if hasattr(symbol, 'StorageClass') and symbol.StorageClass == 2 else 'STB_LOCAL',
                                            mangled_name=name
                                        ))
                                        symbol_names.add(name)
                            except Exception as e:
                                self.logger.warning(f"Error processing COFF symbol: {e}")
                                continue
                    except Exception as e:
                        self.logger.warning(f"Error extracting COFF symbols: {e}")
            
            # Extract debug symbols (CodeView, PDB references)
            if hasattr(pe, 'DIRECTORY_ENTRY_DEBUG') and pe.DIRECTORY_ENTRY_DEBUG:
                for debug_entry in pe.DIRECTORY_ENTRY_DEBUG:
                    try:
                        # Check for CodeView debug info
                        if hasattr(debug_entry, 'entry') and debug_entry.entry:
                            debug_type = debug_entry.entry.Type if hasattr(debug_entry.entry, 'Type') else 0
                            # IMAGE_DEBUG_TYPE_CODEVIEW = 2
                            if debug_type == 2:
                                # Try to extract symbols from CodeView debug info
                                # This is a simplified extraction - full CodeView parsing is complex
                                if hasattr(debug_entry, 'struct') and debug_entry.struct:
                                    # CodeView debug info may contain function names
                                    # Note: Full CodeView parsing requires specialized libraries
                                    pass
                    except Exception as e:
                        self.logger.debug(f"Error processing debug entry: {e}")
                        continue
            
            # Extract function symbols from code sections by analyzing entry points
            # This is a heuristic approach - look for common function prologues
            try:
                image_base = pe.OPTIONAL_HEADER.ImageBase if hasattr(pe, 'OPTIONAL_HEADER') else 0
                for section in pe.sections:
                    section_name = section.Name.decode('utf-8', errors='ignore').rstrip('\x00')
                    # Check if it's a code section
                    if section.Characteristics & 0x20000000:  # IMAGE_SCN_MEM_EXECUTE
                        try:
                            section_data = section.get_data()
                            section_rva = section.VirtualAddress
                            section_base = image_base + section_rva
                            
                            # Look for function entry points (common patterns)
                            # This is a simple heuristic - can be improved with more sophisticated analysis
                            # Common x86/x64 function prologues:
                            # - push ebp; mov ebp, esp (x86)
                            # - sub rsp, XX (x64)
                            # - mov [rsp+XX], rXX (x64)
                            
                            # For now, we'll skip this as it requires more sophisticated analysis
                            # and may produce false positives
                            
                        except Exception as e:
                            self.logger.debug(f"Error analyzing section {section_name}: {e}")
                            continue
            except Exception as e:
                self.logger.debug(f"Error extracting symbols from code sections: {e}")
                
        except Exception as e:
            self.logger.error(f"Error extracting PE symbols: {e}")
        
        self.logger.info(f"Extracted {len(symbols)} symbols from {file_path}")
        return symbols

