"""Check multilingual metadata and migrate edits in an isolated catalogue."""

import os
import sqlite3
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    os.environ["WALL_HOME"] = folder
    legacy = sqlite3.connect(Path(folder) / "catalog.db")
    with legacy:
        legacy.execute(
            "create table wallpaper_details(file primary key,title,note,link)"
        )
        legacy.execute(
            "insert into wallpaper_details values ('a','My bridge','Green','https://example.org/my')"
        )
    legacy.close()
    import captions
    import sync as s

    s.initialize_details()
    assert len(captions.DESCRIPTIONS) == 30
    for versions in captions.DESCRIPTIONS.values():
        assert versions.keys() == captions.LANGUAGES.keys()
        for lang, entry in versions.items():
            assert entry["note"] and len(entry["note"]) <= 240
            if lang != "en":
                assert entry["title"] and len(entry["title"]) <= 140
    assert captions.LANGUAGES["zh-Hant"].keys() == captions.LANGUAGES["zh-Hans"].keys()
    s.q("""insert into images(url,source,artist,file,category,title,year,accession)
           values('https://example.org/1','https://example.org/bridge','Claude Monet',
           'a','Art','The Japanese Footbridge','1899','1992.9.1')""")
    row = s.q("select * from images").fetchone()

    def details():
        return s.image_details(row)

    assert details()["title"] == "My bridge"
    assert details()["note"] == "Green"
    s.update_caption(languages=("zh-Hant", "auto"))
    assert details()["title"] == "日式拱橋"
    assert details()["year"] == "1899年"
    assert details()["link"] == row["source"]
    s.update_caption(
        edit={
            "v": "a",
            "title": "木橋",
            "note": "池塘",
            "link": "https://example.org/tw",
        }
    )
    s.update_caption(languages=("en", "zh-Hant"))
    assert s.ui_language() == "en" and details()["title"] == "木橋"
    s.update_caption(languages=("zh-Hans", "auto"))
    assert details()["title"] == "日式拱桥"
    assert details()["artist"] == "克劳德·莫奈"
    s.update_caption(languages=("zh-Hant", "en"))
    assert details()["link"] == "https://example.org/my"
    assert s.image_details(row, "zh-Hant")["note"] == "池塘"
    s.update_caption(
        edit={"v": "a", "title": "", "note": "", "link": "", "language": "zh-Hant"}
    )
    assert s.image_details(row, "zh-Hant")["title"] == "日式拱橋"
    for invalid in [("auto", "en"), ("en", "fr"), ("zz", "zh-Hant")]:
        try:
            s.update_caption(languages=invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("Unsupported language accepted")
    assert s.ui_language() == "zh-Hant" and s.description_language() == "en"
    assert details()["title"] == "My bridge"
    assert s.q("pragma integrity_check").fetchone()[0] == "ok"
    assert (
        s.image_details(dict(row, file="new", accession=""), "zh-Hant")["title"]
        == row["title"]
    )
    print("Language catalogue, migration and editing tests passed")
