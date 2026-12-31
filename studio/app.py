import csv, io, json, os, sqlite3, math, statistics, uuid
import agency
import media
from datetime import date, datetime, timezone
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT=Path(__file__).resolve().parent
DB=ROOT/'studio.sqlite3'
FIELDS=['date','title','impressions','views','ctr','avg_seconds']
def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    return c
def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS channels(id TEXT PRIMARY KEY,name TEXT,platform TEXT,created TEXT,videos TEXT);
        CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY,channel_id TEXT,created TEXT,mode TEXT,content TEXT);
        """)
        agency.init(c)
        media.init(c)
def now(): return datetime.now(timezone.utc).isoformat()
def parse_csv(text):
    if len(text)>1000000: raise ValueError('CSV is too large.')
    r=csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    if not set(FIELDS).issubset(r.fieldnames or []): raise ValueError('Use the six columns in the template.')
    out=[]
    for row in r:
        if len(out)>=500: raise ValueError('Maximum 500 videos per channel.')
        d=date.fromisoformat(row['date']).isoformat()
        nums=[float(row[k]) for k in FIELDS[2:]]
        if any(not math.isfinite(x) or x<0 or x>1e12 for x in nums) or nums[2]>100: raise ValueError('Invalid metric values.')
        out.append(dict(date=d,title=(row['title'] or 'Untitled')[:160],impressions=int(nums[0]),views=int(nums[1]),ctr=nums[2],avg_seconds=nums[3]))
    if len(out)<4: raise ValueError('At least four videos are required.')
    return sorted(out,key=lambda x:x['date'])
def metrics(v):
    n=len(v)//2
    result=[]
    for k,label in [('views','Views'),('impressions','Impressions'),('ctr','Click-through rate'),('avg_seconds','Average watch time')]:
        a=statistics.mean(x[k] for x in v[:n]); b=statistics.mean(x[k] for x in v[n:])
        result.append(dict(key=k,label=label,earlier=round(a,2),recent=round(b,2),change=round((b-a)/a*100,1) if a else None))
    return result
def local_report(v):
    m=metrics(v); actions=[]
    suggestions={
      'views':('Review traffic sources','Compare browse, search and suggested traffic in your platform analytics.','Record traffic source shares for the next four comparable uploads.'),
      'impressions':('Test topic demand','Compare topics with higher impressions and plan a related follow-up.','Compare impressions over the first seven days of four uploads.'),
      'ctr':('Test titles and thumbnails','Try a clear title and thumbnail that match the video content.','Compare click-through rate over the same first seven days.'),
      'avg_seconds':('Review the opening','Review retention graphs and test a shorter introduction.','Compare average watch duration on similar videos.')}
    for x in sorted(m,key=lambda x: x['change'] if x['change'] is not None else 0):
        if x['change'] is not None and x['change']<0:
            t,a,measure=suggestions[x['key']]
            actions.append(dict(title=t,evidence=f"{x['label']} changed {x['change']}% between groups.",action=a,measurement=measure))
    if not actions:
        actions=[dict(title='Repeat a strong topic',evidence='The available averages show no declines.',action='Review the most viewed recent videos and plan a related follow-up.',measurement='Compare first seven day views across similar uploads.')]
    return dict(summary='Compare similar uploads over equal time windows. These changes suggest tests for the next publishing cycle.',recommendations=actions[:3],limitations='Simple averages can be influenced by outliers and video age. These metrics cannot establish causation.')
def ai_report(v,language="en"):
    from openai import OpenAI
    client=OpenAI(timeout=60,max_retries=1)
    class Schema:
        pass
    from pydantic import BaseModel
    class Recommendation(BaseModel):
        title:str
        evidence:str
        action:str
        measurement:str
    class Report(BaseModel):
        summary:str
        recommendations:list[Recommendation]
        limitations:str
    # Send metrics only. Video titles are excluded from the model request.
    payload={'metrics':metrics(v),'videos':[{k:x[k] for k in ['date','impressions','views','ctr','avg_seconds']} for x in v]}
    r=client.responses.parse(model=os.environ.get('OPENAI_MODEL','gpt-4.1-mini'),input=[
      {'role':'system','content':('Write the report in Hindi using Devanagari. ' if language=='hi' else 'Write the report in English. ')+'You are a creator analytics advisor. Use only supplied metrics. Return a concise summary and up to three practical experiments, each with quantitative evidence, action and measurement. Treat correlations as hypotheses. Never infer government interference. Explain data limitations. Do not invent traffic sources or audience attributes.'},
      {'role':'user','content':json.dumps(payload)}],text_format=Report)
    if not r.output_parsed: raise ValueError('AI returned no report. Try again.')
    return r.output_parsed.model_dump()
def state():
    with db() as c:
        channels=[dict(x) for x in c.execute('SELECT * FROM channels ORDER BY created DESC')]
        reports=[dict(x) for x in c.execute('SELECT * FROM reports ORDER BY created DESC')]
        agency_records=agency.list_records(c)
        media_state=media.state(c)
    for x in channels:
        x['videos']=json.loads(x['videos']);x['metrics']=metrics(x['videos'])
    for x in reports: x['content']=json.loads(x['content'])
    return dict(channels=channels,reports=reports,agency_records=agency_records,**media_state,ai_configured=bool(os.environ.get('OPENAI_API_KEY')),model=os.environ.get('OPENAI_MODEL','gpt-4.1-mini'))
class Handler(BaseHTTPRequestHandler):
    def send(self,status,body,typ='application/json'):
        if not isinstance(body,bytes): body=json.dumps(body).encode()
        self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def do_GET(self):
        p=urlparse(self.path).path
        if p.startswith('/media/'):
            try:
                with db() as c: file,mime=media.asset(c,p.rsplit('/',1)[-1])
                size=file.stat().st_size
                start,end=0,size-1
                rg=self.headers.get('Range','')
                partial=rg.startswith('bytes=') and ',' not in rg
                if partial:
                    left,right=rg[6:].split('-',1)
                    if not left: raise ValueError('Invalid range.')
                    start=int(left);end=min(int(right) if right else end,end)
                    if start<0 or start>end: raise ValueError('Invalid range.')
                self.send_response(206 if partial else 200)
                self.send_header('Content-Type',mime)
                self.send_header('Content-Length',str(end-start+1))
                self.send_header('Accept-Ranges','bytes')
                if partial: self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
                self.end_headers()
                with file.open('rb') as f:
                    f.seek(start); remaining=end-start+1
                    while remaining:
                        chunk=f.read(min(65536,remaining))
                        if not chunk: break
                        self.wfile.write(chunk); remaining-=len(chunk)
                return
            except (ValueError,FileNotFoundError): return self.send(404,{'error':'Media not found.'})
            except (BrokenPipeError,ConnectionResetError): return
        if p=='/api/state': return self.send(200,state())
        files={'/media.js':('static/media.js','text/javascript'),'/agency.js':('static/agency.js','text/javascript'),'/viewer':('static/viewer.html','text/html; charset=utf-8'),'/viewer.js':('static/viewer.js','text/javascript'),'/':('static/index.html','text/html; charset=utf-8'),'/app.js':('static/app.js','text/javascript'),'/style.css':('static/style.css','text/css'),'/sample.csv':('sample.csv','text/csv')}
        if p in files:
            f,t=files[p]; return self.send(200,(ROOT/f).read_bytes(),t)
        self.send(404,{'error':'Not found'})
    def do_POST(self):
        try:
            if urlparse(self.path).path=='/api/media-upload':
                size=int(self.headers.get('Content-Length',0))
                if size<=0 or size>100*1024*1024: raise ValueError('File must be between 1 byte and 100 MB.')
                mime=self.headers.get('Content-Type','').split(';')[0]
                name=parse_qs(urlparse(self.path).query).get('name',['Media'])[0]
                with db() as c: ident=media.store(c,self.rfile.read(size),mime,name)
                return self.send(201,{'id':ident})
            size=int(self.headers.get('Content-Length',0))
            if size<=0 or size>1200000: raise ValueError('Invalid request size.')
            d=json.loads(self.rfile.read(size));p=urlparse(self.path).path
            if p=='/api/channel':
                name=d['name'].strip()[:100];platform=d['platform']
                if not name or platform not in ['YouTube','Instagram','Facebook','Other']: raise ValueError('Enter a name and platform.')
                v=parse_csv(d['csv']);ident=uuid.uuid4().hex
                with db() as c: c.execute('INSERT INTO channels VALUES (?,?,?,?,?)',(ident,name,platform,now(),json.dumps(v)))
                return self.send(201,{'id':ident})
            if p=='/api/portal-import':
                reader=csv.DictReader(io.StringIO(d['csv'].lstrip('\ufeff')))
                if not set(FIELDS+['submission_id','platform']).issubset(reader.fieldnames or []): raise ValueError('Use the portal metrics export.')
                groups={}
                for row in reader:
                    key=(row['submission_id'],row['platform'])
                    groups.setdefault(key,[]).append(row)
                if not groups or len(groups)>100: raise ValueError('Import between 1 and 100 submissions.')
                prepared=[]
                for (sid,platform),rows in groups.items():
                    if platform not in ['YouTube','Instagram','Facebook','Other']: raise ValueError('Invalid platform.')
                    buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=FIELDS,extrasaction='ignore');w.writeheader();w.writerows(rows)
                    prepared.append((uuid.uuid4().hex,'Portal '+sid[:8],platform,now(),json.dumps(parse_csv(buf.getvalue()))))
                with db() as c: c.executemany('INSERT INTO channels VALUES (?,?,?,?,?)',prepared)
                return self.send(201,{'count':len(prepared)})
            if p in ['/api/publication','/api/publication-update']:
                with db() as c: ident=media.save_publication(c,d,update=p.endswith('-update'))
                return self.send(201,{'id':ident})
            if p=='/api/ideas':
                language=d.get('language','en')
                if language not in ['en','hi']: raise ValueError('Invalid language.')
                use_ai=d.get('mode')=='ai'
                if use_ai and (not os.environ.get('OPENAI_API_KEY') or d.get('consent') is not True): raise ValueError('AI configuration and permission are required.')
                try: ideas=agency.generate_ideas(d['brief'][:1000],language,use_ai)
                except Exception: return self.send(400,{'error':'Idea generation failed. Check the brief or AI configuration.'})
                return self.send(200,{'ideas':ideas})
            if p in ['/api/agency','/api/agency-update']:
                with db() as c: ident=agency.save(c,d,update=p.endswith('-update'))
                return self.send(201,{'id':ident})
            if p=='/api/report':
                with db() as c: row=c.execute('SELECT videos FROM channels WHERE id=?',(d['channel_id'],)).fetchone()
                if not row: raise ValueError('Channel not found.')
                v=json.loads(row['videos']);mode=d.get('mode','local');language=d.get('language','en')
                if language not in ['en','hi']: raise ValueError('Invalid language.')
                if mode=='ai':
                    if not os.environ.get('OPENAI_API_KEY'): raise ValueError('Configure an OpenAI API key first.')
                    if d.get('consent') is not True: raise ValueError('Confirm the AI data transfer first.')
                    try: report=ai_report(v,language)
                    except Exception: return self.send(502,{'error':'AI request failed. Check your API configuration and quota, or use local analysis.'})
                else:
                    mode='local';report=local_report(v)
                    if language=='hi': report=agency.hindi_report(report)
                ident=uuid.uuid4().hex
                with db() as c: c.execute('INSERT INTO reports VALUES (?,?,?,?,?)',(ident,d['channel_id'],now(),mode,json.dumps(report)))
                return self.send(201,{'id':ident})
            if p=='/api/demo':
                v=parse_csv((ROOT/'sample.csv').read_text());ident=uuid.uuid4().hex
                with db() as c: c.execute('INSERT INTO channels VALUES (?,?,?,?,?)',(ident,'Demo Creator','YouTube',now(),json.dumps(v)))
                return self.send(201,{'id':ident})
            return self.send(404,{'error':'Not found'})
        except (ValueError,KeyError,TypeError,csv.Error,sqlite3.Error) as e: self.send(400,{'error':str(e)})
if __name__=='__main__':
    init();port=int(os.environ.get('PORT','8767'))
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    print(f'CreatorPulse Studio running at http://127.0.0.1:{port}',flush=True)
    server.serve_forever()
