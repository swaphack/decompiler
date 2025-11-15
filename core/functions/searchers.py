#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Search and Filter Functionality
===============================

Classes for searching and filtering functions and classes.
"""

import re
from typing import List, Dict, Set
from core.types import FunctionInfo, FunctionType


class FunctionSearcher:
    """Search and filter functions"""
    
    def __init__(self, functions: List[FunctionInfo]):
        self.functions = functions
        self._build_search_index()
    
    def _build_search_index(self):
        """Build search index for fast lookups"""
        self.name_index = {}
        self.address_index = {}
        
        for func in self.functions:
            # Index by name
            name_lower = func.name.lower()
            if name_lower not in self.name_index:
                self.name_index[name_lower] = []
            self.name_index[name_lower].append(func)
            
            # Index by address
            self.address_index[func.address] = func
    
    def search_by_name(self, query: str, fuzzy: bool = True) -> List[FunctionInfo]:
        """Search functions by name"""
        query_lower = query.lower()
        results = []
        
        if fuzzy:
            # Fuzzy search - find partial matches
            for name, funcs in self.name_index.items():
                if query_lower in name:
                    results.extend(funcs)
        else:
            # Exact match
            if query_lower in self.name_index:
                results.extend(self.name_index[query_lower])
        
        return results
    
    def search_by_pattern(self, pattern: str) -> List[FunctionInfo]:
        """Search functions by regex pattern"""
        regex = re.compile(pattern, re.IGNORECASE)
        results = []
        
        for func in self.functions:
            if regex.search(func.name):
                results.append(func)
        
        return results
    
    def filter_by_type(self, function_type: FunctionType) -> List[FunctionInfo]:
        """Filter functions by type"""
        return [f for f in self.functions if f.function_type == function_type]
    
    def filter_exported(self) -> List[FunctionInfo]:
        """Get only exported functions"""
        return [f for f in self.functions if f.is_exported]
    
    def filter_imported(self) -> List[FunctionInfo]:
        """Get only imported functions"""
        return [f for f in self.functions if f.is_imported]

