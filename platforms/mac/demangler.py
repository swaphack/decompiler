#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
macOS C++ Name Demangler
========================

GCC/Clang Itanium ABI name demangling for macOS Mach-O files.
Supports complex C++ features including templates, namespaces, and overloading.
macOS uses the same Itanium ABI as Linux, so this is similar to the Linux demangler.
"""

# macOS uses the same Itanium ABI as Linux, so we can reuse the Linux demangler
from ..linux.demangler import GccDemangler

# Alias for macOS
MaccDemangler = GccDemangler

# Alias for backward compatibility
CppDemangler = GccDemangler

