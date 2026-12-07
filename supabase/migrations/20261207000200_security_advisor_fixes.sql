-- Fixes from Supabase's database linter (Splinter, the checks behind the dashboard's
-- Security Advisor and Performance Advisor), run against the accounts schema on 7 December 2026.
-- Safe to run more than once.

-- 1. Security: three helper functions could be called directly through the API by anyone
--    signed in (/rest/v1/rpc/...). Nothing needs that: only the database's own trigger and
--    maintainer functions call them, and those run with the owner's rights. Remove the access.
revoke execute on function public.setting_int(text), public.current_email_domain(),
                           public.is_council_domain(text, text) from public, anon, authenticated;

-- 2. Performance: work out who is signed in once per query, not once per row
--    ("auth_rls_initplan"). Same rules as before, written as (select auth.uid()).
drop policy if exists profile_read_own on public.profiles;
create policy profile_read_own on public.profiles for select to authenticated
  using (id = (select auth.uid()));
drop policy if exists profile_update_own on public.profiles;
create policy profile_update_own on public.profiles for update to authenticated
  using (id = (select auth.uid())) with check (id = (select auth.uid()));

drop policy if exists suspensions_read_own on public.suspensions;
create policy suspensions_read_own on public.suspensions for select to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists terms_read_own on public.terms_acceptances;
create policy terms_read_own on public.terms_acceptances for select to authenticated
  using (user_id = (select auth.uid()));
drop policy if exists terms_insert_own on public.terms_acceptances;
create policy terms_insert_own on public.terms_acceptances for insert to authenticated
  with check (user_id = (select auth.uid()));

drop policy if exists marks_read_own on public.marks;
create policy marks_read_own on public.marks for select to authenticated
  using (user_id = (select auth.uid()));
drop policy if exists marks_insert_own on public.marks;
create policy marks_insert_own on public.marks for insert to authenticated
  with check (user_id = (select auth.uid()));

-- 3. Performance: index the suspensions table's link to the user ("unindexed_foreign_keys").
create index if not exists suspensions_user_id_idx on public.suspensions (user_id);
