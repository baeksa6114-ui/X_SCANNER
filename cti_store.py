"""CTI classification and SQLite storage; no credentials are stored here."""
import json
import re
import sqlite3
from datetime import date, datetime, time, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
KST = ZoneInfo('Asia/Seoul')
TYPES = ['데이터 판매 주장 후보', '데이터 유출·침해 언급 후보', '랜섬웨어 관련 언급 후보', '초기 접근권 판매 관련 후보', '기타 또는 분류 어려움']

def settings():
    return json.loads((ROOT / 'cti_config.json').read_text(encoding='utf-8'))

def hits(text, terms):
    # ASCII word boundaries stop Korea matching Korean or North Korea filtering by accident.
    return [x for x in terms if re.search(r'(?<![A-Za-z0-9])' + re.escape(x) + r'(?![A-Za-z0-9])', text, re.I)]

def classify(text, cfg):
    text = text or ''
    kr = hits(text, cfg['korea_keywords'])
    d, s = hits(text, cfg['data_terms']), hits(text, cfg['sale_terms'])
    b, r, a = (hits(text, cfg[k]) for k in ('breach_terms','ransom_terms','access_terms'))
    reasons = {}
    if d and s: reasons[TYPES[0]] = d + s
    if b: reasons[TYPES[1]] = b
    if r: reasons[TYPES[2]] = r
    if a and (s or hits(text, ['selling access'])): reasons[TYPES[3]] = list(dict.fromkeys(a + s))
    if not reasons: reasons[TYPES[4]] = []
    return bool(kr), kr, reasons

def utc_date(value):
    if not value: return None
    try:
        try: dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        except ValueError: dt = parsedate_to_datetime(str(value))
        if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError, OverflowError): return None

def date_bounds(start, end):
    return (datetime.combine(start, time.min, KST).astimezone(timezone.utc).isoformat(),
            datetime.combine(end + timedelta(days=1), time.min, KST).astimezone(timezone.utc).isoformat())

def connect(path=None):
    path = Path(path or ROOT / 'data' / 'cti.sqlite3')
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript('''
    CREATE TABLE IF NOT EXISTS posts (id TEXT PRIMARY KEY, source TEXT, text TEXT, url TEXT,
      created_at TEXT, collected_at TEXT, likes INTEGER, reposts INTEGER, replies INTEGER, views INTEGER,
      auto_korea INTEGER, korea_terms TEXT, auto_types TEXT, manual_korea INTEGER,
      manual_types TEXT, review TEXT DEFAULT '미검토', memo TEXT DEFAULT '');
    CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, started TEXT, finished TEXT, status TEXT,
      returned INTEGER, saved INTEGER, detail TEXT);
    ''')
    return db

def save_post(db, record, cfg):
    ident = str(record.get('tweet_id') or '')
    created = utc_date(record.get('created_at'))
    if not ident or not created: return False
    korea, terms, reasons = classify(record.get('text'), cfg)
    db.execute('''INSERT INTO posts (id,source,text,url,created_at,collected_at,likes,reposts,replies,views,auto_korea,korea_terms,auto_types)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
      source=excluded.source,text=excluded.text,url=excluded.url,created_at=excluded.created_at,
      collected_at=excluded.collected_at,likes=excluded.likes,reposts=excluded.reposts,
      replies=excluded.replies,views=excluded.views,auto_korea=excluded.auto_korea,
      korea_terms=excluded.korea_terms,auto_types=excluded.auto_types''',
      (ident, record.get('username'), record.get('text'), record.get('url'), created,
       utc_date(record.get('collected_at')) or datetime.now(timezone.utc).isoformat(),
       record.get('favorite_count'),record.get('retweet_count'),record.get('reply_count'),record.get('view_count'),
       int(korea),json.dumps(terms,ensure_ascii=False),json.dumps(reasons,ensure_ascii=False)))
    return True

def fetch_posts(db, start, end):
    lo, hi = date_bounds(start,end)
    return [dict(r) for r in db.execute('SELECT * FROM posts WHERE created_at >= ? AND created_at < ? ORDER BY created_at DESC', (lo,hi))]

def effective(row):
    korea = row['auto_korea'] if row['manual_korea'] is None else row['manual_korea']
    types = list(json.loads(row['auto_types'])) if row['manual_types'] is None else json.loads(row['manual_types'])
    return bool(korea), types
