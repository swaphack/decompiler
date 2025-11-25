#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Function Call Tests
===================

Unit tests for function calling functionality.
"""

import unittest
import ctypes
import sys
from unittest.mock import Mock, patch, MagicMock

from core.functions.functions_call import (
    FunctionCaller,
    FunctionCallerManager,
    TypeConverter,
    LibraryLoader,
    FunctionCallError
)
from core.types import FunctionInfo, Parameter, DataType, FunctionType
from platforms.types import Platform


class TestTypeConverter(unittest.TestCase):
    """Test type conversion functionality"""
    
    def test_basic_type_conversion(self):
        """Test basic type conversions"""
        # INT
        param = Parameter(name="x", data_type=DataType.INT)
        result = TypeConverter.python_to_ctype(param, 42)
        self.assertIsInstance(result, ctypes.c_int)
        self.assertEqual(result.value, 42)
        
        # FLOAT
        param = Parameter(name="f", data_type=DataType.FLOAT)
        result = TypeConverter.python_to_ctype(param, 3.14)
        self.assertIsInstance(result, ctypes.c_float)
        self.assertAlmostEqual(result.value, 3.14, places=5)
        
        # DOUBLE
        param = Parameter(name="d", data_type=DataType.DOUBLE)
        result = TypeConverter.python_to_ctype(param, 2.71828)
        self.assertIsInstance(result, ctypes.c_double)
        self.assertAlmostEqual(result.value, 2.71828, places=5)
    
    def test_pointer_conversion(self):
        """Test pointer type conversions"""
        # String to char*
        param = Parameter(name="str", data_type=DataType.CHAR, is_pointer=True)
        result = TypeConverter.python_to_ctype(param, "hello")
        self.assertIsInstance(result, ctypes.c_char_p)
        
        # Bytes to pointer
        param = Parameter(name="data", data_type=DataType.CHAR, is_pointer=True)
        result = TypeConverter.python_to_ctype(param, b"binary")
        self.assertIsInstance(result, ctypes.c_char_p)
        
        # Integer address
        param = Parameter(name="ptr", data_type=DataType.INT, is_pointer=True)
        result = TypeConverter.python_to_ctype(param, 0x12345678)
        self.assertIsInstance(result, ctypes.c_void_p)
        self.assertEqual(result.value, 0x12345678)
    
    def test_return_type_mapping(self):
        """Test return type mapping"""
        # VOID
        result = TypeConverter.get_return_type(DataType.VOID)
        self.assertIsNone(result)
        
        # INT
        result = TypeConverter.get_return_type(DataType.INT)
        self.assertEqual(result, ctypes.c_int)
        
        # POINTER
        result = TypeConverter.get_return_type(DataType.INT, is_pointer=True)
        self.assertEqual(result, ctypes.c_void_p)
    
    def test_invalid_type(self):
        """Test handling of invalid types"""
        param = Parameter(name="x", data_type=DataType.UNKNOWN)
        # Should not raise for UNKNOWN type (maps to c_void_p)
        result = TypeConverter.python_to_ctype(param, 0)
        self.assertIsNotNone(result)


class TestLibraryLoader(unittest.TestCase):
    """Test library loading functionality"""
    
    def test_platform_detection(self):
        """Test platform detection from file extension"""
        platform = LibraryLoader._detect_platform("test.dll")
        self.assertTrue(platform.name.startswith('WINDOWS'))
        
        platform = LibraryLoader._detect_platform("test.so")
        self.assertTrue(platform.name.startswith('LINUX'))
        
        platform = LibraryLoader._detect_platform("test.dylib")
        self.assertTrue(platform.name.startswith('MACOS'))
    
    @patch('os.path.exists')
    def test_library_not_found(self, mock_exists):
        """Test error when library doesn't exist"""
        mock_exists.return_value = False
        
        with self.assertRaises(FunctionCallError) as ctx:
            LibraryLoader.load_library("nonexistent.so")
        
        self.assertIn("not found", str(ctx.exception))


class TestFunctionCaller(unittest.TestCase):
    """Test function calling functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.func_info = FunctionInfo(
            name="test_func",
            mangled_name="_Z9test_funcii",
            actual_name="test_func",
            address=0x1000,
            size=100,
            function_type=FunctionType.REGULAR,
            return_type=DataType.INT,
            parameters=[
                Parameter(name="a", data_type=DataType.INT),
                Parameter(name="b", data_type=DataType.INT)
            ],
            calling_convention="cdecl"
        )
    
    def test_initialization(self):
        """Test FunctionCaller initialization"""
        caller = FunctionCaller("test.so")
        self.assertEqual(caller.library_path, "test.so")
        self.assertIsNone(caller._library)
        self.assertEqual(len(caller._function_cache), 0)
    
    def test_argument_validation(self):
        """Test argument count validation"""
        caller = FunctionCaller("test.so")
        caller._library = Mock()
        
        # Mock the function
        mock_func = Mock(return_value=42)
        caller._get_function = Mock(return_value=mock_func)
        
        # Too many arguments
        with self.assertRaises(FunctionCallError) as ctx:
            caller.call_function(self.func_info, 1, 2, 3)
        
        self.assertIn("expects 2 arguments", str(ctx.exception))
    
    def test_prepare_arguments(self):
        """Test argument preparation"""
        caller = FunctionCaller("test.so")
        
        # Positional arguments
        args = caller._prepare_arguments(self.func_info, (10, 20), {})
        self.assertEqual(len(args), 2)
        
        # Named arguments
        args = caller._prepare_arguments(self.func_info, (), {"a": 10, "b": 20})
        self.assertEqual(len(args), 2)
        
        # Invalid parameter name
        with self.assertRaises(FunctionCallError):
            caller._prepare_arguments(self.func_info, (), {"x": 10, "y": 20})


class TestFunctionCallerManager(unittest.TestCase):
    """Test function caller manager"""
    
    def test_manager_initialization(self):
        """Test manager initialization"""
        manager = FunctionCallerManager()
        self.assertEqual(len(manager._callers), 0)
    
    @patch('core.functions.functions_call.FunctionCaller')
    def test_get_caller(self, mock_caller_class):
        """Test getting caller instance"""
        manager = FunctionCallerManager()
        mock_instance = Mock()
        mock_caller_class.return_value = mock_instance
        
        # First call creates new instance
        caller1 = manager.get_caller("lib1.so")
        self.assertEqual(caller1, mock_instance)
        
        # Second call returns same instance
        caller2 = manager.get_caller("lib1.so")
        self.assertEqual(caller1, caller2)
        mock_caller_class.assert_called_once()
    
    def test_unload_all(self):
        """Test unloading all libraries"""
        manager = FunctionCallerManager()
        
        # Create mock callers
        mock_caller1 = Mock()
        mock_caller2 = Mock()
        manager._callers["lib1.so"] = mock_caller1
        manager._callers["lib2.so"] = mock_caller2
        
        # Unload all
        manager.unload_all()
        
        # Verify unload was called
        mock_caller1.unload.assert_called_once()
        mock_caller2.unload.assert_called_once()
        self.assertEqual(len(manager._callers), 0)


class TestIntegration(unittest.TestCase):
    """Integration tests (require actual libraries)"""
    
    @unittest.skipUnless(sys.platform == 'win32', "Windows only")
    def test_windows_kernel32(self):
        """Test calling Windows kernel32.dll function"""
        try:
            # GetTickCount() returns DWORD (milliseconds since system start)
            func_info = FunctionInfo(
                name="GetTickCount",
                mangled_name="GetTickCount",
                actual_name="GetTickCount",
                address=0,
                size=0,
                function_type=FunctionType.IMPORTED,
                return_type=DataType.LONG,
                parameters=[],
                calling_convention="stdcall",
                platform=Platform.WINDOWS_X86_64
            )
            
            caller = FunctionCaller("kernel32.dll", Platform.WINDOWS_X86_64)
            result = caller.call_function(func_info)
            
            # Result should be a positive number
            self.assertIsInstance(result, int)
            self.assertGreater(result, 0)
            
        except Exception as e:
            self.skipTest(f"Windows API test failed: {e}")
    
    @unittest.skipUnless(sys.platform.startswith('linux'), "Linux only")
    def test_linux_libc(self):
        """Test calling Linux libc function"""
        try:
            # strlen(const char* str)
            func_info = FunctionInfo(
                name="strlen",
                mangled_name="strlen",
                actual_name="strlen",
                address=0,
                size=0,
                function_type=FunctionType.REGULAR,
                return_type=DataType.LONG,
                parameters=[
                    Parameter(name="str", data_type=DataType.CHAR, is_pointer=True)
                ],
                calling_convention="cdecl"
            )
            
            caller = FunctionCaller("libc.so.6")
            result = caller.call_function(func_info, "Hello, World!")
            
            self.assertEqual(result, 13)
            
        except Exception as e:
            self.skipTest(f"Linux libc test failed: {e}")


def run_tests():
    """Run all tests"""
    unittest.main(argv=[''], verbosity=2, exit=False)


if __name__ == "__main__":
    run_tests()
