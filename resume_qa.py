"""Read-only automated gates. Every result still requires exact-file visual review."""
from __future__ import annotations
import re
from pathlib import Path
from pypdf import PdfReader
import pdfplumber
import hashlib


def file_digest(path):
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


QA_VERSION = "pdfqa-v2-page-fill"
PAGE_MARGIN_PT = 43.2
MAX_UNUSED_BOTTOM_PT = 36.0
MAX_INTERNAL_BLANK_PT = 36.0

def page_fill(page):
    """Measure real text, not rules/artwork; visual review still rejects padding."""
    chars = [c for c in page.chars if c["text"].strip() and c["text"] not in ("\u2022", "\uf0b7")]
    if not chars:
        return {"passed": False, "failures": ["NO_SEARCHABLE_TEXT"], "text_bounds_pt": None}
    top = min(c["top"] for c in chars); bottom = max(c["bottom"] for c in chars)
    bands = []
    for c in sorted(chars, key=lambda c: c["top"]):
        if not bands or c["top"] > bands[-1][1] + .5:
            bands.append([c["top"], c["bottom"]])
        else: bands[-1][1] = max(bands[-1][1], c["bottom"])
    gap = max((b[0]-a[1] for a,b in zip(bands,bands[1:])), default=0.0)
    slack = page.height-PAGE_MARGIN_PT-bottom
    failures = []
    if slack > MAX_UNUSED_BOTTOM_PT+.1: failures.append("PAGE_UNDERFILLED")
    if gap > MAX_INTERNAL_BLANK_PT+.1: failures.append("EXCESSIVE_INTERNAL_WHITESPACE")
    if bottom > page.height-PAGE_MARGIN_PT+.1: failures.append("TEXT_BELOW_BOTTOM_MARGIN")
    if top < PAGE_MARGIN_PT-.5: failures.append("TEXT_ABOVE_TOP_MARGIN")
    return {"passed": not failures, "failures": failures,
            "text_bounds_pt": [round(top,3),round(bottom,3)],
            "usable_height_pt": round(page.height-2*PAGE_MARGIN_PT,3),
            "vertical_fill_ratio": round((bottom-PAGE_MARGIN_PT)/(page.height-2*PAGE_MARGIN_PT),4),
            "unused_bottom_pt": round(slack,3), "largest_internal_blank_pt": round(gap,3),
            "maximum_unused_bottom_pt": MAX_UNUSED_BOTTOM_PT,
            "maximum_internal_blank_pt": MAX_INTERNAL_BLANK_PT}

def normalize(value):
    value = re.sub(r"\s+", " ", value).strip()
    return re.sub(r"(?<=-)\s+", "", value)

def check_pdf(path, paragraphs, allowed_links):
    path = Path(path)
    before = file_digest(path)
    reader = PdfReader(path)
    failures = []
    if reader.is_encrypted:
        failures.append("ENCRYPTED_PDF")
        return {"passed": False, "failures": failures, "pdf_hash": before[0]}
    if len(reader.pages) != 1: failures.append("PAGE_COUNT")
    dimensions = [[float(p.mediabox.width), float(p.mediabox.height)] for p in reader.pages]
    if any(abs(w-612)>.1 or abs(h-792)>.1 for w,h in dimensions): failures.append("NOT_US_LETTER")
    if any(int(p.get("/Rotate", 0)) != 0 for p in reader.pages): failures.append("ROTATED_PAGE")
    combined = normalize("\n".join(p.extract_text() or "" for p in reader.pages))
    cursor = 0; missing = []
    for index, paragraph in enumerate(paragraphs):
        target = normalize(paragraph)
        found = combined.find(target, cursor)
        if found < 0: missing.append(index)
        else: cursor = found + len(target)
    if missing: failures.append("CONTENT_OR_ORDER_MISMATCH")
    without_bullets = normalize(combined.replace("•", "").replace("\uf0b7", ""))
    if without_bullets != normalize(" ".join(paragraphs)): failures.append("UNEXPECTED_OR_MISSING_TEXT")
    links = []
    for page in reader.pages:
        for reference in page.get("/Annots", []):
            annotation = reference.get_object()
            action = annotation.get("/A")
            if action:
                action = action.get_object()
                if action.get("/S") != "/URI": failures.append("UNEXPECTED_PDF_ACTION")
                else: links.append(str(action.get("/URI", "")))
    if any(link not in allowed_links for link in links): failures.append("UNEXPECTED_LINK")
    if set(allowed_links) - set(links): failures.append("MISSING_LINK")
    if reader.trailer["/Root"].get("/OpenAction") or reader.trailer["/Root"].get("/AA"):
        failures.append("ACTIVE_PDF")
    min_size = None; fill = []
    with pdfplumber.open(path) as pdf:
        alternate = normalize(" ".join((page.extract_text() or "").replace("•", "") for page in pdf.pages))
        if alternate != normalize(" ".join(paragraphs)):
            failures.append("SECOND_READER_TEXT_MISMATCH")
        fill = [page_fill(page) for page in pdf.pages]
        for item in fill: failures.extend(item["failures"])
        characters = [c for page in pdf.pages for c in page.chars if c["text"].strip() and c["text"] not in ("•",)]
        if not characters: failures.append("NO_SEARCHABLE_TEXT")
        else:
            min_size = min(c["size"] for c in characters)
            if min_size < 9.95: failures.append("BODY_FONT_BELOW_10")
        if any(c["x0"] < 0 or c["x1"] > page.width+.1 or c["top"] < 0 or c["bottom"] > page.height+.1
               for page in pdf.pages for c in page.chars): failures.append("GLYPH_OUTSIDE_PAGE")
    if file_digest(path) != before: failures.append("PDF_CHANGED_DURING_QA")
    return {"passed": not failures, "failures": sorted(set(failures)), "pdf_hash": before[0],
            "links": links, "title": reader.metadata.title, "pages": len(reader.pages), "dimensions": dimensions, "minimum_font_pt": min_size,
            "missing_paragraph_indices": missing, "text_characters": len(combined),
            "qa_version": QA_VERSION, "page_fill": fill,
            "visual_review": "Required", "factual_review": "Required", "release_authority": False}
