import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from classification.__main__ import _write_classifications, main
from classification.outfits import OutfitClassification
from data import FashionDataset, Garment, Outfit


class ClassificationCliTest(unittest.TestCase):
    def test_limit_classifies_only_the_first_outfit_of_the_selected_split(self) -> None:
        dataset = FashionDataset(
            "polyvore", "validation", [Outfit("1", (), "First"), Outfit("2", (), "Second")], {},
        )

        def decide(state, questions):
            field = next(iter(questions))
            return {"answers": {field: {"type": "choice", "choice": "unknown"}}}

        with TemporaryDirectory() as directory:
            output = Path(directory) / "classifications.json"
            arguments = ["classification", "--split", "validation", "--limit", "1", "--output", str(output)]
            with patch("sys.argv", arguments), patch("classification.__main__.OpenRouterLDM") as router, patch(
                "classification.__main__.load_dataset", return_value=dataset,
            ):
                router.return_value.decide.side_effect = decide
                main()

            self.assertEqual(
                json.loads(output.read_text(encoding="utf-8")),
                [{"outfit_id": "1", "occasion": None, "season": None, "style": None}],
            )
        self.assertEqual(router.return_value.decide.call_count, 3)

    def test_writes_catalog_json_and_sends_examples_only_to_the_matching_target(self) -> None:
        datasets = {
            "train": FashionDataset(
                "polyvore", "train", [Outfit("1", ("10",), "Preppy Grunge")],
                {"10": Garment("10", "Combat boots")},
            ),
            "validation": FashionDataset("polyvore", "validation", [Outfit("2", (), "Summer look")], {}),
            "test": FashionDataset("polyvore", "test", [Outfit("3", (), "Office look")], {}),
        }

        def decide(state, questions):
            field = next(iter(questions))
            choice = {"season": "summer", "style": "grunge"}.get(field, "unknown")
            return {"answers": {field: {"type": "choice", "choice": choice}}}

        with TemporaryDirectory() as directory:
            examples = Path(directory) / "examples.json"
            examples.write_text(
                '[{"target":"style","outfit_id":"1","label":"grunge",'
                '"image":"data:image/jpeg;base64,/9j/2Q=="},'
                '{"target":"occasion","outfit_id":"1","label":null}]',
                encoding="utf-8",
            )
            output = Path(directory) / "classifications.json"
            arguments = [
                "classification", "--examples", str(examples), "--output", str(output), "--no-images",
            ]
            with patch("sys.argv", arguments), patch("classification.__main__.OpenRouterLDM") as router, patch(
                "classification.__main__.load_dataset",
                side_effect=lambda source, normalizer: datasets[source.split],
            ):
                router.return_value.decide.side_effect = decide
                main()

            self.assertEqual(
                json.loads(output.read_text(encoding="utf-8")),
                [
                    {"outfit_id": outfit_id, "occasion": None, "season": "summer", "style": "grunge"}
                    for outfit_id in ("1", "2", "3")
                ],
            )

        calls = router.return_value.decide.call_args_list
        self.assertEqual(len(calls), 9)
        self.assertTrue(all("examples" not in call.args[0] for call in calls[:3]))
        self.assertEqual(calls[3].args[0]["examples"][0]["labels"], {"occasion": "unknown"})
        self.assertNotIn("examples", calls[4].args[0])
        style_example = calls[5].args[0]["examples"][0]
        self.assertEqual(style_example["labels"], {"style": "grunge"})
        self.assertEqual(style_example["outfit"]["garments"][0]["title"], "Combat boots")

    def test_keeps_previous_output_when_classification_fails(self) -> None:
        def results():
            yield OutfitClassification("1", None, None, "grunge")
            raise ValueError("Model failed.")

        with TemporaryDirectory() as directory:
            output = Path(directory) / "classifications.json"
            output.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Model failed"):
                _write_classifications(output, results())
            self.assertEqual(output.read_text(encoding="utf-8"), "[]")
            self.assertEqual(list(Path(directory).iterdir()), [output])
