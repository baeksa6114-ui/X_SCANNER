# X Scanner

X(Twitter) 기반 국내 사이버 위협 정보(CTI) 수집 및 통계 시각화 도구입니다.

공개 게시물을 키워드 및 CTI 정보원별로 수집하고, 국내 관련 위협 정보를 자동 분류하여 대시보드에서 확인할 수 있습니다.

<img width="1257" height="629" alt="image" src="https://github.com/user-attachments/assets/cd423841-6ca0-47e9-83e4-51ccdacff73f" />
<img width="1240" height="580" alt="image" src="https://github.com/user-attachments/assets/cb0d8296-bde8-4677-aaf0-27f0d069d169" />

## Development Background

기존 프로젝트는 `twikit` 라이브러리를 활용하여 X의 공개 게시물을 키워드 기반으로 수집하고 CSV 및 JSON 형식으로 저장하는 도구였습니다.

이후 X의 내부 서비스 구조 변경으로 기존 `twikit` 버전에서 정상적인 게시물 수집이 어려워졌습니다.

이를 해결하기 위해 기존 라이브러리의 유지보수 포크인 [twifork](https://github.com/PawiX25/twifork)를 도입했습니다.

또한 단순 게시물 수집에서 나아가 국내 사이버 위협 동향을 파악할 수 있도록 CTI 정보원별 모니터링, 자동 분류, 통계 시각화 및 게시물 검토 기능을 추가했습니다.

## Features

### CTI Statistics Dashboard

- CTI 정보원별 게시물 수집
- 한국 관련 키워드 기반 필터링
- 위협 유형별 자동 분류
- 기간별 게시물 통계 시각화
- 게시물 ID 기반 중복 제거
- 자동 분류 결과 검토 및 수정
- SQLite 기반 수집 데이터 누적 관리

### Keyword Crawler

- 사용자 지정 키워드 검색
- Latest / Top 검색 방식 선택
- 최대 수집 개수 설정
- CSV 및 JSON 형식으로 결과 저장
- 수집 중 오류 발생 및 중단 시 기존 수집 결과 저장

## Installation

### 1. 가상환경 생성

Windows PowerShell 및 Python 3.13 기준입니다.

```powershell
py -3.13 -m venv .venv-twifork
```

### 2. 패키지 설치

```powershell
.\.venv-twifork\Scripts\python.exe -m pip install python-dotenv twifork==2.5.0

.\.venv-twifork\Scripts\python.exe -m pip install -r requirements-dashboard.txt
```

기존 `requirements.txt`는 `twikit==2.3.3`을 사용하는 기존 수집기용입니다.

Twifork 환경에서는 해당 파일을 그대로 재설치하지 않도록 주의하세요.

## Authentication

### 1. 환경변수 파일 생성

```powershell
Copy-Item .env.example .env
```

### 2. X 인증 쿠키 확인

1. Chrome 또는 Edge에서 본인의 X 계정에 로그인합니다.
2. `F12`를 눌러 개발자 도구를 실행합니다.
3. `Application` 탭을 선택합니다.
4. `Storage → Cookies → https://x.com`으로 이동합니다.
5. `auth_token`과 `ct0` 쿠키의 값을 확인합니다.

<img width="452" height="196" alt="image" src="https://github.com/user-attachments/assets/e3a4b39a-de9f-47c1-be0b-6dd0165ea317" />

### 3. 환경변수 설정

`.env` 파일에 다음과 같이 입력합니다.

```env
X_USERNAME=
X_EMAIL=
X_PASSWORD=
X_AUTH_TOKEN=your_auth_token
X_CT0=your_ct0
```

> [!WARNING]
> 인증 쿠키는 계정 접근에 사용되는 민감한 정보입니다.
> `.env`, 비밀번호, 쿠키 및 실제 인증정보가 포함된 
> 스크린샷을 GitHub에 업로드하지 마세요.

## Dashboard Usage

### 1. 대시보드 실행

```powershell
.\.venv-twifork\Scripts\python.exe -m streamlit run dashboard.py
```

브라우저에서 Streamlit 대시보드에 접속합니다.

### 2. 데이터 수집

수집 기간을 설정한 후 CTI 정보원의 게시물을 수집합니다.

수집 대상 정보원 및 한국 관련 키워드는
`cti_config.json`에서 수정할 수 있습니다.

### 3. 통계 조회

조회 기간을 설정하여 수집된 게시물의 통계를
확인할 수 있습니다.

수집 기간과 조회 기간은 별도로 관리되며,
게시일은 한국 시간(KST)을 기준으로 처리합니다.

### 4. 게시물 검토

자동 분류된 게시물의 상세 내용을 확인하고
필요에 따라 분류 결과를 수정할 수 있습니다.

### 5. 수집 데이터 관리

수집된 게시물은 다음 SQLite 데이터베이스에
누적 저장됩니다.

```text
data/cti.sqlite3
```
## Configuration

`cti_config.json`을 수정하여 수집 및 분류 조건을
관리할 수 있습니다.

| 설정 항목 | 설명 |
|---|---|
| CTI Sources | 수집 대상 정보원 |
| Korea Keywords | 국내 관련 탐지 키워드 |
| Classification Keywords | 위협 유형별 자동 분류 키워드 |
| max_results_per_query | 검색어별 최대 수집 개수 |

## CLI Usage

기존 키워드 수집기 역시 별도로 사용할 수 있습니다.

기존 수집기의 실행 명령어는 다음과 같습니다.

```powershell
python main.py
```

입력 예시:

```text
검색 키워드 입력: South Korea
검색 방식 선택 [1]: 1
최대 수집 개수 [100]: 10
```
수집 결과는 다음 경로에 저장됩니다.

- `data/tweets.csv`
- `data/tweets.json`

## Limitations

- X의 검색 응답 및 수집 제한에 따라 일부 게시물이 누락될 수 있습니다.
- 검색어별 최대 수집 개수에 도달하면 일부 실패로 표시될 수 있습니다.
- 통계는 수집된 게시물의 개수를 기준으로 하며, 실제로 검증된 침해사고의 수를 의미하지 않습니다.
- 자동 분류는 키워드 기반으로 수행되므로 오탐 및 미탐이 발생할 수 있습니다.
- X의 서비스 구조 변경에 따라 추가적인 유지보수가 필요할 수 있습니다.

## References

- [Twikit](https://github.com/d60/twikit)
- [Twifork](https://github.com/PawiX25/twifork)
- [Streamlit](https://streamlit.io/)
- [Chrome DevTools - Cookies](https://developer.chrome.com/docs/devtools/application/cookies)
