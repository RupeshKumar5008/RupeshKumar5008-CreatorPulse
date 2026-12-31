import csv, io, json, os, math, uuid, sqlite3, statistics
from pathlib import Path
from datetime import date
from urllib.parse import parse_qs

ROOT=Path(__file__).parent
DATABASE=os.environ.get('DATABASE_URL')
def db():
    if DATABASE:
        import psycopg
        return psycopg.connect(DATABASE)
    return sqlite3.connect(ROOT/'submissions.sqlite3')
def execute(c,sql,args=()):
    return c.execute(sql.replace('?', '%s') if DATABASE else sql,args)
def init():
    with db() as c:
        execute(c,'CREATE TABLE IF NOT EXISTS submissions (id TEXT PRIMARY KEY, platform TEXT NOT NULL, created TEXT NOT NULL, videos TEXT NOT NULL)')
def parse_csv(text):
    if len(text)>500000: raise ValueError('CSV exceeds 500 KB.')
    reader=csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    fields=['date','title','impressions','views','ctr','avg_seconds']
    if not set(fields).issubset(reader.fieldnames or []): raise ValueError('CSV needs all six columns shown in the template.')
    videos=[]
    for r in reader:
        if len(videos)>=500: raise ValueError('Maximum 500 videos.')
        day=date.fromisoformat(r['date']).isoformat()
        nums=[float(r[k]) for k in fields[2:]]
        if any(not math.isfinite(n) or n<0 or n>10**12 for n in nums) or nums[2]>100: raise ValueError('Invalid metric value.')
        videos.append(dict(date=day,title=(r['title'] or 'Untitled')[:160],impressions=int(nums[0]),views=int(nums[1]),ctr=nums[2],avg_seconds=nums[3]))
    if len(videos)<4: raise ValueError('Provide at least four videos.')
    return sorted(videos,key=lambda x:x['date'])
def analyze(v):
    n=len(v)//2
    result=[]
    for key,label,advice in [
      ('views','Views','Compare the changes in impressions and click-through rate.'),
      ('impressions','Impressions','Review traffic sources and any notices in the platform dashboard.'),
      ('ctr','Click-through rate','Try clearer titles or thumbnails on comparable videos.'),
      ('avg_seconds','Average viewing duration','Review the opening of comparable videos and test a shorter introduction.')]:
        a=statistics.mean(x[key] for x in v[:n]); b=statistics.mean(x[key] for x in v[n:])
        result.append(dict(label=label,earlier=round(a,2),recent=round(b,2),change=round((b-a)/a*100,1) if a else None,advice=advice))
    return result
def reply(start,status,body,ctype='application/json'):
    if not isinstance(body,bytes): body=json.dumps(body).encode()
    start(status,[('Content-Type',ctype),('Content-Length',str(len(body))),('Cache-Control','no-store')])
    return [body]
def app(env,start):
    path=env.get('PATH_INFO','/'); method=env.get('REQUEST_METHOD','GET')
    try:
      if method=='GET' and path in ['/','/app.js','/style.css','/sample.csv']:
        files={'/':('static/index.html','text/html; charset=utf-8'),'/app.js':('static/app.js','text/javascript'),'/style.css':('static/style.css','text/css'),'/sample.csv':('sample.csv','text/csv')}
        file,typ=files[path]; return reply(start,'200 OK',(ROOT/file).read_bytes(),typ)
      if method=='POST' and path=='/api/submit':
        size=int(env.get('CONTENT_LENGTH') or 0)
        if size<=0 or size>600000: raise ValueError('Invalid submission size.')
        d=json.loads(env['wsgi.input'].read(size))
        if d.get('consent') is not True: raise ValueError('Consent is required.')
        platform=d.get('platform')
        if platform not in ['YouTube','Instagram','Facebook','Other']: raise ValueError('Select a platform.')
        videos=parse_csv(d['csv']); ident=uuid.uuid4().hex
        from datetime import datetime, timezone
        with db() as c:
            execute(c,'INSERT INTO submissions VALUES (?,?,?,?)',(ident,platform,datetime.now(timezone.utc).isoformat(),json.dumps(videos)))
        return reply(start,'201 Created',dict(id=ident,analysis=analyze(videos),count=len(videos)))
      if method=='GET' and path=='/api/overview':
        with db() as c: records=execute(c,'SELECT platform,videos FROM submissions').fetchall()
        groups={}
        for platform,raw in records:
          videos=json.loads(raw)
          group=groups.setdefault(platform,{'submissions':0,'videos':0,'views':0,'changes':[]})
          group['submissions']+=1; group['videos']+=len(videos)
          group['views']+=sum(v['views'] for v in videos)
          change=analyze(videos)[0]['change']
          if change is not None: group['changes'].append(change)
        for g in groups.values():
          changes=g.pop('changes')
          g['mean_view_change']=round(statistics.mean(changes),1) if changes else None
        return reply(start,'200 OK',dict(submissions=len(records),platforms=groups))
      if method=='GET' and path.startswith('/api/report/'):
        ident=path.rsplit('/',1)[-1]
        with db() as c: row=execute(c,'SELECT platform,created,videos FROM submissions WHERE id=?',(ident,)).fetchone()
        if not row: return reply(start,'404 Not Found',{'error':'Report not found.'})
        v=json.loads(row[2]); return reply(start,'200 OK',dict(platform=row[0],created=row[1],videos=v,analysis=analyze(v)))
      return reply(start,'404 Not Found',{'error':'Not found.'})
    except (ValueError,KeyError,TypeError,csv.Error) as e:
      return reply(start,'400 Bad Request',{'error':str(e)})
init()
if __name__=='__main__':
    from wsgiref.simple_server import make_server
    with make_server('127.0.0.1',int(os.environ.get('PORT','8766')),app) as s:
        print('CreatorPulse Web: http://127.0.0.1:8766',flush=True)
        s.serve_forever()
