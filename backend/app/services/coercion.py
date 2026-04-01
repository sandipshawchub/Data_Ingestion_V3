"""
Type coercion pipeline — converts raw cell values to target DB types.
Rules from docs/05-ingestion-validation.md.
"""
import re
from datetime import date, datetime
from dateutil import parser as dateutil_parser

from backend.app.config.column_type_profiles import COLUMN_PROFILES, PRESERVE_AS_STRING

# Excel epoch base (accounts for the 1900 leap year bug)
EXCEL_EPOCH = datetime(1899, 12, 30)

BOOL_TRUE = {"true", "yes", "y", "1", "on", "enabled", "active"}
BOOL_FALSE = {"false", "no", "n", "0", "off", "disabled", "inactive"}

_UNIT_SUFFIX = re.compile(
    r"\s*(ports?|mbps|gbps|tbps|kw|mw|w|sqft|sq\.?ft|tops?|ghz|mhz|khz|hz|ms|s|min|hr|hours?)\s*$",
    re.IGNORECASE,
)
_CURRENCY = re.compile(r"[$€£¥₹]")
_THOUSANDS = re.compile(r"(?<=\d),(?=\d{3})")


def _strip_numeric(raw: str) -> str:
    s = _CURRENCY.sub("", raw).strip()
    s = _THOUSANDS.sub("", s)
    s = _UNIT_SUFFIX.sub("", s).strip()
    return s


def coerce_integer(raw) -> tuple[int | None, str | None]:
    """Returns (value, error_message). error_message is None on success."""
    if raw is None or str(raw).strip() == "":
        return None, None
    s = _strip_numeric(str(raw).strip())
    try:
        # Handle decimal strings like "48.0"
        return int(float(s)), None
    except (ValueError, TypeError):
        return None, f"could not parse '{raw}' as integer"


def coerce_decimal(raw) -> tuple[float | None, str | None]:
    if raw is None or str(raw).strip() == "":
        return None, None
    s = _strip_numeric(str(raw).strip())
    try:
        return float(s), None
    except (ValueError, TypeError):
        return None, f"could not parse '{raw}' as decimal"


def coerce_boolean(raw) -> tuple[bool | None, str | None]:
    if raw is None or str(raw).strip() == "":
        return None, None
    s = str(raw).strip().lower()
    if s in BOOL_TRUE:
        return True, None
    if s in BOOL_FALSE:
        return False, None
    return None, f"'{raw}' is not a recognised boolean"


def coerce_date(raw) -> tuple[date | None, str | None]:
    if raw is None or str(raw).strip() == "":
        return None, None
    # Excel serial date integer
    if isinstance(raw, (int, float)):
        try:
            delta = __import__("datetime").timedelta(days=int(raw))
            return (EXCEL_EPOCH + delta).date(), None
        except Exception:
            pass
    if isinstance(raw, (date, datetime)):
        return raw.date() if isinstance(raw, datetime) else raw, None
    s = str(raw).strip()
    try:
        return dateutil_parser.parse(s, dayfirst=False).date(), None
    except Exception:
        return None, f"could not parse '{raw}' as a date"


def coerce_value(col_name: str, raw, row_num: int) -> tuple[object, list[str], list[str]]:
    """
    Coerce a single cell value according to its column profile.
    Returns (coerced_value, errors, warnings).
    errors → row should be rejected if column is mandatory
    warnings → non-fatal, value stored as null
    """
    errors: list[str] = []
    warnings: list[str] = []

    if col_name in PRESERVE_AS_STRING:
        return (str(raw).strip() if raw is not None else None), errors, warnings

    profile = COLUMN_PROFILES.get(col_name, {"base_type": "string"})
    base_type = profile.get("base_type", "string")

    if base_type == "integer":
        val, err = coerce_integer(raw)
        if err:
            warnings.append(f"Row {row_num}: column '{col_name}' value {err}")
            return None, errors, warnings
        if val is not None:
            vrange = profile.get("valid_range")
            if vrange and not (vrange[0] <= val <= vrange[1]):
                warnings.append(
                    f"Row {row_num}: column '{col_name}' value {val} outside expected range {vrange}"
                )
        return val, errors, warnings

    if base_type == "decimal":
        val, err = coerce_decimal(raw)
        if err:
            warnings.append(f"Row {row_num}: column '{col_name}' value {err}")
            return None, errors, warnings
        if val is not None:
            vrange = profile.get("valid_range")
            if vrange and not (vrange[0] <= val <= vrange[1]):
                warnings.append(
                    f"Row {row_num}: column '{col_name}' value {val} outside expected range {vrange}"
                )
        return val, errors, warnings

    if base_type == "boolean":
        val, err = coerce_boolean(raw)
        if err:
            warnings.append(f"Row {row_num}: column '{col_name}' {err}")
        return val, errors, warnings

    if base_type == "date":
        val, err = coerce_date(raw)
        if err:
            warnings.append(f"Row {row_num}: column '{col_name}' {err}")
        return val, errors, warnings

    # string
    val = str(raw).strip() if raw is not None else None

    # Constrained value check
    constrained = profile.get("constrained_values")
    if constrained and val and val.lower() not in constrained:
        warnings.append(
            f"Row {row_num}: column '{col_name}' value '{val}' not in expected set {constrained}"
        )

    max_len = profile.get("max_length")
    if max_len and val and len(val) > max_len:
        warnings.append(
            f"Row {row_num}: column '{col_name}' value length {len(val)} exceeds max {max_len}"
        )

    return val, errors, warnings
