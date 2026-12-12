"""Exercise both display shapes and reversible metadata changes without changing GNOME."""

import json
import os
import tempfile
from unittest.mock import patch

from PIL import Image, ImageChops

with tempfile.TemporaryDirectory() as tmp:
    os.environ["WALL_HOME"] = tmp
    import sync as s
    import captions

    for bad in (
        "javascript:x()",
        "file:///etc/passwd",
        "http://user:pwd@some.example",
        "https://bad link",
        "//foo",
        "http://[",
    ):
        assert not captions.web_link(bad)
    for url in (
        "https://www.nga.gov/artworks/74796-japanese-footbridge",
        "https://example.org/a?q=2#here",
    ):
        assert captions.web_link(url)
    display = [
        dict(model="Wide", connector="Display A", rect=[0, 100, 1280, 720]),
        dict(model="Tall", connector="Display B", rect=[1280, 0, 720, 1280]),
    ]
    settings = {k: "" for k in s.keys}

    def fake_setting(k, v=None):
        if v is not None:
            settings[k] = v
        return settings[k]

    for n, (w, h) in enumerate([(3840, 2160), (2160, 3840)]):
        path = s.lib / (str(n) * 64 + ".jpeg")
        Image.new("RGB", (w, h), "white" if n else "#adcfab").save(path)
        s.q(
            """insert into images(file,url,source,category,title,year,artist,institution,w,h)
            values(?,?,?,?,?,?,?,?,?,?)""",
            (
                path.name,
                "https://example.org/" + str(n) + ".jpg",
                "https://example.org/work",
                "Art",
                "Rouen Cathedral, West Façade, Sunlight" if n else "A view",
                "1894",
                "Claude Monet",
                "National Gallery of Art",
                w,
                h,
            ),
        )
    with (
        patch.object(s, "setting", fake_setting),
        patch.object(s, "display_info", return_value=display),
        patch.object(s.subprocess, "check_output", return_value="'prefer-dark'"),
    ):
        s.rotate()
        files = json.loads(s.get("current"))
        assert len(files) == 2

        def existing():
            return (
                s.root / json.loads(s.get("current_layout"))["uri"].split("/")[-1]
            ).read_bytes()

        clean = existing()
        s.update_caption(enabled=True)
        assert files == json.loads(s.get("current")) and clean != existing()
        assert len(s.menu_items()) == 2
        english = existing()
        s.update_caption(languages=("zh-Hant", "auto"))
        assert s.menu_items()[0][1]["artist"] == "克勞德・莫內"
        assert files == json.loads(s.get("current")) and existing() != english
        s.update_caption(languages=("zh-Hans", "en"))
        assert existing() == english
        s.update_caption(languages=("en", "auto"))

        def active():
            return Image.open(s.io.BytesIO(existing())).convert("RGB")

        diff = ImageChops.difference(active(), Image.open(s.io.BytesIO(clean)))
        for d in display:
            x, y, w, h = d["rect"]
            assert diff.crop((x, y, x + w, y + h // 2)).getbbox() is None
            assert diff.crop((x, y + h // 2, x + w // 2, y + h)).getbbox()
        edit = dict(
            v=files[0], title="光影", note="風景 " * 50, link="https://example.org/info"
        )
        s.update_caption(edit=edit)
        assert (
            s.menu_items()[0][1]["title"] == "光影"
            and s.menu_items()[0][1]["link"] == edit["link"]
        )
        assert s.menu_items()[1][1]["link"] == "https://example.org/work"
        try:
            s.update_caption(edit={**edit, "link": "javascript:alert(1)"})
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid URL accepted")
        s.update_caption(edit=dict(v=files[0], title="", note="", link=""))
        assert s.menu_items()[0][1]["title"] == "A view"
        s.update_caption(enabled=False)
        assert clean == existing() and files == json.loads(s.get("current"))
        s.put("mode", "landscape")
        s.rotate()
        assert settings["picture-options"] == "zoom"
        original = settings["picture-uri"]
        s.update_caption(enabled=True)
        assert len(s.menu_items()) == 2 and settings["picture-options"] == "spanned"
        s.update_caption(enabled=False)
        assert (
            settings["picture-uri"] == original
            and settings["picture-options"] == "zoom"
        )
        display.pop()
        s.put("mode", "auto")
        s.update_caption(enabled=True)
        s.rotate()
        assert len(s.menu_items()) == 1
        s.update_caption(enabled=False)
        assert settings["picture-options"] == "zoom"
        settings["picture-uri-dark"] = "file:///foreign"
        s.update_caption(enabled=True)
        assert settings["picture-uri-dark"] == "file:///foreign"
    print("Caption tests passed")
