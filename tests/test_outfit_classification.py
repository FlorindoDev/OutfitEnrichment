import io
import json
import unittest
from contextlib import contextmanager
from unittest.mock import Mock, patch

from classification import OutfitClassification, classify_outfits
from data import FashionDataset, Garment, Outfit
from model.openrouter import OpenRouterLDM


class OutfitClassificationTest(unittest.TestCase):
    def test_sends_three_choice_requests_with_the_same_outfit_and_examples(self) -> None:
        @contextmanager
        def open_images():
            yield {"10": b"\xff\xd8\xff\xd9"}.get

        dataset = FashionDataset(
            source="polyvore",
            split="test",
            outfits=[Outfit("1", ("10", "20"), "Preppy Grunge")],
            garments={"10": Garment("10", "Combat boots"), "20": Garment("20", "Skirt")},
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
        self.assertEqual(text["target_outfit"]["title"], "Preppy Grunge")
        self.assertEqual([garment["id"] for garment in text["target_outfit"]["garments"]], ["10", "20"])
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
