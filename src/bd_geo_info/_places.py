"""Lookup for named places outside the administrative hierarchy."""

from heapq import nsmallest

from ._data import dataset, fold_name

PLACES_ATTRIBUTION = (
    "Place names and coordinates from GeoNames (https://www.geonames.org/), "
    "CC BY 4.0, supplemented by bd-geo-info. Some Bangla names are transliterated."
)


def _groups(places, upazila_id, district_id):
    districts = dataset("bd-upazilas.json")
    selected = (
        districts
        if district_id is None
        else {district_id: districts.get(district_id, ())}
    )
    for district, upazilas in selected.items():
        for area in upazilas:
            current = area["id"]
            if upazila_id is None or upazila_id == current:
                yield district, current, places["byUpazila"].get(current, ())
    if upazila_id is None:
        for district, rows in places["byDistrict"].items():
            if district_id is None or district_id == district:
                yield district, None, rows


def _matches(groups, query, kind):
    for district_id, upazila_id, rows in groups:
        for name, bn_name, place_kind, latitude, longitude in rows:
            if kind is not None and kind != place_kind:
                continue
            rank = 0
            if query:
                names = fold_name(name), fold_name(bn_name)
                if query in names:
                    rank = 0
                elif any(value.startswith(query) for value in names):
                    rank = 1
                elif any(query in value for value in names):
                    rank = 2
                else:
                    continue
            yield (
                (rank, len(name), name.lower()),
                {
                    "name": name,
                    "bn_name": bn_name or name,
                    "kind": place_kind,
                    "latitude": latitude,
                    "longitude": longitude,
                    "district_id": district_id,
                    "upazila_id": upazila_id,
                },
            )


def get_places(
    *,
    query: str | None = None,
    upazila_id: str | None = None,
    district_id: str | None = None,
    kind: str | None = None,
    limit: int = 50,
) -> list[dict]:
    """Find villages, towns, markets, islands, beaches, and areas."""
    normalized = fold_name(query or "")
    if limit <= 0 or (query and query.strip() and not normalized):
        return []

    groups = _groups(dataset("bd-places.json"), upazila_id, district_id)
    matches = _matches(groups, normalized, kind.upper() if kind else None)
    return [
        place
        for _, place in nsmallest(min(500, limit), matches, key=lambda item: item[0])
    ]
