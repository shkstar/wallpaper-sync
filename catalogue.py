"""Artist discovery, bounded offline downloads and local storage accounting."""
import datetime as dt
import fcntl
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.parse import urlencode, urlsplit
from thumbnails import Thumbnails

HERE = Path(__file__).parent
NGA = json.loads((HERE / "nga.json").read_text())
SEEDS = json.loads((HERE / "artworks.json").read_text())
KNOWN = sorted({w["artist"] for w in NGA + SEEDS} | {"Claude Monet", "Piet Mondrian"})
CMA = "https://openaccess-api.clevelandart.org/api/artworks/"
CMA_IMAGES = "https://openaccess-cdn.clevelandart.org/"
ALIASES = {"J. M. W. Turner": "Joseph Mallord William Turner"}
DAY = 86400


def is_4k(w, h):
    return max(w, h) >= 3840 and min(w, h) >= 2160


def museum_works(name, fetch):
    """Only exact artist credits, open originals, and no attributed/copy-after works."""
    artist = ALIASES.get(name, name)
    for skip in range(0, 500, 100):
        params = dict(artists=artist, cc0=1, has_image=1, limit=100, skip=skip)
        raw, _ = fetch(CMA + "?" + urlencode(params), limit=16000000)
        page = json.loads(raw)["data"]
        for obj in page:
            if obj.get("share_license_status") != "CC0":
                continue
            creators = obj.get("creators") or []
            if not any(
                c.get("role") == "artist" and not c.get("qualifier")
                and (c.get("description") or "").split(" (")[0].casefold() == artist.casefold()
                for c in creators
            ):
                continue
            full = (obj.get("images") or {}).get("full") or {}
            url = full.get("url", "")
            if not url.startswith(CMA_IMAGES) or not str(obj.get("url", "")).startswith(
                ("https://clevelandart.org/art/", "https://www.clevelandart.org/art/")
            ):
                continue
            w, h = int(full["width"]), int(full["height"])
            if not is_4k(w, h) or w*h > 80000000 or int(full.get("filesize") or 0) > 150000000:
                continue
            yield dict(url=url, source=obj["url"], artist=name, title=obj["title"],
                       thumbnail=((obj.get("images") or {}).get("web") or {}).get("url"),
                       year=obj.get("creation_date") or "", credit=obj.get("creditline") or "",
                       institution="Cleveland Museum of Art", rights="CC0",
                       accession=obj["accession_number"], width=w, height=h)
        if len(page) < 100:
            break


class Catalogue:
    def __init__(self, app):
        self.app = app
        self.thumbs = Thumbnails(app)
        self.q = app.q
        self.get = app.get
        self.put = app.put
        self.q("""CREATE TABLE IF NOT EXISTS rolling_files(
            url TEXT PRIMARY KEY, file TEXT UNIQUE, fetched INTEGER NOT NULL)""")

    def plan(self):
        return dict(gb=int(self.get("gb", 5)), interval=self.get("interval", "daily"),
                    days=int(self.get("days", 14)), sets=int(self.get("sets", 1)),
                    mode=self.get("downloads", "all"),
                    artists=json.loads(self.get("artists", "[]")))

    def configure(self, data):
        gb, days, sets = (int(data[k]) for k in ("gb", "days", "sets"))
        names = data["artists"]
        if not (1 <= gb <= 1000 and days in (7, 14, 30) and 1 <= sets <= 1440
                and data["mode"] in ("rolling", "all")
                and data["interval"] in ("daily", "weekly", "monthly")
                and isinstance(names, list) and len(names) <= 150
                and all(isinstance(n, str) and 0 < len(n.strip()) <= 100 for n in names)):
            raise ValueError("Invalid download plan")
        with self.app.db:
            self.q("begin immediate")
            if data["mode"] == "all":
                self.q("delete from rolling_files")
            self.put("artists", json.dumps(sorted(set(n.strip() for n in names))))
            self.put("downloads", data["mode"])
            self.put("interval", data["interval"])
            for k, v in (("gb", gb), ("days", days), ("sets", sets)):
                self.put(k, v)

    def used(self):
        total = 0
        for folder in (self.app.lib, self.app.root/"originals"):
            if not folder.is_dir():
                continue
            for path in folder.iterdir():
                try:
                    if path.is_file() and not path.name.endswith(".part"):
                        total += path.stat().st_size
                except FileNotFoundError:
                    pass  # A refresh can retire a file while the UI reads the meter.
        return total

    def due(self, plan):
        last = self.get("last_scheduled", "")
        today = dt.date.today()
        if not last:
            return today
        day = dt.date.fromisoformat(last)
        if plan["interval"] == "monthly":
            import calendar
            year, month = day.year + (day.month == 12), day.month % 12 + 1
            return dt.date(year, month, min(day.day, calendar.monthrange(year, month)[1]))
        return day + dt.timedelta(days=7 if plan["interval"] == "weekly" else 1)

    def busy(self):
        with (self.app.root/"refresh.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
        return False

    def state(self):
        plan = self.plan()
        artists = {n: [0, 0] for n in KNOWN + plan["artists"]}
        for r in self.q("select artist,w,h,category from images where file!='' and flag!='blocked'"):
            if r["artist"] and r["category"] == "Art":
                pair = artists.setdefault(r["artist"], [0, 0])
                if is_4k(r["w"], r["h"]):
                    pair[int(r["w"] < r["h"])] += 1
        cached = list(self.q("select file from rolling_files"))
        size = 0
        for row in cached:
            try:
                size += (self.app.lib/row[0]).stat().st_size
            except FileNotFoundError:
                pass
        check = dt.datetime.now()
        next_day = check.date() + dt.timedelta(days=int((check.hour,check.minute) >= (5,10)))
        return dict(plan=plan, wiki=self.app.wiki_queue.status(), artists=artists, used=self.used(), temporary=size,
                    previews=self.thumbs.listing(), previewBytes=self.thumbs.size(),
                    cached=len(cached), next=str(max(next_day,self.due(plan))),
                    status=self.get("catalogue_status", "") if self.busy() else "",
                    added=self.get("added", 0))

    def prune(self, plan, now, replacements):
        """Only files explicitly registered as rolling downloads can expire."""
        if plan["mode"] != "rolling" or not replacements:
            return
        with self.app.rotation_lock(), self.app.db:
            self.q("begin immediate")
            if self.plan() != plan:
                return
            active = set(json.loads(self.get("current", "[]")))
            expired = self.q("""select c.url,c.file from rolling_files c join images i
                on i.url=c.url and i.file=c.file where c.fetched<=? and i.flag=''
                and not exists(select 1 from wallpaper_details d where d.file=c.file)
                and not exists(select 1 from images x where x.file=c.file and x.url!=c.url) order by c.fetched""",
                (now - plan["days"] * DAY,)).fetchall()
            for url, file in expired:
                if file in active or not re.fullmatch(r"[a-f0-9]{64}\.(jpeg|png|webp|avif|tiff)", file):
                    continue
                path = self.app.lib / file
                if path.is_symlink():
                    continue
                if path.exists():
                    digest = hashlib.sha256()
                    with path.open("rb") as stream:
                        for block in iter(lambda: stream.read(1024*1024), b""):
                            digest.update(block)
                    if digest.hexdigest() != path.stem:
                        continue
                    path.unlink()
                self.q("update images set file='',status='remote' where url=?", (url,))
                self.q("delete from rolling_files where url=?", (url,))
                replacements -= 1
                if not replacements:
                    break

    def queue(self, name):
        records = {w["url"]: w for w in SEEDS + NGA if w["artist"] == name}
        if name == "Claude Monet":
            for group in self.app.MUSEUMS.values():
                for work in group:
                    records.setdefault(work["url"], work)
        try:
            for w in museum_works(name, self.app.fetch):
                records.setdefault(w["url"], w)
        except Exception as exc:
            print("Museum lookup deferred", name, str(exc)[:160], flush=True)
        return list(records.values())

    def preview_catalogue(self, names):
        self.put("catalogue_status", "Preparing previews")
        self.thumbs.local()
        inventory = {}
        for name in names:
            self.put("catalogue_status", name)
            inventory[name] = [dict(w, artist=name) for w in self.queue(name)]
        # Start each artist before filling deeper pages of the catalogue.
        from itertools import zip_longest
        self.put("catalogue_status", "Preparing previews")
        for batch in zip_longest(*inventory.values()):
            self.thumbs.prepare(w for w in batch if w)
        return inventory

    def expand(self, names, budget, inventory=None):
        pools = {}
        seen = {r["url"]: r for r in self.q("select url,file,status,flag,w,h from images")}
        for name in names:
            self.put("catalogue_status", name)
            todo = []
            for item in (inventory[name] if inventory is not None else self.queue(name)):
                r = seen.get(item["url"])
                if r and (r["file"] or r["flag"] == "blocked" or r["status"] in ("duplicate","small")):
                    continue
                todo.append(item)
            pools[name] = todo
        # Re-evaluate actual dimensions after every pass. Give each artist a turn.
        while any(pools.values()) and budget.room():
            def counts(name):
                return [sum(1 for w,h in self.q("""select w,h from images where artist=?
                    and category='Art' and file!='' and flag!='blocked'""", (name,))
                    if is_4k(w,h) and (w<h)==vertical) for vertical in (False,True)]
            def rank(name):
                h, v = counts(name)
                return (min(h, v), h + v == 0, h + v)
            for name in sorted(names, key=rank):
                if not budget.room():
                    break
                pool = pools[name]
                if not pool:
                    continue
                landscape, portrait = counts(name)
                def priority(item):
                    w,h = item.get("width",0),item.get("height",0)
                    return (not bool(w), (w<h) != (portrait<landscape),
                            item["url"] in seen, item["url"].endswith(".tif"))
                work = min(pool,key=priority)
                pool.remove(work)
                host = urlsplit(work["url"])
                if host.scheme + "://" + host.netloc in self.app.blocked:
                    continue
                self.put("catalogue_status", name)
                if self.app.wikimedia(work["url"]):
                    self.app.wiki_queue.work(dict(work, artist=name), followed=True)
                else:
                    self.app.collect((work["source"], name, 0, "Art"), budget=budget, work=work)

    def refresh(self, only=""):
        with (self.app.root/"refresh.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            request = self.get("refresh_request", "")
            self.put("refresh_request", "")
            plan = self.plan()
            today = dt.date.today()
            if not request and not only and self.due(plan) > today:
                return
            self.put("catalogue_status", "Checking sources")
            self.put("added", 0)
            try:
                sources = [] if request == "artists" else self.q("select * from sources").fetchall()
                for row in sources:
                    if self.app.wikimedia(row[0]) and (not only or only == row[0]):
                        record = getattr(self.app, "ARTWORKS", {}).get(row[0])
                        if record:
                            self.app.wiki_queue.work(record, origin=row[0], category=row[3],
                                                     preview_only=request=="previews")
                        else:
                            self.app.wiki_queue.add("page", row[0], origin=row[0], artist=row[1],
                                                    category=row[3], preview_only=request=="previews")
                sources = [r for r in sources if not self.app.wikimedia(r[0])]
                inventory = self.preview_catalogue(plan["artists"] if not only else [])
                discovered = {}
                for row in sources:
                    if only and only != row[0]:
                        continue
                    try:
                        discovered[row[0]] = self.thumbs.source(row)
                    except Exception as exc:
                        self.put("note"+row[0], str(exc)[:200])
                if request == "previews":
                    return
                budget = Budget(self, plan)
                if budget.rolling and not only:
                    pending = self.app.wiki_queue.status()["originals"]
                    budget.available -= min(pending, (budget.available + 3) // 4)
                if request == "artists" and plan["artists"] and budget.room():
                    self.expand(plan["artists"], budget, inventory)
                if request != "artists":
                    for row in sources:
                        if row[0] not in discovered:
                            continue
                        if not budget.room():
                            break
                        try:
                            self.put("catalogue_status", row["artist"])
                            self.put("note"+row[0], "Refreshing…")
                            # Reserve room for artist discovery alongside gallery imports.
                            if plan["artists"] and budget.rolling:
                                budget.gallery_end = max(1, budget.available // 4)
                            self.app.collect(row, budget=budget, discovered=discovered[row[0]])
                        except Exception as exc:
                            self.put("note"+row[0], str(exc)[:200])
                        finally:
                            budget.gallery_end = None
                if not only and request != "artists" and plan["artists"] and budget.room():
                    self.expand(plan["artists"], budget, inventory)
                self.thumbs.local()
                if budget.added and budget.rolling:
                    total = self.q("select count(*) from rolling_files").fetchone()[0]
                    self.prune(plan, time.time(), max(0, total - budget.limit))
                if not only and request != "artists":
                    self.put("last_scheduled", str(today))
            finally:
                self.put("catalogue_status", "")


class Budget:
    def __init__(self, catalogue, plan):
        self.catalogue, self.plan = catalogue, plan
        screens = json.loads(catalogue.get("current_layout", "{}")).get("screens", [])
        try:
            screens = catalogue.app.display_info() or screens
        except Exception:
            pass
        copies = max(1,len(screens)) if catalogue.get("mode","auto")=="auto" else 1
        self.limit = plan["days"] * plan["sets"] * copies
        self.rolling = plan["mode"] == "rolling"
        self.added = 0
        self.gallery_end = None
        # Download replacements before retiring old files. Protect offline users.
        occupied = catalogue.q("""select count(*) from rolling_files c join images i
            on i.url=c.url and i.file=c.file where c.fetched>? or i.flag!=''
            or exists(select 1 from wallpaper_details d where d.file=c.file)""",
            (time.time() - plan["days"] * DAY,)).fetchone()[0]
        self.available = max(0, self.limit - occupied)
        self.expires = catalogue.q("select count(*) from rolling_files").fetchone()[0] - occupied
        self.full = False

    def room(self):
        if self.plan != self.catalogue.plan():
            return False
        if self.full or (self.expires == 0 and self.catalogue.used() >= self.plan["gb"]*10**9):
            return False
        if self.gallery_end is not None and self.added >= self.gallery_end:
            return False
        return not self.rolling or self.added < self.available

    def fit(self, size):
        """Make room only after the incoming file passes all content checks."""
        limit = self.plan["gb"] * 10**9
        if self.catalogue.used() + size <= limit:
            return True
        if self.rolling and self.expires:
            self.catalogue.prune(self.plan, time.time(), 1)
            self.expires -= 1
            if self.catalogue.used() + size <= limit:
                return True
        self.full = True
        return False

    def accepted(self, url, file):
        if self.rolling and self.catalogue.get("downloads") == "rolling":
            self.catalogue.q("insert or replace into rolling_files values(?,?,?)",
                             (url,file,int(time.time())))
        self.added += 1
        self.catalogue.put("added",self.added)
