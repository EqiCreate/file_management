from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

from .config import (
    DOCX_EXTENSIONS,
    IMAGE_EXTENSIONS,
    PDF_EXTENSIONS,
    PPTX_EXTENSIONS,
    TEXT_EXTENSIONS,
    XLSX_EXTENSIONS,
)


def read_text_with_fallback(path: Path, max_chars: int) -> str:
    """Read text files with encoding fallback. This is important for Chinese files."""
    encodings = ["utf-8-sig", "utf-8", "gb18030", "latin-1"]
    for encoding in encodings:
        try:
            return path.read_text(encoding=encoding, errors="strict")[:max_chars]
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="ignore")[:max_chars]


def extract_text(path: Path, max_chars: int = 8000) -> str:
    ext = path.suffix.lower()

    try:
        if ext in TEXT_EXTENSIONS:
            return extract_plain_text(path, max_chars)
        if ext in DOCX_EXTENSIONS:
            return extract_docx_text(path, max_chars)
        if ext in PDF_EXTENSIONS:
            return extract_pdf_text(path, max_chars)
        if ext in XLSX_EXTENSIONS:
            return extract_xlsx_text(path, max_chars)
        if ext in PPTX_EXTENSIONS:
            return extract_pptx_text(path, max_chars)
        if ext in IMAGE_EXTENSIONS:
            return ""
    except Exception as exc:
        return f"[TEXT_EXTRACTION_ERROR] {type(exc).__name__}: {exc}"

    return ""


def extract_plain_text(path: Path, max_chars: int) -> str:
    ext = path.suffix.lower()

    if ext == ".csv":
        rows: List[str] = []
        with path.open("r", encoding="utf-8-sig", errors="ignore", newline="") as file:
            reader = csv.reader(file)
            for index, row in enumerate(reader):
                if index >= 30:
                    break
                rows.append(" | ".join(row[:20]))
        return "\n".join(rows)[:max_chars]

    if ext == ".json":
        raw = read_text_with_fallback(path, max_chars)
        try:
            obj = json.loads(raw)
            return json.dumps(obj, ensure_ascii=False, indent=2)[:max_chars]
        except Exception:
            return raw[:max_chars]

    return read_text_with_fallback(path, max_chars)


def extract_docx_text(path: Path, max_chars: int) -> str:
    try:
        from docx import Document
    except ImportError:
        return "[MISSING_DEPENDENCY] python-docx is not installed"

    document = Document(str(path))
    chunks: List[str] = []

    for paragraph in document.paragraphs[:120]:
        text = paragraph.text.strip()
        if text:
            chunks.append(text)

    for table in document.tables[:5]:
        for row in table.rows[:10]:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells[:8]]
            if any(cells):
                chunks.append(" | ".join(cells))

    return "\n".join(chunks)[:max_chars]


def extract_pdf_text(path: Path, max_chars: int) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:
        return "[MISSING_DEPENDENCY] pypdf is not installed"

    reader = PdfReader(str(path))
    chunks: List[str] = []

    for page in reader.pages[:8]:
        text = page.extract_text() or ""
        if text.strip():
            chunks.append(text.strip())
        if sum(len(item) for item in chunks) >= max_chars:
            break

    return "\n".join(chunks)[:max_chars]


def extract_xlsx_text(path: Path, max_chars: int) -> str:
    try:
        from openpyxl import load_workbook
    except ImportError:
        return "[MISSING_DEPENDENCY] openpyxl is not installed"

    workbook = load_workbook(str(path), read_only=True, data_only=True)
    chunks: List[str] = []

    try:
        for worksheet in workbook.worksheets[:8]:
            chunks.append(f"[Sheet] {worksheet.title}")
            for row_index, row in enumerate(
                worksheet.iter_rows(min_row=1, max_row=20, values_only=True)
            ):
                values = [str(value) for value in row[:12] if value is not None]
                if values:
                    chunks.append(" | ".join(values))
                if len("\n".join(chunks)) >= max_chars:
                    break
            if len("\n".join(chunks)) >= max_chars:
                break
    finally:
        workbook.close()

    return "\n".join(chunks)[:max_chars]


def extract_pptx_text(path: Path, max_chars: int) -> str:
    try:
        from pptx import Presentation
    except ImportError:
        return "[MISSING_DEPENDENCY] python-pptx is not installed"

    presentation = Presentation(str(path))
    chunks: List[str] = []

    for slide_index, slide in enumerate(presentation.slides[:20], start=1):
        chunks.append(f"[Slide {slide_index}]")
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text = shape.text.strip()
                if text:
                    chunks.append(text)
        if len("\n".join(chunks)) >= max_chars:
            break

    return "\n".join(chunks)[:max_chars]
