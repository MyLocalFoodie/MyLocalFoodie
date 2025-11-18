# rag_ingest/cli.py
# -*- coding: utf-8 -*-

from __future__ import annotations

import argparse
import logging
import shutil
from pathlib import Path
from typing import List

from .config import (
    SOURCE_PDF_DIR,
    OUTPUT_TEXT_DIR,
    MAESTRO_REFERENCES_DIR,
    MAESTRO_TARGET_SUBDIR,
    DEFAULT_EXPORT_FORMAT,
    ExportFormat,
    ensure_directories,
)
from .pdf_convert import bulk_convert_pdfs, find_pdfs

log = logging.getLogger(__name__)


def copy_converted_to_maestro() -> List[Path]:
    """
    Copy all files from OUTPUT_TEXT_DIR into
    MAESTRO_REFERENCES_DIR / MAESTRO_TARGET_SUBDIR.

    Returns list of target paths.
    """
    ensure_directories()

    target_root = MAESTRO_REFERENCES_DIR / MAESTRO_TARGET_SUBDIR
    target_root.mkdir(parents=True, exist_ok=True)

    outputs: List[Path] = []
    for src in sorted(OUTPUT_TEXT_DIR.iterdir()):
        if not src.is_file():
            continue
        if src.suffix.lower() not in {".md", ".txt"}:
            continue
        dest = target_root / src.name
        shutil.copy2(src, dest)
        outputs.append(dest)
        log.info("Copied %s → %s", src, dest)

    return outputs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert PDFs for Maestro agentic RAG and optionally copy to references."
    )
    parser.add_argument(
        "--source",
        type=str,
        default=str(SOURCE_PDF_DIR),
        help=f"Directory containing PDFs (default: {SOURCE_PDF_DIR})",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=str(OUTPUT_TEXT_DIR),
        help=f"Directory for converted files (default: {OUTPUT_TEXT_DIR})",
    )
    parser.add_argument(
        "--format",
        type=str,
        choices=["md", "txt"],
        default=DEFAULT_EXPORT_FORMAT,
        help=f"Output format (default: {DEFAULT_EXPORT_FORMAT})",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing converted files.",
    )
    parser.add_argument(
        "--copy-to-maestro",
        action="store_true",
        help="After conversion, copy outputs into Maestro references tree.",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=log_level, format="%(levelname)s: %(message)s")

    source_dir = Path(args.source)
    output_dir = Path(args.output)

    # Update config paths at runtime if user overrides directories.
    global SOURCE_PDF_DIR, OUTPUT_TEXT_DIR
    SOURCE_PDF_DIR = source_dir
    OUTPUT_TEXT_DIR = output_dir

    ensure_directories()

    pdfs = find_pdfs(source_dir)
    if not pdfs:
        log.warning("No PDFs found in %s.", source_dir)
    else:
        log.info("Found %d PDF(s) in %s.", len(pdfs), source_dir)

    export_format: ExportFormat = args.format  # type: ignore[assignment]

    converted = bulk_convert_pdfs(
        pdf_paths=pdfs,
        export_format=export_format,
        overwrite=args.overwrite,
    )
    log.info("Converted %d file(s).", len(converted))

    if args.copy_to_maestro:
        copied = copy_converted_to_maestro()
        log.info(
            "Copied %d file(s) into Maestro references (%s).",
            len(copied),
            MAESTRO_REFERENCES_DIR / MAESTRO_TARGET_SUBDIR,
        )


if __name__ == "__main__":
    main()
