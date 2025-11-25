#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cross-Platform Function Caller
==============================

Enable calling functions from foreign platform binaries using emulation.
For example: calling ARM Linux functions on Windows x86_64.
"""

import os
import sys
import subprocess
import tempfile
import json
from typing import Any, List, Optional, Dict
from pathlib import Path

from core.types import FunctionInfo, Parameter, DataType
from core.errors import DecompilerError


class EmulationError(DecompilerError):
    """Exception raised for emulation errors"""
    pass


class QEMUUserEmulator:
    """
    Use QEMU user-mode emulation to run foreign binaries.
    
    Supports:
    - ARM Linux binaries on Windows/macOS/x86_64 Linux
    - ARM64 Linux binaries on Windows/macOS/x86_64 Linux
    - x86 Linux binaries on ARM/ARM64/macOS
    """
    
    # QEMU binaries for different architectures
    QEMU_BINARIES = {
        'arm': 'qemu-system-arm',
        'arm64': 'qemu-system-aarch64',
        'aarch64': 'qemu-system-aarch64',
        'x86': 'qemu-system-i386',
        'x86_64': 'qemu-system-x86_64',
        'mips': 'qemu-system-mips',
        'mipsel': 'qemu-system-mipsel',
    }
    
    def __init__(self, library_path: str, architecture: str = 'arm'):
        """
        Initialize QEMU emulator.
        
        Args:
            library_path: Path to the library file
            architecture: Target architecture (arm, arm64, x86, x86_64, mips)
        """
        self.library_path = library_path
        self.architecture = architecture.lower()
        self.qemu_binary = self.QEMU_BINARIES.get(self.architecture)

        #当前系统
        self.current_platform = sys.platform
        self.qemu_path = None
        if self.current_platform == 'win32':
            self.qemu_path = r"C:/Program Files/qemu"
        
        if not self.qemu_binary:
            raise EmulationError(f"Unsupported architecture: {architecture}")
    
    def check_qemu_available(self) -> bool:
        """Check if QEMU is installed and available"""
        try:
            result = subprocess.run(
                [self.qemu_binary, '--version'],
                capture_output=True,
                timeout=5,
                cwd=self.qemu_path,
                text=True,
                shell=True
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def get_installation_instructions(self) -> str:
        """Get QEMU installation instructions for current platform"""
        if sys.platform == 'win32':
            return f"""
QEMU Installation on Windows:
1. Download QEMU for Windows from: https://qemu.weilnetz.de/w64/
2. Install QEMU to C:\\Program Files\\qemu
3. Add C:\\Program Files\\qemu to your PATH environment variable
4. Or use WSL2 with Linux instructions below

Alternative (using WSL2):
1. Install WSL2: wsl --install
2. Inside WSL: sudo apt-get update && sudo apt-get install qemu-user
"""
        elif sys.platform == 'linux':
            return f"""
QEMU Installation on Linux:
Ubuntu/Debian:
  sudo apt-get update
  sudo apt-get install qemu-user qemu-user-static

Fedora/RHEL:
  sudo dnf install qemu-user qemu-user-static

Arch Linux:
  sudo pacman -S qemu-user qemu-user-static
"""
        elif sys.platform == 'darwin':
            return f"""
QEMU Installation on macOS:
Using Homebrew:
  brew install qemu

Using MacPorts:
  sudo port install qemu
"""
        return "Please install QEMU for your platform"
    
    def call_function_emulated(
        self,
        func_info: FunctionInfo,
        *args
    ) -> Any:
        """
        Call a function using QEMU emulation.
        
        This creates a small C wrapper program, compiles it for the target
        architecture, and runs it with QEMU.
        
        Args:
            func_info: Function information
            *args: Function arguments
            
        Returns:
            Function return value
            
        Raises:
            EmulationError: If emulation fails
        """
        if not self.check_qemu_available():
            raise EmulationError(
                f"QEMU is not installed or not in PATH.\n"
                f"{self.get_installation_instructions()}"
            )
        
        # Generate C wrapper
        wrapper_code = self._generate_c_wrapper(func_info, args)
        
        # Create temporary directory for compilation
        with tempfile.TemporaryDirectory() as tmpdir:
            wrapper_path = Path(tmpdir) / "wrapper.c"
            binary_path = Path(tmpdir) / "wrapper"
            
            # Write wrapper code
            wrapper_path.write_text(wrapper_code)
            
            # Compile wrapper (this requires cross-compiler)
            try:
                self._compile_wrapper(str(wrapper_path), str(binary_path))
            except Exception as e:
                raise EmulationError(
                    f"Failed to compile wrapper: {e}\n"
                    f"Cross-compilation is required. See documentation for setup."
                )
            
            # Run with QEMU
            try:
                result = self._run_with_qemu(str(binary_path))
                return self._parse_result(result, func_info.return_type)
            except Exception as e:
                raise EmulationError(f"Failed to run emulated function: {e}")
    
    def _generate_c_wrapper(self, func_info: FunctionInfo, args: tuple) -> str:
        """Generate C wrapper code to call the function"""
        # Build function signature
        param_decls = []
        param_names = []
        
        for i, param in enumerate(func_info.parameters):
            param_type = self._datatype_to_c(param.data_type, param.is_pointer)
            param_name = param.name or f"arg{i}"
            param_decls.append(f"{param_type} {param_name}")
            param_names.append(param_name)
        
        return_type = self._datatype_to_c(func_info.return_type)
        
        # Generate wrapper
        code = f'''
#include <stdio.h>
#include <stdint.h>
#include <dlfcn.h>

typedef {return_type} (*func_ptr_t)({", ".join(param_decls) if param_decls else "void"});

int main() {{
    void* lib = dlopen("{self.library_path}", RTLD_LAZY);
    if (!lib) {{
        fprintf(stderr, "Failed to load library: %s\\n", dlerror());
        return 1;
    }}
    
    func_ptr_t func = (func_ptr_t)dlsym(lib, "{func_info.mangled_name or func_info.name}");
    if (!func) {{
        fprintf(stderr, "Failed to find function: %s\\n", dlerror());
        dlclose(lib);
        return 1;
    }}
    
    {return_type} result = func({", ".join(str(arg) for arg in args)});
    
    printf("RESULT:%lld\\n", (long long)result);
    
    dlclose(lib);
    return 0;
}}
'''
        return code
    
    def _datatype_to_c(self, data_type: DataType, is_pointer: bool = False) -> str:
        """Convert DataType to C type string"""
        type_map = {
            DataType.VOID: "void",
            DataType.CHAR: "char",
            DataType.INT: "int",
            DataType.LONG: "long",
            DataType.FLOAT: "float",
            DataType.DOUBLE: "double",
            DataType.POINTER: "void*",
            DataType.UNKNOWN: "void*",
        }
        
        c_type = type_map.get(data_type, "int")
        if is_pointer and c_type != "void*":
            c_type += "*"
        
        return c_type
    
    def _compile_wrapper(self, source_path: str, output_path: str):
        """Compile wrapper with cross-compiler"""
        # Determine cross-compiler
        compiler_map = {
            'arm': 'arm-linux-gnueabihf-gcc',
            'arm64': 'aarch64-linux-gnu-gcc',
            'aarch64': 'aarch64-linux-gnu-gcc',
            'x86': 'gcc -m32',
            'x86_64': 'gcc',
        }
        
        compiler = compiler_map.get(self.architecture, 'gcc')
        
        cmd = [
            *compiler.split(),
            '-o', output_path,
            source_path,
            '-ldl'
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30,
                cwd=self.qemu_path,
                shell=True,
            )
        except Exception as e:
            raise Exception(f"Compilation failed: {e}")
        
        if result.returncode != 0:
            raise Exception(f"Compilation failed: {result.stderr}")
    
    def _run_with_qemu(self, binary_path: str) -> str:
        """Run binary with QEMU"""
        # Set library path for QEMU
        lib_dir = str(Path(self.library_path).parent)
        
        cmd = [
            self.qemu_binary,
            '-L', lib_dir,  # Set library search path
            binary_path
        ]
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10,
                cwd=self.qemu_path,
                shell=True,
                env={**os.environ, 'LD_LIBRARY_PATH': lib_dir}
            )
        except Exception as e:
            raise Exception(f"Failed to run QEMU: {e}")
        
        if result.returncode != 0:
            raise Exception(f"QEMU execution failed: {result.stderr}")
        
        return result.stdout
    
    def _parse_result(self, output: str, return_type: DataType) -> Any:
        """Parse result from wrapper output"""
        for line in output.split('\n'):
            if line.startswith('RESULT:'):
                value_str = line.split(':', 1)[1].strip()
                
                if return_type == DataType.FLOAT:
                    return float(value_str)
                elif return_type == DataType.DOUBLE:
                    return float(value_str)
                else:
                    return int(value_str)
        
        raise Exception("No result found in output")


class EmulatedFunctionCaller:
    """
    High-level interface for calling functions with automatic emulation.
    
    Automatically detects when emulation is needed and uses QEMU.
    """
    
    def __init__(self, library_path: str, architecture: str = None):
        """
        Initialize emulated caller.
        
        Args:
            library_path: Path to library
            architecture: Target architecture (auto-detect if None)
        """
        self.library_path = library_path
        self.architecture = architecture or self._detect_architecture()
        self.emulator = None
    
    def _detect_architecture(self) -> str:
        """Detect architecture from library path"""
        path_lower = self.library_path.lower()
        
        if 'armeabi-v7a' in path_lower or 'arm-linux' in path_lower:
            return 'arm'
        elif 'arm64-v8a' in path_lower or 'aarch64' in path_lower:
            return 'arm64'
        elif 'x86_64' in path_lower or 'amd64' in path_lower:
            return 'x86_64'
        elif 'x86' in path_lower or 'i386' in path_lower:
            return 'x86'
        
        # Try to read ELF header
        try:
            with open(self.library_path, 'rb') as f:
                magic = f.read(4)
                if magic == b'\x7fELF':
                    f.seek(18)
                    machine = int.from_bytes(f.read(2), 'little')
                    
                    machine_map = {
                        0x28: 'arm',      # ARM
                        0xB7: 'arm64',    # AArch64
                        0x03: 'x86',      # x86
                        0x3E: 'x86_64',   # x86-64
                    }
                    
                    return machine_map.get(machine, 'unknown')
        except:
            pass
        
        return 'unknown'
    
    def _needs_emulation(self) -> bool:
        """Check if emulation is needed"""
        current_platform = sys.platform
        
        # Check if current platform can run the binary natively
        if current_platform == 'win32':
            # Windows cannot run Linux binaries
            if self.library_path.endswith('.so'):
                return True
        elif current_platform == 'linux':
            # Check architecture match
            import platform
            current_arch = platform.machine().lower()
            
            if current_arch in ['x86_64', 'amd64'] and self.architecture in ['arm', 'arm64']:
                return True
            elif current_arch in ['aarch64', 'arm64'] and self.architecture in ['x86', 'x86_64']:
                return True
        
        return False
    
    def call_function(self, func_info: FunctionInfo, *args) -> Any:
        """
        Call function with automatic emulation if needed.
        
        Args:
            func_info: Function information
            *args: Function arguments
            
        Returns:
            Function return value
        """
        if not self._needs_emulation():
            # Try native call first
            from core.functions.functions_call import FunctionCaller
            try:
                caller = FunctionCaller(self.library_path)
                return caller.call_function(func_info, *args)
            except Exception as e:
                # Fall back to emulation
                pass
        
        # Use emulation
        if self.emulator is None:
            self.emulator = QEMUUserEmulator(self.library_path, self.architecture)
        
        return self.emulator.call_function_emulated(func_info, *args)
    
    def check_emulation_available(self) -> tuple[bool, str]:
        """
        Check if emulation is available.
        
        Returns:
            (is_available, message)
        """
        if self.emulator is None:
            self.emulator = QEMUUserEmulator(self.library_path, self.architecture)
        
        if self.emulator.check_qemu_available():
            return True, f"QEMU is available for {self.architecture}"
        else:
            instructions = self.emulator.get_installation_instructions()
            return False, f"QEMU is not installed.\n{instructions}"
