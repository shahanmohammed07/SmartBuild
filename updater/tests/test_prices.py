import base64
import copy
import datetime as dt
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))

import ai
import bulletin
import update_prices as up
from catalog import CITIES, MATERIALS, month_from_caption

TODAY = dt.date(2026, 12, 23)
PAGE = (HERE / "fixtures/rebar-2026-12-23.html").read_text(encoding="utf-8")
BASE = json.loads((HERE.parent / "governorates_2025.json").read_text(encoding="utf-8"))


def text(month):
    return (HERE / f"fixtures/{month}.txt").read_text(encoding="utf-8")


def empty():
    return up.load(Path("does-not-exist"))


class Bulletins(unittest.TestCase):
    def test_every_real_bulletin_is_read_and_confirmed(self):
        for month in ("2026-04", "2026-06", "2026-08", "2026-10", "2026-11"):
            prices = bulletin.parse_materials(text(month))
            self.assertGreaterEqual(len(prices), 20, month)
            wrong = [(k, o) for k, row in prices.items() for o, c in row.items() if not c["ok"] and c["change"] is not None]
            self.assertEqual(wrong, [], month)

    def test_known_values(self):
        rebar = bulletin.parse_materials(text("2026-11"))["rebar"]
        self.assertEqual([rebar[o]["now"] for o in ("iraqi", "arab", "imported")], [1040, 1120, 1150])

    def test_november_repeats_octobers_prices(self):
        october, november = (bulletin.parse_materials(text(m)) for m in ("2026-10", "2026-11"))
        for key in november:
            self.assertEqual(november[key]["iraqi"]["prev"], october[key]["iraqi"]["now"], key)

    def test_wages(self):
        wages = bulletin.parse_wages(text("2026-11"))
        self.assertEqual(wages["governorates"]["baghdad"]["skilled"], 75000)
        self.assertEqual(wages["average"]["skilled"], 62000)
        self.assertEqual(bulletin.parse_wages(text("2026-06")), {}, "June's own average row is inconsistent")

    def test_captions(self):
        for caption, month in {"نشرة اسعار المواد الانشائية لشهر آب": 8, "اسعار المواد الانشائية  لشهر تشرين الثاني": 11,
                               "معدلات أسعار المواد الأنشائیة لشھر كانون الاول لسنة 2025": 12,
                               "معدلات أسعار المواد الأنشائیة لشهرتشرين الاول لسنة 2025": 10,
                               "نشرة اسعار المواد الانشائية لشهر أيار لسنة 2026": 5, "تقرير": None}.items():
            self.assertEqual(month_from_caption(caption), month, caption)

    def test_misaligned_bulletin_is_rejected(self):
        data = empty()
        up.apply_bulletin(data, "2026-10", text("2026-10"))
        before = copy.deepcopy(data)
        with self.assertRaises(up.Rejected):  # June's numbers presented as November
            up.apply_bulletin(data, "2026-11", text("2026-06"))
        self.assertEqual(data, before)

    def test_listing_and_download(self):
        menu = {"mediaGroupData": [{"id": 371, "title": "اسعار المواد الانشائية  لسنة 2026", "isDeleted": False},
                                   {"id": 58, "title": "اجور العاملين", "isDeleted": False}]}
        items = [{"id": 3721, "caption": "اسعار المواد الانشائية  لشهر تشرين الثاني", "fileExtension": ".pdf"}]
        media = {"recordmediaResult": {"fileContents": base64.b64encode(b"%PDF-1.7").decode()}}
        answers = {"Id=76": menu, "GroupId?id=371": items, "ById?id=3721": media}
        get = lambda url: json.dumps(next(v for k, v in answers.items() if url.endswith(k))).encode()
        self.assertEqual(up.list_bulletins(get)[0][:2], ("2026-11", 3721))
        with mock.patch.object(bulletin, "pdf_text", return_value=text("2026-11")):
            data = empty()
            up.update_bulletins(data, get)
            self.assertEqual(data["official"]["month"], "2026-11")
            self.assertIn("still the newest", up.update_bulletins(data, get))


class Ai(unittest.TestCase):
    def test_ai_cannot_overrule_confirmed_price(self):
        rules = bulletin.parse_materials(text("2026-11"))
        fake = {"rebar": {"iraqi": bulletin._entry(-1, 2000, 2020)}}
        merged, notes = bulletin.merge_ai(rules, fake)
        self.assertEqual(merged["rebar"]["iraqi"]["now"], 1040)
        self.assertEqual(len(notes), 1)

    def test_ai_fills_a_gap_only_when_the_arithmetic_works(self):
        rules = bulletin.parse_materials(text("2026-11"))
        good = rules.pop("rebar")
        self.assertEqual(bulletin.merge_ai(rules, {"rebar": good})[0]["rebar"]["iraqi"]["checked"], "ai")
        invented = {"rebar": {"iraqi": bulletin._entry(5, 1500, 1050)}}
        self.assertNotIn("rebar", bulletin.merge_ai(rules, invented)[0])

    def test_invented_supplier_price_is_dropped(self):
        rows = [{"supplier": "Erbil Steel", "city": "Erbil", "price": p, "currency": "USD", "date": "2026-12-21"} for p in (545, 999)]
        with mock.patch.object(ai, "ask", return_value=rows):
            self.assertEqual([r["price"] for r in ai.read_rebar("Erbil Steel $545 2026-12-21")], [545])

    def test_note_with_an_unknown_number_is_rejected(self):
        with mock.patch.object(ai, "ask", return_value="Rebar costs 900,000 IQD."):
            self.assertIsNone(ai.write_note("Rebar: 910,000"))
        with mock.patch.object(ai, "ask", return_value="Rebar costs 910,000 IQD."):
            self.assertEqual(ai.write_note("Rebar: 910,000"), "Rebar costs 910,000 IQD.")


class Rebar(unittest.TestCase):
    def test_city_prices(self):
        data = empty()
        up.update_rebar(data, PAGE, TODAY)
        cities = data["rebar"]["cities"]
        self.assertEqual(data["fx"]["usdIqd"], 1682)
        self.assertEqual(cities["erbil"], {"amount": 916500, "date": "2026-12-21", "suppliers": 4})
        self.assertEqual(cities["sulaymaniyah"]["suppliers"], 8)
        self.assertNotIn("baghdad", cities, "its only listing is out of stock")
        self.assertEqual([o["supplier"] for o in data["rebar"]["offers"] if o["outlier"]], ["Van Steel"])

    def test_big_jump_is_held_back(self):
        data = empty()
        up.update_rebar(data, PAGE, TODAY)
        data["rebar"]["cities"]["karbala"]["amount"] = 600000
        self.assertIn("Karbala", up.update_rebar(data, PAGE, TODAY))
        self.assertEqual(data["rebar"]["cities"]["karbala"]["amount"], 600000)

    def test_broken_page_keeps_old_prices(self):
        data = empty()
        up.update_rebar(data, PAGE, TODAY)
        before = copy.deepcopy(data["rebar"])
        with mock.patch.object(ai, "available", return_value=False):
            self.assertFalse(up.step(data, "rebar", "now", lambda: up.update_rebar(data, "<p>Maintenance</p>", TODAY)))
        self.assertEqual(data["rebar"], before)


class Cities(unittest.TestCase):
    def setUp(self):
        self.data = empty()
        up.apply_bulletin(self.data, "2026-11", text("2026-11"))
        up.update_rebar(self.data, PAGE, TODAY)
        self.cities = up.build_cities(self.data, BASE)

    def test_every_city_has_the_project_materials(self):
        for cid in CITIES:
            for key in ("largeBlock", "rebar", "ordinaryTile", "woodDoor", "aluminumWindow"):
                self.assertGreater(self.cities[cid][key]["amount"], 0, (cid, key))

    def test_basis(self):
        self.assertEqual(self.cities["sulaymaniyah"]["rebar"]["basis"], "live")
        self.assertEqual(self.cities["halabja"]["rebar"], {**self.cities["sulaymaniyah"]["rebar"], "basis": "nearest"})
        self.assertEqual(self.cities["sulaymaniyah"]["largeBlock"], {"amount": 669000, "date": "2026-11", "basis": "national"})
        self.assertEqual(self.cities["baghdad"]["largeBlock"]["basis"], "estimate")

    def test_note(self):
        self.assertIn("November 2026", up.plain_note(self.data))


if __name__ == "__main__":
    unittest.main()
