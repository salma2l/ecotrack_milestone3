#!/usr/bin/env python3
"""
Script to remove unicode characters that cause encoding issues on Windows
"""
import re

def fix_unicode_chars(file_path):
    """Fix unicode characters in a Python file"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Replace common unicode characters with text equivalents
    replacements = {
        '🌱': '',  # Remove these emoji
        '🚗': '',
        '🌿': '',
        '🗺️': '',
        '⛽': '',
        '📋': '',
        '🌡️': '',
        '❄️': '',
        '🚙': '',
        '🔧': '',
        '🌅': '',
        '⏰': '',
        '🏃': '',
        '🚶': '',
        '🛣️': '',
        '🎯': '',
        '🎉': '',
        '🏁': '',
        '📅': '',
        '💪': '',
        '🌟': '',
        '🏆': '',
        '🦸': '',
        '🧭': '',
        '📊': '',
        '📈': '',
        '📱': '',
        '⚠️': '',
        '💡': '',
        '🔄': '',
        '✅': '',
        '📁': '',
        '👥': '',
        '🚀': '',
        '🚫': '',
        '😌': '',
        '⚡': '',
        '⏰': '',
    }

    for unicode_char, replacement in replacements.items():
        content = content.replace(unicode_char, replacement)

    # Clean up extra spaces left by removed emojis
    content = re.sub(r'\s+', ' ', content)
    content = re.sub(r'^\s+', '', content, flags=re.MULTILINE)

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

    print(f"Fixed unicode characters in {file_path}")

if __name__ == "__main__":
    files_to_fix = [
        "notification_system.py",
        "social_system.py"
    ]

    for file_path in files_to_fix:
        fix_unicode_chars(file_path)

    print("Unicode character fixes complete!")