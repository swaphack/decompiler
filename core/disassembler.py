#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Disassembler Engine
===================

Handles disassembly using Capstone engine.
"""

from typing import List, Dict
from platforms import Architecture
from .errors import DecompilerError

try:
    import capstone
    CAPSTONE_AVAILABLE = True
except ImportError:
    CAPSTONE_AVAILABLE = False


class DisassemblerEngine:
    """Handles disassembly using Capstone engine"""
    
    def __init__(self):
        if not CAPSTONE_AVAILABLE:
            raise DecompilerError("Capstone library is required for disassembly")
        
        self.arch_map = {
            Architecture.X86: (capstone.CS_ARCH_X86, capstone.CS_MODE_32),
            Architecture.X86_64: (capstone.CS_ARCH_X86, capstone.CS_MODE_64),
            Architecture.ARM: (capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM),
            Architecture.ARM64: (capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM),
            Architecture.MIPS: (capstone.CS_ARCH_MIPS, capstone.CS_MODE_32),
        }
    
    def disassemble(self, code: bytes, architecture: Architecture, base_address: int = 0x1000) -> List[Dict]:
        """Disassemble binary code to assembly instructions"""
        if architecture not in self.arch_map:
            raise DecompilerError(f"Unsupported architecture: {architecture}")
        
        arch, mode = self.arch_map[architecture]
        md = capstone.Cs(arch, mode)
        md.detail = True
        
        instructions = []
        for insn in md.disasm(code, base_address):
            instruction = {
                'address': f"0x{insn.address:x}",
                'mnemonic': insn.mnemonic,
                'operands': insn.op_str,
                'bytes': ' '.join([f"{b:02x}" for b in insn.bytes]),
                'size': insn.size
            }
            instructions.append(instruction)
        
        return instructions

