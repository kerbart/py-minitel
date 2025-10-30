#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Smart text wrapper that doesn't break tags"""

import re

def wrap_text_smart(text, width=40):
    """
    Wraps text to a given width without breaking tags.
    
    Tags like {fg:color|texte} are kept intact on the same line.
    
    Args:
        text: Text that may contain tags {fg:color|texte}
        width: Maximum line width
    
    Returns:
        List of wrapped lines
    """
    lines = []
    current_line = ""
    
    # Split by spaces but keep tags intact
    tokens = re.split(r'(\s+|{[^}]+})', text)
    
    for token in tokens:
        if not token:
            continue
            
        # Check if adding this token would exceed width
        if len(current_line) + len(token) <= width:
            current_line += token
        else:
            # Token would exceed width
            if current_line:
                lines.append(current_line)
                current_line = ""
            
            # If token itself is longer than width, add it anyway
            # (it's likely a tag or a long word)
            current_line = token
    
    if current_line:
        lines.append(current_line)
    
    return lines


# Test
if __name__ == '__main__':
    test_text = "Les marchés de quartier sont idéaux pour découvrir une variété de fruits de saison. Par exemple, le {fg:green|Marché Bastille} et le {fg:green|Marché d'Aligre} offrent une large sélection de produits frais."
    
    print("Original text:")
    print(test_text)
    print("\nWrapped to 40 characters (smart):")
    wrapped = wrap_text_smart(test_text, 40)
    for i, line in enumerate(wrapped, 1):
        print(f"  {i}: '{line}' ({len(line)} chars)")
