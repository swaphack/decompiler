#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
from typing import List, Dict, Set
from core.types import ClassInfo

class ClassSearcher:
    """Search and filter classes"""
    
    def __init__(self, classes: List[ClassInfo]):
        self.classes = classes
        self._build_search_index()
    
    def _build_search_index(self):
        """Build search index for fast lookups"""
        self.name_index = {}
        
        for cls in self.classes:
            name_lower = cls.name.lower()
            if name_lower not in self.name_index:
                self.name_index[name_lower] = []
            self.name_index[name_lower].append(cls)
    
    def search_by_name(self, query: str, fuzzy: bool = True) -> List[ClassInfo]:
        """Search classes by name"""
        query_lower = query.lower()
        results = []
        
        if fuzzy:
            for name, classes in self.name_index.items():
                if query_lower in name:
                    results.extend(classes)
        else:
            if query_lower in self.name_index:
                results.extend(self.name_index[query_lower])
        
        return results
    
    def get_inheritance_tree(self, class_name: str) -> Dict[str, List[str]]:
        """Get inheritance tree for a class"""
        tree = {}
        
        def build_tree(cls_name: str, visited: Set[str] = None):
            if visited is None:
                visited = set()
            
            if cls_name in visited:
                return  # Avoid circular inheritance
            
            visited.add(cls_name)
            
            for cls in self.classes:
                if cls.name == cls_name:
                    tree[cls_name] = cls.base_classes.copy()
                    for base in cls.base_classes:
                        build_tree(base, visited)
                    break
        
        build_tree(class_name)
        return tree