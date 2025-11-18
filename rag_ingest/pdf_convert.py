# rag_ingest/pdf_convert.py
# -*- coding: utf-8 -*-

from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable, List, Optional

from pypdf import PdfReader

from .config import (
    SOURCE_PDF_DIR,
    OUTPUT_TEXT_DIR,
    DEFAULT_EXPORT_FORMAT,
    ExportFormat,
    POPPLER_PATH,
    ensure_directories,
)

log = logging.getLogger(__name__)

# ---------------- OCR stack (optional but recommended) ---------------- #

try:
    import pytesseract  # type: ignore
    from pdf2image import convert_from_path  # type: ignore
    from PIL import Image  # type: ignore

    # If you want to be explicit (recommended on Windows if Tesseract
    # is not 100% reliably on PATH), uncomment and adjust:
    #
    # pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

    _OCR_AVAILABLE = True
    log.debug("rag_ingest: OCR stack available (pytesseract/pdf2image/Pillow).")
except Exception as exc:  # pragma: no cover
    _OCR_AVAILABLE = False
    log.warning(
        "rag_ingest: OCR stack NOT available (pytesseract/pdf2image/Pillow import failed): %s",
        exc,
    )


def find_pdfs(source_dir: Optional[Path] = None) -> List[Path]:
    """
    Return a list of all .pdf files in the given source directory (non-recursive).
    """
    src = source_dir or SOURCE_PDF_DIR
    if not src.exists():
        return []
    return sorted(
        p for p in src.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"
    )


# ---------------- Low-level extractors ---------------- #

def _extract_text_with_pypdf(pdf_path: Path) -> str:
    """
    Primary text extraction using PyPDF.
    """
    reader = PdfReader(str(pdf_path))
    parts: List[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        parts.append(text)
    return "\n\n".join(parts).strip()


def _extract_text_with_ocr(pdf_path: Path, dpi: int = 300) -> str:
    """
    OCR-based extraction for image-only PDFs.

    REQUIREMENTS:
    - System Tesseract installed and on PATH (or pytesseract.tesseract_cmd set).
    - Poppler installed; either in PATH or POPPLER_PATH set in .env.
    """
    if not _OCR_AVAILABLE:
        log.warning(
            "rag_ingest: OCR requested but OCR stack not available. "
            "Install pytesseract, pdf2image, Pillow and system Tesseract/Poppler."
        )
        return ""

    try:
        if POPPLER_PATH is not None:
            images = convert_from_path(
                str(pdf_path),
                dpi=dpi,
                poppler_path=str(POPPLER_PATH),
            )
            log.debug(
                "rag_ingest: Using explicit Poppler path for OCR: %s",
                POPPLER_PATH,
            )
        else:
            images = convert_from_path(str(pdf_path), dpi=dpi)
            log.debug(
                "rag_ingest: Using Poppler from PATH for OCR for %s",
                pdf_path,
            )
    except Exception as exc:
        log.warning(
            "rag_ingest: Failed to render PDF pages for OCR (%s): %s",
            pdf_path,
            exc,
        )
        return ""

    text_parts: List[str] = []
    for idx, img in enumerate(images):
        try:
            if not isinstance(img, Image.Image):
                img = img.convert("RGB")  # type: ignore[attr-defined]
            page_text = pytesseract.image_to_string(img) or ""
            if page_text.strip():
                text_parts.append(page_text)
        except Exception as exc:
            log.warning(
                "rag_ingest: OCR failed for page %d of %s: %s",
                idx + 1,
                pdf_path,
                exc,
            )

    return "\n\n".join(text_parts).strip()


def extract_text_from_pdf(
    pdf_path: Path,
    use_ocr_fallback: bool = True,
) -> str:
    """
    Hybrid PDF text extraction:

    1. Try PyPDF text extraction first.
    2. If that yields no text and use_ocr_fallback is True, try OCR.

    Logs clearly which path was taken.
    """
    # Step 1: PyPDF
    try:
        base_text = _extract_text_with_pypdf(pdf_path)
        if base_text.strip():
            log.info(
                "rag_ingest: Extracted text via PyPDF: %s", pdf_path.name
            )
            return base_text
        else:
            log.warning(
                "rag_ingest: No text extracted from PDF via PyPDF: %s",
                pdf_path,
            )
    except Exception as exc:
        log.warning(
            "rag_ingest: PyPDF extraction failed for %s: %s",
            pdf_path,
            exc,
        )
        base_text = ""

    # Step 2: OCR fallback
    if use_ocr_fallback:
        ocr_text = _extract_text_with_ocr(pdf_path)
        if ocr_text.strip():
            log.info(
                "rag_ingest: Extracted text from PDF via OCR fallback: %s",
                pdf_path.name,
            )
            return ocr_text
        else:
            log.warning(
                "rag_ingest: OCR fallback also produced no text for PDF: %s",
                pdf_path,
            )
            return ""

    # No OCR requested or OCR failed
    return ""


# ---------------- Conversion orchestrators ---------------- #

def target_name_for(pdf_path: Path, export_format: ExportFormat) -> Path:
    """
    Build output path for a given PDF.
    """
    stem = pdf_path.stem
    if export_format == "md":
        return OUTPUT_TEXT_DIR / f"{stem}.md"
    return OUTPUT_TEXT_DIR / f"{stem}.txt"


def convert_pdf(
    pdf_path: Path,
    export_format: ExportFormat = DEFAULT_EXPORT_FORMAT,
    overwrite: bool = False,
    use_ocr_fallback: bool = True,
) -> Optional[Path]:
    """
    Convert a single PDF to markdown/text.

    Returns:
        Path to output file, or None if conversion was skipped/failed.
    """
    ensure_directories()

    out_path = target_name_for(pdf_path, export_format)
    if out_path.exists() and not overwrite:
        log.info("Skipping existing conversion: %s", out_path)
        return out_path

    text = extract_text_from_pdf(
        pdf_path,
        use_ocr_fallback=use_ocr_fallback,
    )
    if not text:
        log.warning("No text extracted from PDF (PyPDF + OCR): %s", pdf_path)
        return None

    header = f"# {pdf_path.name}\n\n" if export_format == "md" else ""
    try:
        out_path.write_text(header + text, encoding="utf-8")
        log.info("Converted PDF → %s", out_path)
        return out_path
    except Exception as exc:
        log.exception("Failed to write converted file %s: %s", out_path, exc)
        return None


def bulk_convert_pdfs(
    pdf_paths: Optional[Iterable[Path]] = None,
    export_format: ExportFormat = DEFAULT_EXPORT_FORMAT,
    overwrite: bool = False,
    use_ocr_fallback: bool = True,
) -> List[Path]:
    """
    Convert all given PDFs (or all from SOURCE_PDF_DIR if not provided).
    Returns list of successfully converted output files.
    """
    ensure_directories()
    pdfs = list(pdf_paths) if pdf_paths is not None else find_pdfs()
    outputs: List[Path] = []

    for pdf in pdfs:
        out = convert_pdf(
            pdf,
            export_format=export_format,
            overwrite=overwrite,
            use_ocr_fallback=use_ocr_fallback,
        )
        if out is not None:
            outputs.append(out)

    return outputs
