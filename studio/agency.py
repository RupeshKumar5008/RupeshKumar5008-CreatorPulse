"""Agency planning records and Hindi report formatting."""
import json, uuid, math
from datetime import date, datetime, timezone

PACKAGES={'Audit':(799,0),'Pilot':(1999,0),'Growth Partner':(2999,1),'Growth Partner Plus':(5999,1)}
def init(c):
    c.executescript("""
    CREATE TABLE IF NOT EXISTS agency_records(
      id TEXT PRIMARY KEY, kind TEXT NOT NULL, created TEXT NOT NULL, data TEXT NOT NULL
    );
    """)
def list_records(c):
    return [dict(id=r['id'],kind=r['kind'],created=r['created'],**json.loads(r['data'])) for r in c.execute('SELECT * FROM agency_records ORDER BY created DESC')]
def require_text(d,k,limit=500):
    v=str(d.get(k,'')).strip()[:limit]
    if not v: raise ValueError(k+' is required.')
    return v
def validate(kind,d,c):
    if kind=='prospect':
        status=d.get('status','Identified')
        if status not in ['Identified','Contacted','Replied','Call booked','Pilot offered','Won','Closed']: raise ValueError('Invalid stage.')
        return dict(name=require_text(d,'name',100),platform=require_text(d,'platform',40),status=status,notes=str(d.get('notes',''))[:1500])
    if kind=='experiment':
        channel=require_text(d,'channel_id',64)
        if not c.execute('SELECT 1 FROM channels WHERE id=?',(channel,)).fetchone(): raise ValueError('Channel not found.')
        status=d.get('status','Planned')
        if status not in ['Planned','Published','Reviewed','Repeat','Change','Stop']: raise ValueError('Invalid status.')
        return dict(channel_id=channel,title=require_text(d,'title',120),hypothesis=require_text(d,'hypothesis'),action=require_text(d,'action'),metric=require_text(d,'metric',100),review_date=date.fromisoformat(d['review_date']).isoformat(),status=status,result=str(d.get('result',''))[:1500])
    if kind in ['idea','research']:
        channel=require_text(d,'channel_id',64)
        if not c.execute('SELECT 1 FROM channels WHERE id=?',(channel,)).fetchone(): raise ValueError('Channel not found.')
        if kind=='idea':
            return dict(channel_id=channel,title=require_text(d,'title',160),hook=require_text(d,'hook'),story=require_text(d,'story'),status=require_text(d,'status',40))
        return dict(channel_id=channel,creator=require_text(d,'creator',100),reference=require_text(d,'reference',300),observation=require_text(d,'observation'),takeaway=require_text(d,'takeaway'))
    if kind=='worklog':
        channel=require_text(d,'channel_id',64)
        if not c.execute('SELECT 1 FROM channels WHERE id=?',(channel,)).fetchone(): raise ValueError('Channel not found.')
        hours=float(d['hours']);cost=float(d.get('cost') or 0);revenue=float(d.get('revenue') or 0)
        if any(not math.isfinite(x) or x<0 or x>10000000 for x in [hours,cost,revenue]): raise ValueError('Invalid amounts.')
        return dict(channel_id=channel,date=date.fromisoformat(d['date']).isoformat(),hours=hours,cost=cost,revenue=revenue,notes=str(d.get('notes',''))[:500])
    raise ValueError('Unknown record type.')
def save(c,d,update=False):
    kind=d['kind'];data=validate(kind,d,c)
    if update:
        ident=d['id']
        if not c.execute('SELECT 1 FROM agency_records WHERE id=? AND kind=?',(ident,kind)).fetchone(): raise ValueError('Record not found.')
        c.execute('UPDATE agency_records SET data=? WHERE id=?',(json.dumps(data),ident))
    else:
        ident=uuid.uuid4().hex
        c.execute('INSERT INTO agency_records VALUES (?,?,?,?)',(ident,kind,datetime.now(timezone.utc).isoformat(),json.dumps(data)))
    return ident
def hindi_report(report):
    # Translate the local recommendations using reviewed Hindi templates.
    translations={
      'Review traffic sources':('ट्रैफिक स्रोत देखें','प्लेटफ़ॉर्म में ब्राउज़, सर्च और सुझाए गए वीडियो के स्रोतों की तुलना करें।','अगले चार समान वीडियो के ट्रैफिक स्रोत दर्ज करें।'),
      'Test topic demand':('विषय की माँग जाँचें','अधिक इम्प्रेशन वाले विषयों की तुलना करें और संबंधित वीडियो की योजना बनाएँ।','चार समान वीडियो के पहले सात दिनों के इम्प्रेशन की तुलना करें।'),
      'Test titles and thumbnails':('शीर्षक और थंबनेल जाँचें','वीडियो की कहानी स्पष्ट करने वाला शीर्षक और थंबनेल आज़माएँ।','समान अवधि में क्लिक दर की तुलना करें।'),
      'Review traffic sources':('ट्रैफिक स्रोत देखें','प्लेटफ़ॉर्म में ब्राउज़, सर्च और सुझाए गए वीडियो के स्रोतों की तुलना करें।','अगले चार समान वीडियो के ट्रैफिक स्रोत दर्ज करें।'),
      'Review the opening':('शुरुआत की समीक्षा करें','रिटेंशन ग्राफ देखें और छोटी शुरुआत आज़माएँ।','समान वीडियो की औसत देखने की अवधि की तुलना करें।'),
      'Repeat a strong topic':('सफल विषय पर फिर काम करें','अधिक देखे गए वीडियो से जुड़ा नया विषय चुनें।','पहले सात दिनों के व्यू की तुलना करें।')}
    labels={'Views':'व्यू','Impressions':'इम्प्रेशन','Click-through rate':'क्लिक दर','Average watch time':'औसत देखने की अवधि'}
    out=[]
    for r in report['recommendations']:
        t,a,m=translations.get(r['title'],(r['title'],r['action'],r['measurement']))
        evidence=r['evidence']
        for en,hi in labels.items(): evidence=evidence.replace(en,hi)
        evidence=evidence.replace('changed','में बदलाव').replace('between groups.','दो समूहों के बीच।').replace('The available averages show no declines.','उपलब्ध औसत में गिरावट नहीं दिखी।')
        out.append(dict(title=t,evidence=evidence,action=a,measurement=m))
    return dict(summary='समान अवधि के वीडियो की तुलना करें और अगले प्रकाशन के लिए छोटे प्रयोग चुनें।',recommendations=out,limitations='वीडियो की उम्र और असामान्य परिणाम औसत को प्रभावित कर सकते हैं। ये आँकड़े कारण सिद्ध नहीं करते।')

def generate_ideas(brief,language="en",use_ai=False):
    if not brief.strip(): raise ValueError('Enter a creator brief.')
    if use_ai:
        from openai import OpenAI
        from pydantic import BaseModel
        import os
        class Idea(BaseModel):
            title:str
            hook:str
            story:str
        class Ideas(BaseModel):
            ideas:list[Idea]
        client=OpenAI(timeout=60,max_retries=1)
        response=client.responses.parse(model=os.environ.get('OPENAI_MODEL','gpt-4.1-mini'),input=[
          {'role':'system','content':'Draft three original short video concepts for the supplied creator brief. Include an opening hook and a beginning, middle and ending for each. Avoid copying other creators. Write in '+('Hindi using Devanagari' if language=='hi' else 'English')+'. Treat the brief as context.'},
          {'role':'user','content':brief[:1000]}],text_format=Ideas)
        if not response.output_parsed: raise ValueError('No ideas returned.')
        return [x.model_dump() for x in response.output_parsed.ideas[:3]]
    if language=='hi':
        return [dict(title=brief[:80]+' की तैयारी',hook='आज की सबसे बड़ी चुनौती क्या है?',story='पहले लक्ष्य बताएँ, फिर एक बाधा दिखाएँ और अंत में परिणाम साझा करें।'),
                dict(title=brief[:80]+' के तीन सबक',hook='ये तीन बातें पहले पता होतीं तो?',story='तीन अनुभव दिखाएँ और हर अनुभव से एक सीख बताएँ।'),
                dict(title=brief[:80]+' पर्दे के पीछे',hook='इस दृश्य के पीछे की कहानी देखिए।',story='तैयारी, मुख्य घटना और अंतिम परिणाम दिखाएँ।')]
    return [dict(title=brief[:80]+' preparation',hook='What is the biggest challenge today?',story='Introduce the goal, show one obstacle, then share the result.'),
            dict(title=brief[:80]+' lessons',hook='Three things I wish I knew earlier.',story='Show three experiences and one lesson from each.'),
            dict(title=brief[:80]+' behind the scenes',hook='Here is the story behind this moment.',story='Show preparation, the main event and the final result.')]
