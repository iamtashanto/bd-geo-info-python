"""Shared snapshot readers and normalization."""

import json
import re
import unicodedata
from functools import cache
from importlib.resources import files

_PUNCTUATION = re.compile(r"[^a-z0-9_\u0980-\u09ff]+")
_ALIASES = {
    "barishal": "barisal",
    "bhully": "bhulli",
    "ভুল্লী": "ভূল্লী",
    "chittagong": "chattagram",
    "chattogram": "chattagram",
    "comilla": "cumilla",
    "jessore": "jashore",
}


@cache
def dataset(name):
    return json.loads(
        files("bd_geo_info").joinpath("data", name).read_text(encoding="utf-8")
    )


def fold_name(value):
    return _PUNCTUATION.sub("", unicodedata.normalize("NFKC", value).lower())


def normalize_location_query(value: str) -> str:
    """Normalize a query for matching bilingual names."""
    return fold_name(value).replace("য", "য়")


def alias(value):
    normalized = normalize_location_query(value)
    return _ALIASES.get(normalized, normalized)
