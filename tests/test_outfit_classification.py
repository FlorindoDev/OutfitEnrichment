import io
import json
import unittest
from base64 import b64decode, b64encode
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from PIL import Image

from classification import OutfitClassification, classify_outfits
from classification.examples import load_examples
from data import FashionDataset, Garment, Outfit
from model.openrouter import OpenRouterLDM


class OutfitClassificationTest(unittest.TestCase):
    def test_sends_example_image_only_for_its_field(self) -> None:
        dataset = FashionDataset("polyvore", "test", [Outfit("1", (), "New outfit")], {})
        annotated = FashionDataset("polyvore", "train", [Outfit("2", (), "Grunge")], {})
        with io.BytesIO() as photo:
            Image.new("RGB", (528, 176), "black").save(photo, format="JPEG")
            image = f"data:image/jpeg;base64,{b64encode(photo.getvalue()).decode('ascii')}"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "examples.json"
            path.write_text(json.dumps([
                {"target": "style", "outfit_id": "2", "label": "grunge", "image": image}
            ]), encoding="utf-8")
            examples = load_examples(path, [annotated])

        model = Mock(spec=OpenRouterLDM)
        model.decide.side_effect = [
            {"answers": {"occasion": {"type": "choice", "choice": "unknown"}}},
            {"answers": {"season": {"type": "choice", "choice": "unknown"}}},
            {"answers": {"style": {"type": "choice", "choice": "grunge"}}},
        ]
        self.assertEqual(
            list(classify_outfits(dataset, model, examples=examples)),
            [OutfitClassification("1", None, None, "grunge")],
        )

        calls = model.decide.call_args_list
        self.assertNotIn("examples", calls[0].args[0])
        self.assertNotIn("examples", calls[1].args[0])
        style_state = calls[2].args[0]
        example = json.loads(style_state[0]["text"])["examples"][0]
        self.assertEqual(example["labels"], {"style": "grunge"})
        self.assertNotIn("image", example)
        self.assertEqual(style_state[1]["text"], "Photo grid of example outfit 2")
        header, encoded = style_state[2]["image_url"]["url"].split(",", 1)
        self.assertEqual(header, "data:image/jpeg;base64")
        with Image.open(io.BytesIO(b64decode(encoded))) as padded:
            self.assertEqual(padded.size, (528, 280))
            self.assertEqual(padded.getpixel((264, 0)), (255, 255, 255))
            self.assertEqual(padded.getpixel((264, 140)), (0, 0, 0))

    def test_sends_three_choice_requests_with_the_same_outfit_and_examples(self) -> None:
        @contextmanager
        def open_images():
            yield {"10": b"\xff\xd8\xff\xd9"}.get

        dataset = FashionDataset(
            source="polyvore",
            split="test",
            outfits=[Outfit("1", ("10", "20"), "Preppy Grunge", metadata={"url_name": "90s grunge"})],
            garments={
                "10": Garment("10", "Combat boots", metadata={"related": ["Lace-up boots"]}),
                "20": Garment("20", "Skirt"),
            },
            open_images=open_images,
        )
        examples = [{"outfit": {"title": "Summer holiday"}, "labels": {"season": "summer"}}]
        expected = {"occasion": "unknown", "season": "unknown", "style": "grunge"}
        responses = [
            io.BytesIO(json.dumps({
                "answers": {field: {"type": "choice", "choice": choice}}
            }).encode("utf-8"))
            for field, choice in expected.items()
        ]
        model = OpenRouterLDM("typesafe/jev-1.14", api_key="test-key")

        with patch("model.openrouter.urlopen", side_effect=responses) as open_request:
            self.assertEqual(
                list(classify_outfits(dataset, model, examples=examples)),
                [OutfitClassification("1", None, None, "grunge")],
            )

        self.assertEqual(open_request.call_count, 3)
        payloads = [json.loads(call.args[0].data) for call in open_request.call_args_list]
        state = payloads[0]["state"]
        for payload, field in zip(payloads, expected):
            self.assertEqual(payload["model"], "typesafe/jev-1.14")
            self.assertEqual(payload["state"], state)
            self.assertEqual(list(payload["questions"]), [field])
            question = payload["questions"][field]
            self.assertEqual(question["type"], "choice")
            self.assertIn(expected[field], question["criteria"])

        text = json.loads(state[0]["text"])
        self.assertEqual(text["examples"], examples)
        self.assertEqual(text["target_outfit"], {
            "title": "Preppy Grunge",
            "description": None,
            "garments": [
                {"id": "10", "title": "Combat boots", "description": None, "category": None},
                {"id": "20", "title": "Skirt", "description": None, "category": None},
            ],
        })
        self.assertEqual(state[1]["text"], "Photo of target garment 10")
        self.assertEqual(state[2]["image_url"]["url"], "data:image/jpeg;base64,/9j/2Q==")
        self.assertEqual(len(state), 3)

    def test_rejects_answer_outside_taxonomy(self) -> None:
        dataset = FashionDataset("polyvore", "test", [Outfit("1", (), "Look")], {})
        model = Mock(spec=OpenRouterLDM)
        model.decide.return_value = {
            "answers": {"occasion": {"type": "choice", "choice": "unexpected"}}
        }

        with self.assertRaisesRegex(ValueError, "Invalid choice for occasion in outfit '1'"):
            list(classify_outfits(dataset, model))

        model.decide.assert_called_once()
