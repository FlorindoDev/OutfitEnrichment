import json
from base64 import b64encode
from collections.abc import Generator, Mapping, Sequence
from contextlib import nullcontext
from dataclasses import dataclass
from typing import Any

from data import FashionDataset, Outfit
from data.models import ImageReader
from model import LDM
from model.contracts import DecisionState

from .taxonomy import OUTFIT_QUESTIONS

TargetExamples = Mapping[str, Sequence[dict[str, Any]]]


@dataclass(frozen=True)
class OutfitClassification:
    outfit_id: str
    occasion: str | None
    season: str | None
    style: str | None


def classify_outfits(
    dataset: FashionDataset,
    model: LDM,
    *,
    examples: Sequence[dict[str, Any]] | TargetExamples = (),
) -> Generator[OutfitClassification, None, None]:
    """Yield one classification per outfit using three separate decision calls."""
    images = dataset.open_images() if dataset.open_images is not None else nullcontext()
    with images as read_image:
        for outfit in dataset.outfits:
            target = outfit_metadata(dataset, outfit)
            photos = _photo_parts(outfit, read_image) if read_image is not None else []
            labels: dict[str, str | None] = {}
            for field, question in OUTFIT_QUESTIONS.items():
                candidates = examples.get(field, ()) if isinstance(examples, Mapping) else examples
                state = _question_state(target, photos, candidates, outfit.id)
                result = model.decide(state, {field: question})
                answers = result.get("answers")
                answer = answers.get(field) if isinstance(answers, dict) else None
                if not isinstance(answer, dict) or answer.get("type") != "choice":
                    raise ValueError(f"Missing choice answer for {field} in outfit {outfit.id!r}.")

                choice = answer.get("choice")
                if not isinstance(choice, str) or choice not in question["criteria"]:
                    raise ValueError(f"Invalid choice for {field} in outfit {outfit.id!r}.")
                labels[field] = None if choice == "unknown" else choice

            yield OutfitClassification(
                outfit_id=outfit.id,
                occasion=labels["occasion"],
                season=labels["season"],
                style=labels["style"],
            )


def outfit_metadata(dataset: FashionDataset, outfit: Outfit) -> dict[str, Any]:
    garments = (dataset.garments[item_id] for item_id in outfit.garment_ids)
    return {
        "title": outfit.title,
        "description": outfit.description,
        "garments": [
            {
                "id": garment.id,
                "title": garment.title,
                "description": garment.description,
                "category": garment.category,
            }
            for garment in garments
        ],
    }


def _question_state(
    target: dict[str, Any],
    photos: list[dict[str, Any]],
    examples: Sequence[dict[str, Any]],
    outfit_id: str,
) -> DecisionState:
    state: dict[str, Any] = {"target_outfit": target}
    selected = [example for example in examples if example.get("outfit_id") != outfit_id]
    example_photos = []
    if selected:
        state["examples"] = []
        for example in selected:
            metadata = example.copy()
            image = metadata.pop("image", None)
            state["examples"].append(metadata)
            if image:
                example_photos.extend([
                    {"type": "text", "text": f"Photo grid of example outfit {example['outfit_id']}"},
                    {"type": "image_url", "image_url": {"url": image}},
                ])
    if photos or example_photos:
        return [
            {"type": "text", "text": json.dumps(state, ensure_ascii=False)},
            *example_photos,
            *photos,
        ]
    return state


def _photo_parts(outfit: Outfit, read_image: ImageReader) -> list[dict[str, Any]]:
    parts: list[dict[str, Any]] = []
    for item_id in outfit.garment_ids:
        image = read_image(item_id)
        if not image:
            continue
        if image.startswith(b"\xff\xd8"):
            media_type = "image/jpeg"
        elif image.startswith(b"\x89PNG\r\n\x1a\n"):
            media_type = "image/png"
        else:
            raise ValueError(f"Expected a JPEG or PNG image for garment {item_id!r}.")

        url = f"data:{media_type};base64,{b64encode(image).decode('ascii')}"
        parts.extend([
            {"type": "text", "text": f"Photo of target garment {item_id}"},
            {"type": "image_url", "image_url": {"url": url}},
        ])
    return parts
