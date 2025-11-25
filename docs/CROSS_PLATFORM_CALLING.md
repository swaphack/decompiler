# 跨平台函数调用指南

## 概述

本系统支持在Windows上调用Linux SO文件中的函数,以及其他跨平台场景。有两种方式:

1. **QEMU模拟** - 实际执行跨平台二进制代码
2. **静态分析** - 不执行代码,仅分析和转换

## 方法1: QEMU模拟执行

### 安装QEMU

#### Windows

**选项A: 原生Windows QEMU**
```powershell
# 下载安装程序
https://qemu.weilnetz.de/w64/

# 安装到 C:\Program Files\qemu
# 添加到PATH: C:\Program Files\qemu
```

**选项B: 使用WSL2 (推荐)**
```powershell
# 安装WSL2
wsl --install

# 在WSL中安装QEMU
wsl
sudo apt-get update
sudo apt-get install qemu-user qemu-user-static
```

#### Linux

```bash
# Ubuntu/Debian
sudo apt-get install qemu-user qemu-user-static

# Fedora/RHEL
sudo dnf install qemu-user qemu-user-static

# Arch Linux
sudo pacman -S qemu-user qemu-user-static
```

#### macOS

```bash
# 使用Homebrew
brew install qemu
```

### 使用模拟调用器

```python
from core.functions.emulated_caller import EmulatedFunctionCaller
from core.types import FunctionInfo, Parameter, DataType

# 创建模拟调用器
caller = EmulatedFunctionCaller("path/to/libgame.so")

# 检查QEMU是否可用
is_available, message = caller.check_emulation_available()
if not is_available:
    print(f"QEMU未安装: {message}")
    exit(1)

# 准备函数信息
func_info = FunctionInfo(
    name="my_function",
    mangled_name="_Z11my_functionii",
    address=0x1000,
    return_type=DataType.INT,
    parameters=[
        Parameter(name="a", data_type=DataType.INT),
        Parameter(name="b", data_type=DataType.INT)
    ]
)

# 调用函数
result = caller.call_function(func_info, 10, 20)
print(f"Result: {result}")
```

### 支持的架构

- ARM (32位) - armeabi-v7a
- ARM64 (64位) - arm64-v8a
- x86 (32位)
- x86_64 (64位)
- MIPS
- MIPSEL

### 工作原理

1. **自动检测架构** - 从文件路径或ELF头检测目标架构
2. **生成C包装器** - 创建调用目标函数的小程序
3. **交叉编译** - 编译为目标架构
4. **QEMU执行** - 使用QEMU用户模式运行
5. **结果解析** - 提取返回值

### 限制

- 需要安装交叉编译工具链 (arm-linux-gnueabihf-gcc等)
- 复杂参数类型可能需要特殊处理
- 依赖库需要在QEMU环境中可用
- 性能比本机执行慢

## 方法2: 静态分析 (推荐)

**优点:**
- 无需安装QEMU
- 跨平台工作
- 更快更安全
- 不执行实际代码

**缺点:**
- 不能获取实际运行结果
- 仅分析代码结构

### 二进制分析和反汇编

```python
from core.decompiler import Decompiler

# 加载二进制文件 (任何平台)
decompiler = Decompiler("I:/Tools/lib/armeabi-v7a/libgame.so")
decompiler.load()

# 获取函数列表
functions = decompiler.get_functions()
print(f"找到 {len(functions)} 个函数")

# 反汇编特定函数
func_info = functions[0]
instructions = decompiler.disassemble_function(func_info)

for instr in instructions:
    print(f"{instr.address:08x}: {instr.mnemonic} {instr.op_str}")
```

### 汇编转C/C++代码

```python
from converter.cpp.arm_converter import ARMAssemblyToCConverter
from core.decompiler import Decompiler

# 加载和反汇编
decompiler = Decompiler("path/to/libgame.so")
decompiler.load()
func_info = decompiler.get_functions()[0]
instructions = decompiler.disassemble_function(func_info)

# 转换为C代码
converter = ARMAssemblyToCConverter()
c_code = converter.convert_to_c(instructions, func_info)

print("生成的C代码:")
print(c_code)
```

### 参数映射

```python
from core.functions.parameter_mapper import FunctionCodeGenerator

# 生成带参数注释的代码
generator = FunctionCodeGenerator()
code_with_params = generator.generate_function_with_parameters(
    func_info, 
    instructions, 
    architecture='arm'
)

print(code_with_params)
```

## 错误处理

### 自动检测跨平台问题

```python
from core.functions.functions_call import FunctionCaller

try:
    # 尝试直接加载
    caller = FunctionCaller("path/to/arm_linux.so")
    caller.load()
except Exception as e:
    # 错误消息会自动提示使用模拟器
    print(e)
    # 输出包含:
    # - 问题说明
    # - EmulatedFunctionCaller使用示例
    # - 静态分析替代方案
    # - 其他解决方案
```

## 完整示例

### 示例1: 分析ARM SO文件

```python
from core.decompiler import Decompiler
from converter.cpp.arm_converter import ARMAssemblyToCConverter

# 1. 加载二进制文件
decompiler = Decompiler("I:/Tools/lib/armeabi-v7a/libgame.so")
decompiler.load()

# 2. 获取函数
functions = decompiler.get_functions()
print(f"函数总数: {len(functions)}")

# 3. 分析特定函数
for func in functions[:10]:  # 前10个函数
    print(f"\n函数: {func.name}")
    print(f"地址: 0x{func.address:x}")
    print(f"大小: {func.size} bytes")
    
    # 反汇编
    instructions = decompiler.disassemble_function(func)
    print(f"指令数: {len(instructions)}")
    
    # 转换为C代码
    converter = ARMAssemblyToCConverter()
    c_code = converter.convert_to_c(instructions, func)
    
    print("C代码:")
    print(c_code[:500])  # 前500字符
```

### 示例2: 使用QEMU执行 (如果可用)

```python
from core.functions.emulated_caller import EmulatedFunctionCaller
from core.types import FunctionInfo, Parameter, DataType

caller = EmulatedFunctionCaller("path/to/libgame.so")

# 检查QEMU
is_available, msg = caller.check_emulation_available()
if not is_available:
    print("QEMU未安装,使用静态分析...")
    # 使用上面的静态分析方法
else:
    print("QEMU已安装,可以执行函数")
    
    # 创建函数信息
    func = FunctionInfo(
        name="calculate",
        return_type=DataType.INT,
        parameters=[
            Parameter("x", DataType.INT),
            Parameter("y", DataType.INT)
        ]
    )
    
    # 执行
    result = caller.call_function(func, 5, 10)
    print(f"执行结果: {result}")
```

## 最佳实践

### 1. 优先使用静态分析

对于大多数逆向工程任务,静态分析足够:
- 理解代码逻辑
- 提取算法
- 查找漏洞
- 了解函数调用关系

### 2. 需要实际结果时使用QEMU

仅在以下情况使用QEMU:
- 需要验证算法正确性
- 需要测试特定输入的输出
- 调试复杂的程序逻辑

### 3. 性能考虑

- **静态分析**: 快速,适合批量处理
- **QEMU模拟**: 慢,适合单个函数测试
- **本机执行**: 最快,但需要原生二进制

### 4. 安全考虑

- 在沙箱环境中运行未知二进制文件
- 使用静态分析避免执行恶意代码
- QEMU提供一定程度的隔离

## 故障排除

### QEMU未找到

```bash
# Windows
where qemu-arm

# Linux/macOS
which qemu-arm
```

如果未找到,重新安装或添加到PATH。

### 交叉编译器未找到

```bash
# Ubuntu/Debian
sudo apt-get install gcc-arm-linux-gnueabihf gcc-aarch64-linux-gnu

# Fedora
sudo dnf install gcc-arm-linux-gnu gcc-aarch64-linux-gnu
```

### 库依赖问题

```bash
# 检查SO依赖
ldd path/to/libgame.so

# 或在Windows上
dumpbin /dependents path\to\file.dll
```

### 函数未找到

- 使用 `nm` 或 `objdump` 查看符号表
- 尝试使用mangled name而不是demangled name
- 检查函数是否被导出

## API参考

### EmulatedFunctionCaller

```python
class EmulatedFunctionCaller:
    def __init__(self, library_path: str, architecture: str = None)
    def call_function(self, func_info: FunctionInfo, *args) -> Any
    def check_emulation_available(self) -> tuple[bool, str]
```

### QEMUUserEmulator

```python
class QEMUUserEmulator:
    def __init__(self, library_path: str, architecture: str = 'arm')
    def check_qemu_available(self) -> bool
    def get_installation_instructions(self) -> str
    def call_function_emulated(self, func_info: FunctionInfo, *args) -> Any
```

## 相关文档

- [函数调用系统文档](FUNCTION_CALLING.md)
- [ARM转换验证报告](ARM_CONVERSION_VALIDATION_REPORT.md)
- [参数映射文档](PARAMETER_MAPPING.md)
