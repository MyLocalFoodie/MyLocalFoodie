"""
Loads the documents in library/library.yaml so Maestro's agents can search them.

Each document is split at its own headings, and every passage keeps the headings
above it, so "clause 24.2" is never separated from the award it belongs to. Voyage
sees the passages of a document together, so each one is indexed with its context.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import click
import requests
import yaml
from flask.cli import AppGroup

from app.services.maestro.maestro_knowledge import (
    COLLECTION, DIMENSIONS, EMBED_MODEL, TEXT_INDEX, VECTOR_INDEX, search, voyage)
from app.utils.auth.auth_utils import _get_db

ROOT = Path(__file__).parents[3]
LIBRARY = Path(__file__).parent / "library"
FILES = ROOT / "library_files"  # documents saved by hand. Not kept in git
PASSAGE_CHARS = 2_800
BATCH_CHARS = 70_000  # Voyage reads at most 32,000 tokens together, and scans use more tokens than clean text
UPLOAD_ROWS = 50  # about 1 MB, so a slow connection doesn't reach the database's time limit
EMBED_PRICE = 0.12  # US dollars per million tokens

Section = Tuple[Tuple[str, ...], str]  # the headings above some text, and the text


class LibraryError(Exception):
    """A document can't be loaded; the message says what to do."""


def entries() -> List[Dict[str, Any]]:
    found = yaml.safe_load((LIBRARY / "library.yaml").read_text(encoding="utf-8"))
    return [e for e in found if e.get("enabled", True)]


# ----------------------------------------------------------------------------
# Reading documents
# ----------------------------------------------------------------------------
def _download(url: str) -> bytes:
    try:
        response = requests.get(url, timeout=60, headers={"User-Agent": "MyLocalFoodie-library/1.0"})
        response.raise_for_status()
    except requests.RequestException as exc:
        raise LibraryError(f"couldn't download {url}: {exc}") from exc
    return response.content


def _clean(text: str) -> str:
    return re.sub(r"[\s\u200b]+", " ", text).strip()


class _Outline:
    """Collects text under the headings it belongs to."""

    def __init__(self, *start: str):
        self.start, self.levels = start, {}
        self.sections: List[Tuple[Tuple[str, ...], List[str]]] = []

    def heading(self, level: int, text: str) -> None:
        self.levels = {k: v for k, v in self.levels.items() if k < level}
        self.levels[level] = text

    def text(self, text: str) -> None:
        path = (*self.start, *(self.levels[k] for k in sorted(self.levels)))
        if not self.sections or self.sections[-1][0] != path:
            self.sections.append((path, []))
        self.sections[-1][1].append(text)

    def result(self) -> List[Section]:
        return [(path, "\n".join(lines)) for path, lines in self.sections]


def read_html(content: bytes, *start: str) -> List[Section]:
    """Web pages, and Acts, whose headings are paragraphs with a class such as ActHead5."""
    from bs4 import BeautifulSoup

    page = BeautifulSoup(content, "html.parser")
    body = page.find("main") or page.body or page
    for junk in body.find_all(["script", "style", "nav", "header", "footer", "form", "button"]):
        junk.decompose()
    outline = _Outline(*start)
    for tag in body.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "tr"]):
        name = " ".join(tag.get("class") or [])
        if name.startswith(("TOC", "Header", "Footer")) or tag.find_parent("tr") or (
                tag.name != "tr" and tag.find_parent("li")):
            continue  # contents pages, and text that its row or list item already includes
        if tag.name == "tr":
            text = " | ".join(_clean(cell.get_text(" ")) for cell in tag.find_all(["td", "th"]))
        else:
            text = _clean(tag.get_text(" " if tag.name == "li" else ""))
        if not text.strip(" |"):
            continue
        head = re.match(r"h(\d)$", tag.name) or re.match(r"ActHead(\d)", name)
        if head:
            outline.heading(int(head[1]), text)
        else:
            outline.text(f"- {text}" if tag.name == "li" else text)
    return outline.result()


def read_pdf(path: Path) -> List[Section]:
    from pypdf import PdfReader

    pages = [[_clean(line) for line in (page.extract_text() or "").splitlines()] for page in PdfReader(path).pages]
    seen = Counter(line for page in pages for line in set(page))
    running = {line for line, count in seen.items() if count > max(5, len(pages) * 0.05)}  # page headers
    outline = _Outline()
    for page in pages:
        if sum(bool(re.search(r"\.{4,}\s*\d+$", line)) for line in page) > 5:
            continue  # contents page
        for line in page:
            if not line or line in running or line.isdigit():
                continue
            # "Part 4—Wages", "24. Overtime" or "24.2 Overtime rate"
            if re.match(r"(Part|Division|Schedule|Appendix|Chapter)\s+[\dA-Z]+\s*[—–:-]\s*\S.{0,90}$", line):
                outline.heading(1, line)
            elif re.match(r"\d+[A-Z]?\.\s+[A-Z][^.;:]{2,80}$", line):
                outline.heading(2, line)
            elif re.match(r"\d+[A-Z]?\.\d+\s+[A-Z][^.;:]{2,80}$", line):
                outline.heading(3, line)
            else:
                outline.text(line)
    return outline.result()


def read_text(text: str) -> List[Section]:
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)
    outline = _Outline()
    for line in text.splitlines():
        if line.count(".") > max(3, len(line) / 12) and "...." not in line:
            # A scan with dots where the spaces should be. Real full stops are doubled
            line = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", line.replace("..", "\0")).replace("\0", ". ")
            line = re.sub(r" +", " ", line)
        if line.startswith("```") or re.match(r"# .*\.pdf$", line):
            continue
        head = re.match(r"(#+)\s+(.+)", line)
        if head:
            outline.heading(len(head[1]), head[2].strip())
        elif len(re.findall(r"[A-Za-z0-9]", line)) > len(line.strip()) / 2:  # leaves out specks in scans
            outline.text(line.strip())
    return outline.result()


def read_json(text: str) -> List[Section]:
    """A list of records, each named by its first field."""
    return [((str(next(iter(record.values()))),), yaml.safe_dump(record, sort_keys=False, allow_unicode=True))
            for record in json.loads(text)]


def _read_file(path: Path) -> List[Section]:
    if path.suffix == ".pdf":
        return read_pdf(path)
    if path.suffix == ".html":
        return read_html(path.read_bytes())
    text = path.read_text(encoding="utf-8")
    return read_json(text) if path.suffix == ".json" else read_text(text)


def read(entry: Dict[str, Any]) -> Tuple[List[Tuple[Optional[str], List[Section]]], str]:
    """The sections at each of a document's web addresses, and which version it is."""
    today = datetime.now().strftime("%d %B %Y")
    if "path" in entry:
        return [(None, _read_file(ROOT / entry["path"]))], ""
    if "manual" in entry:
        for path in FILES.glob(f"{entry['id']}.*"):
            saved = datetime.fromtimestamp(path.stat().st_mtime).strftime("%d %B %Y")
            return [(entry["manual"], _read_file(path))], f"saved {saved}"
        raise LibraryError(f"save {entry['manual']} as library_files/{entry['id']}.pdf")

    urls = entry["url"] if isinstance(entry["url"], list) else [entry["url"]]
    if "legislation.gov.au" in urls[0]:
        # The page lists the files that hold the text, with the version's date in their addresses
        listing = _download(urls[0]).decode("utf-8")
        files = sorted(set(re.findall(r'https://www\.legislation\.gov\.au/[^"#]*/document_\d+\.html', listing)))
        if not files:
            raise LibraryError(f"no text found at {urls[0]}")
        date = datetime.strptime(re.search(r"/(\d{4}-\d\d-\d\d)/", files[0])[1], "%Y-%m-%d")
        return [(urls[0], [s for f in files for s in read_html(_download(f))])], f"in force from {date:%d %B %Y}"
    if urls[0].endswith(".pdf"):
        FILES.mkdir(exist_ok=True)
        path = FILES / f".{entry['id']}.pdf"
        path.write_bytes(_download(urls[0]))
        return [(urls[0], read_pdf(path))], f"downloaded {today}"
    return [(u, read_html(_download(u))) for u in urls], f"downloaded {today}"


# ----------------------------------------------------------------------------
# Splitting and storing
# ----------------------------------------------------------------------------
def _pieces(text: str) -> Iterator[str]:
    """Split long text between lines, or between words if a line is too long."""
    piece = ""
    for line in text.splitlines():
        while len(line) > PASSAGE_CHARS:
            cut = line.rfind(" ", 0, PASSAGE_CHARS)
            cut = cut if cut > 0 else PASSAGE_CHARS
            if piece:
                yield piece
                piece = ""
            yield line[:cut]
            line = line[cut:].strip()
        if piece and len(piece) + len(line) > PASSAGE_CHARS:
            yield piece
            piece = ""
        piece = f"{piece}\n{line}" if piece else line
    if piece:
        yield piece


def split(sections: List[Section]) -> List[Dict[str, str]]:
    """Passages of a useful size. Short neighbours under the same parent heading are joined."""
    passages: List[Dict[str, Any]] = []
    for path, text in sections:
        parent, own = path[:-1], path[-1] if path else ""
        for piece in _pieces(text):
            body = f"{own}\n{piece}" if own else piece
            last = passages[-1] if passages else None
            if last and last["parent"] == parent and len(last["text"]) + len(body) < PASSAGE_CHARS / 2:
                last["text"] += f"\n{body}"
                last["own"].append(own)
            else:
                passages.append({"parent": parent, "own": [own], "text": body})
    return [{"heading": " > ".join(filter(None, [*p["parent"], "; ".join(filter(None, p["own"]))[:300]])),
             "text": p["text"]} for p in passages]


def _embed_batch(batch: List[str]) -> List[List[float]]:
    for wait in (5, 20, 60, None):
        try:
            reply = voyage("contextualizedembeddings", timeout=120, inputs=[batch], input_type="document",
                           model=EMBED_MODEL, output_dimension=DIMENSIONS)
            return [item["embedding"] for item in sorted(reply["data"][0]["data"], key=lambda i: i["index"])]
        except requests.HTTPError as exc:
            if exc.response.status_code == 400 and "too many tokens" in exc.response.text and len(batch) > 1:
                half = len(batch) // 2
                return _embed_batch(batch[:half]) + _embed_batch(batch[half:])
            if exc.response.status_code != 429 or wait is None:
                raise
            time.sleep(wait)  # too many requests at once
    raise AssertionError("unreachable")


def _embed(passages: List[Dict[str, str]]) -> List[List[float]]:
    batches, size = [[]], 0
    for passage in passages:
        text = f"{passage['heading']}\n{passage['text']}"
        if size + len(text) > BATCH_CHARS:
            batches.append([])
            size = 0
        batches[-1].append(text)
        size += len(text)
    return [vector for batch in batches for vector in _embed_batch(batch)]


def store(entry: Dict[str, Any], passages: List[Dict[str, Any]], version: str) -> bool:
    """Replace a document's passages. Returns False if they haven't changed."""
    collection = _get_db()[COLLECTION]
    details = {"title": entry["title"], "agents": ["general", *entry["agents"]], "version": version}
    digest = hashlib.sha256(json.dumps([EMBED_MODEL, DIMENSIONS, passages]).encode()).hexdigest()
    changed = collection.count_documents({"document": entry["id"], "digest": digest}) != len(passages)
    if changed:
        rows = [{**passage, **details, "document": entry["id"], "position": i, "digest": digest, "embedding": vector}
                for i, (passage, vector) in enumerate(zip(passages, _embed(passages), strict=True))]
        collection.delete_many({"document": entry["id"], "digest": digest})  # left by a load that was stopped
        for start in range(0, len(rows), UPLOAD_ROWS):
            collection.insert_many(rows[start:start + UPLOAD_ROWS])
    # Remove the old passages last, so searches never find the document missing. Do it even when nothing changed,
    # in case an earlier load was stopped just before this
    collection.delete_many({"document": entry["id"], "digest": {"$ne": digest}})
    if not changed:
        collection.update_many({"document": entry["id"]}, {"$set": details})
    return changed


def make_indexes() -> None:
    db = _get_db()
    if COLLECTION not in db.list_collection_names():
        db.create_collection(COLLECTION)
    db[COLLECTION].create_index([("agents", 1), ("position", 1)])
    db[COLLECTION].create_index([("document", 1), ("digest", 1)])
    existing = {index["name"] for index in db[COLLECTION].aggregate([{"$listSearchIndexes": {}}])}
    text = {"type": "string", "analyzer": "lucene.english"}
    wanted = [
        {"name": VECTOR_INDEX, "type": "vectorSearch", "definition": {"fields": [
            {"type": "vector", "path": "embedding", "numDimensions": DIMENSIONS, "similarity": "cosine"},
            {"type": "filter", "path": "agents"}]}},
        {"name": TEXT_INDEX, "type": "search", "definition": {"mappings": {"dynamic": False, "fields": {
            "title": text, "heading": text, "text": text, "agents": {"type": "token"}}}}},
    ]
    missing = [index for index in wanted if index["name"] not in existing]
    if missing:
        db.command({"createSearchIndexes": COLLECTION, "indexes": missing})


# ----------------------------------------------------------------------------
# Commands
# ----------------------------------------------------------------------------
library_cli = AppGroup("maestro-library", help="Load the documents that Maestro's agents can search.")


def _prepare(only: Tuple[str, ...]) -> Iterator[Tuple[Dict[str, Any], List[Dict[str, Any]], str]]:
    for entry in entries():
        if only and entry["id"] not in only:
            continue
        try:
            pages, version = read(entry)
            passages = [{**passage, "url": url} for url, sections in pages for passage in split(sections)]
            if not passages:
                raise LibraryError("no text found")
        except LibraryError as exc:
            click.secho(f"SKIPPED  {entry['id']}: {exc}", fg="yellow")
            continue
        yield entry, passages, version


@library_cli.command("plan")
@click.argument("only", nargs=-1)
def plan(only):
    """Show what would be loaded and the most it could cost. Changes nothing."""
    total = 0
    for entry, passages, version in _prepare(only):
        size = sum(len(p["text"]) + len(p["heading"]) for p in passages)
        total += size
        click.echo(f"{len(passages):6,} passages  {entry['id']}  {version}")
    click.echo(f"About {total // 4:,} tokens: US${total / 4 * EMBED_PRICE / 1_000_000:.2f} at the full price")


@library_cli.command("load")
@click.argument("only", nargs=-1)
def load(only):
    """Load new and changed documents, and remove any that left library.yaml."""
    make_indexes()
    for entry, passages, version in _prepare(only):
        changed = store(entry, passages, version)
        click.echo(f"{'loaded   ' if changed else 'unchanged'}  {entry['id']}  {len(passages):,} passages")
    if not only:
        gone = _get_db()[COLLECTION].delete_many({"document": {"$nin": [e["id"] for e in entries()]}})
        click.echo(f"removed {gone.deleted_count:,} old passages")


@library_cli.command("check")
def check():
    """Test whether searches find the right documents. Wait a few minutes after loading."""
    loaded = set(_get_db()[COLLECTION].distinct("document"))
    passed = tested = 0
    for item in yaml.safe_load((LIBRARY / "checks.yaml").read_text(encoding="utf-8")):
        if not loaded & set(item["expect"]):
            click.secho(f"NOT LOADED  {item['question']}", fg="yellow")
            continue
        tested += 1
        found = [p["document"] for p in search(item["agent"], item["question"])[0]]
        ok = bool(set(found[:3]) & set(item["expect"]))
        passed += ok
        click.secho(f"{'found ' if ok else 'MISSED'}  {item['question']}  {found}", fg=None if ok else "red")
    click.echo(f"{passed} of {tested} had the right document in the top three")
    raise SystemExit(passed != tested)
