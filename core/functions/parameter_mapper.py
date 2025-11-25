#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
函数参数关联器
=============

将函数的参数信息与汇编转C/C++代码关联起来,生成带参数映射的C/C++代码
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from core.types import FunctionInfo, Parameter, DataType
from converter.cpp.arm.arm_converter import ARMAssemblyToCConverter
from converter.cpp.arm.arm64_converter import ARM64AssemblyToCConverter
from platforms.types import Architecture


@dataclass
class RegisterMapping:
    """寄存器到参数的映射"""
    register: str
    parameter: Parameter
    parameter_index: int


class ParameterMapper:
    """参数映射器 - 将函数参数映射到寄存器"""
    
    # ARM32调用约定 (AAPCS)
    ARM32_PARAM_REGISTERS = ['r0', 'r1', 'r2', 'r3']
    
    # ARM64调用约定 (AAPCS64)
    ARM64_PARAM_REGISTERS = ['x0', 'x1', 'x2', 'x3', 'x4', 'x5', 'x6', 'x7']
    ARM64_FLOAT_REGISTERS = ['v0', 'v1', 'v2', 'v3', 'v4', 'v5', 'v6', 'v7']
    
    # x86调用约定 (cdecl - 通过栈传递)
    # x86_64调用约定 (System V AMD64 ABI)
    X86_64_PARAM_REGISTERS = ['rdi', 'rsi', 'rdx', 'rcx', 'r8', 'r9']
    X86_64_FLOAT_REGISTERS = ['xmm0', 'xmm1', 'xmm2', 'xmm3', 'xmm4', 'xmm5', 'xmm6', 'xmm7']
    
    # Windows x64调用约定
    WIN_X64_PARAM_REGISTERS = ['rcx', 'rdx', 'r8', 'r9']
    WIN_X64_FLOAT_REGISTERS = ['xmm0', 'xmm1', 'xmm2', 'xmm3']
    
    def __init__(self, architecture: Architecture, calling_convention: str = "default"):
        self.architecture = architecture
        self.calling_convention = calling_convention
        
    def map_parameters(self, parameters: List[Parameter]) -> List[RegisterMapping]:
        """将参数映射到寄存器"""
        mappings = []
        
        if self.architecture == Architecture.ARM:
            mappings = self._map_arm32_parameters(parameters)
        elif self.architecture == Architecture.ARM64:
            mappings = self._map_arm64_parameters(parameters)
        elif self.architecture == Architecture.X86_64:
            if self.calling_convention == "win64":
                mappings = self._map_win_x64_parameters(parameters)
            else:
                mappings = self._map_x86_64_parameters(parameters)
        elif self.architecture == Architecture.X86:
            mappings = self._map_x86_parameters(parameters)
            
        return mappings
    
    def _map_arm32_parameters(self, parameters: List[Parameter]) -> List[RegisterMapping]:
        """ARM32参数映射"""
        mappings = []
        reg_index = 0
        
        for i, param in enumerate(parameters):
            if reg_index < len(self.ARM32_PARAM_REGISTERS):
                mappings.append(RegisterMapping(
                    register=self.ARM32_PARAM_REGISTERS[reg_index],
                    parameter=param,
                    parameter_index=i
                ))
                reg_index += 1
            else:
                # 超过4个参数,通过栈传递
                mappings.append(RegisterMapping(
                    register=f"[sp, #{(reg_index - 4) * 4}]",
                    parameter=param,
                    parameter_index=i
                ))
                reg_index += 1
                
        return mappings
    
    def _map_arm64_parameters(self, parameters: List[Parameter]) -> List[RegisterMapping]:
        """ARM64参数映射"""
        mappings = []
        int_reg_index = 0
        float_reg_index = 0
        
        for i, param in enumerate(parameters):
            is_float = param.data_type in [DataType.FLOAT, DataType.DOUBLE]
            
            if is_float and float_reg_index < len(self.ARM64_FLOAT_REGISTERS):
                mappings.append(RegisterMapping(
                    register=self.ARM64_FLOAT_REGISTERS[float_reg_index],
                    parameter=param,
                    parameter_index=i
                ))
                float_reg_index += 1
            elif not is_float and int_reg_index < len(self.ARM64_PARAM_REGISTERS):
                mappings.append(RegisterMapping(
                    register=self.ARM64_PARAM_REGISTERS[int_reg_index],
                    parameter=param,
                    parameter_index=i
                ))
                int_reg_index += 1
            else:
                # 通过栈传递
                stack_offset = max(int_reg_index - 8, float_reg_index - 8, 0) * 8
                mappings.append(RegisterMapping(
                    register=f"[sp, #{stack_offset}]",
                    parameter=param,
                    parameter_index=i
                ))
                
        return mappings
    
    def _map_x86_64_parameters(self, parameters: List[Parameter]) -> List[RegisterMapping]:
        """x86_64参数映射 (System V AMD64 ABI)"""
        mappings = []
        int_reg_index = 0
        float_reg_index = 0
        
        for i, param in enumerate(parameters):
            is_float = param.data_type in [DataType.FLOAT, DataType.DOUBLE]
            
            if is_float and float_reg_index < len(self.X86_64_FLOAT_REGISTERS):
                mappings.append(RegisterMapping(
                    register=self.X86_64_FLOAT_REGISTERS[float_reg_index],
                    parameter=param,
                    parameter_index=i
                ))
                float_reg_index += 1
            elif not is_float and int_reg_index < len(self.X86_64_PARAM_REGISTERS):
                mappings.append(RegisterMapping(
                    register=self.X86_64_PARAM_REGISTERS[int_reg_index],
                    parameter=param,
                    parameter_index=i
                ))
                int_reg_index += 1
            else:
                # 通过栈传递
                stack_offset = max(int_reg_index - 6, float_reg_index - 8, 0) * 8
                mappings.append(RegisterMapping(
                    register=f"[rsp + {stack_offset}]",
                    parameter=param,
                    parameter_index=i
                ))
                
        return mappings
    
    def _map_win_x64_parameters(self, parameters: List[Parameter]) -> List[RegisterMapping]:
        """Windows x64参数映射"""
        mappings = []
        
        for i, param in enumerate(parameters):
            if i < len(self.WIN_X64_PARAM_REGISTERS):
                is_float = param.data_type in [DataType.FLOAT, DataType.DOUBLE]
                if is_float and i < len(self.WIN_X64_FLOAT_REGISTERS):
                    register = self.WIN_X64_FLOAT_REGISTERS[i]
                else:
                    register = self.WIN_X64_PARAM_REGISTERS[i]
                    
                mappings.append(RegisterMapping(
                    register=register,
                    parameter=param,
                    parameter_index=i
                ))
            else:
                # 通过栈传递
                stack_offset = (i + 1) * 8  # Windows x64有shadow space
                mappings.append(RegisterMapping(
                    register=f"[rsp + {stack_offset}]",
                    parameter=param,
                    parameter_index=i
                ))
                
        return mappings
    
    def _map_x86_parameters(self, parameters: List[Parameter]) -> List[RegisterMapping]:
        """x86参数映射 (cdecl - 所有参数通过栈传递)"""
        mappings = []
        
        for i, param in enumerate(parameters):
            # x86 cdecl: 所有参数通过栈传递,从右到左压栈
            stack_offset = (len(parameters) - i - 1) * 4
            mappings.append(RegisterMapping(
                register=f"[esp + {stack_offset}]",
                parameter=param,
                parameter_index=i
            ))
            
        return mappings


class FunctionCodeGenerator:
    """函数C/C++代码生成器"""
    
    def __init__(self, architecture: Architecture):
        self.architecture = architecture
        self.parameter_mapper = ParameterMapper(architecture)
        
        # 选择合适的汇编转换器
        if architecture == Architecture.ARM:
            self.asm_converter = ARMAssemblyToCConverter()
        elif architecture == Architecture.ARM64:
            self.asm_converter = ARM64AssemblyToCConverter()
        elif architecture in [Architecture.X86, Architecture.X86_64]:
            # x86转换器暂未实现,使用ARM转换器作为模板
            self.asm_converter = ARMAssemblyToCConverter()
        else:
            self.asm_converter = None
            
    def generate_function_code(self, function_info: FunctionInfo) -> str:
        """生成带参数映射的函数C/C++代码"""
        if not self.asm_converter:
            return f"// Unsupported architecture: {self.architecture.value}\n"
        
        # 获取参数映射
        param_mappings = self.parameter_mapper.map_parameters(function_info.parameters)
        
        # 生成函数签名
        signature = self._generate_function_signature(function_info)
        
        # 生成参数映射注释
        param_comments = self._generate_parameter_comments(param_mappings)
        
        # 转换汇编代码为C代码
        if function_info.assembly_code:
            c_body = self.asm_converter.convert_assembly_to_c(function_info.assembly_code)
            # 提取main函数体部分
            c_body = self._extract_function_body(c_body)
        else:
            c_body = "    // No assembly code available\n"
        
        # 添加参数初始化代码
        param_init = self._generate_parameter_initialization(param_mappings)
        
        # 组合完整代码
        full_code = []
        full_code.append("/*")
        full_code.append(f" * Function: {function_info.name}")
        full_code.append(f" * Address: 0x{function_info.address:x}")
        full_code.append(f" * Size: {function_info.size} bytes")
        full_code.append(f" * Calling Convention: {function_info.calling_convention}")
        full_code.append(" */")
        full_code.append("")
        full_code.append(signature + " {")
        full_code.append(param_comments)
        full_code.append(param_init)
        full_code.append("")
        full_code.append("    // Function body from assembly")
        full_code.append(c_body)
        full_code.append("}")
        full_code.append("")
        
        return "\n".join(full_code)
    
    def _generate_function_signature(self, function_info: FunctionInfo) -> str:
        """生成函数签名"""
        # 返回类型
        return_type = function_info.return_type.value if function_info.return_type else "void"
        
        # 参数列表
        param_list = []
        for i, param in enumerate(function_info.parameters):
            param_type = param.data_type_string()
            param_name = param.name if param.name else f"param{i}"
            param_list.append(f"{param_type} {param_name}")
        
        params = ", ".join(param_list) if param_list else "void"
        
        return f"{return_type} {function_info.name}({params})"
    
    def _generate_parameter_comments(self, mappings: List[RegisterMapping]) -> str:
        """生成参数映射注释"""
        if not mappings:
            return ""
        
        lines = []
        lines.append("    /*")
        lines.append("     * Parameter to Register Mapping:")
        for mapping in mappings:
            param_type = mapping.parameter.data_type_string()
            param_name = mapping.parameter.name if mapping.parameter.name else f"param{mapping.parameter_index}"
            lines.append(f"     *   {param_name} ({param_type}) -> {mapping.register}")
        lines.append("     */")
        
        return "\n".join(lines)
    
    def _generate_parameter_initialization(self, mappings: List[RegisterMapping]) -> str:
        """生成参数初始化代码"""
        if not mappings:
            return ""
        
        lines = []
        lines.append("    // Initialize parameters from registers")
        
        for mapping in mappings:
            param_name = mapping.parameter.name if mapping.parameter.name else f"param{mapping.parameter_index}"
            register = mapping.register
            
            # 将寄存器映射到C变量
            if register.startswith('['):
                # 栈参数
                lines.append(f"    // {param_name} is passed on stack: {register}")
            else:
                # 寄存器参数
                reg_var = self._register_to_variable(register)
                lines.append(f"    {param_name} = {reg_var};  // from {register}")
        
        return "\n".join(lines)
    
    def _register_to_variable(self, register: str) -> str:
        """将寄存器名转换为C变量名"""
        # ARM寄存器: r0-r15, x0-x31
        if register.startswith('r') or register.startswith('x'):
            return f"reg_{register}"
        # x86寄存器: rdi, rsi, rdx, rcx, r8, r9
        elif register in ['rdi', 'rsi', 'rdx', 'rcx', 'r8', 'r9']:
            return f"reg_{register}"
        # 浮点寄存器
        elif register.startswith('v') or register.startswith('xmm'):
            return f"reg_{register}"
        else:
            return register
    
    def _extract_function_body(self, full_c_code: str) -> str:
        """从完整的C代码中提取函数体"""
        lines = full_c_code.split('\n')
        in_main = False
        body_lines = []
        indent = "    "
        
        for line in lines:
            if 'int main()' in line:
                in_main = True
                continue
            
            if in_main:
                if line.strip() == 'return 0;':
                    break
                if line.strip() == '}':
                    break
                    
                # 跳过初始化栈指针的行
                if 'Initialize stack pointer' in line or 'reg_sp = 0x' in line:
                    continue
                if 'Assembly code conversion begins here' in line:
                    continue
                    
                # 添加到函数体
                if line.strip():
                    body_lines.append(indent + line.strip())
        
        return "\n".join(body_lines) if body_lines else indent + "// Empty function body"


def generate_function_c_code(function_info: FunctionInfo, architecture: Architecture) -> str:
    """
    生成带参数映射的函数C/C++代码
    
    Args:
        function_info: 函数信息
        architecture: 架构类型
        
    Returns:
        生成的C/C++代码
    """
    generator = FunctionCodeGenerator(architecture)
    return generator.generate_function_code(function_info)
