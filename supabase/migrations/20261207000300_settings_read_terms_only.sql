-- Only the terms version is public. The speed limits and ban rules stay private, so nobody can
-- read the exact thresholds and keep their activity just under them.
-- The limit checks still work: they run inside security-definer functions, which read the table
-- with the owner's rights rather than the visitor's.
-- Safe to run again.

drop policy if exists settings_read on public.settings;
create policy settings_read on public.settings for select to anon, authenticated
  using (key = 'terms_version');
