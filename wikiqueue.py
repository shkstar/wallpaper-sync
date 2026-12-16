"""Pace Wikimedia work across refreshes, manual clicks and restarts."""
from email.utils import parsedate_to_datetime
import fcntl
import hashlib
import io
import json
from pathlib import Path
import tempfile
import time
from urllib.parse import urlsplit, urljoin

from catalogue import Budget
from thumbnails import MAX_CACHE

INTERVAL = 900


def wikimedia(url):
    host = urlsplit(url).hostname or ""
    return host == "wikimedia.org" or host.endswith(".wikimedia.org")


def retry_delay(value, failures, now):
    floor = min(86400, 3600 * 2 ** min(5, failures))
    try:
        seconds = int(value) if value.isdigit() else parsedate_to_datetime(value).timestamp() - now
    except (AttributeError, TypeError, ValueError, OverflowError):
        seconds = 0
    return max(floor, seconds)


class WikiQueue:
    def __init__(self, app):
        self.app = app
        self.q, self.get, self.put = app.q, app.get, app.put
        self.running = False
        self.q("""create table if not exists wiki_tasks(
            kind text, url text, payload text, due real default 0,
            attempts integer default 0, primary key(kind,url))""")
        self.q("""create table if not exists wiki_rules(
            host text primary key, body blob, expires real)""")

    def robots(self, base):
        row = self.q("select body from wiki_rules where host=? and expires>?",
                     (base, time.time())).fetchone()
        if row:
            return row[0]
        data, _ = self.app.fetch(base + "/robots.txt", True, 2000000)
        self.q("replace into wiki_rules values(?,?,?)", (base,data,time.time()+43200))
        return data

    def pause(self, header):
        now = time.time()
        failures = int(self.get("wiki_failures", 0))
        until = now + retry_delay(header.strip(), failures, now)
        self.put("wiki_failures", failures+1)
        self.put("wiki_pause", max(until, self.get("wiki_pause",0)))
        print("Wikimedia cooldown until", time.ctime(until), flush=True)

    def status(self):
        total, originals = self.q(
            "select count(*),count(case when kind='file' then 1 end) from wiki_tasks"
        ).fetchone()
        return dict(pending=total, originals=originals,
                    pause=self.get("wiki_pause",0), next=self.get("wiki_next",0))

    def add(self, kind, url, **job):
        if not wikimedia(url):
            return
        if kind in ("file","thumbnail","record"):
            old = self.q("select file,flag,status from images where url=?",
                         (job["work"]["url"],)).fetchone()
            if old and (old[0] or old[1]=="blocked" or old[2] in ("small","duplicate")):
                return
            if kind!="file" and self.q("select 1 from thumbnails where url=?",
                                       (job["work"]["url"],)).fetchone():
                return
        if kind=="page":
            # A preview-only click cannot cancel an already scheduled full scan.
            old = self.q("select payload from wiki_tasks where kind='page' and url=?",
                         (url,)).fetchone()
            if old and not job["preview_only"]:
                self.q("update wiki_tasks set payload=? where kind='page' and url=?",
                       (json.dumps(job),url))
        self.q("insert or ignore into wiki_tasks(kind,url,payload) values(?,?,?)",
               (kind,url,json.dumps(job)))

    def work(self, work, origin="", category="Art", preview_only=False, thumb="", followed=False):
        args = dict(origin=origin, category=category, work=work, followed=followed)
        if thumb and thumb != work["url"] and wikimedia(thumb):
            self.add("thumbnail",thumb,**args)
        elif work.get("source","").startswith("https://commons.wikimedia.org/wiki/File:"):
            self.add("record",work["source"],**args)
        if not preview_only:
            self.add("file",work["url"],**args)

    def execute(self, kind, url, job, budget):
        app = self.app
        origin = job.get("origin")
        if origin and not self.q("select 1 from sources where url=?", (origin,)).fetchone():
            return
        if kind=="page":
            raw, base = app.fetch(url, limit=8000000)
            variants = {}
            links = app.discover(raw,base,variants)
            for original in links[:150]:
                if not wikimedia(original):
                    continue
                work = dict(url=original, source=url, artist=job["artist"])
                self.work(work,url,job["category"],job["preview_only"],variants.get(original))
            self.put("note"+url, str(len(links))+" candidates · Wikimedia")
            return
        work = job["work"]
        original = work["url"]
        if job.get("followed") and work["artist"] not in app.catalogue.plan()["artists"]:
            return
        old = self.q("select file,flag,status from images where url=?", (original,)).fetchone()
        if old and (old[0] or old[1]=="blocked" or old[2] in ("duplicate","small")):
            return
        if kind!="file":
            if self.q("select 1 from thumbnails where url=?",(original,)).fetchone():
                return
            if app.catalogue.thumbs.size() >= MAX_CACHE:
                return
        if kind=="record":
            raw,base=app.fetch(url,limit=8000000)
            page=app.lxml.html.document_fromstring(raw)
            for src in page.xpath('//*[@id="file"]//img/@src | //meta[@property="og:image"]/@content'):
                thumb=urljoin(base,src)
                if wikimedia(thumb) and "/thumb/" in thumb and thumb!=original:
                    self.add("thumbnail",thumb,**job)
                    break
        elif kind=="thumbnail":
            raw,final=app.fetch(url,limit=3000000)
            if final!=original:
                app.catalogue.thumbs.save(work,io.BytesIO(raw),remote=True)
        else:
            raw,_=app.fetch(url,limit=work.get("size",40000000))
            if work.get("sha1") and hashlib.sha1(raw).hexdigest()!=work["sha1"]:
                raise ValueError("Reviewed original changed")
            if work.get("sha256") and hashlib.sha256(raw).hexdigest()!=work["sha256"]:
                raise ValueError("Reviewed original changed")
            with tempfile.TemporaryDirectory(dir=app.root) as folder:
                path=Path(folder)/"image"
                path.write_bytes(raw)
                app.collect((origin or work["source"],work["artist"],0,job["category"]),
                            cached={url:path},budget=budget,work=work)
            row=self.q("select file,status from images where url=?",(url,)).fetchone()
            if not row or row[1] == "remote":
                raise RuntimeError("Storage or plan changed")
            if row[0]:
                app.catalogue.thumbs.save(work,app.lib/row[0])

    def tick(self):
        with (self.app.root/"wiki.lock").open("a") as lock:
            try:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                return
            now=time.time()
            if now < max(self.get("wiki_pause",0), self.get("wiki_next",0)):
                return
            task=self.q("""select kind,url,payload,attempts from wiki_tasks where due<=?
                order by case kind when 'file' then 1 else 0 end,rowid limit 1""",(now,)).fetchone()
            if not task:
                return
            kind,url,payload,attempts=task
            job=json.loads(payload)
            budget=None
            with (self.app.root/"refresh.lock").open("a") as refresh:
                if kind=="file":
                    try:
                        fcntl.flock(refresh,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    except BlockingIOError:
                        return
                    budget=Budget(self.app.catalogue,self.app.catalogue.plan())
                    if not budget.room():
                        return
                self.put("wiki_next",now+INTERVAL)
                self.running=True
                try:
                    self.execute(kind,url,job,budget)
                except Exception as exc:
                    status=getattr(getattr(exc,"response",None),"status_code",None)
                    print("Wikimedia",kind,"deferred:",str(exc)[:150],flush=True)
                    if status in (429,503) or (attempts<4 and status not in (403,404,410)
                            and str(exc) not in ("robots.txt","Reviewed original changed")):
                        due=max(self.get("wiki_pause",0),time.time()+retry_delay("",attempts,now))
                        self.q("update wiki_tasks set attempts=attempts+1,due=? where kind=? and url=?",
                               (due,kind,url))
                        return
                else:
                    self.put("wiki_failures",0)
                    print("Wikimedia processed",kind,flush=True)
                finally:
                    self.running=False
                self.q("delete from wiki_tasks where kind=? and url=?",(kind,url))
