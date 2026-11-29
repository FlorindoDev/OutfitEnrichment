import json
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Literal, TypedDict, TypeVar
from zipfile import ZipFile

from huggingface_hub import hf_hub_download

from .models import FashionDataset, Garment, ImageReader, Outfit

_REPO_ID = "Stylique/Polyvore"
_REVISION = "15d6c58de0c2a2040297558ede70b2d2f7a070ed"
_GARMENTS_FILE = "polyvore_item_metadata.json"
_TITLES_FILE = "polyvore_outfit_titles.json"
_IMAGES_FILE = "images.zip"
_SPLIT_FILES = {"train": "train.json", "validation": "valid.json", "test": "test.json"}


class _GarmentReference(TypedDict):
    item_id: str
    index: int


class _OutfitRecord(TypedDict):
    set_id: str
    items: list[_GarmentReference]


class _Metadata(TypedDict, total=False):
    title: str | None
    url_name: str | None
    description: str | None
    semantic_category: str | None


@dataclass(frozen=True)
class PolyvoreRaw:
    split: str
    variant: str
    outfits: list[_OutfitRecord]
    garment_metadata: dict[str, _Metadata]
    outfit_metadata: dict[str, _Metadata]
    image_archive: Path | None


@dataclass(frozen=True)
class PolyvoreSource:
    root: Path = Path(".datasets/polyvore")
    variant: Literal["nondisjoint", "disjoint"] = "nondisjoint"
    split: Literal["train", "validation", "test"] = "train"
    include_images: bool = True

    def __post_init__(self) -> None:
        if self.variant not in ("nondisjoint", "disjoint"):
            raise ValueError(f"Unknown Polyvore variant: {self.variant!r}")
        if self.split not in _SPLIT_FILES:
            raise ValueError(f"Unknown Polyvore split: {self.split!r}")

    @property
    def _outfits_file(self) -> str:
        return f"{self.variant}/{_SPLIT_FILES[self.split]}"

    def download(self) -> None:
        filenames = [self._outfits_file, _GARMENTS_FILE, _TITLES_FILE]
        if self.include_images:
            filenames.append(_IMAGES_FILE)

        for filename in filenames:
            if not (self.root / filename).is_file():
                hf_hub_download(
                    repo_id=_REPO_ID,
                    repo_type="dataset",
                    revision=_REVISION,
                    filename=filename,
                    local_dir=self.root,
                    token=False,
                )

    def read(self) -> PolyvoreRaw:
        image_archive = (self.root / _IMAGES_FILE).resolve() if self.include_images else None
        return PolyvoreRaw(
            split=self.split,
            variant=self.variant,
            outfits=_read_json(self.root / self._outfits_file, list),
            garment_metadata=_read_json(self.root / _GARMENTS_FILE, dict),
            outfit_metadata=_read_json(self.root / _TITLES_FILE, dict),
            image_archive=image_archive,
        )


class PolyvoreNormalizer:
    def normalize(self, raw: PolyvoreRaw) -> FashionDataset:
        outfits = []
        garments: dict[str, Garment] = {}

        for record in raw.outfits:
            outfit_id = record["set_id"]
            items = sorted(record["items"], key=lambda item: item["index"])
            garment_ids = tuple(item["item_id"] for item in items)
            outfit_metadata = raw.outfit_metadata.get(outfit_id)
            metadata = outfit_metadata or {}
            outfits.append(
                Outfit(
                    id=outfit_id,
                    garment_ids=garment_ids,
                    title=_text(metadata.get("title")) or _text(metadata.get("url_name")),
                    description=_text(metadata.get("description")),
                    metadata=outfit_metadata,
                    source_record=record,
                )
            )

            for garment_id in garment_ids:
                if garment_id not in garments:
                    garment_metadata = raw.garment_metadata.get(garment_id)
                    metadata = garment_metadata or {}
                    garments[garment_id] = Garment(
                        id=garment_id,
                        title=_text(metadata.get("title")) or _text(metadata.get("url_name")),
                        description=_text(metadata.get("description")),
                        category=_text(metadata.get("semantic_category")),
                        metadata=garment_metadata,
                    )

        return FashionDataset(
            source="polyvore",
            split=raw.split,
            outfits=outfits,
            garments=garments,
            variant=raw.variant,
            open_images=partial(_open_images, raw.image_archive) if raw.image_archive else None,
        )


JsonContainer = TypeVar("JsonContainer", list, dict)


def _read_json(path: Path, expected_type: type[JsonContainer]) -> JsonContainer:
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, expected_type):
        raise ValueError(f"Expected a JSON {expected_type.__name__} in {path}")
    return data


def _text(value: str | None) -> str | None:
    return (value or "").strip() or None


@contextmanager
def _open_images(archive: Path) -> Iterator[ImageReader]:
    with ZipFile(archive) as images:
        def read_image(garment_id: str) -> bytes | None:
            try:
                return images.read(f"images/{garment_id}.jpg")
            except KeyError:
                return None

        yield read_image
