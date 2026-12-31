"""Export stored video metrics for analysis. Run with the database environment configured."""
import csv,json,sys
from server import db,execute
with db() as c:
    records=execute(c,'SELECT id,platform,created,videos FROM submissions').fetchall()
w=csv.writer(sys.stdout)
w.writerow(['submission_id','platform','submitted_at','date','title','impressions','views','ctr','avg_seconds'])
for ident,platform,created,raw in records:
    for v in json.loads(raw):
        w.writerow([ident,platform,created,v['date'],v['title'],v['impressions'],v['views'],v['ctr'],v['avg_seconds']])
