"""Small dependency-free text helpers shared by all modules."""
from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterable
from decimal import Decimal, InvalidOperation

_TAG_RE = re.compile(r"<[^>]+>")
_BLOCK_BREAK_RE = re.compile(r"(?i)<\s*(?:br\s*/?|/p|/li|/div|/h[1-6])\s*>")
_AR_DIACRITICS_RE = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭ]")
_LETTER_HYPHEN_RE = re.compile(r"(?<=[^\W\d_])-(?=[^\W\d_])")
_SPACES_RE = re.compile(r"[ \t  ]+")
_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")
_GROUPED_DIGITS_RE = re.compile(r"(?<=\d)[   ](?=\d{3}(?!\d))")
_SCALE_RE = re.compile(r"(?i)(?:/|\bsur\b|\bout of\b)\s*(?:5|10)\b")


def normalize(text: str | None) -> str:
    """Lowercase, remove Latin accents and Arabic diacritics, unify spaces.

    Hyphens between letters become spaces ("long-distance" -> "long distance")
    while numeric ranges like "100-200" are preserved.
    """
    if not text:
        return ""
    t = unicodedata.normalize("NFKD", str(text))
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = _AR_DIACRITICS_RE.sub("", t)
    t = (
        t.replace("ى", "ي")  # alef maqsura -> yeh
        .replace("ة", "ه")  # teh marbuta -> heh
        .replace("ـ", "")  # tatweel
        .replace("’", "'")
        .replace("œ", "oe")
    )
    t = t.lower()
    t = _LETTER_HYPHEN_RE.sub(" ", t)
    t = t.replace("_", " ")
    return _SPACES_RE.sub(" ", t).strip()


def strip_html(text: str | None) -> str:
    """Remove HTML tags/entities, keeping paragraph breaks as newlines."""
    if not text:
        return ""
    t = _BLOCK_BREAK_RE.sub("\n", str(text))
    t = _TAG_RE.sub("", t)
    t = html.unescape(t)
    lines = [_SPACES_RE.sub(" ", ln).strip() for ln in t.splitlines()]
    return "\n".join(ln for ln in lines if ln).strip()


def clean_line(text: str | None) -> str:
    """Single-line, whitespace-collapsed version of ``text``."""
    return _SPACES_RE.sub(" ", strip_html(text).replace("\n", " ")).strip()


def split_lines(text: str | None) -> list[str]:
    """Non-empty stripped lines of ``text`` (HTML removed)."""
    return [ln.strip() for ln in strip_html(text).splitlines() if ln.strip()]


def dedupe(items: Iterable[str]) -> list[str]:
    """Order-preserving de-duplication (case-insensitive, empty dropped)."""
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if not isinstance(item, str):
            continue
        key = item.strip().lower()
        if key and key not in seen:
            seen.add(key)
            out.append(item.strip())
    return out


def first_sentences(text: str | None, count: int = 2, max_chars: int = 320) -> str:
    """First ``count`` sentences of ``text`` truncated to ``max_chars``."""
    flat = clean_line(text)
    if not flat:
        return ""
    parts = re.split(r"(?<=[.!?])\s+", flat)
    out = " ".join(parts[:count]).strip()
    if len(out) > max_chars:
        out = out[: max_chars - 1].rstrip(" ,;:") + "…"
    return out


def truncate(text: str, max_chars: int) -> str:
    """Truncate to ``max_chars`` characters, adding an ellipsis if cut."""
    text = text.strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip(" ,;:.") + "…"


def parse_number(raw: str | None) -> float | None:
    """Parse "1 299,90", "1,299.90", "1.299", "12", "12.5" into a float."""
    if raw is None:
        return None
    s = str(raw).strip().replace(" ", " ").replace(" ", " ")
    if not s or not re.fullmatch(r"[\d][\d .,]*", s):
        return None
    s = s.replace(" ", "")
    if "," in s and "." in s:
        # the last separator is the decimal one
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s or "." in s:
        sep = "," if "," in s else "."
        head, _, tail = s.rpartition(sep)
        if s.count(sep) > 1:
            s = s.replace(sep, "")  # "1.200.300" -> thousands separators
        elif len(tail) == 3 and head.isdigit() and 1 <= len(head) <= 3 and not head.startswith("0"):
            s = head + tail  # "1.299" / "1,299" -> thousands separator ("0.112" stays decimal)
        else:
            s = head + "." + tail
    try:
        return float(s)
    except ValueError:
        return None


def number_tokens(text: str | None) -> set[str]:
    """Canonical numeric tokens found in ``text`` ("10,50" -> "10.5").

    Rating scales such as "/5" are ignored and digit groups separated by a
    space ("1 149") are merged, so grounding checks stay robust to formatting.
    """
    if not text:
        return set()
    t = _SCALE_RE.sub(" ", str(text))
    t = _GROUPED_DIGITS_RE.sub("", t)
    out: set[str] = set()
    for match in _NUMBER_RE.finditer(t):
        token = match.group().replace(",", ".")
        try:
            out.add(format(Decimal(token).normalize(), "f"))
        except InvalidOperation:  # pragma: no cover - regex guarantees digits
            continue
    return out
