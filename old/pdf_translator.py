"""
PDF Translator - Maintains exact PDF appearance while translating text
Preserves colors, fonts, positions, images, and all formatting
"""

from deep_translator import GoogleTranslator
import fitz  # PyMuPDF
import time
import os

def translate_texts_sequential(texts, source_lang, target_lang):
    """
    Translate texts sequentially (one at a time).

    Args:
        texts: List of text strings to translate
        source_lang: Source language code
        target_lang: Target language code

    Returns:
        List of translated texts in the same order as input
    """
    translator = GoogleTranslator(source=source_lang, target=target_lang)
    translated_texts = []

    for text in texts:
        try:
            result = translator.translate(text)
            # If no translation found, keep original
            if not result or result == text:
                translated_texts.append(text)
            else:
                translated_texts.append(result)
        except Exception as e:
            # Silently keep original for untranslatable text (code, HTML, etc.)
            # Only print if it's an actual error (not "no translation found")
            if "No translation was found" not in str(e):
                print(f"  Warning: '{text[:20]}...' - {str(e)[:50]}")
            translated_texts.append(text)

    return translated_texts

def translate_pdf(input_pdf_path, output_pdf_path, source_lang='en', target_lang='hi', font_path=None, translate_func=None):
    """
    Translate PDF content while preserving exact formatting, colors, and appearance

    Args:
        input_pdf_path: Path to input PDF file
        output_pdf_path: Path to save translated PDF
        source_lang: Source language code (default: 'en')
        target_lang: Target language code (default: 'hi')
        font_path: Path to Unicode font file (default: uses Noto Sans Devanagari for Hindi)
        translate_func: Custom translation function (default: uses sequential translation)
                       Function signature: translate_func(texts, source_lang, target_lang) -> list
    """
    # Use provided translation function or default to sequential
    if translate_func is None:
        translate_func = translate_texts_sequential

    # Determine font path for target language
    if font_path is None:
        # Default to Noto Sans Devanagari for Hindi
        script_dir = os.path.dirname(os.path.abspath(__file__))
        font_path = os.path.join(script_dir, "fonts", "NotoSansDevanagari-Regular.ttf")

        if not os.path.exists(font_path):
            print(f"Warning: Font file not found at {font_path}")
            print("Hindi text may not render correctly. Falling back to default font.")
            font_path = None

    # Open the PDF
    pdf_document = fitz.open(input_pdf_path)

    print(f"Processing {len(pdf_document)} pages...")

    # Process each page
    for page_num in range(len(pdf_document)):
        page = pdf_document[page_num]
        print(f"\nProcessing page {page_num + 1}...")

        # Extract text blocks with their positions and formatting
        blocks = page.get_text("dict")["blocks"]

        text_instances = []

        # Collect all text instances with their properties
        for block in blocks:
            if block["type"] == 0:  # Text block
                for line in block["lines"]:
                    for span in line["spans"]:
                        text = span["text"].strip()
                        if text:
                            text_instances.append({
                                "text": text,
                                "bbox": span["bbox"],
                                "font": span["font"],
                                "size": span["size"],
                                "color": span["color"],
                                "flags": span["flags"],
                                "span": span
                            })

        if not text_instances:
            print(f"  No text found on page {page_num + 1}")
            continue

        # Translate all texts using provided function
        print(f"  Found {len(text_instances)} text instances")
        texts_to_translate = [inst["text"] for inst in text_instances]

        # Use the translation function (sequential or parallel)
        translated_texts = translate_func(texts_to_translate, source_lang, target_lang)

        # Small delay to avoid rate limiting (only for sequential)
        if translate_func == translate_texts_sequential:
            time.sleep(0.1)

        # Create Font object once for this page (if using custom font)
        custom_font = None
        if font_path and os.path.exists(font_path):
            try:
                custom_font = fitz.Font(fontfile=font_path)
            except Exception as e:
                print(f"  Warning: Could not load custom font: {e}")

        # Now replace text while preserving formatting
        for idx, instance in enumerate(text_instances):
            if idx >= len(translated_texts):
                break

            original_text = instance["text"]
            translated_text = translated_texts[idx]

            bbox = instance["bbox"]
            font = instance["font"]
            size = instance["size"]
            color = instance["color"]

            # Convert color from integer to RGB tuple
            if isinstance(color, int):
                # Extract RGB from integer color value
                r = ((color >> 16) & 0xFF) / 255.0
                g = ((color >> 8) & 0xFF) / 255.0
                b = (color & 0xFF) / 255.0
                color_tuple = (r, g, b)
            else:
                color_tuple = (0, 0, 0)  # Default to black

            # Create a white rectangle to cover original text
            rect = fitz.Rect(bbox)
            page.draw_rect(rect, color=(1, 1, 1), fill=(1, 1, 1))

            # Insert translated text using TextWriter for proper Unicode support
            if custom_font:
                try:
                    tw = fitz.TextWriter(page.rect)
                    tw.append(
                        (bbox[0], bbox[3] - 2),  # Position at baseline
                        translated_text,
                        font=custom_font,
                        fontsize=size
                    )
                    tw.write_text(page, color=color_tuple)
                except Exception as e:
                    # Fallback if TextWriter fails
                    page.insert_text(
                        (bbox[0], bbox[3] - 2),
                        translated_text,
                        fontsize=size,
                        color=color_tuple
                    )
            else:
                # Fallback: try original font first, then default
                try:
                    page.insert_text(
                        (bbox[0], bbox[3] - 2),
                        translated_text,
                        fontsize=size,
                        color=color_tuple,
                        fontname=font
                    )
                except:
                    page.insert_text(
                        (bbox[0], bbox[3] - 2),
                        translated_text,
                        fontsize=size,
                        color=color_tuple
                    )

        print(f"  Page {page_num + 1} translated successfully")

    # Save the translated PDF
    pdf_document.save(output_pdf_path)
    pdf_document.close()

    print(f"\n✓ Translation complete! Saved to: {output_pdf_path}")

if __name__ == "__main__":
    import os
    import glob

    # Input and output directories
    input_dir = "input"
    output_dir = "output"

    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    # Find all PDF files in the input directory
    pdf_files = glob.glob(os.path.join(input_dir, "*.pdf"))

    if not pdf_files:
        print(f"No PDF files found in '{input_dir}' directory")
        print(f"Please place your PDF files in the '{input_dir}' folder")
    else:
        print(f"Found {len(pdf_files)} PDF file(s) to translate\n")

        # Translate each PDF
        for input_pdf in pdf_files:
            filename = os.path.basename(input_pdf)
            output_pdf = os.path.join(output_dir, f"translated_{filename}")

            print(f"\n{'='*60}")
            print(f"Translating: {filename}")
            print(f"{'='*60}")

            try:
                # Translate from English to Hindi
                translate_pdf(
                    input_pdf_path=input_pdf,
                    output_pdf_path=output_pdf,
                    source_lang='en',
                    target_lang='hi'
                )
            except Exception as e:
                print(f"Error translating {filename}: {e}")

        print(f"\n{'='*60}")
        print(f"All translations complete!")
        print(f"Translated PDFs saved in '{output_dir}' directory")
        print(f"{'='*60}")
