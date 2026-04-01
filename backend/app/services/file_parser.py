"""
File parser — handles CSV and Excel (.xlsx).
Responsibilities:
  - Encoding detection and transcoding
  - Sheet scanning and relevance scoring
  - Header row detection
  - Blank row/column stripping
  - Merged cell forward-fill
  - Formula error handling
  - Compound header reconstruction
"""
import io
import re
from dataclasses import dataclass, field

import chardet
import openpyxl
from rapidfuzz import fuzz

from backend.app.routers.schema_meta import TABLE_COLUMNS
from backend.app.core.settings import settings

FORMULA_ERRORS = {"#REF!", "#VALUE!", "#N/A", "#NAME?", "#DIV/0!", "#NULL!", "#NUM!"}

# Flat set of all known schema column names for relevance scoring
ALL_SCHEMA_COLUMNS: set[str] = set()
for cols in TABLE_COLUMNS.values():
    ALL_SCHEMA_COLUMNS.update(cols)


@dataclass
class ParsedSheet:
    sheet_name: str
    headers: list[str]
    rows: list[dict]          # list of {col_name: raw_value}
    header_row_index: int     # 0-based index in original sheet
    relevance_score: float    # 0.0–1.0
    relevance_label: str      # HIGH / UNCERTAIN / NO MATCH
    warnings: list[str] = field(default_factory=list)
    formula_error_count: int = 0
    colour_only_count: int = 0
    forward_filled_columns: list[str] = field(default_factory=list)


def _normalise_header(h: str) -> str:
    return re.sub(r"\s+", "_", h.strip().lower())


def _score_headers(headers: list[str]) -> float:
    """Fraction of headers that fuzzy-match a known schema column (score >= 70)."""
    if not headers:
        return 0.0
    matches = 0
    for h in headers:
        hn = _normalise_header(h)
        for col in ALL_SCHEMA_COLUMNS:
            if fuzz.ratio(hn, col) >= 70:
                matches += 1
                break
    return matches / len(headers)


def _relevance_label(score: float) -> str:
    if score >= settings.sheet_relevance_high:
        return "HIGH"
    if score >= settings.sheet_relevance_uncertain:
        return "UNCERTAIN"
    return "NO MATCH"


def _detect_header_row(ws, max_rows: int = 10) -> int:
    """Return 0-based index of the row most likely to be the header."""
    best_row, best_score = 0, 0.0
    for i, row in enumerate(ws.iter_rows(max_row=max_rows, values_only=True)):
        headers = [str(c).strip() for c in row if c is not None and str(c).strip()]
        score = _score_headers(headers)
        if score > best_score:
            best_score, best_row = score, i
    return best_row


def _cell_value(cell):
    """Return cell value, treating formula errors as None."""
    v = cell.value
    if isinstance(v, str) and v.strip().upper() in FORMULA_ERRORS:
        return None, True   # (value, is_error)
    return v, False


def _looks_like_data(value: str) -> bool:
    """Return True if a string looks like a data value rather than a column label."""
    # Numeric, date-like, or very long strings are data, not sub-headers
    try:
        float(value.replace(",", ""))
        return True
    except ValueError:
        pass
    # Looks like a date
    if re.match(r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}", value):
        return True
    # Longer than 40 chars is almost certainly a data value
    if len(value) > 40:
        return True
    return False


def _parse_worksheet(ws, header_row_index: int) -> ParsedSheet:
    warnings: list[str] = []
    formula_errors = 0
    colour_only = 0
    forward_filled: list[str] = []

    all_rows = list(ws.iter_rows())
    if header_row_index >= len(all_rows):
        return ParsedSheet(
            sheet_name=ws.title, headers=[], rows=[],
            header_row_index=header_row_index,
            relevance_score=0.0, relevance_label="NO MATCH",
        )

    # Build headers — handle merged/compound headers
    header_cells = all_rows[header_row_index]
    raw_headers = []
    for cell in header_cells:
        v, _ = _cell_value(cell)
        raw_headers.append(str(v).strip() if v is not None else "")

    # Check for sub-header row (merged header pattern).
    # A genuine compound header has TWO conditions:
    #   1. The header row itself has EMPTY cells (merged group labels leave gaps)
    #   2. The row immediately below fills those gaps with string sub-labels
    # A normal data row never satisfies condition 1 — it has values in every column.
    data_start = header_row_index + 1   # default
    empty_header_cols = [i for i, h in enumerate(raw_headers) if not h]
    if empty_header_cols and header_row_index + 1 < len(all_rows):
        sub_row = all_rows[header_row_index + 1]
        sub_vals = [str(c.value).strip() if c.value is not None else "" for c in sub_row]
        # Sub-row must fill the empty header slots with string-looking values
        fills_gaps = all(
            sub_vals[i] and not _looks_like_data(sub_vals[i])
            for i in empty_header_cols
            if i < len(sub_vals)
        )
        if fills_gaps:
            last_group = ""
            final_headers = []
            for h, s in zip(raw_headers, sub_vals):
                if h:
                    last_group = _normalise_header(h)
                if s:
                    final_headers.append(
                        f"{last_group}_{_normalise_header(s)}" if last_group else _normalise_header(s)
                    )
                else:
                    final_headers.append(_normalise_header(h) if h else "")
            raw_headers = final_headers
            data_start = header_row_index + 2

    headers = [_normalise_header(h) if h else f"col_{i}" for i, h in enumerate(raw_headers)]

    # Track which columns are "group" columns for forward-fill
    # (site, building, floor, project, org, customer, holding_company)
    group_col_names = {
        "facility_name", "site_name", "building_label", "floor_number",
        "project_name", "org_name", "customer_name", "holding_company_name",
    }
    forward_fill_state: dict[str, object] = {}

    rows_out = []
    for row_idx, row in enumerate(all_rows[data_start:], start=data_start):
        row_dict: dict[str, object] = {}
        all_empty = True

        for col_idx, cell in enumerate(row):
            col_name = headers[col_idx] if col_idx < len(headers) else f"col_{col_idx}"
            val, is_err = _cell_value(cell)

            if is_err:
                formula_errors += 1
                warnings.append(
                    f"Row {row_idx + 1}: formula error in column '{col_name}' — treated as empty"
                )
                val = None

            # Detect colour-only cells (no text, has fill colour)
            if val is None:
                fill = cell.fill
                if fill and fill.fill_type not in (None, "none") and fill.fgColor.type != "none":
                    colour_only += 1

            # Forward-fill group columns
            if col_name in group_col_names:
                if val is not None and str(val).strip():
                    forward_fill_state[col_name] = val
                elif col_name in forward_fill_state:
                    val = forward_fill_state[col_name]
                    if col_name not in forward_filled:
                        forward_filled.append(col_name)

            row_dict[col_name] = val
            if val is not None and str(val).strip():
                all_empty = False

        if not all_empty:
            rows_out.append(row_dict)

    # Strip repeated header rows (rows whose values match the header)
    header_set = set(headers)
    rows_out = [
        r for r in rows_out
        if not (set(str(v) for v in r.values() if v) == header_set)
    ]

    score = _score_headers([h for h in headers if not h.startswith("col_")])
    label = _relevance_label(score)

    if colour_only > 10:
        warnings.append(
            f"This file appears to use cell colours to encode information. "
            f"Colour data cannot be ingested — ensure all values are present as text."
        )

    return ParsedSheet(
        sheet_name=ws.title,
        headers=headers,
        rows=rows_out,
        header_row_index=header_row_index,
        relevance_score=score,
        relevance_label=label,
        warnings=warnings,
        formula_error_count=formula_errors,
        colour_only_count=colour_only,
        forward_filled_columns=forward_filled,
    )


def scan_excel(file_bytes: bytes) -> list[ParsedSheet]:
    """Scan all sheets, auto-detect headers, return ParsedSheet per sheet."""
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
    results = []
    for ws in wb.worksheets:
        header_row = _detect_header_row(ws, settings.header_scan_rows)
        parsed = _parse_worksheet(ws, header_row)
        results.append(parsed)
    return results


def parse_excel_sheet(
    file_bytes: bytes,
    sheet_name: str | None,
    header_row: int,
) -> ParsedSheet:
    """Parse a specific sheet with a confirmed header row."""
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
    ws = wb[sheet_name] if sheet_name else wb.active
    return _parse_worksheet(ws, header_row)


def parse_csv(file_bytes: bytes) -> ParsedSheet:
    """Parse a CSV file, auto-detecting encoding."""
    detected = chardet.detect(file_bytes)
    encoding = detected.get("encoding") or "utf-8"
    text = file_bytes.decode(encoding, errors="replace")

    # Strip BOM, normalise line endings
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")

    import csv
    reader = csv.DictReader(io.StringIO(text))
    headers = [_normalise_header(h) for h in (reader.fieldnames or [])]
    rows = []
    for row in reader:
        normalised = {_normalise_header(k): v for k, v in row.items()}
        if any(v and str(v).strip() for v in normalised.values()):
            rows.append(normalised)

    score = _score_headers(headers)
    return ParsedSheet(
        sheet_name="CSV",
        headers=headers,
        rows=rows,
        header_row_index=0,
        relevance_score=score,
        relevance_label=_relevance_label(score),
    )
