"""Reading daily takings from a CSV or Excel (.xlsx) file."""
from __future__ import annotations

import csv
import io
import re
import zipfile
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

MAX_BYTES, MAX_UNPACKED, MAX_ROWS, MAX_COLUMNS, MAX_SKIPPED = 2 * 1024 * 1024, 50 * 1024 * 1024, 5000, 60, 20
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y", "%d-%m-%Y", "%d-%m-%y", "%d.%m.%Y", "%d.%m.%y",
                "%d %b %Y", "%d %B %Y", "%d-%b-%Y", "%d-%b-%y", "%d %b %y")
WEEKDAY = re.compile(r"^(mon|tue|wed|thu|fri|sat|sun)[a-z]*[\s,]+", re.I)
# Best first
AMOUNT_NAMES = ("total takings", "takings", "total sales", "net takings", "gross sales", "sales", "revenue", "total", "amount")


def _blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def read_date(value: Any) -> Optional[date]:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    text = WEEKDAY.sub("", value.strip())
    text = re.sub(r"[ T]0?0:00(:00)?$", "", text)
    for pattern in DATE_FORMATS:
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            continue
    return None


def _month_first(value: Any) -> bool:
    try:
        return isinstance(value, str) and bool(datetime.strptime(value.strip()[:10], "%m/%d/%Y"))
    except ValueError:
        return False


def read_cents(value: Any) -> int:
    """A spreadsheet's amount in cents. Sums in spreadsheets can have stray decimals, so these are rounded."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError("isn't an amount")
    try:
        cents = Decimal(re.sub(r"[$\s,]", "", str(value))) * 100
        if not cents.is_finite() or abs(cents) >= 10 ** 10:
            raise ValueError("isn't an amount")
        cents = int(cents.quantize(Decimal(1), ROUND_HALF_UP))
    except InvalidOperation:
        raise ValueError("isn't an amount") from None
    if cents < 0:
        raise ValueError("is below zero")
    return cents


def _is_amount(value: Any) -> bool:
    try:
        return not _blank(value) and read_cents(value) >= 0
    except ValueError:
        return False


def _rows(name: str, data: bytes) -> List[List[Any]]:
    if not data:
        raise ValueError("This file is empty")
    if len(data) > MAX_BYTES:
        raise ValueError("This file is too big. Files can be up to 2 MB.")
    if data.startswith(b"PK"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as packed:
                if sum(item.file_size for item in packed.infolist()) > MAX_UNPACKED:
                    raise ValueError("This file is too big. Save only the takings sheet, then try again.")
            book = load_workbook(io.BytesIO(data), read_only=True, data_only=True, keep_links=False)
            try:
                sheet = book.active
                # An unusual sheet can claim to be enormous, so never read past these
                rows = [list(row) for row in sheet.iter_rows(max_row=MAX_ROWS + 1, max_col=MAX_COLUMNS, values_only=True)]
            finally:
                book.close()
        except ValueError:
            raise
        except Exception as e:  # damaged files fail in many different ways
            raise ValueError("We couldn't open this Excel file. Save it as a CSV file, then try again.") from e
    elif name.lower().endswith((".xls", ".ods", ".numbers")) or b"\0" in data:
        raise ValueError("We can't read this kind of file. Save it as an Excel (.xlsx) or CSV file, then try again.")
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252", "replace")
        first = next((line for line in text.splitlines() if line.strip()), "")
        between = max(",;\t", key=first.count)
        try:
            rows = [row[:MAX_COLUMNS] for row in csv.reader(io.StringIO(text, newline=""), delimiter=between)]
        except csv.Error as e:
            raise ValueError("We couldn't read this CSV file") from e
    if len(rows) > MAX_ROWS:
        raise ValueError(f"This file has more than {MAX_ROWS:,} rows. Split it into smaller files.")
    width = max(map(len, rows), default=0)
    return [row + [None] * (width - len(row)) for row in rows]


def read_takings(name: str, data: bytes, date_column: Optional[int], amount_column: Optional[int]) -> Dict[str, Any]:
    """Cents for each date, adding up lines with the same date. amount_column is None if it has to be chosen."""
    rows = _rows(name, data)
    width = len(rows[0]) if rows else 0
    for column in (date_column, amount_column):
        if column is not None and not 0 <= column < width:
            raise ValueError("Choose one of the columns in this file")
    if date_column is None:
        found = [sum(1 for row in rows if read_date(row[c])) for c in range(width)]
        if not any(found):
            raise ValueError("We couldn't find a column of dates, such as 31/12/2026")
        date_column = found.index(max(found))
    if any(_month_first(row[date_column]) and not read_date(row[date_column]) for row in rows):
        raise ValueError("These dates look like they have the month first. Change them to day first, such as 31/12/2026.")

    dated = [i for i, row in enumerate(rows) if read_date(row[date_column])]
    if not dated:
        raise ValueError("There are no dates in that column")
    header = next((rows[i] for i in range(dated[0] - 1, -1, -1) if not all(map(_blank, rows[i]))), [None] * width)
    columns = [f"Column {get_column_letter(c + 1)}" if _blank(header[c]) else str(header[c]).strip()[:60] for c in range(width)]
    if amount_column is None:
        choices = [c for c in range(width) if c != date_column and any(_is_amount(rows[i][c]) for i in dated)]
        named = [c for wanted in AMOUNT_NAMES for c in choices if columns[c].lower() == wanted]
        amount_column = named[0] if named else choices[0] if len(choices) == 1 else None

    days: Dict[date, Dict[str, int]] = {}
    skipped = []
    if amount_column is not None:
        for i, row in enumerate(rows[dated[0]:], dated[0] + 1):
            if all(map(_blank, row)):
                continue
            day, amount = read_date(row[date_column]), row[amount_column]
            try:
                if not day:
                    raise ValueError("No date")
                if _blank(amount):
                    raise ValueError("No amount")
                try:
                    cents = read_cents(amount)
                except ValueError as e:
                    raise ValueError(f"“{str(amount)[:30]}” {e}") from None
            except ValueError as e:
                skipped.append({"row": i, "why": str(e)})
                continue
            entry = days.setdefault(day, {"cents": 0, "lines": 0})
            entry["cents"] += cents
            entry["lines"] += 1
    return {"columns": columns, "date_column": date_column, "amount_column": amount_column, "days": days,
            "skipped": skipped[:MAX_SKIPPED], "skipped_count": len(skipped)}
