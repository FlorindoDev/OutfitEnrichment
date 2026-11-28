import argparse
import json
import sys
from collections.abc import Iterable, Iterator
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import NamedTemporaryFile

from data import load_dataset
from data.polyvore import PolyvoreNormalizer, PolyvoreSource
from model.openrouter import OpenRouterLDM

from .examples import load_examples
from .outfits import OutfitClassification, classify_outfits

_SPLITS = ("train", "validation", "test")


def _report_progress(
    results: Iterable[OutfitClassification], total: int
) -> Iterator[OutfitClassification]:
    for count, result in enumerate(results, start=1):
        if count % 10 == 0:
            print(f"Classificati {count}/{total} outfit", file=sys.stderr, flush=True)
        yield result


def _write_classifications(path: Path, results: Iterable[OutfitClassification]) -> None:
    temporary = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    temporary_path = Path(temporary.name)
    try:
        with temporary:
            json.dump([asdict(result) for result in results], temporary, ensure_ascii=False, indent=2)
            temporary.write("\n")
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Classify Polyvore outfits with Jev.")
    parser.add_argument("--output", type=Path, default=Path("classifications.json"))
    parser.add_argument("--examples", type=Path)
    parser.add_argument("--split", choices=("all", *_SPLITS), default="all")
    parser.add_argument("--limit", type=int, metavar="N", help="Classify at most N outfits.")
    parser.add_argument("--variant", choices=("nondisjoint", "disjoint"), default="nondisjoint")
    parser.add_argument("--model", default="typesafe/jev-1.14")
    parser.add_argument("--no-images", action="store_true")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be a positive integer.")
    if args.examples and args.examples.resolve() == args.output.resolve():
        parser.error("--examples and --output must use different files.")

    model = OpenRouterLDM(args.model)
    splits = _SPLITS if args.split == "all" or args.examples else (args.split,)
    datasets = {
        split: load_dataset(
            PolyvoreSource(
                split=split,
                variant=args.variant,
                include_images=not args.no_images and args.split in ("all", split),
            ),
            PolyvoreNormalizer(),
        )
        for split in splits
    }
    examples = (
        load_examples(args.examples, datasets.values(), include_images=not args.no_images)
        if args.examples else ()
    )
    if args.split == "all":
        dataset = replace(
            datasets["train"],
            split="all",
            outfits=list({outfit.id: outfit for data in datasets.values() for outfit in data.outfits}.values()),
            garments={item_id: item for data in datasets.values() for item_id, item in data.garments.items()},
        )
    else:
        dataset = datasets[args.split]

    if args.limit is not None:
        dataset = replace(dataset, outfits=dataset.outfits[:args.limit])

    results = classify_outfits(dataset, model, examples=examples)
    _write_classifications(args.output, _report_progress(results, len(dataset.outfits)))


if __name__ == "__main__":
    main()
