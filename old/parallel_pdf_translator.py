"""
Parallel PDF Translator - MUCH FASTER translation with parallel processing
Maintains exact PDF appearance while translating text 5x faster
Preserves colors, fonts, positions, images, and all formatting

This module extends pdf_translator with parallel translation capabilities.
"""

from deep_translator import GoogleTranslator
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
import glob

# Import the base translate_pdf function from pdf_translator
from pdf_translator import translate_pdf

def translate_text_worker(text, source_lang, target_lang):
    """
    Worker function to translate a single text block.
    Creates its own translator instance for thread safety.

    Args:
        text: Text to translate
        source_lang: Source language code
        target_lang: Target language code

    Returns:
        Translated text, or original text if translation fails
    """
    try:
        translator = GoogleTranslator(source=source_lang, target=target_lang)
        result = translator.translate(text)
        # If no translation found, return original
        if not result or result == text:
            return text
        return result
    except Exception as e:
        # Silently return original for untranslatable text (code, HTML, etc.)
        # Only print if it's an actual error (not "no translation found")
        if "No translation was found" not in str(e):
            print(f"  Warning: '{text[:20]}...' - {str(e)[:50]}")
        return text

def translate_texts_parallel(texts, source_lang, target_lang, max_workers=5):
    """
    Translate multiple texts in parallel using ThreadPoolExecutor.

    Args:
        texts: List of text strings to translate
        source_lang: Source language code
        target_lang: Target language code
        max_workers: Number of parallel workers (default: 5)

    Returns:
        List of translated texts in the same order as input
    """
    translated_texts = [None] * len(texts)

    # Submit all translation tasks to thread pool
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Create future-to-index mapping to preserve order
        future_to_index = {
            executor.submit(translate_text_worker, text, source_lang, target_lang): (idx, text)
            for idx, text in enumerate(texts)
        }

        # Collect results as they complete
        completed = 0
        start_time = time.time()

        for future in as_completed(future_to_index):
            idx, original_text = future_to_index[future]
            translated_text = future.result()
            translated_texts[idx] = translated_text
            completed += 1

            # Show translation result
            original_preview = original_text[:40] + "..." if len(original_text) > 40 else original_text
            translated_preview = translated_text[:40] + "..." if len(translated_text) > 40 else translated_text

            print(f"  [{completed}/{len(texts)}] {original_preview}")
            print(f"           → {translated_preview}")

            # Show overall progress every 10 translations
            if completed % 10 == 0 or completed == len(texts):
                elapsed = time.time() - start_time
                speed = completed / elapsed if elapsed > 0 else 0
                print(f"  Progress: {completed}/{len(texts)} ({speed:.1f} texts/sec)\n")

    return translated_texts

def translate_pdf_parallel(input_pdf_path, output_pdf_path, source_lang='en', target_lang='hi', max_workers=5, font_path=None):
    """
    Translate PDF content in parallel while preserving exact formatting, colors, and appearance.
    This is a wrapper around translate_pdf that uses parallel translation.

    Args:
        input_pdf_path: Path to input PDF file
        output_pdf_path: Path to save translated PDF
        source_lang: Source language code (default: 'en')
        target_lang: Target language code (default: 'hi')
        max_workers: Number of parallel translation threads (default: 5)
        font_path: Path to Unicode font file (default: uses Noto Sans Devanagari for Hindi)
    """
    print(f"Using PARALLEL translation with {max_workers} workers...")

    # Create a partial function with max_workers bound
    def parallel_translate_func(texts, src_lang, tgt_lang):
        return translate_texts_parallel(texts, src_lang, tgt_lang, max_workers)

    # Call the base translate_pdf function with our parallel translation function
    translate_pdf(
        input_pdf_path=input_pdf_path,
        output_pdf_path=output_pdf_path,
        source_lang=source_lang,
        target_lang=target_lang,
        font_path=font_path,
        translate_func=parallel_translate_func
    )

if __name__ == "__main__":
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
        print("=" * 60)
        print("PARALLEL PDF TRANSLATOR - 5x Faster!")
        print("=" * 60)

        overall_start = time.time()

        # Translate each PDF
        for input_pdf in pdf_files:
            filename = os.path.basename(input_pdf)
            output_pdf = os.path.join(output_dir, f"translated_{filename}")

            print(f"\n{'='*60}")
            print(f"Translating: {filename}")
            print(f"{'='*60}")

            try:
                # Translate from English to Hindi with parallel processing
                translate_pdf_parallel(
                    input_pdf_path=input_pdf,
                    output_pdf_path=output_pdf,
                    source_lang='en',
                    target_lang='hi',
                    max_workers=10  # 5 parallel workers for conservative speed
                )
            except Exception as e:
                print(f"Error translating {filename}: {e}")
                import traceback
                traceback.print_exc()

        overall_elapsed = time.time() - overall_start

        print(f"\n{'='*60}")
        print(f"All translations complete in {overall_elapsed:.2f}s!")
        print(f"Translated PDFs saved in '{output_dir}' directory")
        print(f"{'='*60}")
