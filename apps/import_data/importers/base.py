"""Base utilities for all importers."""
from typing import Optional


def safe_str(value) -> str:
    """Convert to str, stripping whitespace. Used for 告示番号, 通番 etc."""
    if value is None:
        return ''
    return str(value).strip()


def safe_int(value) -> Optional[int]:
    """Convert to int. Treats '-', '－', '', None as None."""
    if value is None:
        return None
    s = str(value).strip()
    if s in ('-', '－', '', 'ー', '―'):
        return None
    try:
        return int(float(s))
    except (ValueError, TypeError):
        return None


def safe_float(value) -> Optional[float]:
    """Convert to float. Treats '-', '－', '', None as None."""
    if value is None:
        return None
    s = str(value).strip()
    if s in ('-', '－', '', 'ー', '―'):
        return None
    try:
        return float(s)
    except (ValueError, TypeError):
        return None
