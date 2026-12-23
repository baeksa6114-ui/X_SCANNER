"""Streamlit dashboard for collected CTI posts."""
import json
from collections import Counter
from datetime import datetime, timedelta
import pandas as pd
import streamlit as st
from cti_store import KST, TYPES, connect, effective, fetch_posts, settings

st.set_page_config(page_title='한국 관련 CTI 게시물 통계', layout='wide')
st.title('한국 관련 CTI 게시물 통계')
st.caption('선택한 정보원에서 수집한 게시물 기준입니다. 실제 사건 건수나 X·다크웹 전체 현황이 아니며, 게시물의 주장과 자동 분류는 별도 확인이 필요합니다. 같은 사건이 여러 게시물에 등장할 수 있고, 한 게시물의 중복 유형 분류로 유형별 합계가 전체보다 클 수 있습니다.')
today = datetime.now(KST).date()
db = connect()
try:
    cfg = settings()
except (ValueError, OSError, KeyError) as e:
    st.error(f'설정 파일을 확인해 주세요: {e}')
    st.stop()

st.subheader('게시물 수집')
st.caption('등록된 활성 정보원 전체를 검색합니다. 검색 결과는 X의 응답과 검색 한도에 따라 누락될 수 있습니다.')
a,b = st.columns(2)
start = a.date_input('수집 시작일 (한국 시간)', today-timedelta(days=29), key='collect_start')
end = b.date_input('수집 종료일 (한국 시간)', today, key='collect_end')
st.caption('정보원: ' + ', '.join('@'+s['handle'].lstrip('@') for s in cfg['sources'] if s.get('enabled', True)))
if st.button('전체 정보원 수집', type='primary'):
    if start > end:
        st.error('수집 시작일은 종료일보다 늦을 수 없습니다.')
    else:
        from cti_collect import collect
        bar = st.progress(0, text='수집 준비 중')
        def progress(n,total,label):
            bar.progress(min(n/total,1.0), text=f'{n}/{total} · {label}')
        with st.spinner('검색 중입니다. 정보원과 검색어가 많으면 시간이 걸립니다.'):
            status = collect(start,end,progress)
        st.info(f'수집 완료: {status}')

run = db.execute('SELECT * FROM runs ORDER BY id DESC LIMIT 1').fetchone()
if run:
    stamp = run['finished'] or run['started']
    timestamp = datetime.fromisoformat(stamp).astimezone(KST).strftime('%Y-%m-%d %H:%M')
    st.info(f'마지막 수집: {timestamp} (한국 시간) · {run["status"]} · 검색 결과 {run["returned"] or 0}건 · 기간 내 저장 처리 {run["saved"] or 0}건 (중복 포함)')
    if run['detail']:
        with st.expander('수집 오류 및 제한 보기'): st.text(run['detail'])
else: st.info('아직 수집한 적이 없습니다.')
extent = db.execute('SELECT MIN(created_at), MAX(created_at), COUNT(*) FROM posts').fetchone()
if extent[2]:
    lo, hi = (datetime.fromisoformat(v).astimezone(KST).strftime('%Y-%m-%d') for v in extent[:2])
    st.caption(f'저장된 게시일 범위: {lo} ~ {hi} · 고유 게시물 {extent[2]}건')

st.subheader('통계 조회')
period = st.selectbox('조회 기간 (게시일 기준)', ['최근 30일','최근 7일','최근 90일','직접 지정'])
if period == '직접 지정':
    a,b = st.columns(2)
    view_start = a.date_input('조회 시작일', today-timedelta(days=29))
    view_end = b.date_input('조회 종료일', today)
else:
    days = {'최근 30일':30,'최근 7일':7,'최근 90일':90}[period]
    view_start,view_end = today-timedelta(days=days-1),today
if view_start > view_end:
    st.error('조회 시작일이 종료일보다 늦습니다.')
    st.stop()
rows = fetch_posts(db, view_start, view_end)
sources = sorted({r['source'] for r in rows if r['source']}, key=str.casefold)
a,b,c,d = st.columns(4)
source = a.selectbox('정보원', ['전체']+sources)
typ = b.selectbox('유형', ['전체']+TYPES)
review = c.selectbox('검토 상태', ['전체','미검토','검토 중','검토 완료'])
korea_filter = d.selectbox('한국 관련 여부', ['전체','한국 관련 후보','한국 관련 아님'])
filtered = []
for row in rows:
    kr, types = effective(row)
    if source != '전체' and row['source'] != source: continue
    if typ != '전체' and typ not in types: continue
    if review != '전체' and row['review'] != review: continue
    if korea_filter == '한국 관련 후보' and not kr: continue
    if korea_filter == '한국 관련 아님' and kr: continue
    filtered.append(row)
kr_rows = [r for r in filtered if effective(r)[0]]
a,b,c,d = st.columns(4)
a.metric('한국 관련 후보 게시물 수',len(kr_rows))
for col,kind in zip((b,c,d),TYPES[:3]): col.metric(kind+' 게시물 수',sum(kind in effective(r)[1] for r in kr_rows))
if not filtered:
    if extent[2]: st.info('저장된 데이터는 있지만 현재 기간이나 필터에 맞는 게시물이 없습니다.')
    elif run and run['status'] in ('실패','일부 실패','진행 중'): st.warning('수집이 실패했거나 완료되지 않아 표시할 게시물이 없습니다. 수집 오류를 확인해 주세요.')
    elif run: st.info('저장된 게시물이 없습니다. 수집 결과 또는 기간을 확인해 주세요.')
    else: st.info('먼저 전체 정보원 수집을 실행해 주세요.')
else:
    st.caption('아래 그래프는 현재 필터를 적용한 한국 관련 후보 게시물 기준입니다.')
    a,b,c = st.columns(3)
    daily = Counter(datetime.fromisoformat(r['created_at']).astimezone(KST).date().isoformat() for r in kr_rows)
    kinds = Counter(t for r in kr_rows for t in effective(r)[1])
    counts = Counter(r['source'] for r in kr_rows)
    for col,title,counts_map in ((a,'날짜별 게시물',daily),(b,'유형별 게시물',kinds),(c,'정보원별 게시물',counts)):
        col.markdown('**'+title+'**')
        if counts_map: col.bar_chart(pd.DataFrame({'게시물 수':pd.Series(dict(sorted(counts_map.items())))}))
        else: col.caption('표시할 한국 관련 후보가 없습니다.')

st.subheader('게시물 목록 및 검토')
for row in filtered:
    kr, types = effective(row)
    when = datetime.fromisoformat(row['created_at']).astimezone(KST).strftime('%Y-%m-%d %H:%M')
    title = f'{when} · @{row["source"]} · {row["review"]} · {", ".join(types)}'
    with st.expander(title):
        st.write(row['text'] or '(본문 없음)')
        if row['url'] and row['url'].startswith('https://x.com/'): st.link_button('X 원문 열기',row['url'])
        st.caption('자동 한국 관련 근거: '+(', '.join(json.loads(row['korea_terms'])) or '없음'))
        st.json(json.loads(row['auto_types']), expanded=False)
        with st.form('review_'+row['id']):
            korea = st.selectbox('한국 관련 여부', ['자동 분류 사용','한국 관련 후보','한국 관련 아님'], index=0 if row['manual_korea'] is None else (1 if row['manual_korea'] else 2))
            override = st.checkbox('유형을 직접 지정', value=row['manual_types'] is not None)
            selected = st.multiselect('유형', TYPES, default=types)
            state = st.selectbox('검토 상태', ['미검토','검토 중','검토 완료'], index=['미검토','검토 중','검토 완료'].index(row['review']))
            memo = st.text_area('검토 메모',value=row['memo'] or '')
            if st.form_submit_button('검토 내용 저장'):
                manual_korea = None if korea == '자동 분류 사용' else int(korea == '한국 관련 후보')
                db.execute('UPDATE posts SET manual_korea=?, manual_types=?, review=?, memo=? WHERE id=?', (manual_korea,json.dumps(selected,ensure_ascii=False) if override else None,state,memo,row['id']))
                db.commit()
                st.rerun()
db.close()
