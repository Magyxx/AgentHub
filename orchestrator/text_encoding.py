from __future__ import annotations

from typing import Any


_CP1252_REVERSE = {
    "\u20ac": 0x80,
    "\u201a": 0x82,
    "\u0192": 0x83,
    "\u201e": 0x84,
    "\u2026": 0x85,
    "\u2020": 0x86,
    "\u2021": 0x87,
    "\u02c6": 0x88,
    "\u2030": 0x89,
    "\u0160": 0x8A,
    "\u2039": 0x8B,
    "\u0152": 0x8C,
    "\u017d": 0x8E,
    "\u2018": 0x91,
    "\u2019": 0x92,
    "\u201c": 0x93,
    "\u201d": 0x94,
    "\u2022": 0x95,
    "\u2013": 0x96,
    "\u2014": 0x97,
    "\u02dc": 0x98,
    "\u2122": 0x99,
    "\u0161": 0x9A,
    "\u203a": 0x9B,
    "\u0153": 0x9C,
    "\u017e": 0x9E,
    "\u0178": 0x9F,
}

_MOJIBAKE_MARKERS = (
    "\u00c3",
    "\u00c2",
    "\u00e2",
    "\u00f0",
    "\u00e6",
    "\u00e7",
    "\u00e8",
    "\u00e9",
    "\u00e5",
    "\u00e4",
    "\u00ef",
    "\u00e3",
)


def repair_utf8_mojibake(text: str) -> str:
    """Best-effort display repair for UTF-8 text decoded as latin1/cp1252."""

    if not text or not _looks_mojibake(text):
        return text
    raw = _to_latinish_bytes(text)
    if raw is None:
        return text
    try:
        candidate = raw.decode("utf-8")
    except UnicodeDecodeError:
        return text
    if _readability_score(candidate) > _readability_score(text) + 4:
        return candidate
    return text


def repair_text_fields(value: Any) -> Any:
    if isinstance(value, str):
        return repair_utf8_mojibake(value)
    if isinstance(value, list):
        return [repair_text_fields(item) for item in value]
    if isinstance(value, dict):
        return {key: repair_text_fields(item) for key, item in value.items()}
    return value


def _looks_mojibake(text: str) -> bool:
    marker_count = sum(text.count(marker) for marker in _MOJIBAKE_MARKERS)
    if marker_count < 2:
        return False
    cjk_count = sum(1 for char in text if "\u4e00" <= char <= "\u9fff")
    return cjk_count < max(3, len(text) // 80)


def _to_latinish_bytes(text: str) -> bytes | None:
    data = bytearray()
    for char in text:
        code = ord(char)
        if code <= 0xFF:
            data.append(code)
            continue
        mapped = _CP1252_REVERSE.get(char)
        if mapped is not None:
            data.append(mapped)
            continue
        return None
    return bytes(data)


def _readability_score(text: str) -> int:
    cjk = sum(1 for char in text if "\u4e00" <= char <= "\u9fff")
    mojibake = sum(text.count(marker) for marker in _MOJIBAKE_MARKERS)
    replacement = text.count("\ufffd")
    return cjk * 6 - mojibake * 3 - replacement * 20
