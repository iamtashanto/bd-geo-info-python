import json
import unittest
from importlib.resources import files

import bd_geo_info as geo


class GeographyTests(unittest.TestCase):
    def test_complete_hierarchy_and_places(self):
        divisions = geo.get_location_tree()["divisions"]
        districts = [
            district for division in divisions for district in division["districts"]
        ]
        upazilas = [
            upazila for district in districts for upazila in district["upazilas"]
        ]
        self.assertEqual(len(divisions), 8)
        self.assertEqual(len(districts), 64)
        self.assertEqual(len(upazilas), 610)
        self.assertEqual(sum(len(upazila["unions"]) for upazila in upazilas), 4568)
        self.assertEqual(len(geo.get_post_codes()), 1355)
        places = json.loads(
            files("bd_geo_info")
            .joinpath("data", "bd-places.json")
            .read_text(encoding="utf-8")
        )
        self.assertEqual(
            sum(
                len(rows)
                for group in ("byDistrict", "byUpazila")
                for rows in places[group].values()
            ),
            49831,
        )
        self.assertIn(
            {"value": "3", "label": "ঢাকা"}, geo.options(geo.get_divisions(), "bn")
        )
        self.assertEqual(geo.get_unions("invalid"), [])

    def test_bilingual_search_and_filters(self):
        self.assertEqual(geo.find_location("Ｄｈａｋａ")["name"], "Dhaka")
        self.assertEqual(geo.find_location("ঢাকা", types={"district"})["id"], "47")
        self.assertEqual(geo.find_location("Chittagong")["name"], "Chattagram")
        self.assertEqual(geo.find_location("Cumilla", types={"district"})["id"], "1")
        self.assertEqual(
            geo.find_location("1205", types={"postcode"})["post_code"], "1205"
        )
        self.assertEqual(geo.search_locations("Dhaka", district_id="1"), [])
        self.assertEqual(geo.search_locations("?!"), [])
        self.assertEqual(geo.search_locations("Dhaka", limit=0), [])
        self.assertTrue(geo.get_post_codes(district="ঢাকা", post_code="1205"))
        self.assertEqual(geo.get_post_codes(division_id="1", district="47"), [])

    def test_returned_objects_do_not_mutate_the_snapshot(self):
        divisions = geo.get_divisions()
        divisions[0]["name"] = "Invalid"
        self.assertNotEqual(geo.get_divisions()[0]["name"], "Invalid")
        result = geo.find_location("Dhaka")
        result["path"].clear()
        self.assertEqual(geo.find_location("Dhaka")["path"], ["Dhaka"])

    def test_formatting_and_validation(self):
        address = {
            "division": "2",
            "district": "1",
            "upazila": "1",
            "union": "1",
            "post_code": "3530",
            "street": " Road 27 ",
        }
        self.assertEqual(
            geo.format_address(address),
            "Road 27, Subil, Debidwar, Comilla-3530, Chattagram",
        )
        self.assertEqual(
            geo.format_address(address, language="bn"),
            "Road 27, সুবিল, দেবিদ্বার, কুমিল্লা-3530, চট্টগ্রাম",
        )
        self.assertTrue(geo.validate_address(address)["valid"])
        self.assertIn(
            "union", geo.validate_address({"division": "3", "union": "1"})["errors"]
        )
        self.assertIn(
            "post_code",
            geo.validate_address({"district": "1", "post_code": "1205"})["errors"],
        )
        self.assertFalse(geo.validate_address({"post_code": "0000"})["valid"])
        self.assertFalse(geo.validate_post_code("1205\n"))

    def test_places_and_distances(self):
        place = geo.get_places(query="কুয়াকাটা", limit=1)[0]
        self.assertEqual(place["name"].lower(), "kuakata")
        self.assertEqual(
            geo.get_places(query="Ｋｕａｋａｔａ", limit=1)[0]["name"], place["name"]
        )
        self.assertEqual(len(geo.get_places(kind="beach", limit=500)), 5)
        self.assertEqual(len(geo.get_places(limit=1000)), 500)
        self.assertEqual(geo.get_places(upazila_id="1", district_id="47"), [])
        dhaka, chattogram = (23.8103, 90.4125), (22.3569, 91.7832)
        self.assertAlmostEqual(
            geo.distance_between(dhaka, chattogram), 213.95, places=2
        )
        self.assertEqual(
            geo.find_nearest_location(dhaka, types={"district"})["name"], "Dhaka"
        )
        self.assertIsNone(geo.find_nearest_location((91, 90)))
