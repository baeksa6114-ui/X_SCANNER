"""Collect each configured source and keyword using the existing crawler."""
import asyncio
import re
from datetime import datetime, timedelta, timezone
from cti_store import connect, date_bounds, save_post, settings
from config import ensure_directories, load_credentials
from crawler import XKeywordCrawler

async def collect_async(start, end, cfg, db, progress=None):
    active = [s['handle'].lstrip('@') for s in cfg['sources'] if s.get('enabled', True)]
    keywords = cfg['korea_keywords']
    if not active or not keywords: raise ValueError('활성 정보원과 한국 관련 키워드를 설정해 주세요.')
    if any(not re.fullmatch(r'[A-Za-z0-9_]{1,15}', x) for x in active): raise ValueError('정보원 계정명이 올바르지 않습니다.')
    ensure_directories()
    crawler = XKeywordCrawler(load_credentials())
    failures, done, returned, saved, succeeded = [], 0, 0, 0, 0
    try:
        await crawler.authenticate()
    except Exception as exc:
        return 0, 0, [f'인증 준비 실패: {crawler._error_text(exc)}'], 0, len(active)*len(keywords), 0
    lo, hi = date_bounds(start,end)
    # X search dates are day-granular; search a wider interval and apply exact KST bounds locally.
    since = (start - timedelta(days=1)).isoformat()
    until = (end + timedelta(days=2)).isoformat()
    total = len(active)*len(keywords)
    for account in active:
        for keyword in keywords:
            if progress: progress(done, total, f'@{account} · {keyword}')
            term = '"' + keyword.replace('"', '') + '"'
            query = f'from:{account} {term} since:{since} until:{until}'
            crawler.results, crawler.seen_ids, crawler.partial_error = [], set(), None
            try:
                records = await crawler.run(query, 'Latest', int(cfg.get('max_results_per_query',200)))
                succeeded += 1
                returned += len(records)
                for record in records:
                    from cti_store import utc_date
                    created = utc_date(record.get('created_at'))
                    if (record.get('username') or '').casefold() == account.casefold() and created and lo <= created < hi:
                        saved += int(save_post(db, record, cfg))
                db.commit()
                if crawler.partial_error: failures.append(f'@{account} / {keyword}: 일부 페이지 실패: {crawler.partial_error}')
                elif len(records) >= int(cfg.get('max_results_per_query',200)):
                    failures.append(f'@{account} / {keyword}: 수집 상한 도달, 결과가 누락됐을 수 있음')
            except Exception as exc:
                # Preserve items gathered before an unexpected pagination/authentication failure.
                for record in crawler.results:
                    from cti_store import utc_date
                    created = utc_date(record.get('created_at'))
                    if (record.get('username') or '').casefold() == account.casefold() and created and lo <= created < hi:
                        saved += int(save_post(db,record,cfg))
                db.commit()
                failures.append(f'@{account} / {keyword}: {crawler._error_text(exc)}')
            done += 1
    if progress: progress(total,total,'완료')
    return returned, saved, failures, done, total, succeeded

def collect(start, end, progress=None, db_path=None):
    db = connect(db_path)
    now = datetime.now(timezone.utc).isoformat()
    run_id = db.execute('INSERT INTO runs(started,status,detail) VALUES (?,?,?)',(now,'진행 중','')).lastrowid
    db.commit()
    try:
        returned,saved,failures,done,total,succeeded = asyncio.run(collect_async(start,end,settings(),db,progress))
        status = ('실패' if succeeded == 0 else '일부 실패') if failures else ('성공' if saved else '결과 없음')
        detail = '\n'.join(failures)
    except Exception as exc:
        returned,saved,status,detail = 0,0,'실패',f'{type(exc).__name__}: 수집 작업을 시작하지 못했습니다.'
    db.execute('UPDATE runs SET finished=?,status=?,returned=?,saved=?,detail=? WHERE id=?',
               (datetime.now(timezone.utc).isoformat(),status,returned,saved,detail,run_id))
    db.commit()
    db.close()
    return status
