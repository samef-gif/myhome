# 주말 여행지 — 데이터베이스 테이블 설계도

2026-12-22 · 상태: 설계 (Supabase에 아직 실행하지 않음) · 기준: [BACKEND_PRD.md](BACKEND_PRD.md)

## 1. 관계도

```mermaid
erDiagram
    places |o--o{ posts : "선택 연결"
    posts ||--o{ comments : "댓글"
    posts ||--o{ post_images : "사진"
    posts ||--o{ post_likes : "좋아요"
    posts |o--o{ reports : "글 신고"
    comments |o--o{ reports : "댓글 신고"

    places {
        text contentid PK
        text contenttypeid
        text region_code
        text title
    }
    posts {
        bigint id PK
        text contentid FK
        text title
        text password_hash
        text status
    }
    comments {
        bigint id PK
        bigint post_id FK
        text body
        text status
    }
    post_images {
        bigint id PK
        bigint post_id FK
        text path
    }
    post_likes {
        bigint post_id PK, FK
        uuid visitor_id PK
    }
    reports {
        bigint id PK
        bigint post_id FK
        bigint comment_id FK
        text ip_hash
    }
```

## 2. 테이블

"빈 값"이 `불가`인 컬럼은 반드시 값이 있어야 한다.

### 2.1 `places` — 관광지
| 컬럼 | 타입 | 빈 값 | 기본값 | 설명 |
|---|---|---|---|---|
| `contentid` | text | 불가 | | **PK.** 관광공사 콘텐츠 ID |
| `contenttypeid` | text | 불가 | | 12 관광지, 14 문화시설, 15 축제공연행사, 39 음식점 |
| `region_code` | text | 불가 | | 법정동 시·도 코드 |
| `title` | text | 불가 | | 이름 |
| `addr1` | text | 불가 | `''` | 주소 |
| `tel` | text | 불가 | `''` | 전화번호 |
| `mapx`, `mapy` | text | 불가 | `''` | 경도, 위도 |
| `firstimage` | text | 불가 | `''` | 대표 이미지 주소 |
| `cpyrht_div_cd` | text | 불가 | `''` | 이미지 저작권 유형 |
| `overview` | text | 불가 | `''` | 설명 |
| `modifiedtime` | text | 불가 | `''` | API의 수정일 |
| `synced_at` | timestamptz | 불가 | `now()` | 수집 시각 |

화면이 빈 문자열을 "정보 없음"으로 처리하므로, 값이 없으면 `null` 대신 `''`를 넣는다.

### 2.2 `posts` — 게시글
| 컬럼 | 타입 | 빈 값 | 기본값 | 설명 |
|---|---|---|---|---|
| `id` | bigint | 불가 | 자동 증가 | **PK** |
| `contentid` | text | 가능 | | **FK** `places`. 비어 있으면 자유 글 |
| `nickname` | text | 불가 | `'익명'` | 1~20자 |
| `title` | text | 불가 | | 1~100자 |
| `body` | text | 불가 | | 1~2,000자 |
| `password_hash` | text | 불가 | | Argon2 해시 |
| `ip_hash` | text | 불가 | | 도배 방지용 해시 |
| `like_count` | integer | 불가 | `0` | 자동 계산 |
| `report_count` | integer | 불가 | `0` | 자동 계산 |
| `status` | text | 불가 | `'visible'` | `visible` / `hidden` / `deleted` |
| `reviewed_at` | timestamptz | 가능 | | 관리자가 복구한 시각. 값이 있으면 자동 숨김 제외 |
| `created_at` | timestamptz | 불가 | `now()` | 작성 시각 |
| `updated_at` | timestamptz | 가능 | | 작성자가 수정한 시각 |

### 2.3 `comments` — 댓글
| 컬럼 | 타입 | 빈 값 | 기본값 | 설명 |
|---|---|---|---|---|
| `id` | bigint | 불가 | 자동 증가 | **PK** |
| `post_id` | bigint | 불가 | | **FK** `posts` |
| `nickname` | text | 불가 | `'익명'` | 1~20자 |
| `body` | text | 불가 | | 1~500자 |
| `password_hash` | text | 불가 | | Argon2 해시 |
| `ip_hash` | text | 불가 | | 도배 방지용 해시 |
| `report_count` | integer | 불가 | `0` | 자동 계산 |
| `status` | text | 불가 | `'visible'` | `visible` / `hidden` / `deleted` |
| `reviewed_at` | timestamptz | 가능 | | 관리자가 복구한 시각 |
| `created_at` | timestamptz | 불가 | `now()` | 작성 시각 |

### 2.4 `post_images` — 첨부 사진
| 컬럼 | 타입 | 빈 값 | 설명 |
|---|---|---|---|
| `id` | bigint | 불가 | **PK** |
| `post_id` | bigint | 불가 | **FK** `posts` |
| `path` | text | 불가 | Storage 안의 파일 경로 (중복 불가) |
| `created_at` | timestamptz | 불가 | 올린 시각 |

글 하나에 3장까지인 제한은 서버에서 검사한다.

### 2.5 `post_likes` — 좋아요
| 컬럼 | 타입 | 빈 값 | 설명 |
|---|---|---|---|
| `post_id` | bigint | 불가 | **PK, FK** `posts` |
| `visitor_id` | uuid | 불가 | **PK.** 브라우저가 만든 ID |
| `created_at` | timestamptz | 불가 | 누른 시각 |

### 2.6 `reports` — 신고
| 컬럼 | 타입 | 빈 값 | 설명 |
|---|---|---|---|
| `id` | bigint | 불가 | **PK** |
| `post_id` | bigint | 가능 | **FK** `posts` |
| `comment_id` | bigint | 가능 | **FK** `comments` |
| `ip_hash` | text | 불가 | 신고자 구분 |
| `reason` | text | 불가 | 200자까지 |
| `created_at` | timestamptz | 불가 | 신고 시각 |

`post_id`와 `comment_id` 중 **정확히 하나**만 값이 있다. 같은 IP는 같은 대상을 한 번만 신고할 수 있다.

## 3. 자동 처리와 권한
- 좋아요를 넣거나 빼면 `posts.like_count`가 바뀐다.
- 신고가 들어오면 `report_count`가 1 늘고, 5 이상이면 `hidden`이 된다. 관리자가 복구한 글·댓글은 다시 자동으로 숨기지 않는다.
- 글 삭제는 `status = 'deleted'`로 표시한다. 사진 파일과 `post_images` 행은 서버가 지운다.
- 모든 테이블에 RLS를 켜고 정책을 만들지 않는다. 서버가 쓰는 비밀 키만 접근한다.
- 도배 방지와 비밀번호 시도 제한은 서버 메모리에서 처리하므로 테이블이 없다.

## 4. 생성 SQL

Supabase의 SQL Editor에서 한 번 실행한다. **아직 실행해 검증하지 않았다.**

```sql
create table places (
  contentid     text primary key,
  contenttypeid text not null check (contenttypeid in ('12','14','15','39')),
  region_code   text not null,
  title         text not null,
  addr1         text not null default '',
  tel           text not null default '',
  mapx          text not null default '',
  mapy          text not null default '',
  firstimage    text not null default '',
  cpyrht_div_cd text not null default '',
  overview      text not null default '',
  modifiedtime  text not null default '',
  synced_at     timestamptz not null default now()
);

create table posts (
  id            bigint generated always as identity primary key,
  contentid     text references places (contentid) on delete set null,
  nickname      text not null default '익명' check (char_length(nickname) between 1 and 20),
  title         text not null check (char_length(title) between 1 and 100),
  body          text not null check (char_length(body) between 1 and 2000),
  password_hash text not null,
  ip_hash       text not null,
  like_count    integer not null default 0,
  report_count  integer not null default 0,
  status        text not null default 'visible' check (status in ('visible','hidden','deleted')),
  reviewed_at   timestamptz,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz
);

create table comments (
  id            bigint generated always as identity primary key,
  post_id       bigint not null references posts (id) on delete cascade,
  nickname      text not null default '익명' check (char_length(nickname) between 1 and 20),
  body          text not null check (char_length(body) between 1 and 500),
  password_hash text not null,
  ip_hash       text not null,
  report_count  integer not null default 0,
  status        text not null default 'visible' check (status in ('visible','hidden','deleted')),
  reviewed_at   timestamptz,
  created_at    timestamptz not null default now()
);

create table post_images (
  id         bigint generated always as identity primary key,
  post_id    bigint not null references posts (id) on delete cascade,
  path       text not null unique,
  created_at timestamptz not null default now()
);

create table post_likes (
  post_id    bigint not null references posts (id) on delete cascade,
  visitor_id uuid not null,
  created_at timestamptz not null default now(),
  primary key (post_id, visitor_id)
);

create table reports (
  id         bigint generated always as identity primary key,
  post_id    bigint references posts (id) on delete cascade,
  comment_id bigint references comments (id) on delete cascade,
  ip_hash    text not null,
  reason     text not null default '' check (char_length(reason) <= 200),
  created_at timestamptz not null default now(),
  check (num_nonnulls(post_id, comment_id) = 1),
  unique (post_id, ip_hash),
  unique (comment_id, ip_hash)
);

-- 목록 조회용 색인
create index posts_new_idx on posts (created_at desc) where status = 'visible';
create index posts_likes_idx on posts (like_count desc, created_at desc) where status = 'visible';
create index posts_place_idx on posts (contentid, created_at desc) where status = 'visible';
create index comments_post_idx on comments (post_id, created_at);
create index post_images_post_idx on post_images (post_id);

-- 좋아요 수 계산
create function sync_like_count() returns trigger
language plpgsql set search_path = public as $$
begin
  if tg_op = 'INSERT' then
    update posts set like_count = like_count + 1 where id = new.post_id;
  else
    update posts set like_count = like_count - 1 where id = old.post_id;
  end if;
  return null;
end $$;

create trigger post_likes_count
after insert or delete on post_likes
for each row execute function sync_like_count();

-- 신고 수 계산과 자동 숨김 (5건)
create function apply_report() returns trigger
language plpgsql set search_path = public as $$
begin
  if new.post_id is not null then
    update posts set
      report_count = report_count + 1,
      status = case when status = 'visible' and reviewed_at is null and report_count + 1 >= 5
                    then 'hidden' else status end
    where id = new.post_id;
  else
    update comments set
      report_count = report_count + 1,
      status = case when status = 'visible' and reviewed_at is null and report_count + 1 >= 5
                    then 'hidden' else status end
    where id = new.comment_id;
  end if;
  return null;
end $$;

create trigger reports_apply
after insert on reports
for each row execute function apply_report();

-- 브라우저 키로는 접근할 수 없게 한다
alter table places      enable row level security;
alter table posts       enable row level security;
alter table comments    enable row level security;
alter table post_images enable row level security;
alter table post_likes  enable row level security;
alter table reports     enable row level security;
```

## 5. 파일 저장소
Supabase Storage에 비공개 버킷 `post-images`를 만든다. 공개 정책은 만들지 않는다.
