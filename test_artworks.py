"""Validate public catalogue records and exercise the importer offline."""
import hashlib
import json
import os
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image

with tempfile.TemporaryDirectory() as home:
    os.environ["WALL_HOME"] = home
    import sync

    entries = json.loads(Path(__file__).with_name("artworks.json").read_text())
    assert len(entries) == len(sync.ARTWORKS) > 0
    assert len({a["sha256"] for a in entries}) == len(entries)
    hosts = {
        "clevelandart.org": "openaccess-cdn.clevelandart.org",
        "www.metmuseum.org": "images.metmuseum.org",
        "www.nga.gov": "api.nga.gov",
        "commons.wikimedia.org": "upload.wikimedia.org",
    }
    for work in entries:
        record, original = (urlsplit(work[k]) for k in ("source", "url"))
        assert record.scheme == original.scheme == "https"
        assert hosts[record.netloc] == original.netloc
        assert work["artist"] and work["title"]
        assert work["rights"] in {"CC0", "Public domain"}
        assert len(bytes.fromhex(work["sha256"])) == 32
        short, long = sorted((work["width"], work["height"]))
        assert short >= 2160 and long >= 3840 and short * long <= 80000000
    assert not sync.q("select count(*) from sources").fetchone()[0]
    original = entries[0]
    source, url = original["source"], original["url"]
    path = Path(home) / "sample.png"
    Image.new("RGB", (3840, 2160)).save(path)
    row = (source, "", 0, "Other")
    sync.collect(row, {url: path})
    assert not sync.q("select file from images").fetchone()[0]
    sync.ARTWORKS[source]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    sync.collect(row, {url: path})
    image = sync.q("select * from images").fetchone()
    assert image["status"] == "accepted"
    for field in ("source", "category", "artist", "title", "rights"):
        assert image[field] == original[field]
    print("Artwork catalogue and file integrity checks passed")
