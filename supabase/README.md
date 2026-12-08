# The accounts database (Supabase)

Volunteers and council staff sign in to the explorer with a link sent to their email, then mark
cells as checked. Their checks go into this database. **Nothing is published from here
directly:** every night a GitHub job copies the new checks into a pull request, and they only
appear in the data once a maintainer merges it.

Browsing never needs an account. The explorer only loads the sign-in code when someone turns on
**Review**.

| What | Where |
|---|---|
| Tables, rules, speed limits | `migrations/20261207000000_accounts.sql` |
| Which email domains count as staff of which council | `migrations/20261207000100_council_domains.sql` (made by `scripts/build_council_domains.py`) |
| Fixes from Supabase's Security and Performance Advisor checks | `migrations/20261207000200_security_advisor_fixes.sql` |
| Keep the speed limits private (only the terms version is public) | `migrations/20261207000300_settings_read_terms_only.sql` |
| Attack tests (run on every change) | `tests/run_security_tests.py` |
| Nightly copy into a pull request | `scripts/export_marks.py`, `.github/workflows/export-marks.yml` |
| Undo one person's work | `scripts/revert_user.py` |

Project: `https://xydaccrztcggfjwbbqyc.supabase.co`. The explorer holds the project address
and the **publishable** key (`sb_publishable_…`). Both are meant to be public. The **secret**
key (`sb_secret_…`, or the older `service_role` key) can read and change everything. It only
ever goes in GitHub's secrets (step 5). Never put it in a file, a chat or an issue.

## How it stops people faking things

The rules are in the database, not in the web page: anyone can change a web page in their own
browser, so the database never trusts the page.

- **Who:** each check is stamped with the account from the signed login (Supabase signs it
  with a key only it has). Whatever "user" the page sends is overwritten, so nobody can post
  as someone else.
- **When:** stamped with the database's clock.
- **No editing or deleting:** not even your own checks. A correction is a new check.
- **Council confirmed:** only accepted from an account whose *confirmed* email address is at
  that council's own domain (for example `@camden.gov.uk` for Camden).
- **Terms:** an account must accept the current checker terms before its first check.
- **Speed limits:** going over 400 checks a minute, 1,500 an hour, 3,000 a day, or checks for
  more than 5 councils in an hour suspends the account for 24 hours. Its recent checks are
  held, so they are never exported. A third suspension within 30 days bans it. Change the
  numbers in the `settings` table.
- **On GitHub:** only the nightly job can put an account on a mark. A pull request that writes
  someone's account id into a file is refused. The history in `reviews/applied/` can only grow.

## Setting it up (one-off)

### 1. Sign-in by email

In the Supabase dashboard:

- **Authentication → Sign In / Providers → Email:** turn on *Enable email provider*, *Confirm
  email* and *Secure email change*. Leave the other providers off.
- **Authentication → URL Configuration:**
  - *Site URL:* `https://open-validation.github.io/open-validation/docs/`
  - *Redirect URLs:* add `https://open-validation.github.io/open-validation/docs/` (and
    `http://localhost:8000/docs/` if you want to try it on your own computer)

  The emailed link only works if it goes back to one of these addresses.
- **Email:** Supabase's built-in email sender only sends a few emails an hour, which is fine
  for trying it out. Before you invite volunteers, add your own sender under **Authentication →
  Emails → SMTP Settings** (for example Resend, Postmark or your email provider's SMTP).
- **Project Settings → Data API:** make sure the Data API is on and exposes the `public` schema.

### 2. The database

**With the GitHub link (what you set up):** Supabase applies the files in
`supabase/migrations/` when they reach `main`. Check **Project Settings → Integrations →
GitHub**:

- the Supabase directory is `supabase`;
- the production branch is `main`;
- deploying to production is switched on.

The files then run once, in order, when the pull request that adds them is merged.

**By hand (if the link doesn't pick them up):** open **SQL Editor**, paste the whole of
`migrations/20261207000000_accounts.sql`, run it, then do the same with
`migrations/20261207000100_council_domains.sql`, then
`migrations/20261207000200_security_advisor_fixes.sql`, then
`migrations/20261207000300_settings_read_terms_only.sql`. All four are safe to run again.
If you set the database up by hand before the later files existed, run just the ones you haven't.

**To check it worked:** in **Table Editor** you should see `settings`, `profiles`, `suspensions`,
`terms_acceptances`, `council_domains` (about 300 rows) and `marks`. Each one should show that
row-level security (RLS) is on.

**Changing it later:** once the files have run, never edit them. Add a new file to
`supabase/migrations/` named with a later date and time, for example
`20270115090000_raise_limits.sql`. A migration only ever runs once.

### 3. Council email domains

`build_council_domains.py` guessed each council's domain from its validation list's web
address. Check these in the second migration file before councils start using it:

- **Shared domains** (two councils use one): commented out, so staff can't confirm for the
  other council. Add them back where that is right.
- **16 councils with no domain yet:** add rows for them in **Table Editor → council_domains**.
  The script lists them when it runs.

Subdomains count: `planning.camden.gov.uk` counts for Camden. Look-alikes don't:
`camden.gov.uk.evil.com` and `notcamden.gov.uk` are refused.

### 4. Try it

Open the explorer, turn on **Review**, accept the checker terms and enter your email. Click the
link in the email, **in the same browser**. Give your name, mark a cell, press **Submit**. The
check appears in **Table Editor → marks**.

### 5. Robot check and email limits (before you invite volunteers)

Anyone can ask for a sign-in email, so without a robot check a script could flood people's
inboxes with sign-in emails or create accounts in bulk. Do these steps **in this order**. If
Supabase asks for a robot check before the page sends one, every sign-in email is refused.

1. **Make a Turnstile widget** (Cloudflare's free robot check, usually no puzzle to solve). Sign
   in at dash.cloudflare.com, go to **Turnstile → Add widget**, and add your site's domain (for
   example `open-validation.github.io`). Choose **Managed**. You get a **site key** (public) and
   a **secret key** (private).
2. **Put the site key in the page:** set `CAPTCHA_SITE_KEY` in `docs/index.html` to the site key,
   and merge that change. The sign-in box now shows the robot check and sends its answer to
   Supabase.
3. **Switch it on in Supabase:** **Authentication → Attack Protection → Enable CAPTCHA
   protection**, choose **Turnstile by Cloudflare**, and paste the **secret key**. The secret key
   goes only here, never in the repo or a chat.
4. **Check the email limits:** **Authentication → Rate Limits**. Keep "emails sent per hour" low
   (30 is plenty for a volunteer project) and leave the per-address wait between emails at
   60 seconds or more.

Then sign in once yourself to check it works.

### 6. The nightly job

In GitHub: **Settings → Secrets and variables → Actions → New repository secret**:

- `SUPABASE_URL`: `https://xydaccrztcggfjwbbqyc.supabase.co`
- `SUPABASE_SERVICE_ROLE_KEY`: the secret key from **Project Settings → API Keys** (`sb_secret_…`)

Then **Actions → export-marks → Run workflow** to try it. Each night after that, new checks
arrive as a pull request labelled `accounts-export`. Merge it to publish them, or close it to
drop the batch. Only one is open at a time: while it waits, new checks stay in the database for
the next one.

## Security checks

As well as the attack tests, these were run on 7 December 2026:

- **Splinter**, Supabase's database linter (the same checks as the dashboard's Security Advisor
  and Performance Advisor), against a local copy built from the migrations. Its three security
  warnings and eight performance notices are fixed by `20261207000200_security_advisor_fixes.sql`;
  it now reports nothing. After that migration runs, **Advisors → Security Advisor** in the
  dashboard should be clear for these tables.
- **Settings privacy:** visitors can read only the terms version. The speed limits and ban rules
  are hidden (`20261207000300_settings_read_terms_only.sql`), so nobody can tune their activity
  to stay just under them; the limit checks read them with the owner's rights.
- **plpgsql_check** on every database function: no security warnings.
- **Bandit** (Python code) and **pip-audit** (Python packages): no medium or high findings,
  no known vulnerabilities.

To rerun the database lint: `OV_KEEP_DB=1 python3 supabase/tests/run_security_tests.py`, then run
`splinter.sql` from github.com/supabase/splinter against the `ov_security_test` database.

## Maintainer tasks

All in **SQL Editor** (it runs with full rights):

```sql
-- Who is suspended or banned, and why
select p.id, p.display_name, p.status, p.suspended_until, s.reason, s.created_at
from profiles p join suspensions s on s.user_id = p.id order by s.created_at desc;

-- Lift a suspension or ban
select lift_suspension('<account id>', 'your name');

-- Stop an account's unexported checks ever being exported (or let them through again)
select hold_user_marks('<account id>', 'why');
select release_user_marks('<account id>');

-- Change a speed limit
update settings set value = '600' where key = 'limit_per_minute';
```

To undo everything one person has ever marked in the published data, run
`python scripts/revert_user.py --account <account id> --by "<you>" --reason "<why>"` and open a
pull request with the result. The account id is the `account` on their marks.

## Privacy

The public privacy policy is [`PRIVACY.md`](../PRIVACY.md); keep it in step with this section.

The database holds each checker's email address and the checks they made. Email addresses are
never published or exported. With each check, the data shows the checker's chosen name and the
first 8 characters of their account id. Council confirmations also show the domain of the
email address they signed in with (for example `camden.gov.uk`). To delete an account, use
**Authentication → Users**: this removes their email, profile and checks from the database. Checks
already published stay in the repository's history, as the checker terms say.
