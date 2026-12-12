"""Offline migration, image selection and museum attribution regression tests."""

from io import BytesIO
import os
import sqlite3
import tempfile
from pathlib import Path
from PIL import Image

with tempfile.TemporaryDirectory() as home:
    os.environ["WALL_HOME"] = home
    with sqlite3.connect(Path(home) / "catalog.db") as db:
        db.executescript("""
           CREATE TABLE sources(url primary key,artist,js default 0);
           CREATE TABLE settings(key primary key,val);
           CREATE TABLE images(url primary key,source,artist,w,h,status,file,hash,flag default "",stamp default current_timestamp);
           INSERT INTO settings VALUES ('init',1);
           INSERT INTO sources VALUES('https://example.org','Example Photographer',0);
           INSERT INTO images VALUES('photo','https://example.org','Example Photographer',3840,2160,'accepted','photo.jpeg','','star','timestamp');
        """)
    import sync

    sync.migrate_themes()
    (sync.lib / "photo.jpeg").touch()
    photo = sync.rotation_pool(["Other", "Example Photographer"])[0]
    assert photo["flag"] == "star"
    assert sync.q("select count(*) from sources").fetchone()[0] == 1
    sync.add_monet_sources()
    sync.add_monet_sources()
    assert sync.q("select count(*) from sources").fetchone()[0] == 1 + len(sync.MUSEUMS)
    src = next(iter(sync.MUSEUMS))
    item = sync.MUSEUMS[src][0]
    image = BytesIO()
    Image.new("RGB", (2160, 3840)).save(image, "JPEG")
    path = Path(home) / "art.jpg"
    path.write_bytes(image.getvalue())
    record = sync.q("select * from sources where url=?", (src,)).fetchone()
    assert record["artist"] == "Claude Monet"
    sync.collect(record, {item["url"]: path})
    assert len(sync.rotation_pool([])) == 2
    work = sync.rotation_pool(["Art", "Claude Monet"])[0]
    assert work["title"] == item["title"] and work["institution"] == item["institution"]
    assert work["source"] == item["source"] and work["origin"] == src
    sync.q("update images set flag='blocked' where category='Art'")
    sync.collect(record, {item["url"]: path})
    assert len(sync.rotation_pool(["Art"])) == 0
    assert len(sync.rotation_pool([])) == 1
    print("Theme tests passed")
