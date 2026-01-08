"""
PDF Translator - Better quality translation by grouping into lines
Maintains PDF appearance while translating text
Preserves colors, positions, images, and most formatting
"""

from deep_translator import GoogleTranslator
import fitz  # PyMuPDF
import time
import os
import re
import random
from typing import List, Dict, Tuple, Optional

# -----------------------------
# Heuristics: detect "do not translate" text (code, ids, urls, etc.)
# -----------------------------
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)

def is_probably_code(text: str, font_name: str = "") -> bool:
    t = text.strip()
    if not t:
        return True

    # URLs
    if _URL_RE.search(t):
        return True

    # Common code-ish punctuation / patterns
    code_tokens = ["==", "!=", ">=", "<=", "->", "::", "()", "[]", "{}", "=>", ";;", "#include", "def ", "class "]
    if any(tok in t for tok in code_tokens):
        return True

    # Assignment / params / attributes often in code
    if "=" in t and (" " not in t or '"' in t or "'" in t):
        return True

    # Looks like an identifier / snake_case / dotted path / function call
    if re.search(r"[A-Za-z_]+\.[A-Za-z_]+", t):  # sns.scatterplot, plt.show
        return True
    if re.search(r"\b[A-Za-z_]{2,}_[A-Za-z0-9_]{2,}\b", t):  # total_bill
        return True
    if re.search(r"\b[A-Za-z_]{2,}\(", t):  # function(
        return True

    # Mostly symbols or very short fragments
    letters = sum(ch.isalpha() for ch in t)
    digits = sum(ch.isdigit() for ch in t)
    nonspace = sum(not ch.isspace() for ch in t)
    if nonspace > 0 and (letters / nonspace) < 0.35 and digits > 0:
        return True

    # Monospace fonts often indicate code
    f = (font_name or "").lower()
    if any(k in f for k in ["courier", "consolas", "monaco", "menlo", "mono"]):
        return True

    return False


# -----------------------------
# Translation helpers: cache + retry
# -----------------------------
class TranslateCache:
    def __init__(self):
        self._d: Dict[Tuple[str, str, str], str] = {}

    def get(self, text: str, src: str, tgt: str) -> Optional[str]:
        return self._d.get((text, src, tgt))

    def set(self, text: str, src: str, tgt: str, out: str):
        self._d[(text, src, tgt)] = out


def translate_lines_sequential(
    lines: List[str],
    source_lang: str,
    target_lang: str,
    *,
    max_retries: int = 3,
    base_sleep: float = 0.2,
    cache: Optional[TranslateCache] = None
) -> List[str]:
    """
    Translates line strings sequentially with caching and retries.
    """
    translator = GoogleTranslator(source=source_lang, target=target_lang)
    out: List[str] = []

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            out.append(line)
            continue

        if cache:
            cached = cache.get(line, source_lang, target_lang)
            if cached is not None:
                out.append(cached)
                continue

        # retry loop
        translated = line
        for attempt in range(max_retries):
            try:
                res = translator.translate(line)
                # If API returns None/empty, or returns same line, we may be throttled.
                if res and res.strip() and res.strip() != line_stripped:
                    translated = res
                    break
            except Exception:
                pass

            # Backoff + jitter
            time.sleep(base_sleep * (2 ** attempt) + random.uniform(0.0, 0.15))

        if cache:
            cache.set(line, source_lang, target_lang, translated)

        # Small gentle delay to avoid getting blocked
        time.sleep(base_sleep + random.uniform(0.0, 0.1))
        out.append(translated)

    return out


# -----------------------------
# PDF processing: group spans into lines
# -----------------------------
def _group_spans_into_lines(
    text_instances: List[dict],
    y_tol: float = 2.0,
    x_gap_tol: float = 12.0
) -> List[dict]:
    """
    Group span instances into "line groups" based on y coordinate proximity.
    Each group contains spans sorted by x.
    """
    # Sort by top y, then x
    inst = sorted(text_instances, key=lambda s: (s["bbox"][1], s["bbox"][0]))

    lines: List[dict] = []
    for s in inst:
        x0, y0, x1, y1 = s["bbox"]
        placed = False

        # Find existing line with similar y0
        for ln in lines:
            if abs(ln["y0"] - y0) <= y_tol:
                ln["spans"].append(s)
                ln["y0"] = min(ln["y0"], y0)
                ln["y1"] = max(ln["y1"], y1)
                placed = True
                break

        if not placed:
            lines.append({"y0": y0, "y1": y1, "spans": [s]})

    # sort spans inside each line by x0
    for ln in lines:
        ln["spans"].sort(key=lambda s: s["bbox"][0])

    # Optional: insert spaces if spans are far apart (word gaps)
    for ln in lines:
        composed_parts = []
        prev_x1 = None
        for sp in ln["spans"]:
            x0, y0, x1, y1 = sp["bbox"]
            t = sp["text"]
            if prev_x1 is not None and (x0 - prev_x1) > x_gap_tol:
                composed_parts.append(" ")
            composed_parts.append(t)
            prev_x1 = x1
        ln["text_joined"] = "".join(composed_parts)

        # bbox for the whole line
        x0s = [sp["bbox"][0] for sp in ln["spans"]]
        y0s = [sp["bbox"][1] for sp in ln["spans"]]
        x1s = [sp["bbox"][2] for sp in ln["spans"]]
        y1s = [sp["bbox"][3] for sp in ln["spans"]]
        ln["bbox"] = (min(x0s), min(y0s), max(x1s), max(y1s))

    # Sort lines top->bottom
    lines.sort(key=lambda ln: ln["y0"])
    return lines


def translate_pdf(
    input_pdf_path: str,
    output_pdf_path: str,
    source_lang: str = "en",
    target_lang: str = "hi",
    font_path: Optional[str] = None,
    translate_func=None,
):
    """
    Translate PDF content while preserving appearance.
    Now translates by LINE (grouped spans) for better quality.
    """
    # default translation function
    if translate_func is None:
        cache = TranslateCache()
        translate_func = lambda lines, src, tgt: translate_lines_sequential(
            lines, src, tgt, cache=cache
        )

    # Default font for Hindi
    if font_path is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        font_path = os.path.join(script_dir, "fonts", "NotoSansDevanagari-Regular.ttf")
        if not os.path.exists(font_path):
            print(f"Warning: Font file not found at {font_path}")
            font_path = None

    pdf_document = fitz.open(input_pdf_path)
    print(f"Processing {len(pdf_document)} pages...")

    for page_num in range(len(pdf_document)):
        page = pdf_document[page_num]
        print(f"\nProcessing page {page_num + 1}...")

        blocks = page.get_text("dict")["blocks"]

        text_instances = []
        for block in blocks:
            if block.get("type") == 0:  # text
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        text = (span.get("text") or "").strip()
                        if text:
                            text_instances.append({
                                "text": text,
                                "bbox": span["bbox"],
                                "font": span.get("font", ""),
                                "size": span.get("size", 10),
                                "color": span.get("color", 0),
                            })

        if not text_instances:
            print(f"  No text found on page {page_num + 1}")
            continue

        # Group into line objects
        line_groups = _group_spans_into_lines(text_instances)

        # Build list of translatable line texts
        line_texts = []
        translate_mask = []  # True if translate, False if keep original
        for ln in line_groups:
            joined = ln["text_joined"]
            # If most spans look like code, skip translating this line
            code_votes = sum(is_probably_code(sp["text"], sp.get("font", "")) for sp in ln["spans"])
            if code_votes >= max(1, int(0.6 * len(ln["spans"]))):
                line_texts.append(joined)
                translate_mask.append(False)
            else:
                line_texts.append(joined)
                translate_mask.append(True)

        # Translate (only lines that should be translated)
        to_translate = [t for t, m in zip(line_texts, translate_mask) if m]
        print(f"  Found {len(line_groups)} lines ({len(to_translate)} to translate)")

        translated_only = translate_func(to_translate, source_lang, target_lang) if to_translate else []
        it = iter(translated_only)

        translated_lines = []
        for t, m in zip(line_texts, translate_mask):
            translated_lines.append(next(it) if m else t)

        # Load custom font if available
        custom_font = None
        if font_path and os.path.exists(font_path):
            try:
                custom_font = fitz.Font(fontfile=font_path)
            except Exception as e:
                print(f"  Warning: Could not load custom font: {e}")
                custom_font = None

        # Paint over original text line bbox and insert translated line
        for ln, new_text in zip(line_groups, translated_lines):
            bbox = ln["bbox"]
            rect = fitz.Rect(bbox)

            # Cover original area (white)
            page.draw_rect(rect, color=(1, 1, 1), fill=(1, 1, 1))

            # Choose style from first span (good enough for line)
            first = ln["spans"][0]
            size = float(first["size"])
            color = first["color"]
            fontname = first.get("font", "")

            # color int -> rgb
            if isinstance(color, int):
                r = ((color >> 16) & 0xFF) / 255.0
                g = ((color >> 8) & 0xFF) / 255.0
                b = (color & 0xFF) / 255.0
                color_tuple = (r, g, b)
            else:
                color_tuple = (0, 0, 0)

            # Insert at approx baseline (use bbox bottom)
            insert_pos = (bbox[0], bbox[3] - 2)

            if custom_font:
                try:
                    tw = fitz.TextWriter(page.rect)
                    tw.append(insert_pos, new_text, font=custom_font, fontsize=size)
                    tw.write_text(page, color=color_tuple)
                except Exception:
                    page.insert_text(insert_pos, new_text, fontsize=size, color=color_tuple)
            else:
                try:
                    page.insert_text(insert_pos, new_text, fontsize=size, color=color_tuple, fontname=fontname)
                except Exception:
                    page.insert_text(insert_pos, new_text, fontsize=size, color=color_tuple)

        print(f"  Page {page_num + 1} translated successfully")

    pdf_document.save(output_pdf_path)
    pdf_document.close()
    print(f"\n✓ Translation complete! Saved to: {output_pdf_path}")
