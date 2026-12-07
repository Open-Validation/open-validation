-- A minimal stand-in for Supabase's auth system, for testing the accounts migration on plain Postgres.
-- Not used in Supabase itself (Supabase already has all of this).
--
-- It copies what matters for the rules:
--   * the roles anon, authenticated and service_role (service_role bypasses row-level security);
--   * auth.users, and auth.uid() / auth.jwt(), which read the login token's claims from the
--     'request.jwt.claims' setting, as Supabase's API layer does after checking the token's signature;
--   * Supabase's default grants: every new table, sequence and function in public is open to anon,
--     authenticated and service_role, so the tests prove that the migration locks them down again.

do $$ begin
  if not exists (select 1 from pg_roles where rolname = 'anon') then create role anon nologin; end if;
  if not exists (select 1 from pg_roles where rolname = 'authenticated') then create role authenticated nologin; end if;
  if not exists (select 1 from pg_roles where rolname = 'service_role') then create role service_role nologin bypassrls; end if;
end $$;

create schema if not exists auth;
create table if not exists auth.users (
  id                 uuid primary key,
  email              text,
  email_confirmed_at timestamptz
);

create or replace function auth.jwt() returns jsonb language sql stable as
$$ select coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb $$;

create or replace function auth.uid() returns uuid language sql stable as
$$ select nullif(auth.jwt() ->> 'sub', '')::uuid $$;

grant usage on schema auth to anon, authenticated, service_role;
grant execute on function auth.uid(), auth.jwt() to anon, authenticated, service_role;
grant usage on schema public to anon, authenticated, service_role;

alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
alter default privileges in schema public grant all on sequences to anon, authenticated, service_role;
alter default privileges in schema public grant all on functions to anon, authenticated, service_role;
