# 주말 여행지

가족이 주말에 갈 국내 관광지를 찾고, 저장하고, 익명 게시판에 후기를 남기는 웹앱.

```
frontend/   React + Vite 화면
backend/    FastAPI 서버, Supabase 연결, 테스트
docs/       기획서와 DB 설계도
```

## 처음 한 번

```powershell
python -m venv backend\.venv
```

```powershell
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-local.txt
```

```powershell
npm --prefix frontend install
```

1. `backend\.env.example`을 `backend\.env`로 복사하고 값을 채운다.
2. Supabase의 SQL Editor에서 `backend\supabase\schema.sql`을 실행한다.
3. 관광 데이터를 DB에 넣는다.

```powershell
cd backend\src; ..\.venv\Scripts\python.exe -m app.sync
```

## 실행 (터미널 두 개)

```powershell
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend/src --port 8000
```

```powershell
npm --prefix frontend run dev
```

- 화면: http://localhost:5173
- 백엔드 데이터 표: http://localhost:8000
- API 문서(관리자 기능 포함): http://localhost:8000/docs

## 테스트

```powershell
cd backend; .venv\Scripts\python.exe -m pytest
```

## 배포 (Cloudflare)

- 화면: Pages 프로젝트 `kr-tour` (GitHub에 push하면 자동 빌드). 설정은 루트의 `wrangler.jsonc`, `/api` 중계는 `functions/`.
- 백엔드: Python Worker `myhome-api`. 코드를 바꾸면 직접 올린다.

```powershell
cd backend; $env:UV_PROJECT_ENVIRONMENT='.venv-wk'; uv run pywrangler deploy
```

- 인증키를 바꿨으면 `uv run pywrangler deploy --secrets-file .env`로 다시 올린다.
- Worker를 로컬에서 시험: `uv run pywrangler dev --port 8787`
