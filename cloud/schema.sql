-- PROJECT : OMNI v5.0 - isolated account snapshots and server-enforced writer/generation leases.
-- Run in the project's SQL editor as the project owner. No service role key belongs in the EXE.
begin;
create schema if not exists omni_private;
revoke all on schema omni_private from public, anon, authenticated;
grant usage on schema omni_private to authenticated;
create table if not exists omni_private.omni_state (
  user_id uuid primary key references auth.users(id) on delete cascade,
  revision bigint not null default 0 check (revision >= 0),
  snapshot jsonb,
  writer uuid,
  writer_until timestamptz,
  generation_owner uuid,
  generation_until timestamptz,
  updated_at timestamptz not null default now()
);
alter table omni_private.omni_state enable row level security;
revoke all on omni_private.omni_state from public, anon, authenticated;
-- No direct table permissions; the RPCs below derive the owner from the signed JWT.
create or replace function omni_private.omni_read() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r omni_private.omni_state%rowtype;
begin
  if auth.uid() is null then raise exception 'authentication required'; end if;
  select * into r from omni_private.omni_state where user_id=auth.uid();
  if not found then return jsonb_build_object('revision',0,'snapshot',null); end if;
  return jsonb_build_object('revision',r.revision,'snapshot',r.snapshot);
end $$;

create or replace function omni_private.omni_acquire(p_writer uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r omni_private.omni_state%rowtype;
begin
  if auth.uid() is null or p_writer is null then raise exception 'authentication required'; end if;
  insert into omni_private.omni_state(user_id) values(auth.uid()) on conflict(user_id) do nothing;
  select * into r from omni_private.omni_state where user_id=auth.uid() for update;
  if (r.writer is not null and r.writer<>p_writer and r.writer_until>clock_timestamp())
    or (r.generation_owner is not null and r.generation_owner<>p_writer and r.generation_until>clock_timestamp()) then
    return jsonb_build_object('ok',false,'revision',r.revision,'snapshot',r.snapshot);
  end if;
  update omni_private.omni_state set writer=p_writer,writer_until=clock_timestamp()+interval '90 seconds',
    generation_until=case when generation_owner=p_writer then clock_timestamp()+interval '15 minutes' else generation_until end
    where user_id=auth.uid();
  return jsonb_build_object('ok',true,'revision',r.revision,'snapshot',r.snapshot);
end $$;

create or replace function omni_private.omni_save(p_writer uuid,p_revision bigint,p_snapshot jsonb,p_finish_generation boolean default false) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r omni_private.omni_state%rowtype;
begin
  if auth.uid() is null or p_writer is null or p_revision is null then raise exception 'authentication required'; end if;
  if jsonb_typeof(p_snapshot) is distinct from 'object' or p_snapshot->>'schema' is distinct from '1'
    or octet_length(p_snapshot::text)>12582912 then raise exception 'invalid snapshot'; end if;
  select * into r from omni_private.omni_state where user_id=auth.uid() for update;
  if not found or r.writer is distinct from p_writer or r.writer_until<=clock_timestamp()
    or r.revision<>p_revision then return jsonb_build_object('ok',false,'revision',r.revision); end if;
  -- v5.4: never let an older client silently strip the private life journal.
  -- Empty journals still carry the life_v1 marker (JSON string).
  if (r.snapshot->'settings' ? 'life_v1') and
     (jsonb_typeof(p_snapshot->'settings'->'life_v1') is distinct from 'string'
      or coalesce(p_snapshot->'settings'->>'life_v1','')='') then
    return jsonb_build_object('ok',false,'revision',r.revision);
  end if;
  -- v5.5: protect the skill tree and achievement journal from older clients.
  if (r.snapshot->'settings' ? 'life_expansion_v1') and
     (jsonb_typeof(p_snapshot->'settings'->'life_expansion_v1') is distinct from 'string'
      or coalesce(p_snapshot->'settings'->>'life_expansion_v1','')='') then
    return jsonb_build_object('ok',false,'revision',r.revision);
  end if;
  -- v6.0: protect timeline, philosophy and goals against older clients.
  if (r.snapshot->'settings' ? 'life_story_v1') and
     (jsonb_typeof(p_snapshot->'settings'->'life_story_v1') is distinct from 'string'
      or coalesce(p_snapshot->'settings'->>'life_story_v1','')='') then
    return jsonb_build_object('ok',false,'revision',r.revision);
  end if;
  -- v6.3: preserve synchronized character and room appearance on older clients.
  if (r.snapshot->'settings' ? 'appearance_v1') and
     (jsonb_typeof(p_snapshot->'settings'->'appearance_v1') is distinct from 'string'
      or coalesce(p_snapshot->'settings'->>'appearance_v1','')='') then
    return jsonb_build_object('ok',false,'revision',r.revision);
  end if;
  -- v6.4: preserve daily event choices and claimed rewards on older clients.
  if (r.snapshot->'settings' ? 'daily_events_v1') and
     (jsonb_typeof(p_snapshot->'settings'->'daily_events_v1') is distinct from 'string'
      or coalesce(p_snapshot->'settings'->>'daily_events_v1','')='') then
    return jsonb_build_object('ok',false,'revision',r.revision);
  end if;
  -- v9.4: protect account bookmarks, including an explicitly emptied list.
  if (r.snapshot->'settings' ? 'archive_favorites_v1') and
     (jsonb_typeof(p_snapshot->'settings'->'archive_favorites_v1') is distinct from 'string'
      or coalesce(p_snapshot->'settings'->>'archive_favorites_v1','')='') then
    return jsonb_build_object('ok',false,'revision',r.revision);
  end if;
  update omni_private.omni_state set snapshot=p_snapshot,revision=revision+1,updated_at=clock_timestamp(),
    writer_until=clock_timestamp()+interval '90 seconds',
    generation_owner=case when p_finish_generation and generation_owner=p_writer then null else generation_owner end,
    generation_until=case when p_finish_generation and generation_owner=p_writer then null else generation_until end
    where user_id=auth.uid() returning revision into r.revision;
  return jsonb_build_object('ok',true,'revision',r.revision);
end $$;

create or replace function omni_private.omni_begin_generation(p_writer uuid,p_revision bigint) returns boolean
language plpgsql security definer set search_path = '' as $$
declare r omni_private.omni_state%rowtype;
begin
  if auth.uid() is null or p_writer is null then raise exception 'authentication required'; end if;
  select * into r from omni_private.omni_state where user_id=auth.uid() for update;
  if not found or r.writer is distinct from p_writer or r.writer_until<=clock_timestamp()
     or r.revision<>p_revision or (r.generation_owner is not null and r.generation_until>clock_timestamp())
    then return false; end if;
  update omni_private.omni_state set generation_owner=p_writer,generation_until=clock_timestamp()+interval '15 minutes'
    where user_id=auth.uid();
  return true;
end $$;

create or replace function omni_private.omni_end_generation(p_writer uuid) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null or p_writer is null then raise exception 'authentication required'; end if;
  update omni_private.omni_state set generation_owner=null,generation_until=null
    where user_id=auth.uid() and generation_owner=p_writer;
  return found;
end $$;

create or replace function omni_private.omni_release(p_writer uuid) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null or p_writer is null then raise exception 'authentication required'; end if;
  update omni_private.omni_state set writer=null,writer_until=null
    where user_id=auth.uid() and writer=p_writer and
       (generation_owner is null or generation_until<=clock_timestamp());
  return found;
end $$;

revoke all on function omni_private.omni_read() from public, anon, authenticated;
revoke all on function omni_private.omni_acquire(uuid) from public, anon, authenticated;
revoke all on function omni_private.omni_save(uuid,bigint,jsonb,boolean) from public, anon, authenticated;
revoke all on function omni_private.omni_begin_generation(uuid,bigint) from public, anon, authenticated;
revoke all on function omni_private.omni_end_generation(uuid) from public, anon, authenticated;
revoke all on function omni_private.omni_release(uuid) from public, anon, authenticated;
grant execute on function omni_private.omni_read(),omni_private.omni_acquire(uuid),omni_private.omni_save(uuid,bigint,jsonb,boolean),
  omni_private.omni_begin_generation(uuid,bigint),omni_private.omni_end_generation(uuid),omni_private.omni_release(uuid) to authenticated;


create or replace function public.omni_read() returns jsonb
language sql security invoker set search_path = '' as $$ select omni_private.omni_read() $$;
revoke all on function public.omni_read() from public, anon, authenticated;
grant execute on function public.omni_read() to authenticated;

create or replace function public.omni_acquire(p_writer uuid) returns jsonb
language sql security invoker set search_path = '' as $$ select omni_private.omni_acquire(p_writer) $$;
revoke all on function public.omni_acquire(uuid) from public, anon, authenticated;
grant execute on function public.omni_acquire(uuid) to authenticated;

create or replace function public.omni_save(p_writer uuid,p_revision bigint,p_snapshot jsonb,p_finish_generation boolean default false) returns jsonb
language sql security invoker set search_path = '' as $$ select omni_private.omni_save(p_writer,p_revision,p_snapshot,p_finish_generation) $$;
revoke all on function public.omni_save(uuid,bigint,jsonb,boolean) from public, anon, authenticated;
grant execute on function public.omni_save(uuid,bigint,jsonb,boolean) to authenticated;

create or replace function public.omni_begin_generation(p_writer uuid,p_revision bigint) returns boolean
language sql security invoker set search_path = '' as $$ select omni_private.omni_begin_generation(p_writer,p_revision) $$;
revoke all on function public.omni_begin_generation(uuid,bigint) from public, anon, authenticated;
grant execute on function public.omni_begin_generation(uuid,bigint) to authenticated;

create or replace function public.omni_end_generation(p_writer uuid) returns boolean
language sql security invoker set search_path = '' as $$ select omni_private.omni_end_generation(p_writer) $$;
revoke all on function public.omni_end_generation(uuid) from public, anon, authenticated;
grant execute on function public.omni_end_generation(uuid) to authenticated;

create or replace function public.omni_release(p_writer uuid) returns boolean
language sql security invoker set search_path = '' as $$ select omni_private.omni_release(p_writer) $$;
revoke all on function public.omni_release(uuid) from public, anon, authenticated;
grant execute on function public.omni_release(uuid) to authenticated;
create or replace function omni_private.omni_heartbeat(p_writer uuid,p_revision bigint) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null or p_writer is null or p_revision is null then raise exception 'authentication required'; end if;
  update omni_private.omni_state set writer_until=clock_timestamp()+interval '90 seconds',
    generation_until=case when generation_owner=p_writer then clock_timestamp()+interval '15 minutes' else generation_until end
  where user_id=auth.uid() and writer=p_writer and revision=p_revision
    and (generation_owner is null or generation_owner=p_writer or generation_until<=clock_timestamp());
  return found;
end $$;
revoke all on function omni_private.omni_heartbeat(uuid,bigint) from public,anon,authenticated;
grant execute on function omni_private.omni_heartbeat(uuid,bigint) to authenticated;
create or replace function public.omni_heartbeat(p_writer uuid,p_revision bigint) returns boolean
language sql security invoker set search_path = '' as $$ select omni_private.omni_heartbeat(p_writer,p_revision) $$;
revoke all on function public.omni_heartbeat(uuid,bigint) from public,anon,authenticated;
grant execute on function public.omni_heartbeat(uuid,bigint) to authenticated;
commit;
