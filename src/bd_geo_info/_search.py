"""Bilingual search, address validation, and distance utilities."""

import math
from copy import deepcopy
from functools import lru_cache
from heapq import nsmallest

from ._data import alias
from ._geography import get_location_tree, get_post_codes, validate_post_code


def _location(row, kind, path, division=None, district=None, upazila=None):
    entry = {
        "id": row["id"],
        "type": kind,
        "name": row["name"],
        "bn_name": row["bn_name"],
        "path": path,
        "division_id": division,
        "district_id": district,
        "upazila_id": upazila,
    }
    if "lat" in row:
        entry.update(latitude=float(row["lat"]), longitude=float(row["long"]))
    return entry


@lru_cache(maxsize=1)
def _index():
    locations = []
    division_names, district_names = {}, {}
    for division in get_location_tree()["divisions"]:
        division_names[division["id"]] = division["name"]
        division_path = [division["name"]]
        locations.append(_location(division, "division", division_path))
        for district in division["districts"]:
            district_names[district["id"]] = district["name"]
            district_path = [*division_path, district["name"]]
            parents = (division["id"], district["id"])
            locations.append(_location(district, "district", district_path, parents[0]))
            for upazila in district["upazilas"]:
                upazila_path = [*district_path, upazila["name"]]
                locations.append(_location(upazila, "upazila", upazila_path, *parents))
                for union in upazila["unions"]:
                    locations.append(
                        _location(
                            union,
                            "union",
                            [*upazila_path, union["name"]],
                            *parents,
                            upazila["id"],
                        )
                    )
    for office in get_post_codes():
        division, district = office["division_id"], office.get("district_id")
        path = [
            value
            for value in (
                division_names.get(division),
                district_names.get(district),
                office["upazila"],
                office["postOffice"],
            )
            if value
        ]
        locations.append(
            {
                "id": office["postCode"],
                "type": "postcode",
                "name": office["postOffice"],
                "bn_name": office["postOffice"],
                "path": path,
                "division_id": division,
                "district_id": district,
                "upazila_id": None,
                "post_code": office["postCode"],
                "post_office": office["postOffice"],
            }
        )

    identities, index = {}, []
    for location in locations:
        terms = set(map(alias, (location["name"], location["bn_name"], location["id"])))
        identities[(location["type"], location["id"])] = location
        index.append((location, terms))
    return index, identities


def _in_area(location, area_type, area_id):
    return location[f"{area_type}_id"] == area_id or (
        location["type"] == area_type and location["id"] == area_id
    )


def _matches(query, types, division_id, district_id):
    for location, terms in _index()[0]:
        if types is not None and location["type"] not in types:
            continue
        if division_id is not None and not _in_area(location, "division", division_id):
            continue
        if district_id is not None and not _in_area(location, "district", district_id):
            continue
        if query in terms:
            rank = 0
        elif any(term.startswith(query) for term in terms):
            rank = 1
        elif any(query in term for term in terms):
            rank = 2
        else:
            continue
        yield (rank, len(location["path"]), location["name"].lower()), location


def search_locations(
    query: str,
    *,
    types: set[str] | list[str] | tuple[str, ...] | None = None,
    division_id: str | None = None,
    district_id: str | None = None,
    limit: int = 20,
) -> list[dict]:
    """Search names and IDs, with exact, prefix and substring ranking."""
    normalized = alias(query)
    if not normalized or limit <= 0:
        return []
    matches = _matches(normalized, types, division_id, district_id)
    return [
        deepcopy(location)
        for _, location in nsmallest(limit, matches, key=lambda item: item[0])
    ]


def find_location(query: str, *, types=None) -> dict | None:
    """Return the best result, if any."""
    results = search_locations(query, types=types, limit=1)
    return results[0] if results else None


def _matches_parent(area, parent):
    return parent is None or area[f"{parent['type']}_id"] == parent["id"]


def format_address(address: dict, *, language: str = "en") -> str:
    """Format a complete or partial address using administrative IDs."""
    fields, parent = {}, None
    for kind in ("division", "district", "upazila", "union"):
        value = address.get(kind)
        if not value:
            continue
        location = _index()[1].get((kind, str(value)))
        if location is None or not _matches_parent(location, parent):
            return ""
        fields[kind] = location["bn_name" if language == "bn" else "name"]
        parent = location
    district_and_code = "-".join(
        filter(
            None, (fields.get("district"), str(address.get("post_code") or "").strip())
        )
    )
    return ", ".join(
        filter(
            None,
            (
                (address.get("street") or "").strip(),
                fields.get("union"),
                fields.get("upazila"),
                district_and_code,
                fields.get("division"),
            ),
        )
    )


def validate_address(address: dict) -> dict:
    """Validate exact names or IDs and their administrative relationships."""
    errors, parent = {}, None
    for kind in ("division", "district", "upazila", "union"):
        value = str(address.get(kind) or "").strip()
        if not value:
            continue
        query = alias(value)
        candidates = [
            location
            for location, terms in _index()[0]
            if location["type"] == kind and query in terms
        ]
        if not candidates:
            errors[kind] = f"Unknown {kind}: {value}"
            continue
        match = next(
            (location for location in candidates if _matches_parent(location, parent)),
            None,
        )
        if match is None:
            errors[kind] = f"The {kind} does not belong to {parent['name']}"
        else:
            parent = match
    code = str(address.get("post_code") or "")
    if code.strip():
        offices = get_post_codes(post_code=code)
        if not validate_post_code(code):
            errors["post_code"] = "Postcode must contain exactly 4 digits"
        elif not offices:
            errors["post_code"] = f"Unknown postcode: {code}"
        elif parent:
            division = (
                parent["id"] if parent["type"] == "division" else parent["division_id"]
            )
            district = (
                parent["id"] if parent["type"] == "district" else parent["district_id"]
            )
            if not any(
                (division is None or office["division_id"] == division)
                and (district is None or office.get("district_id") == district)
                for office in offices
            ):
                errors["post_code"] = "Postcode does not belong to the selected area"
    return {"valid": not errors, "errors": errors}


def distance_between(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Return the great-circle distance in kilometers between (lat, lon) pairs."""
    lat_a, lon_a = map(math.radians, a)
    lat_b, lon_b = map(math.radians, b)
    arc = math.sin((lat_b - lat_a) / 2) ** 2
    arc += math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2
    return 12742 * math.asin(math.sqrt(max(0.0, min(1.0, arc))))


def find_nearest_location(
    coordinates: tuple[float, float], *, types=("division", "district")
) -> dict | None:
    """Find the closest representative district or division coordinate."""
    latitude, longitude = coordinates
    if not (
        math.isfinite(latitude)
        and math.isfinite(longitude)
        and abs(latitude) <= 90
        and abs(longitude) <= 180
    ):
        return None
    locations = (
        area for area, _ in _index()[0] if area["type"] in types and "latitude" in area
    )
    match = min(
        locations,
        key=lambda area: distance_between(
            coordinates, (area["latitude"], area["longitude"])
        ),
        default=None,
    )
    return deepcopy(match)
