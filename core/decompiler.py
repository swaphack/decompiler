#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Multi-Platform Decompiler Tool
==============================

A comprehensive decompiler that can handle executable files from Linux, macOS, and Windows,
converting them to assembly code and providing analysis capabilities.

Supported formats:
- Linux: ELF (Executable and Linkable Format)
- macOS: Mach-O (Mach Object)  
- Windows: PE (Portable Executable)

Supported architectures:
- x86, x86_64, ARM, ARM64, MIPS, PowerPC
"""

import os
import sys
import argparse
import logging
from typing import Optional, Dict, List, Tuple, Any

# Import platform-specific handlers
from platforms import PlatformManager, FileFormat, Architecture

# Import split modules
from .errors import DecompilerError
from .file_analyzer import FileAnalyzer
from .disassembler import DisassemblerEngine

try:
    import capstone
    CAPSTONE_AVAILABLE = True
except ImportError:
    CAPSTONE_AVAILABLE = False
    print("Warning: capstone library not found. Install with: pip install capstone")


class Decompiler:
    """Main decompiler class"""
    
    def __init__(self, output_format: str = "text"):
        # Use the new platform manager instead of individual analyzers
        self.platform_manager = PlatformManager()
        # Keep legacy analyzer for backward compatibility
        self.analyzer = FileAnalyzer()
        self.disassembler = DisassemblerEngine() if CAPSTONE_AVAILABLE else None
        self.output_format = output_format
        
        # Initialize function and class analyzers
        self.symbol_analyzer = None
        self.function_searcher = None
        self.class_searcher = None
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def analyze_file(self, file_path: str) -> Dict[str, Any]:
        """Analyze a binary file and return information"""
        if not os.path.exists(file_path):
            raise DecompilerError(f"File not found: {file_path}")
        
        # Use platform manager for detection
        file_format = self.platform_manager.detect_file_format(file_path)
        architecture = self.platform_manager.detect_architecture(file_path, file_format)
        
        file_info = {
            'path': file_path,
            'size': os.path.getsize(file_path),
            'format': file_format.value,
            'architecture': architecture.value,
        }
        
        self.logger.info(f"Analyzed file: {file_path}")
        self.logger.info(f"Format: {file_format.value}, Architecture: {architecture.value}")
        
        return file_info
    
    def extract_code_sections(self, file_path: str) -> List[Tuple[bytes, int]]:
        """Extract executable code sections from the binary"""
        file_format = self.platform_manager.detect_file_format(file_path)
        
        if file_format == FileFormat.UNKNOWN:
            raise DecompilerError(f"Unsupported or unknown file format")
        
        return self.platform_manager.extract_code_sections(file_path, file_format)
    
    # Legacy methods for backward compatibility - use platform manager methods instead
    def _extract_elf_code(self, file_path: str) -> List[Tuple[bytes, int]]:
        """Extract code sections from ELF file (Legacy method)"""
        handler = self.platform_manager.get_handler(FileFormat.ELF)
        if handler:
            return handler.extract_code_sections(file_path)
        return []
    
    def _extract_pe_code(self, file_path: str) -> List[Tuple[bytes, int]]:
        """Extract code sections from PE file (Legacy method)"""
        handler = self.platform_manager.get_handler(FileFormat.PE)
        if handler:
            return handler.extract_code_sections(file_path)
        return []
    
    def _extract_mach_o_code(self, file_path: str) -> List[Tuple[bytes, int]]:
        """Extract code sections from Mach-O file (Legacy method)"""
        handler = self.platform_manager.get_handler(FileFormat.MACH_O)
        if handler:
            return handler.extract_code_sections(file_path)
        return []
    
    def decompile_to_assembly(self, file_path: str, output_path: Optional[str] = None) -> str:
        """Decompile binary file to assembly code"""
        if not self.disassembler:
            raise DecompilerError("Disassembler not available. Install capstone library.")
        
        file_info = self.analyze_file(file_path)
        architecture = Architecture(file_info['architecture'])
        
        if architecture == Architecture.UNKNOWN:
            raise DecompilerError("Unknown or unsupported architecture")
        
        code_sections = self.extract_code_sections(file_path)
        
        if not code_sections:
            raise DecompilerError("No executable code sections found")
        
        assembly_output = []
        assembly_output.append(f"; Decompiled from: {file_path}")
        assembly_output.append(f"; Format: {file_info['format']}")
        assembly_output.append(f"; Architecture: {file_info['architecture']}")
        assembly_output.append(f"; File size: {file_info['size']} bytes")
        assembly_output.append("")
        
        for i, (code, base_addr) in enumerate(code_sections):
            assembly_output.append(f"; Section {i+1} - Base Address: 0x{base_addr:x}")
            assembly_output.append("")
            
            try:
                instructions = self.disassembler.disassemble(code, architecture, base_addr)
                
                for insn in instructions:
                    line = f"{insn['address']}:\t{insn['bytes']} {insn['mnemonic']}\t{insn['operands']}"
                    assembly_output.append(line)
                    
            except Exception as e:
                self.logger.error(f"Error disassembling section {i+1}: {e}")
                assembly_output.append(f"; Error disassembling this section: {e}")
            
            assembly_output.append("")
        
        result = "\n".join(assembly_output)
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(result)
            self.logger.info(f"Assembly saved to: {output_path}")
        
        return result
    
    def get_file_info(self, file_path: str) -> Dict[str, Any]:
        """Get detailed information about the binary file"""
        info = self.analyze_file(file_path)
        self.current_file = file_path
        
        # Use platform manager for detailed information
        file_format = FileFormat(info['format'])
        detailed_info = self.platform_manager.get_detailed_info(file_path, file_format)
        info.update(detailed_info)
        
        # Add function and class analysis - but only if searchers are not already initialized
        # to avoid circular dependency
        if self.symbol_analyzer and not hasattr(self, 'function_searcher'):
            try:
                functions, classes = self.analyze_functions_and_classes(file_path)
                info['functions_count'] = len(functions)
                info['classes_count'] = len(classes)
                info['has_symbols'] = len(functions) > 0 or len(classes) > 0
            except Exception as e:
                self.logger.warning(f"Function/class analysis failed: {e}")
                info['functions_count'] = 0
                info['classes_count'] = 0
                info['has_symbols'] = False
        elif hasattr(self, 'function_searcher') and hasattr(self, 'class_searcher'):
            # Use existing searcher data
            info['functions_count'] = len(self.function_searcher.functions) if self.function_searcher else 0
            info['classes_count'] = len(self.class_searcher.classes) if self.class_searcher else 0
            info['has_symbols'] = info['functions_count'] > 0 or info['classes_count'] > 0
        else:
            # No symbol analyzer available
            info['functions_count'] = 0
            info['classes_count'] = 0
            info['has_symbols'] = False
        
        return info
    
    # Legacy methods for backward compatibility
    def _get_elf_info(self, file_path: str) -> Dict:
        """Get detailed ELF information (Legacy method)"""
        handler = self.platform_manager.get_handler(FileFormat.ELF)
        if handler:
            return handler.get_detailed_info(file_path)
        return {}
    
    def _get_pe_info(self, file_path: str) -> Dict:
        """Get detailed PE information (Legacy method)"""
        handler = self.platform_manager.get_handler(FileFormat.PE)
        if handler:
            return handler.get_detailed_info(file_path)
        return {}
    
    def analyze_functions_and_classes(self, file_path: str) -> Tuple[List, List]:
        """Analyze functions and classes in the binary file"""
        try:
            # Use the new architecture: platforms extracts symbols, platform-specific analyzers analyze them
            from platforms.symbol_extractor_factory import SymbolExtractorFactory
            from platforms.symbol_analyzer_factory import SymbolAnalyzerFactory
            from platforms.types import Platform
            
            # Extract raw symbols using platform-specific extractor
            file_format = self.platform_manager.detect_file_format(file_path)
            symbol_extractor = SymbolExtractorFactory.create(file_format)
            if not symbol_extractor:
                self.logger.warning("No symbol extractor available for file format")
                return [], []
            
            raw_symbols = symbol_extractor.extract_symbols(file_path)
            
            if not raw_symbols:
                self.logger.warning("No symbols extracted from file")
                return [], []
            
            # Detect platform for analysis
            file_format = self.platform_manager.detect_file_format(file_path)
            architecture = self.platform_manager.detect_architecture(file_path, file_format)
            
            # Map to Platform enum (simplified mapping)
            platform = Platform.UNKNOWN
            if file_format == FileFormat.ELF:
                if architecture == Architecture.X86_64:
                    platform = Platform.LINUX_X86_64
                elif architecture == Architecture.X86:
                    platform = Platform.LINUX_X86
                elif architecture == Architecture.ARM64:
                    platform = Platform.LINUX_ARM64
                elif architecture == Architecture.ARM:
                    platform = Platform.LINUX_ARM
            elif file_format == FileFormat.PE:
                if architecture == Architecture.X86_64:
                    platform = Platform.WINDOWS_X86_64
                elif architecture == Architecture.X86:
                    platform = Platform.WINDOWS_X86
            elif file_format == FileFormat.MACH_O:
                if architecture == Architecture.X86_64:
                    platform = Platform.MACOS_X86_64
                elif architecture == Architecture.ARM64:
                    platform = Platform.MACOS_ARM64
            
            # Create platform-specific symbol analyzer
            symbol_analyzer = SymbolAnalyzerFactory.create(platform)
            if not symbol_analyzer:
                self.logger.warning(f"Could not create symbol analyzer for platform: {platform}")
                return [], []
            
            # Analyze symbols to extract functions, classes, and constants
            functions, classes, constants = symbol_analyzer.analyze_symbols(raw_symbols)
            # Store constants for later use
            self.global_constants = constants
            
            # Apply enhanced class analysis to improve results
            try:
                from core.classes.class_analyzer import ClassAnalyzer
                class_analyzer = ClassAnalyzer()
                enhanced_classes = class_analyzer.enhance_class_analysis(functions, classes)
                self.logger.info(f"Enhanced class analysis: {len(enhanced_classes)} classes with improved method/member info")
                classes = enhanced_classes
            except ImportError:
                self.logger.warning("Enhanced class analyzer not available, using basic analysis")
            except Exception as e:
                self.logger.warning(f"Enhanced class analysis failed: {e}, using basic results")
            
            self.logger.info(f"Found {len(functions)} functions and {len(classes)} classes")
            
            # Initialize searchers for later use
            from core.functions.searchers import FunctionSearcher
            from core.classes.searchers import ClassSearcher
            self.function_searcher = FunctionSearcher(functions)
            self.class_searcher = ClassSearcher(classes)
            
            return functions, classes
            
        except Exception as e:
            self.logger.error(f"Error analyzing functions and classes: {e}")
            return [], []
    
    def get_all_symbols(self, file_path: str = None, functions: List = None, classes: List = None) -> List[Dict]:
        """Get all symbols (functions, classes, variables, etc.) from the binary file
        
        Args:
            file_path: Path to binary file (if functions/classes not provided)
            functions: Optional pre-analyzed functions list
            classes: Optional pre-analyzed classes list
        """
        try:
            symbols = []
            
            # Get functions and classes if not provided
            if functions is None or classes is None:
                if file_path:
                    functions, classes = self.analyze_functions_and_classes(file_path)
                elif self.function_searcher and self.class_searcher:
                    # Use existing searchers if available
                    functions = self.function_searcher.functions if self.function_searcher else []
                    classes = self.class_searcher.classes if self.class_searcher else []
                else:
                    self.logger.warning("No file path or pre-analyzed data provided")
                    return []
            
            # Add functions as symbols
            for func in functions:
                symbols.append({
                    'name': getattr(func, 'actual_name', getattr(func, 'name', 'unknown')),
                    'mangled_name': getattr(func, 'mangled_name', ''),
                    'type': 'function',
                    'address': f"0x{func.address:x}" if hasattr(func, 'address') and func.address else "Unknown",
                    'size': getattr(func, 'size', 0),
                    'function_type': getattr(func, 'function_type', type('obj', (object,), {'value': 'unknown'})).value,
                    'class_name': getattr(func, 'class_name', ''),
                    'namespace': getattr(func, 'namespace', ''),
                    'is_exported': getattr(func, 'is_exported', False),
                    'is_imported': getattr(func, 'is_imported', False),
                    'object': func  # Keep reference to original object
                })
            
            # Add classes as symbols
            for cls in classes:
                symbols.append({
                    'name': getattr(cls, 'actual_name', getattr(cls, 'name', 'unknown')),
                    'mangled_name': getattr(cls, 'mangled_name', ''),
                    'type': 'class',
                    'address': 'N/A',
                    'size': getattr(cls, 'size', 0),
                    'function_type': '',
                    'class_name': '',
                    'namespace': getattr(cls, 'namespace', ''),
                    'is_exported': False,
                    'is_imported': False,
                    'object': cls  # Keep reference to original object
                })
            
            # Sort symbols by name
            symbols.sort(key=lambda x: x['name'].lower())
            
            return symbols
            
        except Exception as e:
            self.logger.error(f"Error getting all symbols: {e}")
            return []
    
    def search_functions(self, query: str, fuzzy: bool = True) -> List:
        """Search functions by name"""
        if not self.function_searcher:
            return []
        
        return self.function_searcher.search_by_name(query, fuzzy)
    
    def search_classes(self, query: str, fuzzy: bool = True) -> List:
        """Search classes by name"""
        if not self.class_searcher:
            return []
        
        return self.class_searcher.search_by_name(query, fuzzy)
    
    def get_function_details(self, function_name: str) -> Optional[Dict]:
        """Get detailed information about a specific function"""
        if not self.function_searcher:
            return None
        
        functions = self.function_searcher.search_by_name(function_name, fuzzy=False)
        if not functions:
            return None
        
        func = functions[0]  # Take first exact match
        
        return {
            'name': func.name,
            'actual_name': func.actual_name,
            'mangled_name': func.mangled_name,
            'full_signature': func.full_signature,
            'address': f"0x{func.address:x}" if func.address else "Unknown",
            'size': func.size,
            'type': func.function_type.value,
            'return_type': func.return_type.value,
            'class_name': func.class_name,
            'namespace': func.namespace,
            'parameters': [
                {
                    'name': param.name,
                    'type': param.data_type.value,
                    'is_pointer': param.is_pointer,
                    'is_reference': param.is_reference,
                    'default_value': param.default_value
                }
                for param in func.parameters
            ],
            'calling_convention': func.calling_convention,
            'is_exported': func.is_exported,
            'is_imported': func.is_imported,
            'calls': list(func.calls),
            'called_by': list(func.called_by),
            'assembly_code': func.assembly_code,
            'c_code': func.c_code,
            'source_file': func.source_file,
            'line_number': func.line_number
        }
    
    def get_class_details(self, class_name: str) -> Optional[Dict]:
        """Get detailed information about a specific class"""
        if not self.class_searcher:
            return None
        
        classes = self.class_searcher.search_by_name(class_name, fuzzy=False)
        if not classes:
            return None
        
        cls = classes[0]  # Take first exact match
        
        return {
            'name': cls.name,
            'actual_name': cls.actual_name,
            'full_name': cls.full_name,
            'mangled_name': cls.mangled_name,
            'size': cls.size,
            'namespace': cls.namespace,
            'access_level': cls.access_level,
            'is_template': cls.is_template,
            'template_parameters': cls.template_parameters,
            'is_abstract': cls.is_abstract,
            'base_classes': cls.base_classes,
            'derived_classes': cls.derived_classes,
            'constructor_count': cls.constructor_count,
            'destructor_count': cls.destructor_count,
            'virtual_method_count': cls.virtual_method_count,
            'member_variables': [
                {
                    'name': member.name,
                    'type': member.data_type.value,
                    'offset': member.offset,
                    'size': member.size,
                    'is_static': member.is_static,
                    'is_const': member.is_const,
                    'access_level': member.access_level
                }
                for member in cls.member_variables
            ],
            'methods': [
                {
                    'name': method.name,
                    'actual_name': method.actual_name,
                    'type': method.function_type.value,
                    'return_type': method.return_type.value,
                    'parameters': len(method.parameters),
                    'address': f"0x{method.address:x}" if method.address else "Unknown",
                    'full_signature': method.full_signature
                }
                for method in cls.methods
            ],
            'virtual_table_address': f"0x{cls.virtual_table_address:x}" if cls.virtual_table_address else None,
            'source_file': cls.source_file,
            'line_number': cls.line_number
        }
    
    def get_inheritance_tree(self, class_name: str) -> Dict:
        """Get inheritance tree for a class"""
        if not self.class_searcher:
            return {}
        
        return self.class_searcher.get_inheritance_tree(class_name)
    
    def list_exported_functions(self) -> List:
        """Get list of exported functions"""
        if not self.function_searcher:
            return []
        
        return self.function_searcher.filter_exported()
    
    def list_imported_functions(self) -> List:
        """Get list of imported functions"""
        if not self.function_searcher:
            return []
        
        return self.function_searcher.filter_imported()
    
    def parse_cpp_code(self, cpp_code: str) -> Tuple[List, List]:
        """Parse C++ code to extract functions and classes"""
        # C++ parsing functionality would be in converter module
        # For now, return empty lists
        self.logger.warning("C++ code parsing not yet implemented")
        return [], []
    

def cli_main():
    """CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Multi-Platform Decompiler Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python Decompiler.py analyze binary.exe
  python Decompiler.py disassemble binary.exe -o output.asm
  python Decompiler.py info binary.elf
  python Decompiler.py functions binary.exe --search main
  python Decompiler.py classes binary.exe --search MyClass
        """
    )
    
    parser.add_argument('command', choices=['analyze', 'disassemble', 'info', 'functions', 'classes'],
                       help='Command to execute')
    parser.add_argument('file', help='Binary file to process')
    parser.add_argument('-o', '--output', help='Output file path')
    parser.add_argument('-v', '--verbose', action='store_true',
                       help='Enable verbose logging')
    parser.add_argument('--search', help='Search term for functions/classes')
    parser.add_argument('--fuzzy', action='store_true', 
                       help='Enable fuzzy search (default: exact match)')
    parser.add_argument('--exported', action='store_true',
                       help='Show only exported functions')
    parser.add_argument('--imported', action='store_true',
                       help='Show only imported functions')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        decompiler = Decompiler()
        
        if args.command == 'analyze':
            info = decompiler.analyze_file(args.file)
            print(f"File: {info['path']}")
            print(f"Format: {info['format']}")
            print(f"Architecture: {info['architecture']}")
            print(f"Size: {info['size']} bytes")
            
        elif args.command == 'disassemble':
            result = decompiler.decompile_to_assembly(args.file, args.output)
            if not args.output:
                print(result)
                
        elif args.command == 'info':
            info = decompiler.get_file_info(args.file)
            print("=== File Information ===")
            for key, value in info.items():
                if key == 'sections' and isinstance(value, list):
                    print(f"{key}:")
                    for i, section in enumerate(value):
                        print(f"  Section {i+1}: {section}")
                else:
                    print(f"{key}: {value}")
        
        elif args.command == 'functions':
            functions, _ = decompiler.analyze_functions_and_classes(args.file)
            
            if args.exported:
                functions = decompiler.list_exported_functions()
                print("=== Exported Functions ===")
            elif args.imported:
                functions = decompiler.list_imported_functions()
                print("=== Imported Functions ===")
            elif args.search:
                functions = decompiler.search_functions(args.search, args.fuzzy)
                print(f"=== Functions matching '{args.search}' ===")
            else:
                print("=== All Functions ===")
            
            for func in functions:
                print(f"{func.name} @ 0x{func.address:x} ({func.function_type.value})")
                if func.parameters:
                    params = ", ".join([f"{p.data_type.value} {p.name}" for p in func.parameters])
                    print(f"  Parameters: {params}")
                if func.calls:
                    print(f"  Calls: {', '.join(func.calls)}")
                print()
        
        elif args.command == 'classes':
            _, classes = decompiler.analyze_functions_and_classes(args.file)
            
            if args.search:
                classes = decompiler.search_classes(args.search, args.fuzzy)
                print(f"=== Classes matching '{args.search}' ===")
            else:
                print("=== All Classes ===")
            
            for cls in classes:
                print(f"Class: {cls.name}")
                if cls.base_classes:
                    print(f"  Inherits from: {', '.join(cls.base_classes)}")
                print(f"  Size: {cls.size} bytes")
                print(f"  Members: {len(cls.member_variables)}")
                print(f"  Methods: {len(cls.methods)}")
                if cls.namespace:
                    print(f"  Namespace: {cls.namespace}")
                print()
    
    except DecompilerError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    cli_main()
