"""Small catalogue previews. Never fetch an original to make a preview."""
import hashlib
import io
from urllib.parse import urlsplit
from PIL import Image, ImageOps

MAX_CACHE = 64_000_000


def preview_url(work):
    url = work["url"]
    if url.startswith("https://api.nga.gov/iiif/") and "/full/" in url:
        return url.split("/full/")[0] + "/full/!200,200/0/default.jpg"
    if url.startswith("https://openaccess-cdn.clevelandart.org/"):
        small = work.get("thumbnail") or ""
        if small.startswith("https://openaccess-cdn.clevelandart.org/") and small != url:
            return small
        if url.endswith("_full.tif"):
            return url.removesuffix("_full.tif") + "_web.jpg"
    variant = work.get("gallery_preview", "")
    return variant if variant != url else ""


class Thumbnails:
    def __init__(self, app):
        self.app = app
        self.q = app.q
        self.q("""create table if not exists thumbnails(
            id text primary key, url text unique, artist text, title text,
            source text, rights text, jpeg blob not null)""")

    def size(self):
        return self.q("select coalesce(sum(length(jpeg)),0) from thumbnails").fetchone()[0]

    def listing(self):
        return [dict(r) for r in self.q("""select t.id,t.artist,t.title,t.source,t.rights,
            case when i.file!='' then 1 else 0 end as local
            from thumbnails t left join images i on t.url=i.url
            where coalesce(i.flag,'')!='blocked' and coalesce(i.status,'')!='duplicate'
            order by t.artist,t.title,t.id""")]

    def read(self, key):
        row = self.q("select jpeg from thumbnails where id=?", (key,)).fetchone()
        return row[0] if row else None

    def save(self, work, stream, remote=False):
        with Image.open(stream) as image:
            if image.width * image.height > (8000000 if remote else 80000000):
                return
            image.thumbnail((320,320))
            image = ImageOps.exif_transpose(image).convert("RGB")
            out = io.BytesIO()
            image.save(out, "JPEG", quality=80, optimize=True)
        data = out.getvalue()
        if self.size() + len(data) > MAX_CACHE:
            return
        url = work["url"]
        self.q("insert or ignore into thumbnails values(?,?,?,?,?,?,?)", (
            hashlib.sha256(url.encode()).hexdigest(), url, work["artist"],
            work.get("title") or work["artist"], work["source"], work.get("rights") or "", data))

    def local(self):
        for r in self.q("""select i.* from images i left join thumbnails t on i.url=t.url
            where t.id is null and i.file!='' and i.flag!='blocked'""").fetchall():
            try:
                self.save(dict(r), self.app.lib/r["file"])
            except (ValueError, OSError, Image.DecompressionBombError) as exc:
                print("Local preview unavailable:", exc, flush=True)

    def source(self, row):
        url, artist = row[:2]
        works = self.app.MUSEUMS.get(url)
        if url in getattr(self.app, "ARTWORKS", {}):
            works = [self.app.ARTWORKS[url]]
        if works:
            self.prepare(dict(w, artist=artist) for w in works)
            return None
        raw, base = self.app.fetch(url, limit=8000000)
        variants = {}
        urls = self.app.discover(raw, base, variants)
        self.prepare(dict(url=v, artist=artist, source=url, gallery_preview=small)
                     for v, small in list(variants.items())[:150])
        return base, urls

    def prepare(self, works):
        for work in works:
            url = work["url"]
            if self.q("select 1 from thumbnails where url=?", (url,)).fetchone():
                continue
            if self.q("""select 1 from images where url=? and
                        (flag='blocked' or status in ('duplicate','small') or file!='')""",
                      (url,)).fetchone():
                continue
            if self.app.wikimedia(url):
                self.app.wiki_queue.work(work, preview_only=True, thumb=work.get("gallery_preview"))
                continue
            thumb = preview_url(work)
            if not thumb or self.size() >= MAX_CACHE:
                continue
            host = urlsplit(thumb)
            if host.scheme + "://" + host.netloc in self.app.blocked:
                continue
            try:
                raw, final = self.app.fetch(thumb, limit=3_000_000)
                if final != url:
                    self.save(work, io.BytesIO(raw), remote=True)
            except Exception as exc:
                print("Remote preview unavailable:", work["artist"], str(exc)[:110], flush=True)
