import sys,sqlite3,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
import media,agency

class MediaTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old=media.MEDIA;media.MEDIA=Path(self.tmp.name)
        self.c=sqlite3.connect(':memory:');self.c.row_factory=sqlite3.Row
        self.c.execute('CREATE TABLE channels(id TEXT PRIMARY KEY)')
        self.c.execute("INSERT INTO channels VALUES ('c1')")
        agency.init(self.c);media.init(self.c)
    def tearDown(self):
        self.c.close();media.MEDIA=self.old;self.tmp.cleanup()
    def test_publication(self):
        video=media.store(self.c,b'example','video/mp4','Sample')
        thumb=media.store(self.c,b'image','image/png','Thumb')
        d=dict(channel_id='c1',video_id=video,thumbnail_id=thumb,platform='YouTube',title='Test',status='Published manually',url='https://example.com/post',views=100)
        ident=media.save_publication(self.c,d)
        media.save_publication(self.c,dict(d,id=ident,views=200),True)
        self.assertEqual(media.state(self.c)['publications'][0]['views'],200)
    def test_published_requires_link(self):
        video=media.store(self.c,b'example','video/mp4','Sample')
        with self.assertRaises(ValueError):
            media.save_publication(self.c,dict(channel_id='c1',video_id=video,platform='YouTube',title='Test',status='Published manually'))
