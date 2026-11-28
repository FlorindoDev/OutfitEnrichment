from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass

ImageReader = Callable[[str], bytes | None]


@dataclass(frozen=True)
class Garment:
    id: str
    title: str | None = None
    description: str | None = None
    category: str | None = None


@dataclass(frozen=True)
class Outfit:
    id: str
    garment_ids: tuple[str, ...]
    title: str | None = None
    description: str | None = None


@dataclass(frozen=True)
class FashionDataset:
    source: str
    split: str
    outfits: list[Outfit]
    garments: dict[str, Garment]
    variant: str | None = None
    open_images: Callable[[], AbstractContextManager[ImageReader]] | None = None
