# PDF Translator

Translate PDF files while maintaining exact appearance, colors, fonts, and formatting.

**Now with proper Unicode font support for Hindi/Devanagari text rendering!**

## Installation

```bash
uv pip install -r requirements.txt
```

The required Noto Sans Devanagari font is included in the `fonts/` directory.

## Usage

### Quick Start

1. Place your PDF files in the `data` folder
2. Run the script:
   ```bash
   python pdf_translator.py
   ```
3. Find translated PDFs in the `output` folder

The script will automatically:
- Process all PDFs in the `data` folder
- Translate from English to Hindi
- Save translated files as `translated_[original_name].pdf` in the `output` folder

### Programmatic Usage

```python
from pdf_translator import translate_pdf

# Translate a specific PDF
translate_pdf(
    input_pdf_path="data/input.pdf",
    output_pdf_path="output/translated.pdf",
    source_lang='en',
    target_lang='hi'
)
```

### Change Translation Languages

Edit the script to change source/target languages at [pdf_translator.py:169-174](pdf_translator.py#L169-L174):

```python
translate_pdf(
    input_pdf_path=input_pdf,
    output_pdf_path=output_pdf,
    source_lang='en',  # Change source language
    target_lang='hi'   # Change target language (hi = Hindi)
)
```

### Supported Languages

Common language codes:
- `en` - English
- `hi` - Hindi
- `es` - Spanish
- `fr` - French
- `de` - German
- `zh-cn` - Chinese (Simplified)
- `ja` - Japanese
- `ar` - Arabic
- `ru` - Russian
- `pt` - Portuguese

[Full list of language codes](https://cloud.google.com/translate/docs/languages)

### Custom Translation

```python
translate_pdf(
    input_pdf_path="document.pdf",
    output_pdf_path="document_spanish.pdf",
    source_lang='en',
    target_lang='es',
    batch_size=20  # Translate 20 text blocks at once
)
```

## Features

- ✓ Preserves exact PDF layout and appearance
- ✓ Maintains original colors (text, backgrounds, borders)
- ✓ Keeps font sizes and styles
- ✓ **Proper Unicode font support** - No more dots or missing glyphs!
- ✓ Uses Noto Sans Devanagari for Hindi text (embedded in PDF)
- ✓ Preserves images and graphics
- ✓ Maintains text positioning
- ✓ Batch translation for efficiency
- ✓ Supports all languages available in Google Translate
- ✓ **Parallel processing** available (5x faster with `parallel_pdf_translator.py`)

## How It Works

1. Extracts text blocks with position and formatting information
2. Translates text using Google Translate
3. Overlays translated text in exact same positions with same formatting
4. Preserves all colors, fonts, sizes, and visual properties

## Notes

- The script processes PDFs page by page
- Translation quality depends on Google Translate API
- Some complex fonts may fall back to default fonts
- Very small delays are added to avoid rate limiting
