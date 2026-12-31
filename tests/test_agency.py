import sys, sqlite3, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
import agency
import app

class AgencyTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:')
        self.c.row_factory=sqlite3.Row
        self.c.execute('CREATE TABLE channels(id TEXT PRIMARY KEY)')
        self.c.execute("INSERT INTO channels VALUES ('channel1')")
        agency.init(self.c)
    def tearDown(self): self.c.close()
    def test_prospect_update(self):
        d=dict(kind='prospect',name='Sample',platform='YouTube',status='Identified')
        ident=agency.save(self.c,d)
        agency.save(self.c,dict(d,id=ident,status='Won'),True)
        self.assertEqual(agency.list_records(self.c)[0]['status'],'Won')
    def test_experiment_and_costs(self):
        agency.save(self.c,dict(kind='experiment',channel_id='channel1',title='Opening',hypothesis='Clear opening',action='Short intro',metric='Watch time',review_date='2026-12-31'))
        agency.save(self.c,dict(kind='worklog',channel_id='channel1',date='2026-12-31',hours=2,cost=100,revenue=1999))
        self.assertEqual(len(agency.list_records(self.c)),2)
    def test_unknown_channel(self):
        with self.assertRaises(ValueError):
            agency.save(self.c,dict(kind='worklog',channel_id='missing',date='2026-12-31',hours=1))
    def test_hindi_report(self):
        v=app.parse_csv((ROOT/'studio/sample.csv').read_text())
        report=agency.hindi_report(app.local_report(v))
        self.assertTrue(report['recommendations'])
        self.assertIn('वीडियो',report['limitations'])

if __name__=='__main__': unittest.main()
