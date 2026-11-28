import json
from base64 import b64decode
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from data import FashionDataset

from .outfits import outfit_metadata
from .taxonomy import OUTFIT_QUESTIONS


def load_examples(
    path: Path,
    datasets: Iterable[FashionDataset],
    *,
    include_images: bool = True,
) -> dict[str, list[dict[str, Any]]]:
    """Resolve annotated outfit IDs and group the examples by target field."""
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list):
        raise ValueError("The examples JSON must contain an array.")

    outfits = {outfit.id: (dataset, outfit) for dataset in datasets for outfit in dataset.outfits}
    examples: dict[str, list[dict[str, Any]]] = {}
    seen: set[tuple[str, str]] = set()
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or not {"target", "outfit_id", "label"} <= row.keys():
            raise ValueError(f"Example {index} requires target, outfit_id and label.")
        target, outfit_id, label = row["target"], row["outfit_id"], row["label"]
        if not isinstance(target, str) or target not in OUTFIT_QUESTIONS:
            raise ValueError(f"Invalid target in example {index}.")
        if not isinstance(outfit_id, str) or outfit_id not in outfits:
            raise ValueError(f"Outfit {outfit_id!r} in example {index} was not found in Polyvore.")
        choice = "unknown" if label is None else label
        if not isinstance(choice, str) or choice not in OUTFIT_QUESTIONS[target]["criteria"]:
            raise ValueError(f"Invalid {target} label in example {index}.")
        if (target, outfit_id) in seen:
            raise ValueError(f"Duplicate {target} example for outfit {outfit_id!r}.")
        seen.add((target, outfit_id))

        dataset, outfit = outfits[outfit_id]
        example = {
            "outfit_id": outfit_id,
            "outfit": outfit_metadata(dataset, outfit),
            "labels": {target: choice},
        }
        if include_images and "image" in row:
            example["image"] = _image_url(row["image"], index)
        examples.setdefault(target, []).append(example)
    return examples


def _image_url(value: Any, index: int) -> str:
    if isinstance(value, str):
        header, _, encoded = value.partition(",")
        signatures = {
            "data:image/jpeg;base64": b"\xff\xd8",
            "data:image/png;base64": b"\x89PNG\r\n\x1a\n",
        }
        signature = signatures.get(header)
        if signature is not None:
            try:
                if b64decode(encoded, validate=True).startswith(signature):
                    return value
            except ValueError:
                pass
    raise ValueError(f"Invalid image in example {index}. Expected a JPEG or PNG Base64 data URL.")
