#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Function Call Examples
======================

Examples of dynamically calling functions from compiled binaries.
"""

from core.functions.functions_call import (
    FunctionCaller, 
    FunctionCallerManager,
    FunctionCallError
)
from core.types import FunctionInfo, Parameter, DataType, FunctionType
from platforms.types import Platform


def example_1_simple_call():
    """Example 1: Call a simple function with basic types"""
    print("=" * 60)
    print("Example 1: Simple Function Call")
    print("=" * 60)
    
    # Create function info for: int add(int a, int b)
    func_info = FunctionInfo(
        name="add",
        mangled_name="_Z3addii",  # C++ mangled name (may vary)
        actual_name="add",
        address=0,
        size=0,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=[
            Parameter(name="a", data_type=DataType.INT),
            Parameter(name="b", data_type=DataType.INT)
        ],
        calling_convention="cdecl"
    )
    
    # Load library and call function
    try:
        caller = FunctionCaller("path/to/your/library.so")
        result = caller.call_function(func_info, 10, 20)
        print(f"Result: add(10, 20) = {result}")
    except FunctionCallError as e:
        print(f"Error: {e}")
    
    print()


def example_2_string_parameters():
    """Example 2: Call function with string parameters"""
    print("=" * 60)
    print("Example 2: Function with String Parameters")
    print("=" * 60)
    
    # Create function info for: int strlen(const char* str)
    func_info = FunctionInfo(
        name="strlen",
        mangled_name="strlen",  # C function, no mangling
        actual_name="strlen",
        address=0,
        size=0,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=[
            Parameter(
                name="str", 
                data_type=DataType.CHAR,
                is_pointer=True
            )
        ],
        calling_convention="cdecl"
    )
    
    try:
        caller = FunctionCaller("path/to/your/library.so")
        result = caller.call_function(func_info, "Hello, World!")
        print(f"Result: strlen('Hello, World!') = {result}")
    except FunctionCallError as e:
        print(f"Error: {e}")
    
    print()


def example_3_named_arguments():
    """Example 3: Call function with named arguments"""
    print("=" * 60)
    print("Example 3: Named Arguments")
    print("=" * 60)
    
    # Create function info for: int multiply(int x, int y)
    func_info = FunctionInfo(
        name="multiply",
        mangled_name="_Z8multiplyii",
        actual_name="multiply",
        address=0,
        size=0,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=[
            Parameter(name="x", data_type=DataType.INT),
            Parameter(name="y", data_type=DataType.INT)
        ],
        calling_convention="cdecl"
    )
    
    try:
        caller = FunctionCaller("path/to/your/library.so")
        # Call with named arguments
        result = caller.call_function(func_info, y=5, x=10)
        print(f"Result: multiply(x=10, y=5) = {result}")
    except FunctionCallError as e:
        print(f"Error: {e}")
    
    print()


def example_4_float_types():
    """Example 4: Call function with floating-point types"""
    print("=" * 60)
    print("Example 4: Floating-Point Types")
    print("=" * 60)
    
    # Create function info for: double calculate(double x, double y)
    func_info = FunctionInfo(
        name="calculate",
        mangled_name="_Z9calculatedd",
        actual_name="calculate",
        address=0,
        size=0,
        function_type=FunctionType.REGULAR,
        return_type=DataType.DOUBLE,
        parameters=[
            Parameter(name="x", data_type=DataType.DOUBLE),
            Parameter(name="y", data_type=DataType.DOUBLE)
        ],
        calling_convention="cdecl"
    )
    
    try:
        caller = FunctionCaller("path/to/your/library.so")
        result = caller.call_function(func_info, 3.14, 2.71)
        print(f"Result: calculate(3.14, 2.71) = {result}")
    except FunctionCallError as e:
        print(f"Error: {e}")
    
    print()


def example_5_pointer_parameters():
    """Example 5: Call function with pointer parameters"""
    print("=" * 60)
    print("Example 5: Pointer Parameters")
    print("=" * 60)
    
    # Create function info for: void increment(int* value)
    func_info = FunctionInfo(
        name="increment",
        mangled_name="_Z9incrementPi",
        actual_name="increment",
        address=0,
        size=0,
        function_type=FunctionType.REGULAR,
        return_type=DataType.VOID,
        parameters=[
            Parameter(
                name="value", 
                data_type=DataType.INT,
                is_pointer=True
            )
        ],
        calling_convention="cdecl"
    )
    
    try:
        import ctypes
        caller = FunctionCaller("path/to/your/library.so")
        
        # Create an integer value
        value = ctypes.c_int(42)
        print(f"Before: value = {value.value}")
        
        # Call function with pointer
        caller.call_function(func_info, ctypes.pointer(value))
        print(f"After: value = {value.value}")
    except FunctionCallError as e:
        print(f"Error: {e}")
    
    print()


def example_6_call_by_name():
    """Example 6: Call function by name without FunctionInfo"""
    print("=" * 60)
    print("Example 6: Call by Name")
    print("=" * 60)
    
    try:
        caller = FunctionCaller("path/to/your/library.so")
        
        # Call function directly by name
        result = caller.call_by_name(
            "add",
            DataType.INT,
            [DataType.INT, DataType.INT],
            10, 20
        )
        print(f"Result: add(10, 20) = {result}")
    except FunctionCallError as e:
        print(f"Error: {e}")
    
    print()


def example_7_manager():
    """Example 7: Use FunctionCallerManager for multiple libraries"""
    print("=" * 60)
    print("Example 7: Function Caller Manager")
    print("=" * 60)
    
    # Create function info
    func_info = FunctionInfo(
        name="process",
        mangled_name="_Z7processii",
        actual_name="process",
        address=0,
        size=0,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=[
            Parameter(name="x", data_type=DataType.INT),
            Parameter(name="y", data_type=DataType.INT)
        ],
        calling_convention="cdecl"
    )
    
    try:
        # Create manager
        manager = FunctionCallerManager()
        
        # Call function from library 1
        lib1_path = "path/to/library1.so"
        result1 = manager.call_function(lib1_path, func_info, 10, 20)
        print(f"Library 1 result: {result1}")
        
        # Call function from library 2
        lib2_path = "path/to/library2.so"
        result2 = manager.call_function(lib2_path, func_info, 30, 40)
        print(f"Library 2 result: {result2}")
        
        # Unload all libraries
        manager.unload_all()
        
    except FunctionCallError as e:
        print(f"Error: {e}")
    
    print()


def example_8_windows_dll():
    """Example 8: Call Windows DLL function"""
    print("=" * 60)
    print("Example 8: Windows DLL")
    print("=" * 60)
    
    # Create function info for MessageBoxA
    func_info = FunctionInfo(
        name="MessageBoxA",
        mangled_name="MessageBoxA",
        actual_name="MessageBoxA",
        address=0,
        size=0,
        function_type=FunctionType.IMPORTED,
        return_type=DataType.INT,
        parameters=[
            Parameter(name="hWnd", data_type=DataType.POINTER),
            Parameter(name="lpText", data_type=DataType.CHAR, is_pointer=True),
            Parameter(name="lpCaption", data_type=DataType.CHAR, is_pointer=True),
            Parameter(name="uType", data_type=DataType.INT)
        ],
        calling_convention="stdcall",
        platform=Platform.WINDOWS_X86_64
    )
    
    try:
        # Only works on Windows
        import sys
        if sys.platform == 'win32':
            caller = FunctionCaller("user32.dll", Platform.WINDOWS_X86_64)
            result = caller.call_function(
                func_info,
                0,  # hWnd (NULL)
                "Hello from Python!",  # lpText
                "Message",  # lpCaption
                0  # uType (MB_OK)
            )
            print(f"MessageBox returned: {result}")
        else:
            print("This example only works on Windows")
    except FunctionCallError as e:
        print(f"Error: {e}")
    
    print()


def example_9_platform_specific():
    """Example 9: Platform-specific library loading"""
    print("=" * 60)
    print("Example 9: Platform-Specific Loading")
    print("=" * 60)
    
    # Create function info
    func_info = FunctionInfo(
        name="get_value",
        mangled_name="_Z9get_valuev",
        actual_name="get_value",
        address=0,
        size=0,
        function_type=FunctionType.REGULAR,
        return_type=DataType.INT,
        parameters=[],
        calling_convention="cdecl"
    )
    
    try:
        # Specify platform explicitly
        caller = FunctionCaller(
            "path/to/library.so",
            platform=Platform.LINUX_X86_64
        )
        result = caller.call_function(func_info)
        print(f"Result: {result}")
    except FunctionCallError as e:
        print(f"Error: {e}")
    
    print()


def example_10_real_world():
    """Example 10: Real-world usage with decompiler analysis"""
    print("=" * 60)
    print("Example 10: Real-World Usage")
    print("=" * 60)
    print("This example shows how to use function calling with")
    print("decompiler analysis results.")
    print()
    
    # Pseudo-code example:
    print("""
# Step 1: Analyze binary file
from core.decompiler import Decompiler

decompiler = Decompiler("myapp.so")
decompiler.analyze()

# Step 2: Get function information
functions = decompiler.get_functions()
target_func = None

for func in functions:
    if func.name == "calculate_total":
        target_func = func
        break

if target_func:
    # Step 3: Call the function
    caller = FunctionCaller("myapp.so")
    result = caller.call_function(target_func, 100, 50, 25)
    print(f"Result: {result}")
    
    # Step 4: Call with named parameters
    result2 = caller.call_function(
        target_func,
        price=100,
        quantity=50,
        discount=25
    )
    print(f"Result with named args: {result2}")
    """)


def main():
    """Run all examples"""
    print("\n")
    print("=" * 60)
    print("FUNCTION CALL EXAMPLES")
    print("=" * 60)
    print()
    print("Note: These examples use placeholder library paths.")
    print("Replace 'path/to/your/library.so' with actual library paths.")
    print()
    
    examples = [
        example_1_simple_call,
        example_2_string_parameters,
        example_3_named_arguments,
        example_4_float_types,
        example_5_pointer_parameters,
        example_6_call_by_name,
        example_7_manager,
        example_8_windows_dll,
        example_9_platform_specific,
        example_10_real_world,
    ]
    
    for example in examples:
        try:
            example()
        except Exception as e:
            print(f"Example failed: {e}")
            print()


if __name__ == "__main__":
    main()
