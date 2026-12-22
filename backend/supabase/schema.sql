-- docs/DB_SCHEMA.md의 SQL에 서버 권한과 사진 버킷을 더한 것. SQL Editor에서 한 번 실행한다.
begin;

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

-- 서버(비밀 키)만 접근한다
grant usage on schema public to service_role;
grant select, insert, update, delete on places, posts, comments, post_images, post_likes, reports to service_role;
revoke all on places, posts, comments, post_images, post_likes, reports from anon, authenticated;

-- 첨부 사진 버킷 (비공개)
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('post-images', 'post-images', false, 5242880, array['image/jpeg','image/png','image/webp'])
on conflict (id) do nothing;

commit;
