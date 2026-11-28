import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError

from model import LDM
from model.openrouter import OpenRouterLDM


class OpenRouterLDMTest(unittest.TestCase):
    def test_reads_base_url_and_token_from_env_file(self) -> None:
        questions = {"grunge": {"type": "noul", "instructions": "Is the outfit grunge?"}}
        with TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text(
                'OPENROUTER_BASE_URL="https://router.example/api/"\n'
                "OPENROUTER_API_KEY=file-key\n",
                encoding="utf-8",
            )
            with patch.dict("os.environ", {}, clear=True), patch("model.openrouter._ENV_FILE", env_file):
                model = OpenRouterLDM("typesafe/jev-1.14")
                with patch("model.openrouter.urlopen", return_value=io.BytesIO(b'{"answers":{}}')) as http:
                    model.decide("Preppy Grunge", questions)

        request = http.call_args.args[0]
        self.assertEqual(request.full_url, "https://router.example/api/alpha/decisions")
        self.assertEqual(request.get_header("Authorization"), "Bearer file-key")

    def test_decide_sends_model_and_multimodal_state_and_preserves_usage(self) -> None:
        model_name = "typesafe/jev-1.13"
        state = [
            {"type": "text", "text": "Outfit: Preppy Grunge"},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64,AA=="}},
        ]
        questions = {
            "grunge": {"type": "noul", "instructions": "Is the outfit grunge?"},
            "season": {
                "type": "choice",
                "instructions": "Which season is the outfit intended for?",
                "criteria": {"winter": "Winter", "unknown": "Unclear season"},
            },
        }
        response = {
            "answers": {
                "grunge": {"type": "noul", "noul": 0.91},
                "season": {"type": "choice", "choice": "unknown"},
            },
            "usage": {"input_tokens": 120, "cost": 0.00000504},
        }

        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-key"}):
            model: LDM = OpenRouterLDM(model_name)
        response_body = io.BytesIO(json.dumps(response).encode("utf-8"))
        with patch("model.openrouter.urlopen", return_value=response_body) as open_request:
            self.assertEqual(model.decide(state, questions), response)

        request = open_request.call_args.args[0]
        self.assertEqual(request.full_url, "https://openrouter.ai/api/alpha/decisions")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
        self.assertEqual(request.get_header("Content-type"), "application/json")
        self.assertEqual(
            json.loads(request.data),
            {"model": model_name, "state": state, "questions": questions},
        )

    def test_decide_rejects_a_response_without_answers(self) -> None:
        model = OpenRouterLDM("typesafe/jev-1.14", api_key="test-key")
        questions = {"grunge": {"type": "noul", "instructions": "Is the outfit grunge?"}}
        with patch("model.openrouter.urlopen", return_value=io.BytesIO(b"{}")):
            with self.assertRaisesRegex(ValueError, "invalid Decisions response"):
                model.decide("Preppy Grunge", questions)

    def test_decide_reports_openrouter_error_details(self) -> None:
        model = OpenRouterLDM("typesafe/jev-1.14", api_key="test-key")
        questions = {"grunge": {"type": "noul", "instructions": "Is the outfit grunge?"}}
        error = HTTPError(
            "https://openrouter.ai/api/alpha/decisions", 400, "Bad Request", {},
            io.BytesIO(b'{"error":{"message":"Invalid image dimensions."}}'),
        )
        with patch("model.openrouter.urlopen", side_effect=error):
            with self.assertRaisesRegex(RuntimeError, "OpenRouter Decisions HTTP 400: Invalid image dimensions"):
                model.decide("Preppy Grunge", questions)
