"""Exercise throttling with a fake Wikimedia server. No external requests."""
from email.utils import formatdate
import io
import os
import tempfile
from unittest.mock import patch

from PIL import Image
import requests

with tempfile.TemporaryDirectory() as home:
    os.environ["WALL_HOME"]=home
    import sync
    from wikiqueue import INTERVAL, WikiQueue, retry_delay
    from urllib.parse import urlsplit

    now=1700000000
    assert retry_delay("9",0,now)==3600
    assert retry_delay("18000",1,now)==18000
    assert retry_delay(formatdate(now+15000,usegmt=True),1,now)==15000
    assert retry_delay("",22,now)==86400
    sync.q("delete from sources")
    source="https://commons.wikimedia.org/wiki/Category:Test"
    original="https://upload.wikimedia.org/wikipedia/commons/a/ab/Test.jpg"
    thumb="https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Test.jpg/300px-Test.jpg"
    sync.q("insert into sources(url,artist,category) values(?, 'Example', 'Art')",(source,))
    queue=sync.wiki_queue
    calls=[]
    def respond(url, **kw):
        calls.append(url)
        res=requests.Response()
        res.url=url
        res.status_code=200
        res._content_consumed=True
        if url.endswith("/robots.txt"):
            res._content=b"User-agent: *\nAllow: /"
        elif url==source and calls.count(source)<=2:
            res.status_code=429
            res.headers["Retry-After"]="10"
            res._content=b""
        elif url==source:
            res._content=f'<body><div id="mw-category-media"><img src="{thumb}"></div></body>'.encode()
        elif url in [original,thumb]:
            data=io.BytesIO()
            Image.new("RGB",(3840,2160) if url==original else (300,180)).save(data,"JPEG")
            res._content=data.getvalue()
        else:
            raise AssertionError(url)
        return res
    with (patch.object(sync,"public",urlsplit),patch.object(sync.session,"get",respond),
          patch.object(sync.time,"sleep"),patch.object(sync.time,"time",side_effect=lambda:now),
          patch.object(sync,"display_info",return_value=[])):
        sync.put("refresh_request","manual")
        sync.refresh()
        assert not calls and queue.status()["pending"]==1
        queue.tick()
        assert queue.status()["pause"]==now+3600 and queue.status()["pending"]==1
        now+=1800
        queue.tick()
        assert calls.count(source)==1
        now+=1800
        queue.tick()
        assert queue.status()["pause"]==now+7200
        now+=7200
        queue.tick()
        assert queue.status()["pending"]==2 and calls.count(source)==3
        sync.wiki_queue=WikiQueue(sync)
        queue=sync.wiki_queue
        queue.tick()
        assert not calls.count(thumb)
        now+=INTERVAL
        queue.tick()
        assert calls.count(thumb)==1 and not calls.count(original)
        assert len(sync.catalogue.thumbs.listing())==1
        now+=INTERVAL
        queue.tick()
        assert calls.count(original)==1 and not queue.status()["pending"]
        assert sync.q("select status from images").fetchone()[0]=="accepted"
        assert len([c for c in calls if c.endswith("/robots.txt")])==2
        sync.put("refresh_request","previews")
        sync.refresh()
        sync.q("delete from sources")
        now+=INTERVAL
        queue.tick()
        assert calls.count(source)==3
    if hasattr(sync, "ARTWORKS"):
        record=next(w for w in sync.ARTWORKS.values() if sync.wikimedia(w["url"]))
        sync.q("insert into sources(url,artist,category) values(?,?,'Art')",
               (record["source"],record["artist"]))
        sync.put("refresh_request","manual")
        sync.refresh()
        assert {r[0] for r in sync.q("select kind from wiki_tasks")}=={"record","file"}
    print("Wikimedia pacing and recovery passed")
