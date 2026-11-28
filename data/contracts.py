from typing import Protocol, TypeVar

from .models import FashionDataset

Raw = TypeVar("Raw")
RawOutput = TypeVar("RawOutput", covariant=True)
RawInput = TypeVar("RawInput", contravariant=True)


class DatasetSource(Protocol[RawOutput]):
    def download(self) -> None:
        """Ensure the required source files are available locally."""
        ...

    def read(self) -> RawOutput:
        """Read the local files into the source's native data format."""
        ...


class DatasetNormalizer(Protocol[RawInput]):
    def normalize(self, raw: RawInput) -> FashionDataset:
        """Map source records to the common format."""
        ...


def load_dataset(source: DatasetSource[Raw], normalizer: DatasetNormalizer[Raw]) -> FashionDataset:
    source.download()
    return normalizer.normalize(source.read())
