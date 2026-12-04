-- English B2 Master: run once in Supabase SQL Editor, with postgres role.
begin;
create table public.eb_roles (uid uuid primary key references auth.users(id) on delete cascade, role text not null check(role in ('admin','bot')));
create table public.eb_settings (id int primary key check(id=1), enabled boolean not null default true);
insert into public.eb_settings values(1,true);
create table public.eb_rooms (code text primary key check(code ~ '^[A-Z0-9]{8,24}$'), owner uuid not null references auth.users(id) on delete cascade, created_at timestamptz default now());
create table public.eb_members (code text references public.eb_rooms(code) on delete cascade, uid uuid references auth.users(id) on delete cascade, name text not null check(char_length(name) between 1 and 30), seen timestamptz not null default now(), primary key(code,uid));
create table public.eb_comments (id bigint generated always as identity primary key, code text not null references public.eb_rooms(code) on delete cascade, uid uuid not null references auth.users(id) on delete cascade, topic text not null check(char_length(topic) between 1 and 100), name text not null check(char_length(name) between 1 and 30), text text not null check(char_length(text) between 1 and 500), created_at timestamptz not null default now());
create index eb_comments_topic_idx on public.eb_comments(code,topic,id desc);
create table public.eb_content (id text primary key check(id ~ '^[A-Za-z0-9_-]{1,80}$'), payload jsonb not null check(jsonb_typeof(payload)='object' and payload ? 'id' and payload->>'id'=id and payload ? 'level' and payload->>'level' in ('0','A1','A2','B1','B2') and payload ? 'title'), status text not null default 'draft' check(status in ('draft','published','rejected')), created_at timestamptz default now());
alter table public.eb_roles enable row level security;
alter table public.eb_settings enable row level security;
alter table public.eb_rooms enable row level security;
alter table public.eb_members enable row level security;
alter table public.eb_comments enable row level security;
alter table public.eb_content enable row level security;
revoke all on public.eb_roles,public.eb_settings,public.eb_rooms,public.eb_members,public.eb_comments,public.eb_content from anon,authenticated;
grant select on public.eb_roles to authenticated;
grant select,update on public.eb_settings to authenticated;
grant select on public.eb_rooms,public.eb_members,public.eb_comments to authenticated;
grant select on public.eb_content to anon,authenticated;
grant insert,update on public.eb_content to authenticated;
create policy role_self on public.eb_roles for select to authenticated using(uid=(select auth.uid()));
create policy settings_read on public.eb_settings for select to authenticated using(exists(select 1 from public.eb_roles where uid=(select auth.uid())));
create policy settings_admin on public.eb_settings for update to authenticated using(exists(select 1 from public.eb_roles where uid=(select auth.uid()) and role='admin')) with check(exists(select 1 from public.eb_roles where uid=(select auth.uid()) and role='admin'));
create function public.eb_is_member(p_code text) returns boolean language sql stable security definer set search_path='' as $$ select exists(select 1 from public.eb_members where code=p_code and uid=auth.uid()); $$;
revoke all on function public.eb_is_member(text) from public,anon; grant execute on function public.eb_is_member(text) to authenticated;
create policy rooms_members on public.eb_rooms for select to authenticated using(public.eb_is_member(code));
create policy members_members on public.eb_members for select to authenticated using(public.eb_is_member(code));
create policy comments_members on public.eb_comments for select to authenticated using(public.eb_is_member(code));
create policy content_read on public.eb_content for select to anon,authenticated using(status='published' or exists(select 1 from public.eb_roles where uid=(select auth.uid())));
-- Public read must not require a grant to eb_roles for anon; grant read with self-only RLS.
grant select on public.eb_roles to anon;
create policy content_insert on public.eb_content for insert to authenticated with check(status='draft' and exists(select 1 from public.eb_roles where uid=(select auth.uid()) and role in ('admin','bot')));
create policy content_update on public.eb_content for update to authenticated using(exists(select 1 from public.eb_roles where uid=(select auth.uid()) and role='admin')) with check(exists(select 1 from public.eb_roles where uid=(select auth.uid()) and role='admin'));
create function public.eb_join(p_code text,p_name text,p_create boolean) returns void language plpgsql security definer set search_path='' as $$
begin
 if auth.uid() is null or p_code is null or p_code !~ '^[A-Z0-9]{8,24}$' or p_name is null or char_length(btrim(p_name)) not between 1 and 30 then raise exception 'Thông tin phòng không hợp lệ'; end if;
 if p_create then insert into public.eb_rooms(code,owner) values(p_code,auth.uid()); end if;
 if not exists(select 1 from public.eb_rooms where code=p_code) then raise exception 'Không tìm thấy phòng'; end if;
 insert into public.eb_members(code,uid,name,seen) values(p_code,auth.uid(),btrim(p_name),now()) on conflict(code,uid) do update set name=excluded.name,seen=now();
end; $$;
create function public.eb_heartbeat(p_code text) returns void language sql security definer set search_path='' as $$ update public.eb_members set seen=now() where code=p_code and uid=auth.uid(); $$;
create function public.eb_leave(p_code text) returns void language sql security definer set search_path='' as $$ delete from public.eb_members where code=p_code and uid=auth.uid(); $$;
create function public.eb_comment(p_code text,p_topic text,p_text text) returns void language plpgsql security definer set search_path='' as $$
declare n text; begin
 select name into n from public.eb_members where code=p_code and uid=auth.uid();
 if n is null then raise exception 'Hãy tham gia phòng'; end if;
 -- Serialize comments per user to enforce cooldown even for concurrent requests.
 perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(auth.uid()::text,0));
 if exists(select 1 from public.eb_comments where uid=auth.uid() and created_at>now()-interval '2 seconds') then raise exception 'Vui lòng gửi chậm hơn'; end if;
 insert into public.eb_comments(code,uid,topic,name,text) values(p_code,auth.uid(),p_topic,n,btrim(p_text));
end; $$;
revoke all on function public.eb_join(text,text,boolean),public.eb_heartbeat(text),public.eb_leave(text),public.eb_comment(text,text,text) from public,anon;
grant execute on function public.eb_join(text,text,boolean),public.eb_heartbeat(text),public.eb_leave(text),public.eb_comment(text,text,text) to authenticated;
commit;
-- After creating admin and bot accounts in Authentication > Users, execute separately:
-- insert into public.eb_roles(uid,role) values ('ADMIN-UUID','admin'),('BOT-UUID','bot');
