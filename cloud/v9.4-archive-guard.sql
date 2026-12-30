-- Additive downgrade guard; no existing rows modified.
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
