"""Serve the Polyvore example page and the locally available outfits."""

import json
import re
from contextlib import nullcontext
from dataclasses import asdict, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from data.models import FashionDataset, ImageReader
from data.polyvore import PolyvoreNormalizer, PolyvoreSource

_MODULE_DIR = Path(__file__).resolve().parent
_ROOT = _MODULE_DIR.parent
_PORT = 8765


def _load_catalog(root: Path) -> FashionDataset:
    raw = None
    outfits = {}
    for variant in ("nondisjoint", "disjoint"):
        for split, filename in (("train", "train.json"), ("validation", "valid.json"), ("test", "test.json")):
            path = root / variant / filename
            if not path.is_file():
                continue
            if raw is None:
                raw = PolyvoreSource(
                    root=root, variant=variant, split=split, include_images=(root / "images.zip").is_file()
                ).read()
                records = raw.outfits
            else:
                records = json.loads(path.read_bytes())
            for record in records:
                outfits.setdefault(record["set_id"], record)

    if raw is None:
        raise FileNotFoundError(f"No Polyvore splits found in {root}.")
    return PolyvoreNormalizer().normalize(replace(raw, outfits=list(outfits.values())))


def _viewer_handler(catalog: FashionDataset, read_image: ImageReader | None):
    outfits = {outfit.id: outfit for outfit in catalog.outfits}
    page = _MODULE_DIR / "polyvore-esempio.html"
    files = {
        "/": (page, "text/html"),
        "/polyvore-esempio.html": (page, "text/html"),
        "/polyvore-viewer.js": (_MODULE_DIR / "polyvore-viewer.js", "text/javascript"),
        "/classifications.json": (_ROOT / "classifications.json", "application/json"),
        "/data/README.md": (_ROOT / "data" / "README.md", "text/plain"),
    }

    class ViewerHandler(BaseHTTPRequestHandler):
        def _send(self, body: bytes, content_type: str) -> None:
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path = urlsplit(self.path).path
            if path in files:
                file_path, content_type = files[path]
                try:
                    body = file_path.read_bytes()
                except FileNotFoundError:
                    self.send_error(404)
                    return
                self._send(body, f"{content_type}; charset=utf-8")
                return

            match = re.fullmatch(r"/api/(outfits|images)/([0-9]+)", path)
            if match:
                resource, item_id = match.groups()
                if resource == "outfits" and item_id in outfits:
                    outfit = outfits[item_id]
                    garments = [
                        {
                            **asdict(catalog.garments[garment_id]),
                            "image_url": f"/api/images/{garment_id}" if read_image else None,
                        }
                        for garment_id in outfit.garment_ids
                    ]
                    body = json.dumps({**asdict(outfit), "garments": garments}).encode("utf-8")
                    self._send(body, "application/json; charset=utf-8")
                    return
                if resource == "images" and read_image and item_id in catalog.garments:
                    photo = read_image(item_id)
                    if photo and photo.startswith(b"\xff\xd8"):
                        self._send(photo, "image/jpeg")
                        return
                    if photo and photo.startswith(b"\x89PNG\r\n\x1a\n"):
                        self._send(photo, "image/png")
                        return
            self.send_error(404)

    return ViewerHandler


def main() -> None:
    catalog = _load_catalog(_ROOT / ".datasets" / "polyvore")
    images = catalog.open_images() if catalog.open_images else nullcontext()
    with images as read_image:
        with ThreadingHTTPServer(("127.0.0.1", _PORT), _viewer_handler(catalog, read_image)) as server:
            print(f"http://127.0.0.1:{_PORT}/#classificazioni", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
