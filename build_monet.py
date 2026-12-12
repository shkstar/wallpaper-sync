"""Build a small, auditable list of public museum images from official catalogues."""

import csv
import json
from pathlib import Path

CACHE = Path("stage/monet")
NGA = "https://github.com/NationalGalleryOfArt/opendata"
CMA = "https://openaccess-api.clevelandart.org/api/artworks/?artists=Claude%20Monet&has_image=1&cc0=1&limit=100"


def nga():
    csv.field_size_limit(1000000)
    with (CACHE / "objects.csv").open(newline="") as f:
        works = {
            r["objectid"]: r
            for r in csv.DictReader(f)
            if r["attribution"] == "Claude Monet" and r["classification"] == "Painting"
        }
    with (CACHE / "published_images.csv").open(newline="") as f:
        for pic in csv.DictReader(f):
            key = pic["depictstmsobjectid"]
            if (
                key not in works
                or pic["openaccess"] != "1"
                or pic["viewtype"] != "primary"
            ):
                continue
            obj = works[key]
            assert pic["iiifurl"].startswith("https://api.nga.gov/iiif/")
            size = "6000," if key == "61378" else "full"
            yield dict(
                url=pic["iiifurl"] + f"/full/{size}/0/default.jpg",
                source=f"https://www.nga.gov/collection/art-object-page.{key}.html",
                title=obj["title"],
                year=obj["displaydate"],
                credit=obj["creditline"],
                institution="National Gallery of Art, Washington",
                rights="Open Access",
                accession=obj["accessionnum"],
            )


def cleveland():
    for r in json.loads((CACHE / "cma.json").read_text())["data"]:
        if (
            r["share_license_status"] != "CC0"
            or r["type"] != "Painting"
            or not any(
                c["description"].startswith("Claude Monet (") for c in r["creators"]
            )
        ):
            continue
        for size in ("full", "print"):
            im = r["images"].get(size)
            if (
                im
                and int(im["filesize"]) <= 70000000
                and int(im["width"]) * int(im["height"]) <= 80000000
            ):
                yield dict(
                    url=im["url"],
                    source=r["url"],
                    title=r["title"],
                    year=r["creation_date"],
                    credit=r["creditline"],
                    institution="Cleveland Museum of Art",
                    rights="CC0",
                    accession=r["accession_number"],
                )
                break


if __name__ == "__main__":
    import sys

    if "--download" in sys.argv:
        import os

        os.environ["WALL_HOME"] = str(CACHE)
        import sync

        for name in ("objects.csv", "published_images.csv", "cma.json"):
            url = (
                CMA
                if name == "cma.json"
                else "https://raw.githubusercontent.com/NationalGalleryOfArt/opendata/main/data/"
                + name
            )
            data, _ = sync.fetch(url, limit=175000000)
            (CACHE / name).write_bytes(data)
    sources = {NGA: list(nga()), CMA: list(cleveland())}
    Path("monet.json").write_text(
        json.dumps(sources, ensure_ascii=False, indent=2) + "\n"
    )
