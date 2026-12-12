import os,tempfile
from pathlib import Path
from io import BytesIO
from PIL import Image
with tempfile.TemporaryDirectory() as folder:
 os.environ['WALL_HOME']=folder
 import sync
 page=b'''<img src="logo.jpg"><img srcset="small.jpg 400w, wide.jpg 3840w">
 <img data-src="lazy.jpg"><div style="background-image:url(bg.jpg)"></div>
 <a href="/original.jpg"><img src="preview.jpg"></a><img src="/_next/image?url=%2Fimg.jpg&amp;w=128">'''
 base='https://example.org/'
 assert set(sync.discover(page,base))=={base+n+'.jpg' for n in ('wide','lazy','bg','original','img')}
 rp=sync.RobotFileParser()
 rp.parse(['User-agent: *','Disallow: /private','Disallow: /*secret$'])
 assert sync.allowed(rp,base) and not sync.allowed(rp,base+'private/image') and not sync.allowed(rp,base+'a/secret')
 for url in ['http://127.0.0.1','http://[::1]','file:///etc/hosts']:
  try:sync.public(url)
  except ValueError:continue
  raise AssertionError(url)
 buf=BytesIO();Image.new('RGB',(3840,2160)).save(buf,'PNG')
 sync.fetch=lambda url,**kw:(page if url==base else b'junk' if 'lazy' in url else buf.getvalue(),url)
 sync.collect((base,'Test',False))
 assert sync.q('select count(*) from images where status="accepted"').fetchone()[0]==1
 assert sync.q('select count(*) from images where status="duplicate"').fetchone()[0]==3
 assert sync.q('select count(*) from images where status like "error%"').fetchone()[0]==1
 print('Static tests passed')
