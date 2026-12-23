import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from cti_collect import collect
from cti_store import connect

CFG = {'sources':[{'handle':'Bad','enabled':True},{'handle':'Good','enabled':True}], 'korea_keywords':['한국'], 'data_terms':[], 'sale_terms':[], 'breach_terms':[], 'ransom_terms':[], 'access_terms':[], 'max_results_per_query':10}

class FakeCrawler:
    def __init__(self,*args): self.results=[]; self.seen_ids=set(); self.partial_error=None
    async def authenticate(self): pass
    def _error_text(self,exc): return str(exc)
    async def run(self,query,product,max_count):
        if 'from:Bad' in query: raise RuntimeError('unavailable')
        return [{'tweet_id':'1','username':'Good','text':'한국', 'created_at':'2026-01-01T00:00:00Z'}]

class CollectionTests(unittest.TestCase):
    def test_partial_failure_and_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'test.sqlite'
            with patch('cti_collect.XKeywordCrawler',FakeCrawler), patch('cti_collect.load_credentials',return_value=None), patch('cti_collect.ensure_directories'), patch('cti_collect.settings',return_value=CFG):
                status = collect(date(2026,1,1),date(2026,1,1),db_path=path)
                self.assertEqual(status,'일부 실패')
                db=connect(path)
                self.assertEqual(db.execute('SELECT count(*) FROM posts').fetchone()[0],1)
                self.assertIn('@Bad',db.execute('SELECT detail FROM runs').fetchone()[0])
                db.close()

    def test_empty_and_total_failure_are_distinct(self):
        class Empty(FakeCrawler):
            async def run(self,query,product,max_count): return []
        class Failing(FakeCrawler):
            async def run(self,query,product,max_count): raise RuntimeError('unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'test.sqlite'
            with patch('cti_collect.load_credentials',return_value=None), patch('cti_collect.ensure_directories'), patch('cti_collect.settings',return_value=CFG):
                with patch('cti_collect.XKeywordCrawler',Empty):
                    self.assertEqual(collect(date(2026,1,1),date(2026,1,1),db_path=path),'결과 없음')
                with patch('cti_collect.XKeywordCrawler',Failing):
                    self.assertEqual(collect(date(2026,1,1),date(2026,1,1),db_path=path),'실패')

if __name__ == '__main__': unittest.main()
