#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from enum import Enum

class FileFormat(Enum):
    """Supported file formats"""
    UNKNOWN = "unknown"
    ELF = "elf"
    PE = "pe"
    MACH_O = "mach-o"


class Architecture(Enum):
    """Supported architectures"""
    UNKNOWN = "unknown"
    X86 = "x86"
    X86_64 = "x86_64"
    ARM = "arm"
    ARM64 = "arm64"
    MIPS = "mips"
    PPC = "powerpc"

class Platform(Enum):
    """Target platform types"""
    LINUX_X86_64 = "linux_x86_64"
    LINUX_X86 = "linux_x86" 
    LINUX_ARM64 = "linux_arm64"
    LINUX_ARM = "linux_arm"
    WINDOWS_X86_64 = "windows_x86_64"
    WINDOWS_X86 = "windows_x86"
    MACOS_X86_64 = "macos_x86_64"
    MACOS_ARM64 = "macos_arm64"
    ANDROID_ARM64 = "android_arm64"
    ANDROID_ARM = "android_arm"
    ANDROID_X86 = "android_x86"
    IOS_ARM64 = "ios_arm64"
    UNKNOWN = "unknown"