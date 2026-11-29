import json
import re
import unittest
from dataclasses import asdict
from html import unescape
from pathlib import Path

from data.polyvore import PolyvoreNormalizer, PolyvoreRaw


class ViewerTest(unittest.TestCase):
    def test_example_shows_the_complete_normalized_records(self) -> None:
        page = Path(__file__).resolve().parents[1] / "viewer" / "polyvore-esempio.html"
        html = page.read_text(encoding="utf-8")

        def read_record(block_id):
            match = re.search(rf'<pre id="{re.escape(block_id)}">(.*?)</pre>', html, re.S)
            self.assertIsNotNone(match, block_id)
            return json.loads(unescape(match[1]))

        record = read_record("raw-outfit")
        dataset = PolyvoreNormalizer().normalize(PolyvoreRaw(
            split="train",
            variant="nondisjoint",
            outfits=[record],
            garment_metadata={
                item["item_id"]: read_record(f"raw-{item['item_id']}") for item in record["items"]
            },
            outfit_metadata={record["set_id"]: read_record("raw-title")},
            image_archive=None,
        ))

        self.assertEqual(read_record("normalized-outfit"), json.loads(json.dumps(asdict(dataset.outfits[0]))))
        for garment_id, garment in dataset.garments.items():
            with self.subTest(garment_id=garment_id):
                self.assertEqual(read_record(f"normalized-{garment_id}"), asdict(garment))
