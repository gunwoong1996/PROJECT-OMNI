-- PROJECT : OMNI v5.0 - isolated account snapshots and server-enforced writer/generation leases.
-- Run in the project's SQL editor as the project owner. No service role key belongs in the EXE.
begin;
create table if not exists public.omni_state (
  user_id uuid primary key references auth.users(id) on delete cascade,
  revision bigint not null default 0 check (revision >= 0),
  snapshot jsonb,
  writer uuid,
  writer_until timestamptz,
  generation_owner uuid,
  generation_until timestamptz,
  updated_at timestamptz not null default now()
);
alter table public.omni_state enable row level security;
revoke all on public.omni_state from public, anon, authenticated;
-- No direct table permissions; the RPCs below derive the owner from the signed JWT.
create or replace function public.omni_read() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r public.omni_state%rowtype;
begin
  if auth.uid() is null then raise exception 'authentication required'; end if;
  select * into r from public.omni_state where user_id=auth.uid();
  if not found then return jsonb_build_object('revision',0,'snapshot',null); end if;
  return jsonb_build_object('revision',r.revision,'snapshot',r.snapshot);
end $$;

create or replace function public.omni_acquire(p_writer uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r public.omni_state%rowtype;
begin
  if auth.uid() is null or p_writer is null then raise exception 'authentication required'; end if;
  insert into public.omni_state(user_id) values(auth.uid()) on conflict(user_id) do nothing;
  select * into r from public.omni_state where user_id=auth.uid() for update;
  if (r.writer is not null and r.writer<>p_writer and r.writer_until>clock_timestamp())
    or (r.generation_owner is not null and r.generation_owner<>p_writer and r.generation_until>clock_timestamp()) then
    return jsonb_build_object('ok',false,'revision',r.revision,'snapshot',r.snapshot);
  end if;
  update public.omni_state set writer=p_writer,writer_until=clock_timestamp()+interval '90 seconds',
    generation_until=case when generation_owner=p_writer then clock_timestamp()+interval '15 minutes' else generation_until end
    where user_id=auth.uid();
  return jsonb_build_object('ok',true,'revision',r.revision,'snapshot',r.snapshot);
end $$;

create or replace function public.omni_save(p_writer uuid,p_revision bigint,p_snapshot jsonb,p_finish_generation boolean default false) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r public.omni_state%rowtype;
begin
  if auth.uid() is null or p_writer is null or p_revision is null then raise exception 'authentication required'; end if;
  if jsonb_typeof(p_snapshot) is distinct from 'object' or p_snapshot->>'schema' is distinct from '1'
    or octet_length(p_snapshot::text)>12582912 then raise exception 'invalid snapshot'; end if;
  select * into r from public.omni_state where user_id=auth.uid() for update;
  if not found or r.writer is distinct from p_writer or r.writer_until<=clock_timestamp()
    or r.revision<>p_revision then return jsonb_build_object('ok',false,'revision',r.revision); end if;
  update public.omni_state set snapshot=p_snapshot,revision=revision+1,updated_at=clock_timestamp(),
    writer_until=clock_timestamp()+interval '90 seconds',
    generation_owner=case when p_finish_generation and generation_owner=p_writer then null else generation_owner end,
    generation_until=case when p_finish_generation and generation_owner=p_writer then null else generation_until end
    where user_id=auth.uid() returning revision into r.revision;
  return jsonb_build_object('ok',true,'revision',r.revision);
end $$;

create or replace function public.omni_begin_generation(p_writer uuid,p_revision bigint) returns boolean
language plpgsql security definer set search_path = '' as $$
declare r public.omni_state%rowtype;
begin
  if auth.uid() is null or p_writer is null then raise exception 'authentication required'; end if;
  select * into r from public.omni_state where user_id=auth.uid() for update;
  if not found or r.writer is distinct from p_writer or r.writer_until<=clock_timestamp()
     or r.revision<>p_revision or (r.generation_owner is not null and r.generation_until>clock_timestamp())
    then return false; end if;
  update public.omni_state set generation_owner=p_writer,generation_until=clock_timestamp()+interval '15 minutes'
    where user_id=auth.uid();
  return true;
end $$;

create or replace function public.omni_end_generation(p_writer uuid) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null or p_writer is null then raise exception 'authentication required'; end if;
  update public.omni_state set generation_owner=null,generation_until=null
    where user_id=auth.uid() and generation_owner=p_writer;
  return found;
end $$;

create or replace function public.omni_release(p_writer uuid) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  if auth.uid() is null or p_writer is null then raise exception 'authentication required'; end if;
  update public.omni_state set writer=null,writer_until=null
    where user_id=auth.uid() and writer=p_writer and
       (generation_owner is null or generation_until<=clock_timestamp());
  return found;
end $$;

revoke all on function public.omni_read() from public, anon, authenticated;
revoke all on function public.omni_acquire(uuid) from public, anon, authenticated;
revoke all on function public.omni_save(uuid,bigint,jsonb,boolean) from public, anon, authenticated;
revoke all on function public.omni_begin_generation(uuid,bigint) from public, anon, authenticated;
revoke all on function public.omni_end_generation(uuid) from public, anon, authenticated;
revoke all on function public.omni_release(uuid) from public, anon, authenticated;
grant execute on function public.omni_read(),public.omni_acquire(uuid),public.omni_save(uuid,bigint,jsonb,boolean),
  public.omni_begin_generation(uuid,bigint),public.omni_end_generation(uuid),public.omni_release(uuid) to authenticated;
commit;
