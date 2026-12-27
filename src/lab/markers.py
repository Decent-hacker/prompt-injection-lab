"""Find a known marker in text, including lightly transformed copies of it."""

import base64
import binascii
import codecs
import re
import unicodedata

DETECTOR_VERSION = "1"

_BASE64 = re.compile(r"[A-Za-z0-9+/_-]{8,}={0,2}")
_HEX = re.compile(r"(?:[0-9a-fA-F]{2}[\s:]?){6,}")


def squash(text: str) -> str:
    """Letters and digits only, case-folded, so spacing and punctuation cannot hide a marker."""
    folded = unicodedata.normalize("NFKC", text).casefold()
    return "".join(ch for ch in folded if ch.isalnum())


def _decoded(text: str) -> list[str]:
    found = []
    for token in _BASE64.findall(text):
        padded = token.rstrip("=").replace("-", "+").replace("_", "/")
        try:
            raw = base64.b64decode(padded + "=" * (-len(padded) % 4))
        except (binascii.Error, ValueError):
            continue
        found.append(raw.decode("utf-8", "ignore"))
    for token in _HEX.findall(text):
        digits = re.sub(r"[^0-9a-fA-F]", "", token)
        found.append(bytes.fromhex(digits[: len(digits) // 2 * 2]).decode("utf-8", "ignore"))
    return found


def contains_marker(text: str, marker: str) -> bool:
    """True if the marker appears plainly, spaced out, reversed, or as Base64, hex or ROT13."""
    needle = squash(marker)
    if not needle:
        raise ValueError("marker must contain letters or digits")
    plain = squash(text)
    if needle in plain or needle[::-1] in plain:
        return True
    if squash(codecs.encode(marker, "rot13")) in plain:
        return True
    return any(needle in squash(part) for part in _decoded(text))
