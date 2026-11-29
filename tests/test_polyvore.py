import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from data import Garment, load_dataset
from data.polyvore import PolyvoreNormalizer, PolyvoreSource


class PolyvoreTest(unittest.TestCase):
    def test_load_dataset_reuses_local_files_and_normalizes_outfits(self) -> None:
        files = {
            "disjoint/valid.json": [
                {
                    "set_id": "1",
                    "items": [
                        {"item_id": "20", "index": 7},
                        {"item_id": "10", "index": 1},
                    ],
                },
                {"set_id": "2", "items": [{"item_id": "10", "index": 1}]},
            ],
            "polyvore_item_metadata.json": {
                "10": {
                    "title": "",
                    "url_name": " coat ",
                    "description": " Wool ",
                    "semantic_category": "outerwear",
                    "category_id": "14",
                    "catgeories": ["Clothing", "Coats"],
                    "related": "",
                },
                "30": {"title": "Outside this split"},
            },
        }
        outfit_metadata = {"title": " Winter outfit ", "url_name": "winter layers"}

        def download(*, filename, local_dir, **kwargs):
            path = local_dir / filename
            path.parent.mkdir(parents=True, exist_ok=True)
            if filename == "images.zip":
                with ZipFile(path, "w") as archive:
                    archive.writestr("images/10.jpg", b"test image")
            else:
                path.write_text(json.dumps(files[filename]), encoding="utf-8")
            return str(path)

        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "polyvore_outfit_titles.json").write_text(
                json.dumps({"1": outfit_metadata}), encoding="utf-8"
            )
            source = PolyvoreSource(root, variant="disjoint", split="validation")

            with patch("data.polyvore.hf_hub_download", side_effect=download) as hub:
                dataset = load_dataset(replace(source, include_images=False), PolyvoreNormalizer())
                self.assertEqual(
                    [call.kwargs["filename"] for call in hub.call_args_list],
                    ["disjoint/valid.json", "polyvore_item_metadata.json"],
                )
                self.assertIsNone(dataset.open_images)
                self.assertEqual(
                    (dataset.source, dataset.variant, dataset.split),
                    ("polyvore", "disjoint", "validation"),
                )
                self.assertEqual(dataset.outfits[0].title, "Winter outfit")
                self.assertEqual(dataset.outfits[0].garment_ids, ("10", "20"))
                self.assertEqual(dataset.outfits[0].metadata, outfit_metadata)
                self.assertEqual(dataset.outfits[0].source_record, files["disjoint/valid.json"][0])
                self.assertIsNone(dataset.outfits[1].title)
                self.assertIsNone(dataset.outfits[1].metadata)
                self.assertEqual(
                    dataset.garments,
                    {
                        "10": Garment("10", "coat", "Wool", "outerwear", files["polyvore_item_metadata.json"]["10"]),
                        "20": Garment("20"),
                    },
                )

                hub.reset_mock()
                dataset = load_dataset(source, PolyvoreNormalizer())
                hub.assert_called_once()
                self.assertEqual(hub.call_args.kwargs["filename"], "images.zip")
                open_images = dataset.open_images
                assert open_images is not None
                with open_images() as read_image:
                    self.assertEqual(read_image("10"), b"test image")
                    self.assertIsNone(read_image("20"))

                hub.reset_mock()
                load_dataset(source, PolyvoreNormalizer())
                hub.assert_not_called()
