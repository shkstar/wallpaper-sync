"""Offline catalogue, rolling safety, scheduling and pairing regression tests."""
import datetime as dt
import io
import json
import os
import tempfile
import time
from unittest.mock import patch

from PIL import Image

with tempfile.TemporaryDirectory() as home:
    os.environ["WALL_HOME"] = home
    import sync
    from catalogue import Budget, DAY, museum_works

    cat = sync.catalogue
    q = sync.q
    plan = dict(gb=3, artists=["Example"], interval="weekly", days=7, sets=1, mode="rolling")
    cat.configure(plan)
    assert cat.plan() == plan
    for key, value in (("gb", 0), ("days", -1), ("mode", "delete"), ("interval", "hourly")):
        try:
            cat.configure({**plan, key: value})
        except ValueError:
            continue
        raise AssertionError(key)
    sync.put("last_scheduled", "2028-01-31")
    assert str(cat.due(plan)) == "2028-02-07"
    assert str(cat.due(dict(plan, interval="monthly"))) == "2028-02-29"
    assert str(cat.due(dict(plan, interval="daily"))) == "2028-02-01"
    sync.put("last_scheduled", str(dt.date.today()))
    with patch.object(sync, "fetch", side_effect=AssertionError("Not due")):
        sync.refresh()
    w = dict(share_license_status="CC0", creators=[
        dict(role="artist",description="Example (1800–1870)",qualifier=None)],
        images=dict(full=dict(url="https://openaccess-cdn.clevelandart.org/Test.tif",
                              width=3840,height=2160,filesize=4000000)),
        url="https://clevelandart.org/art/1",title="Test",accession_number="1")
    data = [w, dict(w,share_license_status="Restricted"),dict(w,creators=[]),
            dict(w,creators=[dict(w["creators"][0],qualifier="after")])]
    assert len(list(museum_works("Example",lambda *a,**k:(json.dumps({"data":data}),"")))) == 1
    old = "a"*64+".jpeg"
    (sync.lib/old).write_bytes(b"old")
    q("""insert into images(url,file,w,h,artist,category)
        values('original',?,3840,2160,'Example','Art')""",(old,))
    buf=io.BytesIO()
    Image.new("RGB",(2160,3840)).save(buf,"JPEG")
    portrait = dict(url="https://example.org/p.jpg",source="https://example.org/p",
                    title="Portrait",rights="CC0",width=2160,height=3840)
    landscape = dict(portrait,url="https://example.org/l.jpg",width=3840,height=2160)
    with patch.object(sync,"display_info",return_value=[{},{}]), patch.object(
            cat,"queue",return_value=[landscape,portrait]), patch.object(
            sync,"fetch",return_value=(buf.getvalue(),"")) as request:
        budget=Budget(cat,plan)
        assert budget.limit==14
        cat.expand(plan["artists"],budget)
        assert request.call_args_list[0].args[0]==portrait["url"]
    assert cat.state()["artists"]["Example"]==[1,1]
    assert cat.state()["cached"]==1 and cat.used()==len(buf.getvalue())+3
    f=q("select file from rolling_files").fetchone()[0]
    file=sync.lib/f
    later=time.time()+8*DAY
    cat.prune(plan,time.time(),1)
    assert file.exists()
    cat.prune(plan,later,0)
    assert file.exists()
    sync.put("current",json.dumps([f]))
    cat.prune(plan,later,1)
    assert file.exists()
    sync.put("current","[]")
    q("update images set flag='star' where file=?",(f,))
    cat.prune(plan,later,1)
    assert file.exists()
    q("update images set flag=''")
    q("insert into wallpaper_details(file,title) values(?,'Edited')",(f,))
    cat.prune(plan,later,1)
    assert file.exists()
    q("delete from wallpaper_details")
    cat.prune(plan,later,1)
    assert not file.exists() and (sync.lib/old).exists()
    assert q("select status from images where url=?",(portrait["url"],)).fetchone()[0]=="remote"
    assert cat.used()==3
    cat.configure(dict(plan,mode="all"))
    assert not Budget(cat,cat.plan()).rolling
    print("Catalogue tests passed")
