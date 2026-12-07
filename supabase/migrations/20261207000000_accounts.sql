-- open-validation: accounts and cell checks (Supabase / Postgres)
--
-- Supabase applies this automatically through its GitHub link (supabase/README.md), or you can
-- paste the whole file into Supabase's SQL editor and run it. It is safe to run again: it only
-- creates what is missing and replaces the functions and policies. Once it has been applied, make
-- later changes as NEW files in supabase/migrations/ (a migration only ever runs once).
--
-- The rules live HERE, in the database, not in the web page. Anything in a browser can be changed
-- by the person using it, so the database never trusts the page about who someone is:
--
--   * Who: every check is stamped with the account from the signed login token (auth.uid()).
--     Whatever "user" the page sends is overwritten. A token can't be forged without Supabase's
--     secret key, which never leaves Supabase's servers.
--   * When: stamped with the database's own clock.
--   * Append only: nobody (not even the author) can edit or delete a check. A correction is a new check.
--   * Council confirmed: only accepted when the account's confirmed email address is at that
--     council's own domain (table council_domains), e.g. @camden.gov.uk for Camden.
--   * Terms: an account must accept the current checker terms before its first check.
--   * Speed limits: an account that goes over them is suspended automatically, its recent
--     checks are held (never exported), and a third suspension within 30 days bans it.
--     Deleting an account is left to a maintainer.
--   * Nothing here publishes data. A scheduled GitHub job (scripts/export_marks.py) copies
--     checks into a pull request, and the public data only changes when that is merged.
--
-- Roles (Supabase's): anon = not signed in, authenticated = signed in, service_role = the
-- private key used only by the GitHub job and by maintainers in the Supabase dashboard.

-- ---------------------------------------------------------------------------------------------
-- Settings: the current terms version and the speed limits. Maintainers can change the values.
-- ---------------------------------------------------------------------------------------------
create table if not exists public.settings (
  key   text primary key,
  value text not null
);
insert into public.settings (key, value) values
  ('terms_version',          '2026-11-09'),  -- must match DISCLAIMER_VERSION in docs/index.html
  ('limit_per_minute',       '400'),   -- one submit can mark a whole council (the largest has ~330 cells)
  ('limit_per_hour',         '1500'),
  ('limit_per_day',          '3000'),
  ('limit_councils_per_hour','5'),
  ('suspend_hours',          '24'),
  ('ban_after_suspensions',  '3'),
  ('ban_window_days',        '30')
on conflict (key) do nothing;

create or replace function public.setting_int(k text) returns integer
language sql stable security definer set search_path = public as
$$ select value::integer from public.settings where key = k $$;

-- ---------------------------------------------------------------------------------------------
-- Profiles: one per account, made automatically when someone first signs in.
-- ---------------------------------------------------------------------------------------------
create table if not exists public.profiles (
  id              uuid primary key references auth.users (id) on delete cascade,
  display_name    text check (display_name is null or char_length(display_name) between 1 and 80),
  status          text not null default 'active' check (status in ('active', 'suspended', 'banned')),
  suspended_until timestamptz,
  created_at      timestamptz not null default now()
);

create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as
$$ begin
  insert into public.profiles (id) values (new.id) on conflict (id) do nothing;
  return new;
end $$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

-- Every suspension and ban, kept for the record.
create table if not exists public.suspensions (
  id         bigserial primary key,
  user_id    uuid not null references public.profiles (id) on delete cascade,
  kind       text not null check (kind in ('suspended', 'banned')),
  reason     text not null,
  started_at timestamptz not null default now(),
  ends_at    timestamptz,                -- null for a ban
  lifted_at  timestamptz,
  lifted_by  text
);

-- ---------------------------------------------------------------------------------------------
-- Terms acceptances: which version each account accepted, and when.
-- ---------------------------------------------------------------------------------------------
create table if not exists public.terms_acceptances (
  id          bigserial primary key,
  user_id     uuid not null default auth.uid() references public.profiles (id) on delete cascade,
  version     text not null,
  accepted_at timestamptz not null default now(),
  unique (user_id, version)
);

create or replace function public.terms_before_insert() returns trigger
language plpgsql security definer set search_path = public as
$$ begin
  if auth.uid() is null then raise exception 'sign in first'; end if;
  new.user_id := auth.uid();                                   -- always the signed-in account
  new.accepted_at := now();                                    -- the database's clock
  new.version := (select value from public.settings where key = 'terms_version');
  return new;
end $$;

drop trigger if exists terms_before_insert on public.terms_acceptances;
create trigger terms_before_insert before insert on public.terms_acceptances
  for each row execute function public.terms_before_insert();

-- ---------------------------------------------------------------------------------------------
-- Council email domains: which email domains count as staff of which council.
-- Filled by the next migration (_council_domains.sql); maintainers add or correct rows by hand.
-- 'shared' marks a domain used by more than one council (e.g. a shared planning service).
-- ---------------------------------------------------------------------------------------------
create table if not exists public.council_domains (
  lpa    text not null,
  domain text not null check (domain = lower(domain) and domain ~ '^[a-z0-9.-]+\.[a-z]{2,}$'),
  shared boolean not null default false,
  primary key (lpa, domain)
);

-- ---------------------------------------------------------------------------------------------
-- Marks: one row per cell check. Append only.
-- ---------------------------------------------------------------------------------------------
create table if not exists public.marks (
  id                   bigserial primary key,
  user_id              uuid not null default auth.uid() references public.profiles (id) on delete cascade,
  email_domain         text,
  lpa                  text not null check (lpa ~ '^[A-Z]{2,6}$'),
  file                 text not null check (file ~ '^[a-z0-9_-]{1,80}$'),
  cell                 text not null check (cell in (
                         'requirement', 'application-type', 'required-if', 'must-include', 'policy',
                         'source-text', 'source-url', 'validation-list-url', 'validation-list-date',
                         'validation-list-status', 'submission-standards', 'contact', 'joint-list')),
  status               text not null check (status in (
                         'incorrect', 'unverified', 'human-verified', 'council-verified', 'council-updated')),
  evidence             text check (evidence is null or char_length(evidence) <= 2000),
  note                 text check (note is null or char_length(note) <= 2000),
  suggested            text check (suggested is null or char_length(suggested) <= 4000), -- 'what it should say'
  checked_against_url  text check (checked_against_url is null or checked_against_url ~ '^https?://' and char_length(checked_against_url) <= 500),
  checked_against_date text check (checked_against_date is null or checked_against_date ~ '^[0-9]{4}(-[0-9]{2}){0,2}$'),
  created_at           timestamptz not null default now(),
  held                 boolean not null default false,  -- held marks are never exported
  held_reason          text,
  exported_at          timestamptz,
  constraint council_marks_need_evidence check (status not in ('council-verified', 'council-updated') or coalesce(evidence, '') <> ''),
  constraint incorrect_needs_note        check (status <> 'incorrect' or coalesce(note, '') <> '')
);
create index if not exists marks_user_time on public.marks (user_id, created_at);
create index if not exists marks_to_export on public.marks (exported_at) where exported_at is null and not held;

-- The confirmed email domain of the signed-in account, read from Supabase's own users table.
create or replace function public.current_email_domain() returns text
language sql stable security definer set search_path = public, auth as
$$ select lower(split_part(u.email, '@', 2))
     from auth.users u
    where u.id = auth.uid() and u.email_confirmed_at is not null $$;

-- Is this email domain one of the council's own?
create or replace function public.is_council_domain(p_lpa text, p_domain text) returns boolean
language sql stable security definer set search_path = public as
$$ select p_domain is not null and exists (
     select 1 from public.council_domains d
      where d.lpa = p_lpa and (p_domain = d.domain or p_domain like '%.' || d.domain)) $$;

-- Suspend (or, on a repeat, ban) an account and hold its recent checks. Used by the trigger below
-- and by maintainers. Not callable from the web page.
create or replace function public.suspend_account(p_user uuid, p_reason text) returns text
language plpgsql security definer set search_path = public as
$$ declare
  recent integer;
  kind   text;
  hours  integer := public.setting_int('suspend_hours');
begin
  select count(*) into recent from public.suspensions
   where user_id = p_user and started_at > now() - make_interval(days => public.setting_int('ban_window_days'));
  kind := case when recent + 1 >= public.setting_int('ban_after_suspensions') then 'banned' else 'suspended' end;
  update public.profiles
     set status = kind,
         suspended_until = case when kind = 'banned' then null else now() + make_interval(hours => hours) end
   where id = p_user;
  insert into public.suspensions (user_id, kind, reason, ends_at)
  values (p_user, kind, p_reason, case when kind = 'banned' then null else now() + make_interval(hours => hours) end);
  update public.marks
     set held = true, held_reason = coalesce(held_reason, kind || ': ' || p_reason)
   where user_id = p_user and exported_at is null and created_at > now() - make_interval(hours => hours);
  return kind;
end $$;

-- Everything a new check must pass. Runs before every insert, as the database owner, so the page
-- can't skip it or change what it sets.
create or replace function public.marks_before_insert() returns trigger
language plpgsql security definer set search_path = public as
$$ declare
  uid      uuid := auth.uid();
  p        public.profiles%rowtype;
  n_min    integer; n_hour integer; n_day integer; n_councils integer;
  reason   text;
begin
  if uid is null then raise exception 'sign in first'; end if;
  perform pg_advisory_xact_lock(hashtext(uid::text));   -- one check at a time per account, so limits hold

  -- Fields the page may not set: who, when, domain, held and export state.
  new.user_id      := uid;
  new.created_at   := now();
  new.email_domain := public.current_email_domain();
  new.held         := false;
  new.held_reason  := null;
  new.exported_at  := null;

  select * into p from public.profiles where id = uid;
  if not found then raise exception 'no profile for this account'; end if;
  if p.status = 'banned' then raise exception 'this account is banned'; end if;
  if p.status = 'suspended' then
    if p.suspended_until is not null and p.suspended_until <= now() then
      update public.profiles set status = 'active', suspended_until = null where id = uid;
    else
      raise exception 'this account is suspended until %', p.suspended_until;
    end if;
  end if;

  if new.email_domain is null then raise exception 'confirm your email address first'; end if;

  if not exists (select 1 from public.terms_acceptances t
                  where t.user_id = uid and t.version = (select value from public.settings where key = 'terms_version')) then
    raise exception 'accept the current checker terms first';
  end if;

  if new.status in ('council-verified', 'council-updated') and not public.is_council_domain(new.lpa, new.email_domain) then
    raise exception 'only staff signed in with % own email domain can mark it %', new.lpa, new.status;
  end if;

  -- Speed limits. Going over one doesn't throw the check away (that would also undo the suspension):
  -- it is kept but held, and the account is suspended or banned. Checks already held don't count
  -- (they have been dealt with), so an account whose suspension is lifted starts afresh.
  select count(*) filter (where created_at > now() - interval '1 minute'),
         count(*) filter (where created_at > now() - interval '1 hour'),
         count(*) filter (where created_at > now() - interval '1 day')
    into n_min, n_hour, n_day
    from public.marks where user_id = uid and not held and created_at > now() - interval '1 day';
  select count(distinct lpa) into n_councils from (
    select lpa from public.marks where user_id = uid and not held and created_at > now() - interval '1 hour'
    union select new.lpa) c;
  reason := case
    when n_min + 1 > public.setting_int('limit_per_minute') then 'more than ' || public.setting_int('limit_per_minute') || ' checks in a minute'
    when n_hour + 1 > public.setting_int('limit_per_hour') then 'more than ' || public.setting_int('limit_per_hour') || ' checks in an hour'
    when n_day + 1 > public.setting_int('limit_per_day') then 'more than ' || public.setting_int('limit_per_day') || ' checks in a day'
    when n_councils > public.setting_int('limit_councils_per_hour') then 'checks for more than ' || public.setting_int('limit_councils_per_hour') || ' councils in an hour'
  end;
  if reason is not null then
    reason := public.suspend_account(uid, reason) || ': ' || reason;
    new.held := true;
    new.held_reason := reason;
  end if;
  return new;
end $$;

drop trigger if exists marks_before_insert on public.marks;
create trigger marks_before_insert before insert on public.marks
  for each row execute function public.marks_before_insert();

-- ---------------------------------------------------------------------------------------------
-- Maintainer tools (service role only: the Supabase dashboard's SQL editor or the GitHub job).
-- ---------------------------------------------------------------------------------------------
-- Lift a suspension or ban.
create or replace function public.lift_suspension(p_user uuid, p_by text) returns void
language plpgsql security definer set search_path = public as
$$ begin
  update public.profiles set status = 'active', suspended_until = null where id = p_user;
  update public.suspensions set lifted_at = now(), lifted_by = p_by where user_id = p_user and lifted_at is null;
end $$;

-- Hold every check an account hasn't had exported yet (they will never be exported).
create or replace function public.hold_user_marks(p_user uuid, p_reason text) returns integer
language plpgsql security definer set search_path = public as
$$ declare n integer;
begin
  update public.marks set held = true, held_reason = p_reason where user_id = p_user and exported_at is null;
  get diagnostics n = row_count;
  return n;
end $$;

-- Hold particular checks the export found it could not use (for example the cell is now empty),
-- so one bad check never blocks the others. The reason is kept for the maintainer.
create or replace function public.hold_marks(p_ids bigint[], p_reason text) returns integer
language plpgsql security definer set search_path = public as
$$ declare n integer;
begin
  update public.marks set held = true, held_reason = p_reason where id = any (p_ids) and exported_at is null;
  get diagnostics n = row_count;
  return n;
end $$;

-- Release held checks (e.g. after a false alarm), so the next export picks them up.
create or replace function public.release_user_marks(p_user uuid) returns integer
language plpgsql security definer set search_path = public as
$$ declare n integer;
begin
  update public.marks set held = false, held_reason = null where user_id = p_user and exported_at is null and held;
  get diagnostics n = row_count;
  return n;
end $$;

-- Record that the GitHub job copied these checks into a pull request.
create or replace function public.mark_exported(p_ids bigint[]) returns integer
language plpgsql security definer set search_path = public as
$$ declare n integer;
begin
  update public.marks set exported_at = now() where id = any (p_ids) and exported_at is null and not held;
  get diagnostics n = row_count;
  return n;
end $$;

-- ---------------------------------------------------------------------------------------------
-- Permissions and row-level security. Start from nothing, then grant only what is needed.
-- ---------------------------------------------------------------------------------------------
alter table public.settings          enable row level security;
alter table public.profiles          enable row level security;
alter table public.suspensions       enable row level security;
alter table public.terms_acceptances enable row level security;
alter table public.council_domains   enable row level security;
alter table public.marks             enable row level security;

revoke all on public.settings, public.profiles, public.suspensions, public.terms_acceptances,
              public.council_domains, public.marks from anon, authenticated;
revoke all on all sequences in schema public from anon, authenticated;
revoke execute on all functions in schema public from public, anon, authenticated;

-- Anyone may read the settings (terms version, limits) and the council email domains.
grant select on public.settings, public.council_domains to anon, authenticated;
drop policy if exists settings_read on public.settings;
create policy settings_read on public.settings for select to anon, authenticated using (true);
drop policy if exists domains_read on public.council_domains;
create policy domains_read on public.council_domains for select to anon, authenticated using (true);

-- Your own profile: read it, and change only your display name.
grant select on public.profiles to authenticated;
grant update (display_name) on public.profiles to authenticated;
drop policy if exists profile_read_own on public.profiles;
create policy profile_read_own on public.profiles for select to authenticated using (id = auth.uid());
drop policy if exists profile_update_own on public.profiles;
create policy profile_update_own on public.profiles for update to authenticated
  using (id = auth.uid()) with check (id = auth.uid());

-- Your own suspensions: read only.
grant select on public.suspensions to authenticated;
drop policy if exists suspensions_read_own on public.suspensions;
create policy suspensions_read_own on public.suspensions for select to authenticated using (user_id = auth.uid());

-- Terms: accept (insert) and read your own. No changes or deletions.
grant select, insert on public.terms_acceptances to authenticated;
grant usage on sequence public.terms_acceptances_id_seq to authenticated;
drop policy if exists terms_read_own on public.terms_acceptances;
create policy terms_read_own on public.terms_acceptances for select to authenticated using (user_id = auth.uid());
drop policy if exists terms_insert_own on public.terms_acceptances;
create policy terms_insert_own on public.terms_acceptances for insert to authenticated with check (user_id = auth.uid());

-- Marks: add your own and read your own. No changes or deletions, for anyone signed in.
grant select on public.marks to authenticated;
grant insert (lpa, file, cell, status, evidence, note, suggested, checked_against_url, checked_against_date)
  on public.marks to authenticated;
grant usage on sequence public.marks_id_seq to authenticated;
drop policy if exists marks_read_own on public.marks;
create policy marks_read_own on public.marks for select to authenticated using (user_id = auth.uid());
drop policy if exists marks_insert_own on public.marks;
create policy marks_insert_own on public.marks for insert to authenticated with check (user_id = auth.uid());

-- Helper functions the trigger and policies need (they run as the database owner).
grant execute on function public.setting_int(text), public.current_email_domain(),
                          public.is_council_domain(text, text) to authenticated;

-- Maintainer tools: service role only.
grant execute on function public.suspend_account(uuid, text), public.lift_suspension(uuid, text),
                          public.hold_user_marks(uuid, text), public.hold_marks(bigint[], text),
                          public.release_user_marks(uuid), public.mark_exported(bigint[]) to service_role;
