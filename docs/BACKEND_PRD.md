# 주말 여행지 — 백엔드 기획서

2026-12-22 · 상태: 기획 (구현 전)

화면 기획은 [PRD.md](PRD.md)에 있다. 이 문서는 그 문서에서 "내일 이후로 미룬" 백엔드를 다룬다.

## 1. 목표
- 화면의 가상 데이터를 **한국관광공사 실제 데이터**로 바꾼다.
- 로그인 없이 쓰는 **익명 게시판**(장소 후기 + 자유 글)을 더한다.

## 2. 결정 사항

| 항목 | 결정 |
|---|---|
| 서버 | Python + FastAPI |
| DB·파일 저장 | Supabase (PostgreSQL, Storage) |
| 관광 데이터 | 관광공사 API에서 수집해 DB에 저장하고, 화면은 DB를 읽는다 |
| 게시판 | 게시판 하나. 글에 관광지를 선택적으로 연결한다 |
| 글 수정·삭제 | 글 비밀번호 |
| 게시판 기능 | 댓글, 좋아요, 신고·관리자 삭제, 사진 첨부 |
| 찜 | 지금처럼 브라우저(localStorage)에만 저장한다 |
| 실행 | 로컬 먼저. 서버 배포는 다음 단계 |

## 3. 구조

```
React (localhost:5173)
   │  /api/*
   ▼
FastAPI (localhost:8000) ──▶ Supabase PostgreSQL / Storage
   ▲
수집 스크립트 ◀── 관광공사 TourAPI (KorService2)
```

- 브라우저는 **FastAPI만** 호출한다. Supabase에 직접 접속하지 않는다.
- 모든 테이블에 RLS(행 단위 보안)를 켜고 공개 정책은 만들지 않는다. 브라우저용 키로는 아무것도 읽고 쓸 수 없게 한다.
- 관광공사 인증키, Supabase 비밀 키, 관리자 토큰은 `backend/.env`에만 둔다. 저장소에는 `.env.example`만 올린다.
- 개발 중에는 Vite 프록시로 `/api`를 FastAPI에 넘긴다.

## 4. 화면에 맞춘 데이터

화면이 지금 쓰는 필드 이름을 그대로 쓴다. 그러면 `toItems()`와 `normalize()`를 거의 고치지 않아도 된다.

### 4.1 `places` (관광지)

| 컬럼 | 타입 | 화면에서 쓰는 곳 | API 출처 |
|---|---|---|---|
| `contentid` | text, PK | 선택·찜 | 목록 |
| `contenttypeid` | text | 분류 필터 (12·14·15·39) | 목록 |
| `region_code` | text | 지역 필터 | 목록 `lDongRegnCd` |
| `title` | text | 카드·상세 | 목록 |
| `addr1` | text | 상세, 검색 | 목록 |
| `tel` | text, 빈 값 가능 | 상세 | 목록 |
| `mapx`, `mapy` | text, 빈 값 가능 | 아직 안 씀 | 목록 |
| `firstimage` | text, 빈 값 가능 | 카드·상세 이미지 | 목록 |
| `cpyrht_div_cd` | text | 이미지 저작권 유형 | 목록 `cpyrhtDivCd` |
| `overview` | text, 빈 값 가능 | 카드·상세 설명, 검색 | `detailCommon2` |
| `modifiedtime` | text | 갱신 판단 | 목록 |
| `synced_at` | timestamptz | 수집 시각 | 서버 |

**바뀌는 점:** 지금 화면의 `areacode`는 API 명세에서 삭제 예정 항목이다. `region_code`(법정동 시·도 코드)로 바꾼다. 코드 값은 `ldongCode2`를 호출해 확인한 뒤 `src/tour.js`의 `AREA` 표를 고친다.

### 4.2 수집 방법
1. 대상: 서울·부산·강원·제주 × 관광지·문화시설·축제공연행사·음식점.
2. `areaBasedList2`로 목록을 받아 `contentid` 기준으로 넣거나 갱신한다.
3. `detailCommon2`는 장소마다 1건씩 호출되므로, `overview`가 비었거나 `modifiedtime`이 바뀐 곳만 부른다.
4. 개발계정은 하루 1,000건이다. 처음에는 **지역·분류 조합마다 30곳**(최대 480곳)으로 제한한다.
5. 실행은 수동 명령(`python -m app.sync`)으로 시작한다. 자동 실행은 배포 단계에서 정한다.
6. 호출에 실패하면 기존 DB 데이터를 지우지 않는다.

## 5. 익명 게시판

### 5.1 테이블

| 테이블 | 주요 컬럼 |
|---|---|
| `posts` | `id`, `contentid`(선택, `places` 참조), `nickname`(기본 "익명"), `title`, `body`, `password_hash`, `ip_hash`, `like_count`, `report_count`, `status`, `created_at`, `updated_at` |
| `comments` | `id`, `post_id`, `nickname`, `body`, `password_hash`, `ip_hash`, `report_count`, `status`, `created_at` |
| `post_likes` | `post_id`, `visitor_id` (둘을 묶어 PK) |
| `reports` | `id`, `target_type`(post/comment), `target_id`, `ip_hash`, `reason`, `created_at` (대상 + `ip_hash` 중복 불가) |
| `post_images` | `id`, `post_id`, `path`, `created_at` |

`status`는 `visible` / `hidden` / `deleted` 중 하나다.

### 5.2 규칙
| 항목 | 규칙 (초안) |
|---|---|
| 길이 | 닉네임 20자, 제목 100자, 본문 2,000자, 댓글 500자 |
| 비밀번호 | 4자 이상. 해시(Argon2)로만 저장하고 응답에 넣지 않는다 |
| 비밀번호 시도 | 같은 글에 10분 동안 5회까지 |
| 도배 방지 | 같은 IP에서 글 1분 1건, 댓글 1분 5건 |
| 좋아요 | 브라우저마다 만든 `visitor_id`당 글 하나에 1번, 다시 누르면 취소 |
| 신고 | 서로 다른 IP에서 5건 쌓이면 자동으로 `hidden` |
| 삭제 | `status`만 `deleted`로 바꾼다. 사진 파일은 지운다 |
| IP | 원본을 저장하지 않고, 비밀 값을 섞은 해시만 저장한다 |
| 표시 | 본문은 일반 글자로만 보여 준다 (HTML 실행 금지) |

- 좋아요는 브라우저 데이터를 지우면 다시 누를 수 있다. 로그인이 없는 구조의 한계로 받아들인다.
### 5.3 사진 첨부
- 글 하나에 3장, 장당 5MB까지. JPG·PNG·WEBP만 받는다.
- FastAPI가 받아서 실제 이미지인지 확인하고, 위치 정보(EXIF)를 지우고 다시 저장한 뒤 Storage에 올린다.
- 파일 이름은 서버가 새로 만든다.
- 숨김·삭제된 글의 사진이 열리지 않도록 버킷은 비공개로 두고, 만료 시간이 있는 주소를 내려 준다.

### 5.4 관리자
- `.env`의 관리자 토큰을 `Authorization` 헤더로 보내 확인한다.
- 신고 목록 보기, 숨김·복구, 삭제를 할 수 있다.
- 첫 단계에서는 화면 없이 FastAPI 문서 화면(`/docs`)에서 쓴다.

## 6. API

| 메서드·주소 | 기능 |
|---|---|
| `GET /api/places` | 관광지 전체 목록 `{ "items": [...] }` |
| `GET /api/places/{contentid}` | 관광지 상세 |
| `GET /api/posts?contentid=&q=&sort=new\|likes&page=` | 글 목록 (20건씩, `visible`만) |
| `POST /api/posts` | 글쓰기 (사진 포함, `multipart/form-data`) |
| `GET /api/posts/{id}` | 글 상세 + 댓글 |
| `PATCH /api/posts/{id}` | 수정 (본문에 비밀번호) |
| `POST /api/posts/{id}/delete` | 삭제 (본문에 비밀번호) |
| `POST /api/posts/{id}/like` | 좋아요 켜기·끄기 |
| `POST /api/posts/{id}/comments` | 댓글 쓰기 |
| `POST /api/comments/{id}/delete` | 댓글 삭제 (본문에 비밀번호) |
| `POST /api/reports` | 글·댓글 신고 |
| `GET /api/admin/reports` | 신고 목록 |
| `PATCH /api/admin/{posts\|comments}/{id}` | 숨김·복구·삭제 |

- 비밀번호는 주소에 넣지 않고 요청 본문으로만 보낸다.
- 오류 응답: 400(입력 오류), 403(비밀번호 틀림), 404(없는 글), 413(파일 크기 초과), 429(너무 잦은 요청).
- 관광지는 수가 적어 한 번에 내려 주고, 검색·필터는 지금처럼 화면에서 한다. 수가 크게 늘면 서버 검색으로 바꾼다.

## 7. 폴더 구조

```
backend/
  app/
    main.py          # FastAPI 시작점
    config.py        # 환경 변수
    db.py            # Supabase 연결
    routers/         # places, posts, comments, reports, admin
    schemas.py       # 요청·응답 형식
    security.py      # 비밀번호·IP 해시, 요청 제한
    images.py        # 사진 검사·업로드
    sync.py          # 관광 데이터 수집
  supabase/schema.sql
  tests/
  requirements.txt
  .env.example
```

## 8. 작업 순서
1. Supabase 프로젝트를 만들고 `schema.sql`을 실행한다. 프로젝트 생성과 키 복사는 사용자가 직접 한다.
2. FastAPI 뼈대와 `GET /api/places` (가상 데이터 12곳을 넣어 확인).
3. 화면을 API에 연결한다. 로딩·오류 화면을 더한다.
4. 관광공사 API 수집 (활용신청과 인증키 필요).
5. 게시판: 글·댓글·비밀번호.
6. 좋아요·신고·관리자.
7. 사진 첨부.
8. 게시판 화면과 관광지 상세의 "이곳의 글".

## 9. 완료 기준
- 화면의 관광지 목록이 DB에서 오고, 필터·검색·찜이 전과 같이 동작한다.
- 글을 쓰고, 틀린 비밀번호로는 수정·삭제가 안 되고, 맞는 비밀번호로는 된다.
- 어떤 응답에도 비밀번호 해시와 IP 해시가 없다.
- 신고 5건이 쌓인 글은 목록에서 사라지고, 관리자가 복구할 수 있다.
- 이미지가 아닌 파일과 5MB 넘는 파일은 거절된다.
- 브라우저용 Supabase 키로 테이블에 접근할 수 없다.
- `pytest`가 통과한다.

## 10. 이번에 하지 않는 것
로그인·회원, 서버 저장 찜, 관리자 화면, 알림, 대댓글, 서버 배포, 모바일 화면.

## 11. 남은 일과 열린 질문
- **배포 전:** 익명 게시판을 공개하려면 이용 규칙, 개인정보 처리 안내, 삭제 요청을 받을 연락 수단을 정해야 한다.
- **배포 전:** FastAPI 서버를 어디에서 실행할지, 메모리에 두는 요청 제한을 어디에 옮길지 정한다.
- 기존 찜은 가상 데이터의 `contentid`(900001 등)라서 실제 데이터로 바꾸면 맞지 않는다. 버려도 되는가?
- 5.2의 숫자(길이, 신고 5건, 도배 제한)는 초안이다. 바꾸고 싶은 값이 있는가?
