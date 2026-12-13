from __future__ import annotations

import re
import unicodedata

_SLUG_STRIP = re.compile(r"[^a-z0-9]+")
_POLISH = str.maketrans({"ł": "l", "Ł": "L"})


def slugify(value: str) -> str:
    normalised = unicodedata.normalize("NFKD", value.translate(_POLISH))
    ascii_only = normalised.encode("ascii", "ignore").decode("ascii").lower()
    slug = _SLUG_STRIP.sub("-", ascii_only).strip("-")
    return slug or "moja-przestrzen"
