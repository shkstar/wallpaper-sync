"""Offline pairing, rotation and desktop preview tests. No live GNOME changes."""

import io
import json
import os
import tempfile
from unittest.mock import patch
from PIL import Image

with tempfile.TemporaryDirectory() as home:
    os.environ["WALL_HOME"] = home
    import sync as s

    def entry(name, artist, wide, category="Art"):
        return dict(
            file=name,
            artist=artist,
            category=category,
            w=3840 if wide else 2160,
            h=2160 if wide else 3840,
            flag="",
        )

    a = entry("one", "Monet", True)
    b = entry("two", "Monet", False)
    c = entry("three", "Other", False)
    d = entry("four", "Other", True)
    e = entry("five", "Monet", True, "Photography")
    pool = [a, b, c, d, e]
    for i in range(50):
        assert s.select_wallpapers(pool, [True, False], same_theme=True) in (
            ["one", "two"],
            ["four", "three"],
        )
    assert s.select_wallpapers([a, b, c], [True, False], same_theme=True) == [
        "one",
        "two",
    ]
    assert s.select_wallpapers(pool, [True, False], chosen=c, same_theme=True) == [
        "four",
        "three",
    ]
    assert s.select_wallpapers([a, b], [True, True], same_theme=True) == ["one", "two"]
    assert s.select_wallpapers([a, e], [True, True], chosen=e) == ["five", "one"]
    assert s.select_wallpapers([a, c], [True, False]) == ["one", "three"]
    try:
        s.select_wallpapers([a], [True, False], same_theme=True)
    except ValueError as exc:
        assert "different wallpapers" in str(exc)
    else:
        raise AssertionError("A single file cannot fill two paired screens")
    assert s.select_wallpapers([a, d], [True], previous=["one"]) == ["four"]
    layout = [
        dict(model="Wide", connector="HDMI-1", rect=[0, 25, 160, 90], primary=False),
        dict(model="Tall", connector="DP-1", rect=[160, 0, 90, 160], primary=True),
    ]
    fake = {k: "" for k in s.keys}

    def setting(key, value=None):
        if value is not None:
            fake[key] = value
        return fake[key]

    for i, (row, color) in enumerate([(a, "red"), (b, "blue"), (c, "green")]):
        file = f"{i:064x}.jpeg"
        Image.new("RGB", (48, 48), color).save(s.lib / file)
        s.q(
            "insert into images(url,file,category,artist,w,h) values(?,?,?,?,?,?)",
            (row["file"], file, row["category"], row["artist"], row["w"], row["h"]),
        )
    s.put("rotation_theme", json.dumps(["Art", "Monet"]))
    s.put("same_theme", 1)

    def current():
        return s.current_wallpapers(dict(s.q("select * from settings")))

    with (
        patch.object(s, "setting", setting),
        patch.object(s, "display_info", return_value=layout),
        patch.object(s.subprocess, "check_output", return_value="'prefer-dark'"),
    ):
        s.rotate()
        cards, note = current()
        assert not note and len(cards) == 2
        for i, card in enumerate(cards):
            thumb = Image.open(
                io.BytesIO(s.current_preview(*s.current_previews[card["preview"]]))
            )
            assert thumb.size == tuple(layout[i]["rect"][2:])
            assert thumb.getpixel((30, 30))[i * 2] > 240
        try:
            s.rotate(f"{2:064x}.jpeg")
            raise AssertionError("Outside-theme override should fail")
        except ValueError as exc:
            assert "pinned" in str(exc)
        s.rotate()
        assert current()[0][0]["preview"] != cards[0]["preview"]

        def status():
            return s.screen_state(dict(s.q("select * from settings")))

        def token():
            return status()["display_token"]

        def shown():
            return [d["file"] for d in status()["desktop"]]

        wide, tall = shown()
        dual = layout.copy()
        for captions_on in (0, 1):
            s.put("captions", captions_on)
            layout[:] = [dict(dual[1], rect=[0, 0, 90, 160])]
            assert s.reconcile_monitors() and shown() == [tall]
            s.rotate()  # The scheduled job fires while one monitor is off.
            assert shown() == [tall]
            layout.clear()
            s.rotate()
            assert not s.reconcile_monitors()
            layout[:] = [dict(dual[1], connector="Virtual-1")]
            s.rotate()
            assert not s.reconcile_monitors()
            assert json.loads(s.get("current")) == [tall]
            layout[:] = dual
            assert s.reconcile_monitors() and shown() == [wide, tall]
            unchanged = s.get("current_layout")
            assert s.reconcile_monitors() and unchanged == s.get("current_layout")
        s.put("captions", 0)
        s.put("rotation_theme", "[]")
        layout[:] = [dict(dual[1], rect=[0, 0, 90, 160])]
        s.rotate(f"{2:064x}.jpeg")
        layout[:] = dual
        assert s.reconcile_monitors() and shown() == [wide, tall]
        s.put("rotation_theme", json.dumps(["Art", "Monet"]))
        before = token()
        s.update_display_mode("shared", before)
        assert shown() == [tall, tall] and s.get("same_theme") == 1
        assert fake["picture-options"] == "zoom"
        layout[:] = [dict(dual[1], rect=[0, 0, 90, 160])]
        assert s.reconcile_monitors() and shown() == [tall]
        layout[:] = dual
        assert s.reconcile_monitors() and shown() == [tall, tall]
        s.rotate()
        assert shown() == [wide, wide]
        s.rotate(tall, "all", token())
        assert shown() == [tall, tall]
        s.update_display_mode("landscape", token())
        assert shown() == [wide, wide]
        s.update_display_mode("auto", token())
        assert shown() == [wide, tall] and s.get("same_theme") == 1
        for connector, expected in [("DP-1", "expired"), ("missing", token())]:
            try:
                s.rotate(wide, connector, expected)
            except ValueError as exc:
                assert "choose again" in str(exc)
            else:
                raise AssertionError("Invalid screen selection accepted")
        s.rotate(tall, "HDMI-1", token())
        assert shown() == [tall, tall]
        s.rotate(wide, "all", token())
        assert shown() == [wide, wide] and s.get("mode") == "auto"
        s.rotate(tall, "DP-1", token())
        assert shown() == [wide, tall]
        s.put("rotation_theme", "[]")
        other = f"{2:064x}.jpeg"
        try:
            s.rotate(other, "DP-1", token())
        except ValueError as exc:
            assert "same artist" in str(exc)
        else:
            raise AssertionError("Cross-artist assignment was accepted in paired mode")
        assert shown() == [wide, tall]
        s.put("same_theme", 0)
        s.rotate(other, "DP-1", token())
        assert shown() == [wide, other]
        previous = token()
        layout.reverse()
        assert not current()[0] and "layout" in current()[1]
        assert len(status()["monitors"]) == 2 and previous != token()
        layout.pop()
        assert len(status()["monitors"]) == 1 and not status()["desktop"]
        layout.append(dict(model="Second", connector="HDMI-2", rect=[0, 25, 160, 90]))
        s.put("mode", "portrait")
        s.rotate()
        assert len(current()[0]) == 2 and len({r["file"] for r in current()[0]}) == 1
        fake["picture-uri-dark"] = "file:///somewhere/else.jpg"
        assert not current()[0] and "outside" in current()[1]
        s.update_display_mode("auto", token())
        assert len(status()["monitors"]) == 2
        assert fake["picture-uri-dark"] == "file:///somewhere/else.jpg"
        layout.clear()
        assert not status()["monitors"] and not current()[0]
    print("Monitor tests passed")
