#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试脱敏结果
"""

from src.core.maskers.data_masker import PartialMaskingMasker

def test_masking():
    masker = PartialMaskingMasker()
    
    test_cases = [
        ("13800138000", "phone"),
        ("test@example.com", "email"),
        ("110101199001011234", "id_card"),
    ]
    
    for original, entity_type in test_cases:
        result = masker.mask(original, entity_type, 0, len(original))
        print(f"{entity_type}: '{original}' -> '{result.masked_text}'")

if __name__ == "__main__":
    test_masking()