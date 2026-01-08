"""
Parallel PDF Translator - improved quality + safer parallelism
Uses line-group translation from pdf_translator.translate_pdf
"""

from deep_translator import GoogleTranslator
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
import glob

from pdf_translator import translate_pdf, TranslateCache  # from updated pdf_translator.py

_CACHE = TranslateCache()

def translate_text_worker(text, source_lang, target_lang, max_retries=3):
    """
    Worker translates one line with retries and cache.
    """
    cached = _CACHE.get(text, source_lang, target_lang)
    if cached is not None:
        return cached

    translator = GoogleTranslator(source=source_lang, target=target_lang)
    text_stripped = text.strip()
    out = text

    for attempt in range(max_retries):
        try:
            res = translator.translate(text)
            if res and res.strip() and res.strip() != text_stripped:
                out = res
                break
        except Exception:
            pass
        time.sleep(0.25 * (2 ** attempt) + random.uniform(0.0, 0.15))

    _CACHE.set(text, source_lang, target_lang, out)
    time.sleep(0.15 + random.uniform(0.0, 0.12))  # gentle throttle
    return out


def translate_texts_parallel(texts, source_lang, target_lang, max_workers=4):
    """
    Translate multiple LINE texts in parallel (safe worker count).
    """
    translated = [None] * len(texts)

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        future_map = {
            ex.submit(translate_text_worker, t, source_lang, target_lang): i
            for i, t in enumerate(texts)
        }

        done = 0
        start = time.time()
        for fut in as_completed(future_map):
            i = future_map[fut]
            translated[i] = fut.result()
            done += 1
            if done % 10 == 0 or done == len(texts):
                elapsed = time.time() - start
                print(f"  Progress: {done}/{len(texts)} ({done/elapsed:.1f} lines/sec)")

    return translated


def translate_pdf_parallel(
    input_pdf_path,
    output_pdf_path,
    source_lang="en",
    target_lang="hi",
    max_workers=4,
    font_path=None
):
    print(f"Using PARALLEL translation with {max_workers} workers...")

    def parallel_translate_func(lines, src, tgt):
        return translate_texts_parallel(lines, src, tgt, max_workers=max_workers)

    translate_pdf(
        input_pdf_path=input_pdf_path,
        output_pdf_path=output_pdf_path,
        source_lang=source_lang,
        target_lang=target_lang,
        font_path=font_path,
        translate_func=parallel_translate_func
    )


if __name__ == "__main__":
    input_dir = "input"
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)

    pdfs = glob.glob(os.path.join(input_dir, "*.pdf"))
    if not pdfs:
        print(f"No PDF files found in '{input_dir}'")
        raise SystemExit(1)

    for pdf in pdfs:
        name = os.path.basename(pdf)
        out = os.path.join(output_dir, f"translated_{name}")
        print(f"\nTranslating: {name}")
        translate_pdf_parallel(pdf, out, source_lang="en", target_lang="hi", max_workers=4)
