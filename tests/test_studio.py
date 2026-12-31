import importlib.util
import unittest
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
spec=importlib.util.spec_from_file_location('studio',ROOT/'studio'/'app.py')
studio=importlib.util.module_from_spec(spec)
spec.loader.exec_module(studio)

class StudioAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.csv=(ROOT/'studio'/'sample.csv').read_text()
        self.v=studio.parse_csv(self.csv)
    def test_template_and_order(self):
        self.assertGreaterEqual(len(self.v),4)
        self.assertEqual(self.v,sorted(self.v,key=lambda v:v['date']))
    def test_comparison(self):
        metrics={m['key']:m for m in studio.metrics(self.v)}
        self.assertLess(metrics['ctr']['change'],0)
        self.assertEqual(len(metrics),4)
    def test_report_has_measurement(self):
        report=studio.local_report(self.v)
        self.assertTrue(report['recommendations'])
        for item in report['recommendations']:
            self.assertTrue(all(item[k] for k in ('title','evidence','action','measurement')))
    def test_invalid_csv(self):
        with self.assertRaises(ValueError):
            studio.parse_csv('title,views\nExample,3')
        with self.assertRaises(ValueError):
            studio.parse_csv(self.csv.replace(',8,300',',101,300'))

if __name__=='__main__':
    unittest.main()
