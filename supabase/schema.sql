-- BRAHMO Rules Engine: execute before seed.sql in the Supabase SQL editor.
create table organizations (id text primary key, name text not null, segment text not null, config jsonb default '{}'::jsonb);
create table hierarchy_levels (id text primary key, org_id text not null references organizations(id), level_number integer not null check (level_number between 1 and 15), level_name text not null, department text, parent_ids text[] not null default '{}', zone integer not null default 1 check (zone in (1,2,3)));
create table users (id text primary key, org_id text not null references organizations(id), name text not null, role text not null check (role in ('ADMIN','HOD','EDITOR','VIEWER','QUALITY','AUDITOR')), department text not null, ceiling_level integer not null check (ceiling_level between 1 and 15), write_ceiling integer, compliance_clearance text[] not null default '{}', scope_departments text[] not null default '{}');
create table knowledge_nodes (id text primary key, org_id text not null references organizations(id), hierarchy_level_id text not null references hierarchy_levels(id), type text not null check (type in ('CONSTRAINT','DECISION','ANTI_PATTERN','FACT')), title text not null, content text not null, importance numeric(3,2) not null, zone integer not null default 1 check (zone in (1,2,3)), status text not null default 'ACTIVE', derivability_score numeric(3,2) not null default 0, compliance_tags text[] not null default '{}', valid_until timestamptz, department text);
create table edges (id uuid primary key default gen_random_uuid(), source_id text not null references knowledge_nodes(id), target_id text not null references knowledge_nodes(id), edge_type text not null, confidence numeric(3,2) default 1);
create index idx_nodes_secure_filter on knowledge_nodes(org_id, hierarchy_level_id, status, derivability_score);
create index idx_nodes_tags on knowledge_nodes using gin(compliance_tags);
create index idx_hierarchy_parents on hierarchy_levels using gin(parent_ids);

-- In production, set this setting from the authenticated session/JWT then query through this policy.
alter table knowledge_nodes enable row level security;
alter table users enable row level security;
alter table hierarchy_levels enable row level security;
grant usage on schema public to service_role;
grant select on table public.users, public.hierarchy_levels, public.knowledge_nodes to service_role;
-- Allow the API role to issue a read, but let the RLS policy silently return no rows
-- unless a valid authorized session scope is present.
grant select on table public.knowledge_nodes to anon, authenticated;
create policy candidate_read_before_retrieval on knowledge_nodes for select using (
  org_id = current_setting('app.org_id', true)
  and compliance_tags <@ coalesce(string_to_array(current_setting('app.compliance_clearance', true), ','), '{}'::text[])
  and (zone = 2 or hierarchy_level_id = any(coalesce(string_to_array(current_setting('app.reachable_levels', true), ','), '{}'::text[])))
  and status not in ('SUPERSEDED','EXPIRED')
  and (valid_until is null or valid_until > now())
);

-- This procedure is called only by FastAPI using the service-role key. It keeps all
-- five checks in Postgres and returns only final candidate content plus funnel counts.
create or replace function public.run_candidate_filter(
  p_org_id text, p_reachable_levels text[], p_clearance text[], p_ceiling integer, p_include_zone2 boolean
) returns jsonb language sql security definer set search_path = public as $$
  with base as (
    select n.*, h.level_number from knowledge_nodes n join hierarchy_levels h on h.id = n.hierarchy_level_id
  ), bfs as (
    select * from base where hierarchy_level_id = any(p_reachable_levels)
  ), zone2 as (
    select distinct on (id) * from (
      select * from bfs union all select * from base where p_include_zone2 and zone = 2
    ) scoped
  ), isolation as (
    select * from zone2 where org_id = p_org_id
  ), compliance as (
    select * from isolation where compliance_tags <@ coalesce(p_clearance, '{}'::text[])
  ), permission as (
    select * from compliance where zone = 2 or level_number >= p_ceiling
  ), temporal as (
    select * from permission where status not in ('SUPERSEDED','EXPIRED') and (valid_until is null or valid_until > now())
  ), derivability as (
    select * from temporal where derivability_score < .7
  ), counts as (
    select (select count(*) from base) total_nodes, (select count(*) from bfs) after_bfs,
      (select count(*) from zone2) after_zone2, (select count(*) from isolation) after_isolation,
      (select count(*) from compliance) after_compliance, (select count(*) from permission) after_permission,
      (select count(*) from temporal) after_temporal, (select count(*) from derivability) after_derivability
  )
  select jsonb_build_object(
    'nodes', coalesce((select jsonb_agg(to_jsonb(derivability)) from derivability), '[]'::jsonb),
    'funnel', (select jsonb_build_object('total_nodes', total_nodes, 'after_bfs', after_bfs, 'after_zone2', after_zone2, 'after_isolation', after_isolation, 'after_compliance', after_compliance, 'after_permission', after_permission, 'after_temporal', after_temporal, 'after_derivability', after_derivability) from counts),
    'removed', (select jsonb_build_object('isolation', after_zone2-after_isolation, 'compliance', after_isolation-after_compliance, 'permission', after_compliance-after_permission, 'temporal', after_permission-after_temporal, 'derivability', after_temporal-after_derivability) from counts)
  );
$$;
revoke all on function public.run_candidate_filter(text, text[], text[], integer, boolean) from public, anon, authenticated;
grant execute on function public.run_candidate_filter(text, text[], text[], integer, boolean) to service_role;
