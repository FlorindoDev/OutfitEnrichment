import json
from base64 import b64decode, b64encode
from collections.abc import Iterable
from io import BytesIO
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from data import FashionDataset

from .outfits import outfit_metadata
from .taxonomy import OUTFIT_QUESTIONS

_MIN_IMAGE_SIDE = 280
_MAX_IMAGE_SIDE = 1568
_IMAGE_FORMATS = {"data:image/jpeg;base64": "JPEG", "data:image/png;base64": "PNG"}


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
    message = f"Invalid image in example {index}. Expected a still JPEG or PNG Base64 data URL."
    if not isinstance(value, str):
        raise ValueError(message)
    header, _, encoded = value.partition(",")
    image_format = _IMAGE_FORMATS.get(header)
    if image_format is None:
        raise ValueError(message)

    try:
        with Image.open(BytesIO(b64decode(encoded, validate=True)), formats=[image_format]) as image:
            if getattr(image, "is_animated", False):
                raise ValueError(message)
            if min(image.size) >= _MIN_IMAGE_SIDE and max(image.size) <= _MAX_IMAGE_SIDE:
                image.load()
                return value

            image.thumbnail((_MAX_IMAGE_SIDE, _MAX_IMAGE_SIDE))
            horizontal = max(0, _MIN_IMAGE_SIDE - image.width)
            vertical = max(0, _MIN_IMAGE_SIDE - image.height)
            left, top = horizontal // 2, vertical // 2
            border = (left, top, horizontal - left, vertical - top)
            mode = "RGB" if image_format == "JPEG" else "RGBA"
            padded = ImageOps.expand(image.convert(mode), border=border, fill="white")
            with BytesIO() as output:
                padded.save(output, format=image_format)
                return f"{header},{b64encode(output.getvalue()).decode('ascii')}"
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise ValueError(message) from error
