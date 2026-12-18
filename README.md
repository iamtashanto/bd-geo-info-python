# BD Geo Info for Python

Offline Bangladesh geography, place names and postal codes for Python 3.10+. The package bundles the six original data files from [bd-geo-info 5.3.2 for npm](https://www.npmjs.com/package/bd-geo-info/v/5.3.2) and uses the Python standard library at runtime. It works in Django, FastAPI, notebooks and standalone scripts.

Install from PyPI. The Python import name is `bd_geo_info`.

```sh
python -m pip install iamtashanto-bd-geo-info
```

```python
from bd_geo_info import find_location, get_places, get_post_codes, get_upazilas, options

dhaka = find_location("ঢাকা", types={"district"})
upazilas = options(get_upazilas(dhaka["id"]), language="bn")
offices = get_post_codes(district=dhaka["id"], post_code="1205")
kuakata = get_places(query="কুয়াকাটা", limit=1)[0]
print(upazilas[:3], offices, kuakata["latitude"])
```

| API | Use |
| --- | --- |
| `get_divisions()`, `get_districts(division_id=None)`, `get_upazilas(district_id)`, `get_unions(upazila_id)` | List or traverse administrative units. |
| `options(areas, language="en")` | Create localized value/label pairs for a form. |
| `get_location_tree()` | Read the entire division → district → upazila → union hierarchy. |
| `get_post_codes(division_id=, district=, upazila=, post_code=)` | Find postal offices by division ID, district ID or name, upazila name, and code. |
| `search_locations(query, types=, division_id=, district_id=, limit=)`, `find_location(query, types=)` | Search Bangla or English names, aliases, postal codes and area IDs. |
| `get_places(query=, upazila_id=, district_id=, kind=, limit=)` | Find villages, towns, markets, islands, beaches and areas with coordinates. |
| `format_address(address, language=)`, `validate_address(address)`, `validate_post_code(code)` | Format or validate a complete or partial address. Use administrative IDs when formatting. |
| `distance_between(a, b)`, `find_nearest_location(coordinates, types=)` | Calculate kilometers or find the nearest division or district. Coordinates are `(latitude, longitude)` tuples. |

Address dictionaries use `division`, `district`, `upazila`, `union`, `post_code` and `street`. Each field is optional. Administrative and postal lookup rows retain field names from the upstream JSON. Search results expose `division_id`, `district_id`, `upazila_id`, `post_code` and `post_office` where applicable.

[Official packages and examples](https://bdgeoinfo.tashanto.com/packages) · [Data and downloads](https://bdgeoinfo.tashanto.com/data)

## Data and attribution

See the [December 2026 data audit](https://github.com/iamtashanto/bd-geo-info/blob/main/audit/2026-12-18.md) for sources, corrections and known coverage gaps.

The snapshot includes 8 divisions, 64 districts, 610 subdistrict records, including 503 official upazilas, 4,568 unions, 1,355 postal entries and 49,831 named places. Administrative IDs come from the npm snapshot. Credit [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) when displaying named places. Some Bangla place names are transliterated. Package code is MIT-licensed.

## Development

Run `python -m pip install -e .` then `python -m unittest discover -s tests -v`.
