"""Administrative and postal lookups."""

import re
from functools import lru_cache

from ._data import alias, dataset, fold_name

_POSTCODE = re.compile(r"[0-9]{4}")


def get_divisions() -> list[dict]:
    """Return all divisions."""
    return [row.copy() for row in dataset("bd-divisions.json")["divisions"]]


def get_districts(division_id: str | None = None) -> list[dict]:
    """Return all districts or the districts in one division."""
    return [
        row.copy()
        for row in dataset("bd-districts.json")["districts"]
        if division_id is None or row["division_id"] == division_id
    ]


def get_upazilas(district_id: str) -> list[dict]:
    """Return the upazilas in one district."""
    return [row.copy() for row in dataset("bd-upazilas.json").get(district_id, ())]


def get_unions(upazila_id: str) -> list[dict]:
    """Return the unions in one upazila."""
    return [row.copy() for row in dataset("unions.json").get(upazila_id, ())]


def options(areas: list[dict], language: str = "en") -> list[dict]:
    """Convert administrative rows into localized value/label choices."""
    name_key = "bn_name" if language == "bn" else "name"
    return [{"value": area["id"], "label": area[name_key]} for area in areas]


@lru_cache(maxsize=1)
def _district_names() -> dict:
    lookup = {}
    for area in get_districts():
        for term in {area["id"], alias(area["name"]), alias(area["bn_name"])}:
            lookup.setdefault(term, set()).add(area["id"])
    return lookup


def get_post_codes(
    *,
    division_id: str | None = None,
    district: str | None = None,
    upazila: str | None = None,
    post_code: str | None = None,
) -> list[dict]:
    """Filter offices by division ID, district ID or name, upazila name and code."""
    district_ids = (
        None if district is None else _district_names().get(alias(district), ())
    )
    upazila_name = None if upazila is None else fold_name(upazila)
    return [
        office.copy()
        for office in dataset("bd-postcodes.json")["postcodes"]
        if (division_id is None or office["division_id"] == division_id)
        and (district_ids is None or office.get("district_id") in district_ids)
        and (upazila_name is None or fold_name(office["upazila"]) == upazila_name)
        and (post_code is None or office["postCode"] == post_code)
    ]


def validate_post_code(code: str) -> bool:
    """Check whether a postal code has exactly four ASCII digits."""
    return _POSTCODE.fullmatch(code) is not None


def get_location_tree() -> dict:
    """Return the nested division, district, upazila and union hierarchy."""
    divisions = get_divisions()
    for division in divisions:
        division["districts"] = get_districts(division["id"])
        for district in division["districts"]:
            district["upazilas"] = get_upazilas(district["id"])
            for upazila in district["upazilas"]:
                upazila["unions"] = get_unions(upazila["id"])
    return {"divisions": divisions}
