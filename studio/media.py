"""Local media library and publishing records."""
import json, uuid
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
MEDIA=ROOT/'media_files'
TYPES={'video/mp4':'.mp4','video/quicktime':'.mov','video/webm':'.webm','image/png':'.png','image/jpeg':'.jpg','image/webp':'.webp'}
def now(): return datetime.now(timezone.utc).isoformat()
def init(c):
    c.executescript("""
    CREATE TABLE IF NOT EXISTS assets(id TEXT PRIMARY KEY,name TEXT,mime TEXT,filename TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS publications(id TEXT PRIMARY KEY,created TEXT,data TEXT);
    """)
def state(c):
    assets=[dict(r) for r in c.execute('SELECT id,name,mime,created FROM assets ORDER BY created DESC')]
    pubs=[dict(id=r['id'],created=r['created'],**json.loads(r['data'])) for r in c.execute('SELECT * FROM publications ORDER BY created DESC')]
    return dict(assets=assets,publications=pubs)
def store(c,body,mime,name):
    if mime not in TYPES: raise ValueError('Choose an MP4, MOV, WebM, PNG, JPEG or WebP file.')
    if not body: raise ValueError('File is empty.')
    ident=uuid.uuid4().hex;filename=ident+TYPES[mime]
    MEDIA.mkdir(exist_ok=True)
    (MEDIA/filename).write_bytes(body)
    c.execute('INSERT INTO assets VALUES (?,?,?,?,?)',(ident,name[:160],mime,filename,now()))
    return ident
def asset(c,ident):
    row=c.execute('SELECT * FROM assets WHERE id=?',(ident,)).fetchone()
    if not row: raise ValueError('Media file not found.')
    return MEDIA/row['filename'],row['mime']
def save_publication(c,d,update=False):
    channel=d.get('channel_id','')
    if not c.execute('SELECT 1 FROM channels WHERE id=?',(channel,)).fetchone(): raise ValueError('Select a channel.')
    video=d.get('video_id','');_,mime=asset(c,video)
    if not mime.startswith('video/'): raise ValueError('Select a video.')
    thumb=d.get('thumbnail_id','')
    if thumb and not asset(c,thumb)[1].startswith('image/'): raise ValueError('Select an image for the thumbnail.')
    platform=d.get('platform')
    if platform not in ['YouTube','Instagram','Facebook']: raise ValueError('Select a platform.')
    status=d.get('status','Draft')
    if status not in ['Draft','Ready','Published manually','Needs review']: raise ValueError('Invalid status.')
    title=str(d.get('title','')).strip()[:160]
    if not title: raise ValueError('Enter a title.')
    url=str(d.get('url','')).strip()[:1000]
    if url and urlparse(url).scheme not in ['http','https']: raise ValueError('Use a full post URL.')
    if status=='Published manually' and not url: raise ValueError('Add the published post URL.')
    idea=str(d.get('idea_id',''))
    if idea and not c.execute("SELECT 1 FROM agency_records WHERE id=? AND kind='idea'",(idea,)).fetchone(): raise ValueError('Idea not found.')
    metrics={}
    for k in ['views','likes','shares','subscribers']:
        n=int(d.get(k) or 0)
        if n<0: raise ValueError('Metrics must be positive.')
        metrics[k]=n
    data=dict(channel_id=channel,video_id=video,thumbnail_id=thumb,platform=platform,status=status,title=title,description=str(d.get('description',''))[:5000],url=url,idea_id=idea,notes=str(d.get('notes',''))[:1000],**metrics)
    if update:
        ident=d['id']
        if not c.execute('SELECT 1 FROM publications WHERE id=?',(ident,)).fetchone(): raise ValueError('Record not found.')
        c.execute('UPDATE publications SET data=? WHERE id=?',(json.dumps(data),ident))
    else:
        ident=uuid.uuid4().hex
        c.execute('INSERT INTO publications VALUES (?,?,?)',(ident,now(),json.dumps(data)))
    return ident
