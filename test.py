"""
Simple test to verify translation is working
"""

import sys
import io
from deep_translator import GoogleTranslator

# Fix Windows console encoding for Unicode
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Test sentences
test_sentences = [
    "Good morning",
    "How are you?",
    "This is a test",
    "The quick brown fox jumps over the lazy dog"
]

print("Testing deep-translator with Google Translate")
print("="*60)

# Create translator (English to Hindi)
translator = GoogleTranslator(source='en', target='hi')

print("\nTranslating English to Hindi:\n")

success_count = 0
for sentence in test_sentences:
    try:
        translated = translator.translate(sentence)
        print(f"EN: {sentence}")
        print(f"HI: {translated}")
        print(f"✓ Translation successful")
        print()
        success_count += 1
    except Exception as e:
        print(f"✗ Error translating '{sentence}': {e}")
        print()

print("="*60)
print(f"Translation test complete! {success_count}/{len(test_sentences)} successful")
print("✓ deep-translator is working correctly!" if success_count == len(test_sentences) else "⚠ Some translations failed")
