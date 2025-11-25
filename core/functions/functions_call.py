#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Function Caller
===============

Dynamically call functions from compiled binaries (SO, EXE, DLL, DYLIB).
Supports multiple platforms and architectures.
"""

import ctypes
import os
import sys
from typing import Any, List, Optional, Dict, Union
from pathlib import Path

from core.types import FunctionInfo, Parameter, DataType, FunctionType
from platforms.types import Platform, FileFormat, Architecture
from core.errors import DecompilerError


class FunctionCallError(DecompilerError):
    """Exception raised for function call errors"""
    pass


class TypeConverter:
    """Convert between Python types and C types"""
    
    # Mapping from DataType to ctypes
    _TYPE_MAP = {
        DataType.VOID: None,
        DataType.CHAR: ctypes.c_char,
        DataType.INT: ctypes.c_int,
        DataType.LONG: ctypes.c_long,
        DataType.FLOAT: ctypes.c_float,
        DataType.DOUBLE: ctypes.c_double,
        DataType.POINTER: ctypes.c_void_p,
        DataType.UNKNOWN: ctypes.c_void_p,
    }
    
    @classmethod
    def python_to_ctype(cls, param: Parameter, value: Any) -> Any:
        """
        Convert Python value to appropriate C type based on parameter info.
        
        Args:
            param: Parameter information from FunctionInfo
            value: Python value to convert
            
        Returns:
            Converted ctypes value
            
        Raises:
            FunctionCallError: If conversion fails
        """
        try:
            # Handle None for void pointers
            if value is None and (param.is_pointer or param.data_type == DataType.POINTER):
                return ctypes.c_void_p(0)
            
            # Handle pointer types
            if param.is_pointer:
                if isinstance(value, int):
                    # Direct address
                    return ctypes.c_void_p(value)
                elif isinstance(value, bytes):
                    # Byte array to pointer
                    return ctypes.c_char_p(value)
                elif isinstance(value, str):
                    # String to char pointer
                    return ctypes.c_char_p(value.encode('utf-8'))
                elif hasattr(value, '_as_parameter_'):
                    # Already a ctypes type
                    return value
                else:
                    # Try to create pointer to the value
                    base_type = cls._TYPE_MAP.get(param.data_type, ctypes.c_void_p)
                    if base_type:
                        return ctypes.pointer(base_type(value))
                    return ctypes.c_void_p(id(value))
            
            # Handle reference types (treat as pointers)
            if param.is_reference:
                base_type = cls._TYPE_MAP.get(param.data_type, ctypes.c_void_p)
                if base_type:
                    return ctypes.pointer(base_type(value))
                return ctypes.byref(value)
            
            # Handle basic types
            ctype = cls._TYPE_MAP.get(param.data_type)
            if ctype is None:
                raise FunctionCallError(f"Unsupported data type: {param.data_type}")
            
            return ctype(value)
            
        except Exception as e:
            raise FunctionCallError(
                f"Failed to convert parameter '{param.name}' "
                f"from {type(value)} to {param.data_type}: {e}"
            )
    
    @classmethod
    def ctype_to_python(cls, ctype_value: Any, data_type: DataType) -> Any:
        """
        Convert C type value to Python type.
        
        Args:
            ctype_value: Value returned from C function
            data_type: Expected data type
            
        Returns:
            Python value
        """
        if ctype_value is None:
            return None
        
        # Handle pointer types
        if isinstance(ctype_value, ctypes.c_void_p):
            return ctype_value.value
        
        # Handle basic types
        if hasattr(ctype_value, 'value'):
            return ctype_value.value
        
        return ctype_value
    
    @classmethod
    def get_return_type(cls, data_type: DataType, is_pointer: bool = False) -> Any:
        """
        Get ctypes return type for function.
        
        Args:
            data_type: Return data type
            is_pointer: Whether return type is pointer
            
        Returns:
            ctypes type for return value
        """
        if data_type == DataType.VOID and not is_pointer:
            return None
        
        if is_pointer:
            return ctypes.c_void_p
        
        return cls._TYPE_MAP.get(data_type, ctypes.c_int)


class LibraryLoader:
    """Load dynamic libraries based on platform"""
    
    @staticmethod
    def load_library(library_path: str, platform: Platform = None, 
                    allow_emulation: bool = True) -> ctypes.CDLL:
        """
        Load a dynamic library.
        
        Args:
            library_path: Path to library file (SO, DLL, DYLIB, EXE)
            platform: Target platform (auto-detect if None)
            allow_emulation: If True, suggest emulation in error messages
            
        Returns:
            Loaded library object
            
        Raises:
            FunctionCallError: If library cannot be loaded
        """
        if not os.path.exists(library_path):
            raise FunctionCallError(f"Library not found: {library_path}")
        
        # Detect platform if not provided
        if platform is None:
            platform = LibraryLoader._detect_platform(library_path)
        
        # Check for cross-platform incompatibility
        LibraryLoader._check_platform_compatibility(library_path, platform, allow_emulation)
        
        try:
            # Windows PE (EXE/DLL)
            if platform.name.startswith('WINDOWS'):
                return ctypes.WinDLL(library_path)
            
            # Linux ELF (SO)
            elif platform.name.startswith('LINUX') or platform.name.startswith('ANDROID'):
                return ctypes.CDLL(library_path)
            
            # macOS/iOS Mach-O (DYLIB)
            elif platform.name.startswith('MACOS') or platform.name.startswith('IOS'):
                return ctypes.CDLL(library_path)
            
            else:
                # Try generic CDLL
                return ctypes.CDLL(library_path)
                
        except OSError as e:
            error_msg = str(e)
            if "193" in error_msg or "不是有效的 Win32 应用程序" in error_msg:
                raise FunctionCallError(
                    f"Cannot load {library_path}: Cross-platform incompatibility detected.\n"
                    f"You are trying to load a library compiled for a different platform/architecture.\n"
                    f"Details: {error_msg}\n\n"
                    f"Solutions:\n"
                    f"1. Use a native library compiled for your current platform ({sys.platform})\n"
                    f"2. Use an emulator or virtual machine for the target platform\n"
                    f"3. Recompile the library for your current platform"
                )
            raise FunctionCallError(f"Failed to load library {library_path}: {e}")
    
    @staticmethod
    def _detect_platform(library_path: str) -> Platform:
        """Detect platform from library file"""
        ext = Path(library_path).suffix.lower()
        
        if ext in ['.dll', '.exe']:
            return Platform.WINDOWS_X86_64 if sys.maxsize > 2**32 else Platform.WINDOWS_X86
        elif ext == '.so':
            return Platform.LINUX_X86_64 if sys.maxsize > 2**32 else Platform.LINUX_X86
        elif ext == '.dylib':
            return Platform.MACOS_X86_64
        
        # Default to current system
        if sys.platform == 'win32':
            return Platform.WINDOWS_X86_64
        elif sys.platform == 'darwin':
            return Platform.MACOS_X86_64
        else:
            return Platform.LINUX_X86_64
    
    @staticmethod
    def _check_platform_compatibility(library_path: str, target_platform: Platform, 
                                     allow_emulation: bool = False) -> None:
        """
        Check if the library can be loaded on the current platform.
        
        Args:
            library_path: Path to the library
            target_platform: Target platform of the library
            allow_emulation: If True, suggest emulation instead of raising error
            
        Raises:
            FunctionCallError: If cross-platform incompatibility is detected and emulation not allowed
        """
        current_system = sys.platform
        ext = Path(library_path).suffix.lower()
        
        # Check for obvious incompatibilities
        incompatible = False
        reason = ""
        
        if current_system == 'win32':
            # Windows can only load Windows binaries
            if ext == '.so':
                incompatible = True
                reason = "Cannot load Linux/Android SO files on Windows"
            elif ext == '.dylib':
                incompatible = True
                reason = "Cannot load macOS DYLIB files on Windows"
            elif 'armeabi' in library_path.lower() or 'arm64' in library_path.lower():
                incompatible = True
                reason = "Cannot load ARM binaries on Windows x86/x64"
                
        elif current_system == 'linux':
            # Linux can only load Linux binaries
            if ext in ['.dll', '.exe']:
                incompatible = True
                reason = "Cannot load Windows DLL/EXE files on Linux"
            elif ext == '.dylib':
                incompatible = True
                reason = "Cannot load macOS DYLIB files on Linux"
                
        elif current_system == 'darwin':
            # macOS can only load macOS binaries
            if ext in ['.dll', '.exe']:
                incompatible = True
                reason = "Cannot load Windows DLL/EXE files on macOS"
            elif ext == '.so':
                incompatible = True
                reason = "Cannot load Linux SO files on macOS"
        
        if incompatible:
            error_msg = (
                f"Cross-platform incompatibility: {reason}\n"
                f"Library: {library_path}\n"
                f"Current platform: {current_system}\n"
                f"Target platform: {target_platform.name}\n\n"
            )
            
            if allow_emulation:
                error_msg += (
                    f"Solutions:\n"
                    f"1. Use EmulatedFunctionCaller for QEMU-based emulation\n"
                    f"   from core.functions.emulated_caller import EmulatedFunctionCaller\n"
                    f"   caller = EmulatedFunctionCaller('{library_path}')\n"
                    f"   result = caller.call_function(func_info, *args)\n\n"
                    f"2. Use static analysis features (work on any platform):\n"
                    f"   - Binary analysis and disassembly\n"
                    f"   - Assembly to C/C++ conversion\n"
                    f"   - Function signature extraction\n\n"
                    f"3. Use a native environment:\n"
                    f"   - WSL2 for Linux binaries on Windows\n"
                    f"   - Virtual machine with matching platform\n"
                    f"   - Physical device with matching architecture"
                )
            else:
                error_msg += (
                    f"Note: Direct function calling requires native binaries.\n"
                    f"For cross-platform analysis, use the decompiler features instead:\n"
                    f"- Binary analysis and disassembly work on any platform\n"
                    f"- Assembly to C/C++ conversion works on any platform\n"
                    f"- Only actual function execution requires native binaries"
                )
            
            raise FunctionCallError(error_msg)


class FunctionCaller:
    """
    Dynamically call functions from compiled binaries.
    
    Example:
        >>> caller = FunctionCaller("mylib.so")
        >>> result = caller.call_function(func_info, arg1, arg2, arg3)
    """
    
    def __init__(self, library_path: str, platform: Platform = None):
        """
        Initialize function caller.
        
        Args:
            library_path: Path to the binary file
            platform: Target platform (auto-detect if None)
        """
        self.library_path = library_path
        self.platform = platform
        self._library = None
        self._function_cache: Dict[str, Any] = {}
        
    def load(self):
        """Load the library"""
        if self._library is None:
            self._library = LibraryLoader.load_library(self.library_path, self.platform)
    
    def call_function(
        self,
        func_info: FunctionInfo,
        *args,
        use_mangled_name: bool = True,
        **kwargs
    ) -> Any:
        """
        Call a function from the loaded library.
        
        Args:
            func_info: Function information with signature details
            *args: Arguments to pass to the function
            use_mangled_name: Whether to use mangled name (True) or actual name (False)
            **kwargs: Named arguments (matched by parameter name)
            
        Returns:
            Function return value converted to Python type
            
        Raises:
            FunctionCallError: If function call fails
            
        Example:
            >>> # Call by position
            >>> result = caller.call_function(func_info, 10, 20)
            >>> 
            >>> # Call by name
            >>> result = caller.call_function(func_info, x=10, y=20)
        """
        # Ensure library is loaded
        self.load()
        
        # Validate arguments
        expected_param_count = len(func_info.parameters)
        provided_args = len(args) + len(kwargs)
        
        if provided_args != expected_param_count:
            raise FunctionCallError(
                f"Function '{func_info.name}' expects {expected_param_count} arguments, "
                f"got {provided_args}"
            )
        
        # Get the function from library
        c_function = self._get_function(func_info, use_mangled_name)
        
        # Prepare arguments
        c_args = self._prepare_arguments(func_info, args, kwargs)
        
        # Call the function
        try:
            result = c_function(*c_args)
            
            # Convert result back to Python type
            return TypeConverter.ctype_to_python(result, func_info.return_type)
            
        except Exception as e:
            raise FunctionCallError(
                f"Failed to call function '{func_info.name}': {e}"
            )
    
    def call_by_name(
        self,
        function_name: str,
        return_type: DataType = DataType.INT,
        param_types: List[DataType] = None,
        *args
    ) -> Any:
        """
        Call a function by name without FunctionInfo.
        
        Args:
            function_name: Name of the function
            return_type: Expected return type
            param_types: List of parameter types
            *args: Arguments to pass
            
        Returns:
            Function return value
            
        Example:
            >>> result = caller.call_by_name(
            ...     "add",
            ...     DataType.INT,
            ...     [DataType.INT, DataType.INT],
            ...     10, 20
            ... )
        """
        # Ensure library is loaded
        self.load()
        
        if param_types is None:
            param_types = []
        
        if len(args) != len(param_types):
            raise FunctionCallError(
                f"Expected {len(param_types)} arguments, got {len(args)}"
            )
        
        try:
            # Get function from library
            c_func = getattr(self._library, function_name)
            
            # Set return type
            c_func.restype = TypeConverter.get_return_type(return_type)
            
            # Set argument types
            c_func.argtypes = [
                TypeConverter._TYPE_MAP.get(pt, ctypes.c_void_p)
                for pt in param_types
            ]
            
            # Call function
            result = c_func(*args)
            
            return TypeConverter.ctype_to_python(result, return_type)
            
        except AttributeError:
            raise FunctionCallError(f"Function '{function_name}' not found in library")
        except Exception as e:
            raise FunctionCallError(f"Failed to call function '{function_name}': {e}")
    
    def _get_function(self, func_info: FunctionInfo, use_mangled_name: bool) -> Any:
        """
        Get function from library and configure it.
        
        Args:
            func_info: Function information
            use_mangled_name: Whether to use mangled name
            
        Returns:
            Configured ctypes function
        """
        # Choose function name
        func_name = func_info.mangled_name if use_mangled_name else func_info.actual_name
        if not func_name:
            func_name = func_info.name
        
        # Check cache
        if func_name in self._function_cache:
            return self._function_cache[func_name]
        
        try:
            # Get function from library
            c_func = getattr(self._library, func_name)
            
            # Set return type
            c_func.restype = TypeConverter.get_return_type(func_info.return_type)
            
            # Set argument types
            c_func.argtypes = [
                TypeConverter.get_return_type(param.data_type, param.is_pointer)
                for param in func_info.parameters
            ]
            
            # Cache the function
            self._function_cache[func_name] = c_func
            
            return c_func
            
        except AttributeError:
            # Try alternative name if mangled name fails
            if use_mangled_name and func_info.actual_name:
                return self._get_function(func_info, use_mangled_name=False)
            
            raise FunctionCallError(
                f"Function '{func_name}' not found in library {self.library_path}"
            )
    
    def _prepare_arguments(
        self,
        func_info: FunctionInfo,
        args: tuple,
        kwargs: dict
    ) -> List[Any]:
        """
        Prepare and convert arguments for C function call.
        
        Args:
            func_info: Function information
            args: Positional arguments
            kwargs: Named arguments
            
        Returns:
            List of converted ctypes arguments
        """
        c_args = []
        param_dict = {p.name: p for p in func_info.parameters}
        
        # Process positional arguments
        for i, arg in enumerate(args):
            if i >= len(func_info.parameters):
                raise FunctionCallError(f"Too many positional arguments")
            
            param = func_info.parameters[i]
            c_arg = TypeConverter.python_to_ctype(param, arg)
            c_args.append(c_arg)
        
        # Process named arguments
        for param_name, arg_value in kwargs.items():
            if param_name not in param_dict:
                raise FunctionCallError(f"Unknown parameter: {param_name}")
            
            param = param_dict[param_name]
            c_arg = TypeConverter.python_to_ctype(param, arg_value)
            c_args.append(c_arg)
        
        return c_args
    
    def get_function_address(self, func_info: FunctionInfo) -> int:
        """
        Get the address of a function in the loaded library.
        
        Args:
            func_info: Function information
            
        Returns:
            Function address
        """
        self.load()
        func = self._get_function(func_info, use_mangled_name=True)
        return ctypes.cast(func, ctypes.c_void_p).value
    
    def unload(self):
        """Unload the library"""
        if self._library is not None:
            # Clear cache
            self._function_cache.clear()
            
            # Python's ctypes doesn't provide explicit unload
            # The library will be unloaded when the object is garbage collected
            self._library = None


class FunctionCallerManager:
    """Manage multiple library loaders"""
    
    def __init__(self):
        self._callers: Dict[str, FunctionCaller] = {}
    
    def get_caller(self, library_path: str, platform: Platform = None) -> FunctionCaller:
        """
        Get or create a FunctionCaller for a library.
        
        Args:
            library_path: Path to library
            platform: Target platform
            
        Returns:
            FunctionCaller instance
        """
        if library_path not in self._callers:
            self._callers[library_path] = FunctionCaller(library_path, platform)
        return self._callers[library_path]
    
    def call_function(
        self,
        library_path: str,
        func_info: FunctionInfo,
        *args,
        platform: Platform = None,
        **kwargs
    ) -> Any:
        """
        Convenience method to call a function.
        
        Args:
            library_path: Path to library
            func_info: Function information
            *args: Function arguments
            platform: Target platform
            **kwargs: Named arguments
            
        Returns:
            Function return value
        """
        caller = self.get_caller(library_path, platform)
        return caller.call_function(func_info, *args, **kwargs)
    
    def unload_all(self):
        """Unload all libraries"""
        for caller in self._callers.values():
            caller.unload()
        self._callers.clear()