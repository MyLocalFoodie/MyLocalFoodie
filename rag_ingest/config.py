# rag_ingest/config.py
# -*- coding: utf-8 -*-

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv

load_dotenv()

# Project root = folder containing `app/` and this `rag_ingest/` directory.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Where raw PDFs live (you drop files here).
SOURCE_PDF_DIR = Path(os.getenv("RAG_SOURCE_PDF_DIR", PROJECT_ROOT / "rag_source_pdfs"))

# Where converted .md/.txt are written.
OUTPUT_TEXT_DIR = Path(os.getenv("RAG_OUTPUT_TEXT_DIR", PROJECT_ROOT / "rag_converted"))

# Where Maestro looks for references (existing tree).
MAESTRO_REFERENCES_DIR = Path(
    os.getenv(
        "MAESTRO_REFERENCES_DIR",
        PROJECT_ROOT / "app" / "api" / "v1" / "chatbot" / "references",
    )
)

# Subdirectory under MAESTRO_REFERENCES_DIR to which we copy converted files.
MAESTRO_TARGET_SUBDIR = os.getenv(
    "MAESTRO_TARGET_SUBDIR", "external_pdfs"
)

# Default export format for converted PDFs ("md" or "txt").
ExportFormat = Literal["md", "txt"]
DEFAULT_EXPORT_FORMAT: ExportFormat = os.getenv(
    "RAG_EXPORT_FORMAT", "md"
).lower()  # type: ignore[assignment]

# Optional explicit Poppler path (directory containing pdftoppm.exe)
_raw_poppler = os.getenv("POPPLER_PATH", "").strip()
POPPLER_PATH: Optional[Path] = Path(_raw_poppler).expanduser() if _raw_poppler else None


def ensure_directories() -> None:
    """
    Ensure core directories exist.
    """
    SOURCE_PDF_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_TEXT_DIR.mkdir(parents=True, exist_ok=True)
    # Do not force-create MAESTRO_REFERENCES_DIR; expect main app to manage it.
