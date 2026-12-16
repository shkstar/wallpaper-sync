"""Offline thumbnail sync, cache and ordering checks."""
import io
import os
import tempfile
from unittest.mock import patch
from PIL import Image

with tempfile.TemporaryDirectory() as home:
    os.environ["WALL_HOME"] = home
    import sync
    from thumbnails import preview_url

    sync.q("delete from sources")
    sync.q("insert into sources(url,artist,category) values('https://example.org/','Test','Art')")
    cat = sync.catalogue
    cat.configure(dict(artists=["Test"], mode="rolling", days=7, sets=1, interval="daily",gb=1))
    src = "https://api.nga.gov/iiif/example/full/full/0/default.jpg"
    thumb = "https://api.nga.gov/iiif/example/full/!200,200/0/default.jpg"
    work = dict(source="https://www.nga.gov/art", artist="Test", rights="Open Access",
                title="View", url=src, width=3840, height=2160)
    assert preview_url(work) == thumb
    assert preview_url(dict(url="https://openaccess-cdn.clevelandart.org/1/1_full.tif")).endswith("1_web.jpg")
    assert not preview_url(dict(url="https://example.org/full.jpg"))
    page=b'<img srcset="sm.jpg 320w, lg.jpg 4000w">'
    small=io.BytesIO()
    Image.new("RGB",(640,400)).save(small,"PNG")
    big=io.BytesIO()
    Image.new("RGB",(3840,2160)).save(big,"JPEG")
    requests=[]
    def fetch(url,**kw):
        requests.append(url)
        if url=="https://example.org/":
            return page,url
        if url in (thumb,"https://example.org/sm.jpg"):
            return small.getvalue(),url
        if url==src:
            return big.getvalue(),url
        raise AssertionError(url)
    with patch.object(sync,"fetch",fetch),patch.object(cat,"queue",return_value=[work]),patch.object(sync,"display_info",return_value=[]):
        sync.put("refresh_request","previews")
        sync.refresh()
        assert requests==[thumb,"https://example.org/","https://example.org/sm.jpg"],requests
        assert not list(sync.lib.iterdir()) and not cat.used()
        assert cat.state()["cached"]==0 and cat.state()["previewBytes"]>0
        assert len(cat.thumbs.listing())==2
        for item in cat.thumbs.listing():
            img=Image.open(io.BytesIO(cat.thumbs.read(item["id"])))
            assert img.format=="JPEG" and max(img.size)<=320 and not item["local"]
        sync.put("refresh_request","artists")
        sync.refresh()
        assert requests[-1]==src and requests.count(thumb)==1
        assert cat.state()["cached"]==1
        assert sum(w["local"] for w in cat.thumbs.listing())==1
        sync.q("update images set flag='blocked'")
        assert len(cat.thumbs.listing())==1
        sync.q("update images set flag=''")
        sync.q("delete from thumbnails")
        requests.clear()
        sync.put("refresh_request","artists")
        sync.refresh()
        assert not requests and cat.thumbs.listing()[0]["local"]
    print("Thumbnail sync, ordering and storage checks passed")
