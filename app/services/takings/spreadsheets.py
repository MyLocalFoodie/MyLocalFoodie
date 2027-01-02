"""Reading takings and costs from a CSV or Excel (.xlsx) file."""
from __future__ import annotations

import csv
import io
import re
import zipfile
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

MAX_BYTES, MAX_UNPACKED, MAX_ROWS, MAX_COLUMNS, MAX_SKIPPED = 2 * 1024 * 1024, 50 * 1024 * 1024, 5000, 60, 20
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y", "%d-%m-%Y", "%d-%m-%y", "%d.%m.%Y", "%d.%m.%y",
                "%d %b %Y", "%d %B %Y", "%d-%b-%Y", "%d-%b-%y", "%d %b %y")
WEEKDAY = re.compile(r"^(mon|tue|wed|thu|fri|sat|sun)[a-z]*[\s,]+", re.I)
# Best first
AMOUNT_NAMES = ("total takings", "takings", "total sales", "net takings", "gross sales", "sales", "revenue", "total", "amount")
# Costs are entered without tax, so columns without tax come first
COST_NAMES = ("net", "net amount", "subtotal", "sub total", "total ex gst", "amount ex gst", "total excl gst", "amount excl gst",
              "ex gst", "cost", "total cost", "amount", "total")
TYPE_NAMES = ("type", "category", "account", "cost type")
NOTE_NAMES = ("supplier", "vendor", "contact", "payee", "name", "description", "details", "note", "notes", "reference")
COST_WORDS = {
    "food": {"food", "foods", "produce", "meat", "seafood", "fish", "dairy", "bakery", "groceries", "grocery"},
    "drinks": {"drink", "drinks", "beverage", "beverages", "liquor", "alcohol", "wine", "wines", "beer", "beers", "spirits", "coffee"},
    "wages": {"wage", "wages", "labour", "labor", "payroll", "salary", "salaries", "superannuation"},
    "other": {"other", "sundry", "overheads", "rent", "cleaning", "packaging", "utilities", "electricity", "gas", "repairs", "insurance"},
}
AREA_NAMES = ("work area", "area", "department", "section", "team")
AREA_WORDS = {
    "BOH": {"kitchen", "boh", "back", "chef", "chefs"},
    "FOH": {"foh", "front", "bar", "dining", "floor", "restaurant", "cafe"},
    "GSH": {"gsh", "guest", "housekeeping", "laundry", "maintenance"},
    "ADM": {"adm", "admin", "administration", "office", "management", "finance"},
}
MAX_NOTE = 100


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


def read_cents(value: Any, allow_credit: bool = False) -> int:
    """A spreadsheet's amount in cents. Sums in spreadsheets can have stray decimals, so these are rounded."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError("isn't an amount")
    try:
        text = re.sub(r"[$\s,]", "", str(value))
        cents = Decimal(re.sub(r"^\((.+)\)$", r"-\1", text)) * 100  # accountants write -5 as (5)
        if not cents.is_finite() or abs(cents) >= 10 ** 10:
            raise ValueError("isn't an amount")
        cents = int(cents.quantize(Decimal(1), ROUND_HALF_UP))
    except InvalidOperation:
        raise ValueError("isn't an amount") from None
    if cents < 0 and not allow_credit:
        raise ValueError("is below zero")
    return cents


def _is_amount(value: Any, allow_credit: bool = False) -> bool:
    try:
        return not _blank(value) and read_cents(value, allow_credit) is not None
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
                    raise ValueError("This file is too big. Save only the sheet you need, then try again.")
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


class _Table:
    """A file's rows, its column of dates, and the names of its columns."""

    def __init__(self, name: str, data: bytes, date_column: Optional[int], *others: Optional[int]):
        rows = self.rows = _rows(name, data)
        width = self.width = len(rows[0]) if rows else 0
        for column in (date_column, *others):
            if column is not None and not 0 <= column < width:
                raise ValueError("Choose one of the columns in this file")
        if date_column is None:
            found = [sum(1 for row in rows if read_date(row[c])) for c in range(width)]
            if not any(found):
                raise ValueError("We couldn't find a column of dates, such as 31/12/2026")
            date_column = found.index(max(found))
        if any(_month_first(row[date_column]) and not read_date(row[date_column]) for row in rows):
            raise ValueError("These dates look like they have the month first. Change them to day first, such as 31/12/2026.")
        self.date_column = date_column
        self.dated = [i for i, row in enumerate(rows) if read_date(row[date_column])]
        if not self.dated:
            raise ValueError("There are no dates in that column")
        header = next((rows[i] for i in range(self.dated[0] - 1, -1, -1) if not all(map(_blank, rows[i]))), [None] * width)
        self.columns = [f"Column {get_column_letter(c + 1)}" if _blank(header[c]) else str(header[c]).strip()[:60]
                        for c in range(width)]

    def cells(self, column: int) -> List[Any]:
        return [self.rows[i][column] for i in self.dated]

    def amount_columns(self, allow_credit: bool = False) -> List[int]:
        return [c for c in range(self.width) if c != self.date_column
                and any(_is_amount(value, allow_credit) for value in self.cells(c))]

    def named(self, names: Sequence[str], among: Iterable[int]) -> Optional[int]:
        """The column with the best of these names."""
        among = list(among)
        return next((c for name in names for c in among if self.columns[c].lower() == name), None)

    def lines(self) -> Iterator[Tuple[int, List[Any]]]:
        """Every row from the first date down, with its number in the file."""
        for i, row in enumerate(self.rows[self.dated[0]:], self.dated[0] + 1):
            if not all(map(_blank, row)):
                yield i, row


def _read_amount(amount: Any, allow_credit: bool = False) -> int:
    if _blank(amount):
        raise ValueError("No amount")
    try:
        return read_cents(amount, allow_credit)
    except ValueError as e:
        raise ValueError(f"“{str(amount)[:30]}” {e}") from None


def _sales_columns(table: _Table, kind: str) -> List[int]:
    """The columns named as food or drink sales. A till can list beer, wine and coffee separately."""
    return [c for c in table.amount_columns() if cost_type(table.columns[c]) == kind
            and not re.search(r"%|\b(costs?|gp|margin|profit|tax|gst|qty|quantity|covers)\b", table.columns[c].lower())]


def read_takings(name: str, data: bytes, date_column: Optional[int], amount_column: Any,
                 food: Optional[List[int]] = None, drinks: Optional[List[int]] = None) -> Dict[str, Any]:
    """
    Cents for each date, adding up lines with the same date, with food and drinks if the file
    splits them. amount_column is None if it has to be chosen, or "split" to add up food and drinks.
    """
    total = None if amount_column == "split" else amount_column
    table = _Table(name, data, date_column, total, *(food or []), *(drinks or []))
    food = _sales_columns(table, "food") if food is None else food
    drinks = _sales_columns(table, "drinks") if drinks is None else drinks
    if set(food) & set(drinks):
        raise ValueError("Choose different columns for food and drinks")
    is_split = bool(food and drinks)
    if amount_column == "split" and not is_split:
        amount_column = None
    if amount_column is None:
        choices = [c for c in table.amount_columns() if c not in (*food, *drinks)] if is_split else table.amount_columns()
        amount_column = table.named(AMOUNT_NAMES, choices)
        if amount_column is None and is_split:
            amount_column = "split"
        elif amount_column is None and len(choices) == 1:
            amount_column = choices[0]

    days: Dict[date, Dict[str, Any]] = {}
    skipped = []
    if amount_column is not None:
        for i, row in table.lines():
            try:
                day = read_date(row[table.date_column])
                if not day:
                    raise ValueError("No date")
                parts = [None, None]
                if is_split and not all(_blank(row[c]) for c in (*food, *drinks)):
                    parts = [sum(_read_amount(row[c]) for c in columns if not _blank(row[c])) for columns in (food, drinks)]
                if amount_column == "split":
                    if None in parts:
                        raise ValueError("No amount")
                    cents = sum(parts)
                else:
                    cents = _read_amount(row[amount_column])
                if None not in parts and sum(parts) > cents:
                    raise ValueError("Food and drinks come to more than the total")
            except ValueError as e:
                skipped.append({"row": i, "why": str(e)})
                continue
            entry = days.setdefault(day, {"cents": 0, "food": 0, "drinks": 0, "lines": 0})
            entry["cents"] += cents
            entry["lines"] += 1
            for key, part in zip(("food", "drinks"), parts):
                # One line that isn't split means the day's split isn't known
                entry[key] = None if part is None or entry[key] is None else entry[key] + part
    return {"columns": table.columns, "date_column": table.date_column, "amount_column": amount_column,
            "food_columns": food, "drinks_columns": drinks, "days": days,
            "skipped": skipped[:MAX_SKIPPED], "skipped_count": len(skipped)}


def cost_type(value: Any) -> Optional[str]:
    """The type of cost some words describe, or None if they don't say or could be more than one."""
    words = set(re.findall(r"[a-z]+", str(value).lower())) if isinstance(value, str) else set()
    found = [kind for kind, names in COST_WORDS.items() if words & names]
    if "wages" in found:  # "Food prep wages"
        return "wages"
    return found[0] if len(found) == 1 else None


def cost_area(value: Any) -> Optional[str]:
    """The work area some words name, or None if they don't say or could be more than one."""
    words = set(re.findall(r"[a-z]+", value.lower())) if isinstance(value, str) else set()
    found = [area for area, names in AREA_WORDS.items() if words & names]
    return found[0] if len(found) == 1 else None


def read_costs(name: str, data: bytes, date_column: Optional[int], amount_column: Optional[int],
               kind: Optional[str], note_column: Optional[int], area_column: Optional[int] = None) -> Dict[str, Any]:
    """
    Each cost in a file. `kind` is a type of cost for every line, "column:3" to read it from
    a column, or "own" if each type has its own column of amounts. Anything that has to be
    chosen comes back as None, with no lines. A line's area is the work area named next to
    its type or in `area_column`, or None if neither says.
    """
    type_column = int(kind[7:]) if re.fullmatch(r"column:\d{1,3}", kind or "") else None
    if kind and type_column is None and kind != "own" and kind not in COST_WORDS:
        raise ValueError("Choose food, drinks, wages or other")
    table = _Table(name, data, date_column, amount_column, type_column, note_column, area_column)
    amounts = table.amount_columns(allow_credit=True)
    own = {c: cost_type(table.columns[c]) for c in amounts if cost_type(table.columns[c])}
    words = [c for c in range(table.width) if c != table.date_column and c not in amounts]
    if not kind:
        known = {c: sum(1 for value in table.cells(c) if cost_type(value)) for c in words}
        # A supplier can be called "The Wine Company", so most lines have to match, unless the column says what it is
        listed = [c for c in words if known[c] * 2 > len(table.dated)
                  or (known[c] and table.columns[c].lower() in TYPE_NAMES)]
        if listed:
            type_column = next((c for c in listed if table.columns[c].lower() in TYPE_NAMES), max(listed, key=known.get))
            kind = f"column:{type_column}"
        elif len(own) > 1:
            kind = "own"
        elif own:
            kind = next(iter(own.values()))
    if kind == "own" and not own:
        raise ValueError("This file has no columns named food, drinks, wages or other")
    if kind != "own" and amount_column is None:
        amount_column = table.named(COST_NAMES, amounts)
        if amount_column is None and len(amounts) == 1:
            amount_column = amounts[0]
        elif amount_column is None and len(own) == 1:
            amount_column = next(iter(own))
    if note_column is None:
        note_column = table.named(NOTE_NAMES, (c for c in words if c != type_column))
    if area_column is None:
        area_column = table.named(AREA_NAMES, (c for c in words if c not in (type_column, note_column)))

    lines, skipped = [], []
    if kind == "own" or (kind and amount_column is not None):
        for i, row in table.lines():
            note = "" if note_column is None or _blank(row[note_column]) else " ".join(str(row[note_column]).split())[:MAX_NOTE]
            try:
                day = read_date(row[table.date_column])
                if not day:
                    raise ValueError("No date")
                if kind == "own":
                    found = {}
                    for c, type_ in own.items():
                        if not _blank(row[c]):
                            key = (type_, cost_area(table.columns[c]))
                            found[key] = found.get(key, 0) + _read_amount(row[c], True)
                    if not found:
                        raise ValueError("No amount")
                else:
                    type_ = kind if type_column is None else cost_type(row[type_column])
                    if not type_:
                        words_ = "" if _blank(row[type_column]) else str(row[type_column])[:30]
                        raise ValueError(f"“{words_}” isn't food, drinks, wages or other" if words_ else "No type")
                    area = None if type_column is None else cost_area(row[type_column])
                    found = {(type_, area): _read_amount(row[amount_column], True)}
            except ValueError as e:
                skipped.append({"row": i, "why": str(e)})
                continue
            named = None if area_column is None else cost_area(row[area_column])
            lines += [{"date": day, "type": type_, "area": area or named, "cents": cents, "note": note}
                      for (type_, area), cents in found.items() if cents]
    return {"columns": table.columns, "date_column": table.date_column, "amount_column": None if kind == "own" else amount_column,
            "type": kind, "note_column": note_column, "area_column": area_column, "has_own_columns": bool(own), "lines": lines,
            "skipped": skipped[:MAX_SKIPPED], "skipped_count": len(skipped)}
