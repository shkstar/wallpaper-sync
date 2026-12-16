import calendar
from datetime import datetime
import os
import sys
import re
import time
import json
import sqlite3
import socket
import ipaddress
import subprocess
import hashlib
import io
import shutil
from contextlib import contextmanager
import captions
from wikiqueue import WikiQueue, wikimedia
from catalogue import Catalogue, is_4k
from pathlib import Path
from urllib.parse import urljoin, urlsplit, parse_qs, unquote
from urllib.robotparser import RobotFileParser
import requests
import lxml.html
from PIL import Image, ImageOps

root = Path(
    os.getenv("WALL_HOME", Path.home() / ".local/share/wallpaper-sync")
).absolute()
lib = root / "library"
lib.mkdir(parents=True, exist_ok=True)
db = sqlite3.connect(root / "catalog.db", timeout=30, isolation_level=None)
db.row_factory = sqlite3.Row
q = db.execute
q("create table if not exists sources(url primary key,artist,js default 0)")
q(
    'create table if not exists images(url primary key,source,artist,w,h,status,file,hash,flag default "",stamp default current_timestamp)'
)
q("create table if not exists settings(key primary key,val)")


def initialize_details():
    sql = """create table if not exists wallpaper_details(
        file text,language text default 'en',title text,note text,link text,
        primary key(file,language))"""
    q(sql)
    if "language" not in {r["name"] for r in q("pragma table_info(wallpaper_details)")}:
        with db:
            q("begin immediate")
            if "language" not in {
                r["name"] for r in q("pragma table_info(wallpaper_details)")
            }:
                q("alter table wallpaper_details rename to original_details")
                q(sql)
                q("""insert into wallpaper_details(file,title,note,link)
                     select file,title,note,link from original_details""")
                q("drop table original_details")


initialize_details()


def get(k, d=""):
    r = q("select val from settings where key=?", (k,)).fetchone()
    return r[0] if r else d


def put(k, v):
    q("replace into settings values(?,?)", (k, v))


if not get("init"):
    put("fallback", 1)
    put("init", 1)

MUSEUMS = json.loads(Path(__file__).with_name("monet.json").read_text())


ARTWORKS = {
    work["source"]: work
    for work in json.loads(Path(__file__).with_name("artworks.json").read_text())
    if work["rights"] in ("Public domain", "CC0")
}


def add_monet_sources():
    with db:
        q("begin immediate")
        db.executemany(
            """insert or ignore into sources(url,artist,js,category)
               values(?, 'Claude Monet', 0, 'Art')""",
            ((url,) for url in MUSEUMS),
        )


def migrate_themes():
    if get("themes_version"):
        return
    q("begin immediate")
    try:
        if not get("themes_version"):
            q("alter table sources add column category text not null default 'Other'")
            for column in (
                "category",
                "origin",
                "title",
                "year",
                "credit",
                "institution",
                "rights",
                "accession",
            ):
                q(f"alter table images add column {column} text not null default ''")
            q("update images set origin=source")
            for table in ("images", "sources"):
                q(f"""update {table} set category=case artist
                     when 'Claude Monet' then 'Art'
                     else 'Other' end""")
            put("themes_version", 1)
        db.commit()
    except Exception:
        db.rollback()
        raise


migrate_themes()
ua = "WallpaperSync/1.0 (personal wallpaper library; local desktop)"
rules = {}
last = {}
blocked = set()
session = requests.Session()
session.headers.update({"User-Agent": ua})


def public(u):
    p = urlsplit(u)
    if (
        p.scheme not in ("https", "http")
        or p.username
        or p.port not in (None, 80, 443)
        or not p.hostname
    ):
        raise ValueError("Invalid URL")
    if any(
        not ipaddress.ip_address(x[4][0]).is_global
        for x in socket.getaddrinfo(p.hostname, 443)
    ):
        raise ValueError("Private host")
    return p


def allowed(rp, url):
    if not rp.can_fetch(ua, url):
        return False
    # Apply wildcard and end-anchor exclusions also on Python versions
    # whose standard robotparser only matches literal prefixes.
    group = next(
        (entry for entry in rp.entries if entry.applies_to(ua)), rp.default_entry
    )
    p = urlsplit(url)
    path = unquote(p.path + ("?" + p.query if p.query else ""))
    if group:
        for rule in group.rulelines:
            pattern = unquote(rule.path)
            if rule.allowance or ("*" not in pattern and not pattern.endswith("$")):
                continue
            parts = pattern.removesuffix("$").split("*")
            regex = ".*".join(re.escape(part) for part in parts)
            if re.match(regex + ("$" if pattern.endswith("$") else ""), path):
                return False
    return True


def fetch(u, robot=False, limit=40000000):
    for _ in range(6):
        wiki = wikimedia(u)
        if wiki and not wiki_queue.running:
            raise ValueError("Wikimedia requests use the scheduled queue")
        p = public(u)
        base = p.scheme + "://" + p.netloc
        if get("pause" + base, 0) > time.time():
            blocked.add(base)
        if base in blocked:
            raise ValueError("Host paused")
        if not robot:
            if base not in rules:
                rp = RobotFileParser()
                if wiki:
                    data = wiki_queue.robots(base)
                else:
                    data, _ = fetch(base + "/robots.txt", True, 2000000)
                rp.parse(data.decode("utf-8-sig", "replace").splitlines())
                rules[base] = rp
            if not allowed(rules[base], u):
                raise ValueError("robots.txt")
        delay = 12 if "wikimedia.org" in base else (10 if "api.nga.gov" in base else 1.1)
        if base in rules:
            rp = rules[base]
            rate = rp.request_rate(ua)
            delay = max(
                delay,
                rp.crawl_delay(ua) or 0,
                rate.seconds / rate.requests if rate else 0,
            )
        time.sleep(max(0, last.get(base, 0) + delay - time.time()))
        last[base] = time.time()
        with session.get(u, stream=True, timeout=(8, 25), allow_redirects=False) as r:
            if r.is_redirect:
                u = urljoin(u, r.headers["Location"])
                continue
            if robot and r.status_code in (404, 410):
                return b"", u
            if wiki and r.status_code in (429, 503):
                wiki_queue.pause(r.headers.get("Retry-After", ""))
                r.raise_for_status()
            if r.status_code in (429, 503, 403):
                blocked.add(base)
                retry = r.headers.get("Retry-After", "")
                wait = 86400
                if retry.isdigit():
                    wait = max(wait, int(retry))
                elif retry:
                    from email.utils import parsedate_to_datetime

                    try:
                        wait = max(
                            wait, parsedate_to_datetime(retry).timestamp() - time.time()
                        )
                    except ValueError:
                        pass
                put("pause" + base, time.time() + wait)
            r.raise_for_status()
            out = bytearray()
            for chunk in r.iter_content(65536):
                out.extend(chunk)
                if len(out) > limit:
                    raise ValueError("Size limit")
            return bytes(out), u
    raise ValueError("Redirect limit")


def discover(data, u, previews=None):
    d = lxml.html.document_fromstring(data)
    if urlsplit(u).hostname == "commons.wikimedia.org" and "/wiki/Category:" in u:
        media = d.xpath('//*[@id="mw-category-media"]')
        if media:
            d = media[0]
    found = {}

    def add(s, small=None):
        if not s or s.startswith(("data:", "blob:")):
            return
        v = urljoin(u, s.strip())
        p = urlsplit(v)
        if p.path == "/_next/image":
            v = urljoin(u, parse_qs(p.query).get("url", [v])[0])
        if urlsplit(v).hostname in ("upload.wikimedia.org", "thumb.wikimedia.org"):
            v = v.split("?")[0]
        if "wikimedia.org/" in v and "/thumb/" in v:
            v = (
                v.split("?")[0]
                .replace("thumb.wikimedia.org", "upload.wikimedia.org")
                .replace("/thumb/", "/")
                .rsplit("/", 1)[0]
            )
        if re.search(
            r"(?i)(?:^|[/_.-])(logo|icon|avatar|ads?|banner|thumbs?|thumbnail|sprite|tracking|pixel|signature|advertisement)(?:[/_.-]|$)|\.(svg|gif|ico)$",
            urlsplit(v).path,
        ):
            return
        if v.startswith(("https://", "http://")):
            found[v] = None
            if wikimedia(v) and "/thumb/" in s:
                small = s
            if previews is not None and small:
                candidate = urljoin(u, small.strip())
                if candidate.startswith(("https://", "http://")) and candidate != v:
                    previews[v] = candidate

    for el in d.xpath('.//img|.//source|.//a[@href]|.//meta[@property="og:image"]'):
        a = el.xpath("ancestor-or-self::a[1]/@href")
        if (
            a
            and re.search(r"(?i)\.(jpg|jpeg|png|webp|avif)(\?|$)", a[0])
            and "/wiki/" not in a[0]
        ):
            add(a[0], el.get("src") if el.tag == "img" else None)
            continue
        if el.tag == "a":
            continue
        opts = []
        for k in ("data-srcset", "srcset"):
            for part in el.get(k, "").split(","):
                t = part.split()
                if t:
                    opts.append(
                        (
                            float(t[-1][:-1])
                            if re.fullmatch(r"[0-9]+(?:\.\d+)?[wx]", t[-1])
                            else 1,
                            t[0],
                        )
                    )
        small = next((src for width, src in sorted(opts) if 160 <= width <= 640), None)
        if not small and (el.get("data-full") or el.get("data-original")):
            small = el.get("src")
        add(
            el.get("data-original")
            or el.get("data-full")
            or (max(opts)[1] if opts else None)
            or el.get("data-src")
            or el.get("data-lazy-src")
            or el.get("src")
            or el.get("content"), small
        )
    for css in d.xpath(".//style/text()|.//@style|.//@data-bg"):
        if css.startswith(("http", "/")):
            add(css)
        for s in re.findall(r'url\(\s*["\x27]?([^"\x27)]+)', css):
            add(s)
    return list(found)


def suitable(w, h):
    if w >= h and get("fallback", 0) and w >= 2560 and h >= 1440:
        return True
    return max(w, h) >= int(get("long", 3840)) and min(w, h) >= int(get("short", 2160))


def collect(row, cached=None, budget=None, work=None, discovered=None):
    u, artist, js = row[:3]
    category = row[3] if len(row) > 3 else "Other"
    works = {item["url"]: item for item in MUSEUMS.get(u, [])}
    if u in ARTWORKS:
        work = ARTWORKS[u]
        works = {work["url"]: work}
        artist, category = work["artist"], work["category"]
    if work is not None:
        works = {work["url"]: work}
    if works:
        urls = list(works)
    else:
        if discovered is None:
            data, base = fetch(u, limit=8000000)
            urls = discover(data, base)
        else:
            base, urls = discovered
        if js or not urls:
            try:
                urls = list(dict.fromkeys(urls + render(base)))
            except Exception:
                if not urls:
                    raise
                print("Rendering failed, using static HTML")
    print(u, "discovered", len(urls), flush=True)
    errors = 0
    hashes = [
        int(r[0], 16)
        for r in q(
            'select hash from images where hash!="" and (file!="" or flag="blocked")'
        )
    ]
    used = catalogue.used()
    count = 0
    for v in urls:
        if budget and not budget.room():
            break
        item = works.get(v, {})
        if cached is None and wikimedia(v):
            wiki_queue.work(dict(item, url=v, artist=artist, source=item.get("source", u)),
                            origin="" if work and u not in getattr(sys.modules[__name__], "ARTWORKS", {}) else u,
                            category=category)
            continue
        if cached is not None and v not in cached:
            continue
        old = q("select * from images where url=?", (v,)).fetchone()
        if old and (
            old["flag"] == "blocked"
            or old["file"]
            or old["status"] == "duplicate"
            or (old["status"] == "small" and not suitable(old["w"], old["h"]))
        ):
            continue
        if count >= 150 or (not budget and used >= int(get("gb", 5)) * 10**9):
            break
        count += 1
        w = h = 0
        file = dh = ""
        try:
            limit = 150000000 if item else 40000000
            if cached is None:
                raw, _ = fetch(v, limit=limit)
            else:
                if cached[v].stat().st_size > limit:
                    raise ValueError("Size limit")
                raw = cached[v].read_bytes()
            if item.get("sha256") and hashlib.sha256(raw).hexdigest() != item["sha256"]:
                raise ValueError("Original changed. Check the source before downloading.")
            with Image.open(io.BytesIO(raw)) as im:
                if (
                    im.format not in ("JPEG", "PNG", "WEBP", "AVIF", "TIFF")
                    or im.width * im.height > 80000000
                ):
                    raise ValueError("Unsupported format or dimensions")
                ext = im.format.lower()
                im.load()
                pic = ImageOps.exif_transpose(im)
                w, h = pic.size
                gray = list(pic.convert("L").resize((17, 16)).getdata())
                dh = hex(
                    sum(
                        (gray[i] > gray[i + 1]) << i for i in range(272) if i % 17 != 16
                    )
                )
            if not suitable(w, h) or (work is not None and not is_4k(w, h)):
                status = "small"
            elif any((int(dh, 16) ^ n).bit_count() <= 5 for n in hashes):
                status = "duplicate"
            elif budget and (not budget.room() or not budget.fit(len(raw))):
                break
            elif not budget and used + len(raw) > int(get("gb", 5)) * 10**9:
                break
            else:
                name = hashlib.sha256(raw).hexdigest() + "." + ext
                if (lib / name).exists():
                    continue
                tmp = lib / (name + ".part")
                tmp.write_bytes(raw)
                tmp.replace(lib / name)
                file = name
                used += len(raw)
                hashes.append(int(dh, 16))
                status = "accepted"
        except Exception as e:
            errors += 1
            status = "error " + str(e)[:150]
        q(
            """replace into images(url,source,artist,w,h,status,file,hash,
               category,origin,title,year,credit,institution,rights,accession)
               values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                v,
                item.get("source", u),
                artist,
                w,
                h,
                status,
                file,
                dh,
                category,
                u,
                *(
                    item.get(k, "")
                    for k in (
                        "title",
                        "year",
                        "credit",
                        "institution",
                        "rights",
                        "accession",
                    )
                ),
            ),
        )
        if budget and file:
            budget.accepted(v, file)
        print(count, w, h, status, v, flush=True)
        if urlsplit(v).scheme + "://" + urlsplit(v).netloc in blocked:
            break

    put("note" + u, f"{len(urls)} candidates · {count} attempted · {errors} errors")


def render(url):
    import base64

    with subprocess.Popen(
        ["node", str(Path(__file__).with_name("render.cjs")), url],
        text=True,
        stdin=-1,
        stdout=-1,
    ) as proc:
        for line in proc.stdout:
            msg = json.loads(line)
            if "html" in msg:
                return discover(msg["html"], url)
            try:
                raw, _ = fetch(msg["url"], limit=8000000)
                answer = base64.b64encode(raw).decode()
            except Exception:
                answer = ""
            print(answer, file=proc.stdin, flush=True)
    raise RuntimeError("Playwright failed")


def display_info():
    from gi.repository import Gio

    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    _, physical, logical, properties = bus.call_sync(
        "org.gnome.Mutter.DisplayConfig",
        "/org/gnome/Mutter/DisplayConfig",
        "org.gnome.Mutter.DisplayConfig",
        "GetCurrentState",
        None,
        None,
        0,
        3000,
        None,
    ).unpack()
    modes = {
        info[0]: (w, h)
        for info, items, _ in physical
        for _, w, h, *_, props in items
        if props.get("is-current")
    }
    result = []
    for x, y, scale, transform, primary, outputs, _ in logical:
        w, h = modes[outputs[0][0]]
        if transform % 2:
            w, h = h, w
        connector, vendor, model, _ = outputs[0]
        factor = scale if properties.get("layout-mode", 1) == 1 else 1
        result.append(
            dict(
                connector=connector,
                model=model or vendor,
                primary=primary,
                mirrored=len(outputs) > 1,
                pixels=[w, h],
                rect=[x, y, round(w / factor), round(h / factor)],
            )
        )
    # Number logical screens by position without reordering an existing composite.
    for i, screen in enumerate(sorted(result, key=lambda d: d["rect"][:2]), 1):
        screen["number"] = i
    return result


def displays():
    return [screen["rect"] for screen in display_info()]


schema = "org.gnome.desktop.background"
keys = ["picture-uri", "picture-uri-dark", "picture-options"]


def setting(k, val=None):
    return subprocess.check_output(
        ["gsettings", "get" if val is None else "set", schema, k]
        + ([] if val is None else [val]),
        text=True,
    ).strip()


def backup():
    path = root / "desktop.json"
    if not path.exists():
        path.write_text(json.dumps({k: setting(k) for k in keys}))


def rotation_pool(theme):
    return [
        r
        for r in q('select * from images where file!="" and flag!="blocked"')
        if [r["category"], r["artist"]][: len(theme)] == theme
        and suitable(r["w"], r["h"])
        and (lib / r["file"]).is_file()
    ]


def current_wallpapers(settings, layout=None):
    """Resolve only wallpapers owned by this app. Don't expose arbitrary GNOME files."""
    try:
        files = json.loads(settings.get("current", "[]"))
        dark = (
            subprocess.check_output(
                ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                text=True,
            ).strip()
            == "'prefer-dark'"
        )
        uri = setting(keys[int(dark)]).strip("'")
        if layout is None:
            layout = display_info()
        if not layout:
            return [], "No active screens detected."
        screens = [d["rect"] for d in layout]
        style = setting(keys[2]).strip("'")
        composites = {
            p.as_uri(): p for p in (root / "desktop-A.jpg", root / "desktop-B.jpg")
        }
        if uri in composites and style == "spanned":
            path = composites[uri]
            last = json.loads(settings.get("current_layout", "{}"))
            if len(files) != len(layout) or (
                last and (last["uri"] != uri or last["screens"] != screens)
            ):
                return (
                    [],
                    "Display layout changed. Change wallpaper to fit the new layout.",
                )
            with Image.open(path) as image:
                if image.size != desktop_size(screens):
                    return [], "Change wallpaper to fit the current screens."
        elif style == "zoom" and uri.startswith(lib.as_uri() + "/"):
            name = uri.rsplit("/", 1)[-1]
            if (
                not re.fullmatch(r"[a-f0-9]{64}\.\w+", name)
                or not q("select 1 from images where file=?", (name,)).fetchone()
            ):
                return [], "Wallpaper unavailable."
            path = lib / name
            files = [name] * len(layout)
        else:
            return [], "GNOME is using a background outside Wallpaper Sync."
        version = path.stat().st_mtime_ns
        cards = []
        for display, file in zip(layout, files):
            x, y, w, h = display["rect"]
            token = hashlib.sha256(
                f"{uri}:{version}:{display['rect']}".encode()
            ).hexdigest()[:24]
            preview = "/current/" + token + ".jpg"
            cards.append(dict(display, file=file, preview=preview))
            # Use only opaque preview IDs. The URL never supplies a file or crop.
            current_previews[preview] = (path, version, (x, y, w, h), style)
        return cards, ""
    except Exception as exc:
        print("Display status:", exc, flush=True)
        return [], "Could not read the GNOME desktop. The library is still available."


def display_token(layout, settings):
    # A click in an old picker must never land on a different screen.
    values = [
        layout,
        *(
            settings.get(k)
            for k in (
                "current",
                "current_layout",
                "mode",
                "same_theme",
                "rotation_theme",
            )
        ),
    ]
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()[:20]


def screen_state(settings):
    try:
        layout = display_info()
    except Exception as exc:
        print("Screen detection:", exc, flush=True)
        return dict(
            monitors=[],
            desktop=[],
            desktop_note="Could not read the GNOME desktop. The library is still available.",
            display_token="",
        )
    cards, note = current_wallpapers(settings, layout)
    return dict(
        monitors=layout,
        desktop=cards,
        desktop_note=note,
        display_token=display_token(layout, settings),
    )


current_previews = {}


def current_preview(path, version, rect, style):
    if path.stat().st_mtime_ns != version:
        raise ValueError("Backdrop changed")
    x, y, w, h = rect
    scale = min(1, 1600 / max(w, h))
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    with Image.open(path) as im:
        if style == "spanned":
            preview = im.resize(
                size, Image.Resampling.LANCZOS, box=(x, y, x + w, y + h)
            )
        else:
            preview = ImageOps.fit(ImageOps.exif_transpose(im), size)
        buf = io.BytesIO()
        preview.convert("RGB").save(buf, "JPEG", quality=89)
        return buf.getvalue()


def desktop_size(screens):
    return max(x + w for x, y, w, h in screens), max(y + h for x, y, w, h in screens)


def paired_groups(rows, orientations):
    """Prefer distinct files with a native orientation for every screen."""
    from collections import Counter

    groups = {}
    for row in rows:
        key = row["category"], row["artist"]
        groups.setdefault(key, {})[row["file"]] = row
    needed = Counter(orientations)
    complete, fallback = [], []
    for group in groups.values():
        if len(group) < len(orientations):
            continue
        available = Counter(r["w"] >= r["h"] for r in group.values())
        (fallback if needed - available else complete).append(list(group.values()))
    return complete or fallback


def select_wallpapers(rows, orientations, chosen=None, same_theme=False, previous=()):
    """Select a collection before ranking resolution when matching screens."""
    import random

    if same_theme and len(orientations) > 1:
        if chosen:
            rows = [
                r for r in rows
                if (r["category"], r["artist"]) == (chosen["category"], chosen["artist"])
            ] + [chosen]
        groups = paired_groups(rows, orientations)
        if not groups:
            raise ValueError("Choose an artist with enough different wallpapers for all screens.")
        rows = random.choice(groups)
    target = None
    if chosen:
        horizontal = chosen["w"] >= chosen["h"]
        target = orientations.index(horizontal) if horizontal in orientations else 0
    files = []
    for i, horizontal in enumerate(orientations):
        if i == target:
            files.append(chosen["file"])
            continue
        reserved = files + ([chosen["file"]] if chosen else [])
        pool = [
            r for r in rows if horizontal is None or (r["w"] >= r["h"]) == horizontal
        ] or rows
        unused = [r for r in pool if r["file"] not in reserved]
        if not unused and same_theme:
            unused = [r for r in rows if r["file"] not in reserved]
        pool = unused or pool
        if not pool:
            raise ValueError("No eligible images in this theme")
        pool = [
            r
            for r in pool
            if max(r["w"], r["h"]) >= 3840 and min(r["w"], r["h"]) >= 2160
        ] or pool
        pool = [r for r in pool if r["file"] not in previous] or pool
        files.append(
            random.choices(pool, [4 if r["flag"] == "star" else 1 for r in pool])[0][
                "file"
            ]
        )
    return files


def ui_language():
    return get("language", "en")


def description_language():
    selected = get("caption_language", "auto")
    return ui_language() if selected == "auto" else selected


def image_details(row, language=None):
    language = language or description_language()
    custom = q(
        "select title,note,link from wallpaper_details where file=? and language=?",
        (row["file"], language),
    ).fetchone()
    return captions.localized(row, dict(custom) if custom else {}, language)


def menu_items():
    cards, _ = current_wallpapers(dict(q("select * from settings")))
    result = []
    for screen in cards:
        row = q("select * from images where file=?", (screen["file"],)).fetchone()
        if row:
            details = image_details(row)
            result.append((screen["model"] + " · " + details["artist"], details))
    return result


@contextmanager
def rotation_lock():
    import fcntl

    with (root / "rotation.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


DISPLAY_MODES = ("auto", "shared", "landscape", "portrait")


def check_layout(layout, expected):
    if not layout:
        raise ValueError("No active screens detected.")
    settings = dict(q("select * from settings"))
    if expected is not None and expected != display_token(layout, settings):
        raise ValueError("Screens or wallpapers changed. Please choose again.")
    return settings


def rotate(chosen="", target="auto", expected=None):
    with rotation_lock():
        # The timer runs on empty profiles too.
        if expected is None and not chosen:
            theme = json.loads(get("rotation_theme", "[]"))
            if not rotation_pool(theme):
                return
        layout = display_info()
        if expected is None and not chosen and not physical_layout(layout):
            return
        settings = check_layout(layout, expected)
        apply_wallpapers(chosen, target, layout, settings)


def update_display_mode(mode, expected):
    if mode not in DISPLAY_MODES:
        raise ValueError("Invalid screen preference")
    with rotation_lock(), db:
        q("begin immediate")
        layout = display_info()
        settings = check_layout(layout, expected)
        if mode == settings.get("mode", "auto"):
            return
        cards, _ = current_wallpapers(settings, layout)
        put("mode", mode)
        if not cards:
            # A preference change should not replace someone else's background.
            return
        # When sharing, prefer the primary screen's current picture if eligible.
        preferred = ""
        if mode != "auto":
            eligible = {
                r["file"]
                for r in rotation_pool(json.loads(get("rotation_theme", "[]")))
                if mode == "shared" or (r["w"] >= r["h"]) == (mode == "landscape")
            }
            preferred = next(
                (
                    c["file"]
                    for c in sorted(cards, key=lambda c: not c.get("primary"))
                    if c["file"] in eligible
                ),
                "",
            )
        apply_wallpapers(preferred, "auto", layout, settings)


def apply_wallpapers(chosen, target, layout, settings):
    backup()
    mode = get("mode", "auto")
    screens = [d["rect"] for d in layout]
    orientations = [w >= h for x, y, w, h in screens]
    pin = json.loads(get("rotation_theme", "[]"))
    same = bool(get("same_theme", 0)) and mode == "auto"
    rows = rotation_pool(pin)
    manual = None
    if chosen:
        manual = q(
            'select * from images where file=? and flag!="blocked"', (chosen,)
        ).fetchone()
        if not manual or not (lib / chosen).is_file():
            raise ValueError("Selected image is unavailable")
        if same and [manual["category"], manual["artist"]][: len(pin)] != pin:
            raise ValueError(
                "Choose an image in the pinned theme or change the rotation theme first."
            )
    if target != "auto" and manual is None:
        raise ValueError("Select a wallpaper first.")
    if target == "all":
        return set_background([chosen], screens, True)
    if target != "auto":
        if mode != "auto" or target not in [d["connector"] for d in layout]:
            raise ValueError("Screens or wallpapers changed. Please choose again.")
        cards, _ = current_wallpapers(settings, layout)
        if not cards:
            raise ValueError("Set all screens first to enable individual changes.")
        files = []
        for card in cards:
            if card["connector"] == target:
                files.append(chosen)
                continue
            if (
                same
                and not q(
                    "select 1 from images where file=? and category=? and artist=?",
                    (card["file"], manual["category"], manual["artist"]),
                ).fetchone()
            ):
                raise ValueError(
                    "Choose the same artist or turn off One theme across monitors."
                )
            files.append(card["file"])
        return set_background(files, screens, len(files) == 1)
    if mode in ("landscape", "portrait"):
        orientations = [mode == "landscape"]
        rows = [r for r in rows if (r["w"] >= r["h"]) == orientations[0]]
    elif mode == "shared":
        orientations = [orientations[0] if len(set(orientations)) == 1 else None]
    files = select_wallpapers(
        rows, orientations, manual, same, json.loads(get("current", "[]"))
    )
    set_background(files, screens, len(files) == 1)


def physical_layout(layout):
    return any(
        not d["connector"].upper().startswith(("VIRTUAL", "HEADLESS", "RDP-"))
        for d in layout
    )


def reconcile_monitors():
    """Refit an app-owned desktop after Mutter settles, without advancing rotation."""
    with rotation_lock():
        layout = display_info()
        if not physical_layout(layout):
            return False
        screens = [d["rect"] for d in layout]
        last = json.loads(get("current_layout", "{}"))
        files = json.loads(get("current", "[]"))
        if not files or last.get("screens") == screens:
            return True
        if any(setting(k).strip("'") != last.get("uri") for k in keys[:2]):
            return True
        if get("mode", "auto") != "auto":
            set_background(files[:1], screens, True)
            return True

        orientations = [w >= h for x, y, w, h in screens]
        rows = rotation_pool(json.loads(get("rotation_theme", "[]")))
        if not rows:
            return True
        same = bool(get("same_theme", 0))
        if same and len(screens) > 1:
            # Exclude singletons before considering the surviving wallpaper.
            rows = [r for group in paired_groups(rows, orientations) for r in group]
        keep = next(
            (r for r in rows if r["file"] in files
             and (r["w"] >= r["h"]) in orientations),
            None,
        )
        selection = select_wallpapers(rows, orientations, keep, same)
        set_background(selection, screens, len(selection) == 1)
        print("Wallpaper layout updated:", len(screens), "screens", flush=True)
        return True


def monitor_events():
    """Pump D-Bus on the HTTP server thread so SQLite keeps its owning thread."""
    from gi.repository import Gio, GLib

    context = GLib.MainContext.default()
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    deadline = time.monotonic() + 2
    retries = 0

    def changed(*args):
        nonlocal deadline, retries
        deadline = time.monotonic() + 1.5
        retries = 0

    interface = "org.gnome.Mutter.DisplayConfig"
    subscription = bus.signal_subscribe(
        interface, interface, "MonitorsChanged", "/org/gnome/Mutter/DisplayConfig",
        None, Gio.DBusSignalFlags.NONE, changed,
    )

    def dispatch():
        nonlocal deadline, retries
        while context.pending():
            context.iteration(False)
        if deadline is None or time.monotonic() < deadline:
            return
        deadline = None
        try:
            if reconcile_monitors():
                return
        except Exception as exc:
            print("Wallpaper layout update deferred:", exc, flush=True)
        if retries < 3:
            retries += 1
            deadline = time.monotonic() + 2 ** retries

    return dispatch, lambda: bus.signal_unsubscribe(subscription)


def set_background(files, screens, zoom):
    layout_rects = screens
    # Caption the fitted output so a fill crop can never cut off the label.
    show = bool(get("captions", 0))
    if zoom:
        screens = (screens or displays()) if show else []
        files = [files[0]] * max(1, len(screens))
    if not zoom or show:
        if not screens or len(screens) != len(files):
            raise ValueError("No matching desktop layout")
        canvas = Image.new("RGB", desktop_size(screens))
        for (x, y, w, h), file in zip(screens, files):
            with Image.open(lib / file) as im:
                fitted = ImageOps.fit(ImageOps.exif_transpose(im), (w, h)).convert(
                    "RGB"
                )
                if show:
                    row = q("select * from images where file=?", (file,)).fetchone()
                    captions.paint(fitted, image_details(row))
                canvas.paste(fitted, (x, y))
        path = root / (
            "desktop-B.jpg" if "desktop-A.jpg" in setting(keys[0]) else "desktop-A.jpg"
        )
        tmp = path.with_suffix(".tmp")
        canvas.save(tmp, format="JPEG", quality=96, subsampling=0)
        tmp.replace(path)
        style = "spanned"
    else:
        path = lib / files[0]
        style = "zoom"
    for k in keys[:2]:
        setting(k, path.as_uri())
    setting(keys[2], style)
    q(
        "replace into settings values ('current',?),('current_layout',?)",
        (
            json.dumps(files),
            json.dumps(dict(uri=path.as_uri(), screens=layout_rects, zoom=zoom)),
        ),
    )


def update_caption(enabled=None, edit=None, languages=None):
    """Update the current pair without drawing another random pair or touching external wallpaper."""
    with rotation_lock(), db:
        q("begin immediate")
        if languages is not None:
            previous = description_language()
            ui, desc = languages
            if ui not in captions.LANGUAGES or (
                desc != "auto" and desc not in captions.LANGUAGES
            ):
                raise ValueError("Invalid language")
            put("language", ui)
            put("caption_language", desc)
            if previous == description_language() or not get("captions", 0):
                return
        elif edit is not None:
            language = edit.get("language", description_language())
            if language not in captions.LANGUAGES:
                raise ValueError("Invalid language")
            file = edit["v"]
            if (
                not file
                or not q("select 1 from images where file=?", (file,)).fetchone()
            ):
                raise ValueError("Unknown wallpaper")
            fields = []
            for name, limit in (("title", 140), ("note", 240), ("link", 2048)):
                value = edit[name].strip()
                if len(value) > limit:
                    raise ValueError("Caption field too long")
                fields.append(value)
            if fields[-1] and not captions.web_link(fields[-1]):
                raise ValueError("Enter an HTTP or HTTPS details link.")
            if any(fields):
                q(
                    "replace into wallpaper_details(file,language,title,note,link) values(?,?,?,?,?)",
                    (file, language, *fields),
                )
            else:
                q(
                    "delete from wallpaper_details where file=? and language=?",
                    (file, language),
                )
            if language != description_language() or not get("captions", 0):
                return
        elif isinstance(enabled, bool):
            put("captions", int(enabled))
        else:
            raise ValueError("Invalid caption preference")
        settings = dict(q("select * from settings"))
        cards, _ = current_wallpapers(settings)
        files = [c["file"] for c in cards]
        if not cards or (edit is not None and file not in files):
            return
        last = json.loads(settings.get("current_layout", "{}"))
        zoom = setting(keys[2]).strip("'") == "zoom" or last.get("zoom", False)
        set_background(files, [c["rect"] for c in cards], zoom)


def refresh(only=""):
    catalogue.refresh(only)


def snapshot():
    p = root / "backup"
    p.mkdir(exist_ok=True)
    with sqlite3.connect(p / "catalog.db") as dest:
        db.backup(dest)
    shutil.copy(root / "desktop.json", p / "desktop.json")


def unit(args):
    subprocess.run(["systemctl", "--user", *args], check=True)


INTERVALS = {"minute": 1, "hour": 60, "day": 1440, "week": 10080, "month": None}


def rotation_interval():
    if get("rotation_unit"):
        return int(get("rotation_count")), get("rotation_unit")
    minutes = int(get("minutes", 30))
    for name in ("week", "day", "hour", "minute"):
        if minutes % INTERVALS[name] == 0:
            return minutes // INTERVALS[name], name


def period_index(anchor, now, count, name):
    """Index the latest elapsed calendar period, clipping short months only."""
    if now < anchor:
        return 0
    if name == "month":
        months = (now.year - anchor.year) * 12 + now.month - anchor.month
        day = min(anchor.day, calendar.monthrange(now.year, now.month)[1])
        if now < anchor.replace(year=now.year, month=now.month, day=day):
            months -= 1
        return months // count
    return (now - anchor).days // (count * (7 if name == "week" else 1))


def scheduled_rotation():
    count, name = rotation_interval()
    anchor = get("rotation_anchor")
    if name in ("minute", "hour") or not anchor:
        return rotate()
    period = period_index(datetime.fromisoformat(anchor), datetime.now(), count, name)
    if period > int(get("rotation_period", 0)):
        rotate()
        if get("rotation_anchor") == anchor:
            put("rotation_period", period)


def timer_text(count, name, anchor):
    if name in ("minute", "hour"):
        minutes = count * INTERVALS[name]
        schedule = f"OnActiveSec={minutes}min\nOnUnitActiveSec={minutes}min"
    else:
        schedule = f"OnCalendar=*-*-* {anchor:%H:%M:%S}\nPersistent=true"
    return f"""[Unit]
Description=Rotate Wallpaper Sync
[Timer]
{schedule}
AccuracySec=1s
[Install]
WantedBy=timers.target
"""


def write_timer(count, name, anchor, restart=True):
    path = Path.home() / ".config/systemd/user/wallpaper-sync-rotate.timer"
    previous = path.read_text() if path.exists() else None
    tmp = path.with_suffix(".timer.new")
    tmp.write_text(timer_text(count, name, anchor))
    tmp.replace(path)
    if restart:
        try:
            unit(["daemon-reload"])
            unit(["restart", path.name])
        except Exception:
            if previous is not None:
                path.write_text(previous)
                unit(["daemon-reload"])
                unit(["restart", path.name])
            raise


def save_rotation(data):
    raw = str(data.get("rotation_count", data.get("minutes", "")))
    name = data.get("rotation_unit", "minute")
    longest, shortest = int(data["long"]), int(data["short"])
    if (not re.fullmatch(r"[0-9]{1,5}", raw) or not 1 <= int(raw) <= 10080
            or name not in INTERVALS or not 240 <= shortest <= longest <= 20000):
        raise ValueError("Invalid settings")
    count = int(raw)
    if (count, name) != rotation_interval() or (
        name in ("day", "week", "month") and not get("rotation_anchor")
    ):
        anchor = datetime.now().replace(microsecond=0)
        write_timer(count, name, anchor)
        with db:
            q("begin immediate")
            put("rotation_count", count)
            put("rotation_unit", name)
            put("rotation_anchor", anchor.isoformat())
            put("rotation_period", 0)
            if name != "month":
                put("minutes", count * INTERVALS[name])
            else:
                q("delete from settings where key='minutes'")
    put("fallback", int(bool(data.get("fallback"))))
    put("long", longest)
    put("short", shortest)


def serve(port=8743):
    from http.server import HTTPServer, BaseHTTPRequestHandler
    from html import escape as esc
    import secrets

    token = secrets.token_urlsafe()
    menu = captions.DesktopMenu()
    if get("menu", 0):
        try:
            menu.enable(True)
        except Exception as exc:
            print("Wallpaper menu unavailable", exc, flush=True)
            put("menu", 0)

    class Handler(BaseHTTPRequestHandler):
        timeout = 5

        def log_message(self, *args):
            pass

        def send(self, data, mime="text/html; charset=utf-8"):
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; style-src 'unsafe-inline'; script-src 'nonce-"
                + token
                + "'; frame-ancestors 'none'; base-uri 'none'",
            )
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def valid(self):
            port = self.server.server_port
            return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def do_GET(self):
            if not self.valid():
                return self.send_error(403)
            if self.path == "/":
                return self.send(
                    Path(__file__)
                    .with_name("index.html")
                    .read_text()
                    .replace("NONCE", token)
                    .encode()
                )
            if self.path == "/languages.json":
                return self.send(
                    json.dumps(captions.LANGUAGES, ensure_ascii=False).encode(),
                    "application/json",
                )
            if self.path == "/state":
                language = description_language()
                obj = dict(
                    sources=[
                        dict(
                            r,
                            museum=MUSEUMS[r["url"]][0]["institution"]
                            if r["url"] in MUSEUMS
                            else ARTWORKS.get(r["url"], {}).get("title", ""),
                        )
                        for r in q("select * from sources")
                    ],
                    images=[
                        dict(
                            r, details=image_details(r, language) if r["file"] else None
                        )
                        for r in q("select * from images order by stamp desc")
                    ],
                    settings=dict(q("select * from settings")),
                    rotation_interval=rotation_interval(),
                    catalogue=catalogue.state(),
                    artworks=[
                        {k: work[k] for k in ("source", "artist", "title", "rights", "width", "height")}
                        for work in ARTWORKS.values()
                    ],
                    monet_sources_available=any(
                        not q("select 1 from sources where url=?", (url,)).fetchone()
                        for url in MUSEUMS
                    ),
                )
                current_previews.clear()
                obj.update(screen_state(obj["settings"]))
                return self.send(json.dumps(obj).encode(), "application/json")
            if self.path in current_previews:
                try:
                    return self.send(
                        current_preview(*current_previews[self.path]), "image/jpeg"
                    )
                except (OSError, ValueError):
                    return self.send_error(404)
            if re.fullmatch(r"/preview/[a-f0-9]{64}\.thumb", self.path):
                data = catalogue.thumbs.read(self.path.split("/")[-1].split(".")[0])
                return self.send(data, "image/jpeg") if data else self.send_error(404)
            if re.fullmatch(r"/preview/[a-f0-9]{64}\.\w+", self.path):
                with Image.open(lib / self.path.split("/")[-1]) as im:
                    im.thumbnail((620, 420))
                    buf = io.BytesIO()
                    ImageOps.exif_transpose(im).convert("RGB").save(
                        buf, "JPEG", quality=85
                    )
                    return self.send(buf.getvalue(), "image/jpeg")
            self.send_error(404)

        def do_POST(self):
            if not self.valid() or self.headers.get("X-Token") != token:
                return self.send_error(403)
            try:
                a = json.loads(
                    self.rfile.read(min(12000, int(self.headers["Content-Length"])))
                )
                v = a.get("v", "")
                match self.path:
                    case "/add":
                        public(v)
                        artist = a["artist"].strip() or urlsplit(v).hostname
                        category = a.get("category", "").strip() or "Other"
                        if v in ARTWORKS:
                            artist = ARTWORKS[v]["artist"]
                            category = ARTWORKS[v]["category"]
                        elif v in MUSEUMS:
                            artist, category = "Claude Monet", "Art"
                        q(
                            "replace into sources(url,artist,js,category) values(?,?,?,?)",
                            (v, artist, int(bool(a.get("js"))), category),
                        )
                        q(
                            "update images set artist=?,category=? where origin=?",
                            (artist, category, v),
                        )
                    case "/starter-monet":
                        add_monet_sources()
                    case "/remove":
                        q("delete from sources where url=?", (v,))
                    case "/refresh":
                        if catalogue.busy():
                            raise ValueError("A refresh is already running")
                        put("refresh_request", v if v in ("artists", "previews") else "manual")
                        unit(["start", "--no-block", "wallpaper-sync-refresh.service"])
                    case "/rotate":
                        rotate(v, a.get("target", "auto"), a.get("display_token", ""))
                    case "/display-mode":
                        update_display_mode(v, a.get("display_token", ""))
                    case "/captions":
                        update_caption(enabled=v)
                    case "/language":
                        update_caption(languages=(a["language"], a["caption_language"]))
                    case "/details":
                        update_caption(edit=a)
                    case "/menu":
                        if not isinstance(v, bool):
                            raise ValueError("Invalid menu preference")
                        menu.enable(v)
                        put("menu", int(v))
                    case "/same-theme":
                        if not isinstance(v, bool):
                            raise ValueError("Invalid screen preference")
                        put("same_theme", int(v))
                    case "/rotation-theme":
                        if (
                            not isinstance(v, list)
                            or len(v) > 2
                            or not all(isinstance(x, str) for x in v)
                        ):
                            raise ValueError("Invalid theme")
                        rows = rotation_pool(v)
                        mode = get("mode", "auto")
                        if v and not any(
                            mode in ("auto", "shared")
                            or (r["w"] >= r["h"]) == (mode == "landscape")
                            for r in rows
                        ):
                            raise ValueError("No eligible images with these settings")
                        put("rotation_theme", json.dumps(v))
                    case "/flag":
                        if a["flag"] not in ("", "blocked", "star"):
                            raise ValueError()
                        q("update images set flag=? where file=?", (a["flag"], v))
                    case "/settings" if "plan" in a:
                        if catalogue.busy():
                            raise ValueError("Wait for the current download to finish")
                        catalogue.configure(a["plan"])
                    case "/settings":
                        save_rotation(a)
                    case "/backup":
                        snapshot()
                    case _:
                        raise ValueError()
                self.send(b"OK")
            except Exception as e:
                self.send_error(400, esc(str(e))[:180])

    with HTTPServer(("127.0.0.1", port), Handler) as server:
        try:
            server.service_actions, unsubscribe = monitor_events()
            print("Listening for GNOME monitor changes", flush=True)
        except Exception as exc:
            print("Monitor notifications unavailable:", exc, flush=True)
            server.serve_forever()
        else:
            try:
                server.serve_forever()
            finally:
                unsubscribe()


wiki_queue = WikiQueue(sys.modules[__name__])
catalogue = Catalogue(sys.modules[__name__])


if __name__ == "__main__":
    match sys.argv[1]:
        case "serve":
            serve()
        case "indicator":
            captions.run_menu(menu_items, ui_language)
        case "rotate":
            scheduled_rotation()
        case "install-timer":
            saved = get("rotation_anchor")
            if saved:
                write_timer(*rotation_interval(), datetime.fromisoformat(saved), restart=False)
            else:
                write_timer(int(get("minutes", 30)), "minute", datetime.now(), restart=False)
        case "wiki":
            wiki_queue.tick()
        case "refresh":
            refresh()
        case "backup":
            backup()
            snapshot()
        case "restore":
            for k, v in json.loads((root / "desktop.json").read_text()).items():
                if k in keys:
                    setting(k, v)
