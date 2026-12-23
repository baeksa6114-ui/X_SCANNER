import json
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path

from cti_store import classify, connect, effective, fetch_posts, save_post, settings

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = connect(Path(self.tmp.name) / 'test.sqlite')
        self.cfg = settings()
        self.post = {'tweet_id':'1','username':'DarkWebInformer', 'text':'🇰🇷 personal data for sale and ransomware data breach', 'created_at':'2026-01-01T15:00:00Z'}
    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()
    def test_multi_label_and_no_word_alone(self):
        kr,terms,types = classify(self.post['text'],self.cfg)
        self.assertTrue(kr)
        self.assertEqual(len(types),3)
        self.assertEqual(list(classify('Korea database',self.cfg)[2]), ['기타 또는 분류 어려움'])
    def test_dedup_and_manual_override_survives(self):
        save_post(self.db,self.post,self.cfg)
        self.db.execute('UPDATE posts SET manual_korea=0, manual_types=?, review=? WHERE id=?',(json.dumps(['랜섬웨어 관련 언급 후보'],ensure_ascii=False),'검토 완료','1'))
        save_post(self.db,self.post,self.cfg)
        rows = self.db.execute('SELECT * FROM posts').fetchall()
        self.assertEqual(len(rows),1)
        self.assertEqual(effective(dict(rows[0])),(False,['랜섬웨어 관련 언급 후보']))
        self.assertEqual(rows[0]['review'],'검토 완료')
    def test_korean_midnight_and_empty(self):
        self.assertEqual(fetch_posts(self.db,date(2026,1,2),date(2026,1,2)),[])
        save_post(self.db,self.post,self.cfg)
        self.assertEqual(len(fetch_posts(self.db,date(2026,1,1),date(2026,1,1))),0)
        self.assertEqual(len(fetch_posts(self.db,date(2026,1,2),date(2026,1,2))),1)

if __name__ == '__main__': unittest.main()
