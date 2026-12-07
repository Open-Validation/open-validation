"""Attack tests for the accounts database (supabase/migrations/).

Each test acts as somebody (not signed in, a volunteer, council staff, an attacker, the GitHub
job) and checks that the database does exactly what the rules say: allows it, refuses it, or
suspends the account. If any test fails, the script exits with an error.

Run against a throwaway Postgres you are a superuser of (it creates and drops its own databases):

    PGHOST=/var/run/postgresql PGUSER=postgres python3 supabase/tests/run_security_tests.py

It loads supabase/tests/auth_stub.sql (a stand-in for Supabase's login system), then the accounts migration.
What it can't test: that Supabase rejects a forged or altered login token. That check happens in
Supabase's API layer before a request reaches the database; here the token's contents are taken
as already checked, exactly as the database sees them in Supabase.
"""

import json
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUB = HERE / "auth_stub.sql"
import os
MIGRATIONS = HERE.parent / "migrations"
# Every migration except the council domain list (the tests add their own domains).
SCHEMAS = ([Path(os.environ["OV_SCHEMA"])] if os.environ.get("OV_SCHEMA") else
           [f for f in sorted(MIGRATIONS.glob("*.sql")) if "council_domains" not in f.name])

USERS = {  # name: (email, confirmed)
    "A": ("alice@example.com", True),       # volunteer
    "B": ("bob@example.com", True),         # another volunteer
    "C": ("officer@camden.gov.uk", True),   # Camden staff
    "U": ("unconfirmed@example.com", False),
    "D": ("newcomer@example.com", True),    # hasn't accepted the terms
    "E": ("speedy@example.com", True),      # goes over the per-minute limit
    "F": ("repeat@example.com", True),      # gets banned
    "G": ("hopper@example.com", True),      # too many councils in an hour
    "S1": ("x@camden.gov.uk.evil.com", True),  # looks like Camden, isn't
    "S2": ("x@notcamden.gov.uk", True),        # looks like Camden, isn't
    "S3": ("x@planning.camden.gov.uk", True),  # a real Camden subdomain
}
IDS = {name: str(uuid.uuid4()) for name in USERS}

results = []


def psql(sql, db):
    p = subprocess.run(["psql", "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-d", db, "-c", sql],
                       capture_output=True, text=True)
    return p.returncode == 0, p.stdout.strip(), p.stderr.strip()


def as_(who, sql):
    """Prefix SQL so it runs as somebody: a user name from USERS, 'anon' or 'service'."""
    if who == "anon":
        return "set role anon; " + sql
    if who == "service":
        return "set role service_role; " + sql
    if who == "ghost":  # a well-formed token for an account that doesn't exist
        claims = {"sub": str(uuid.uuid4()), "role": "authenticated"}
    else:
        claims = {"sub": IDS[who], "email": USERS[who][0], "role": "authenticated"}
    return f"set role authenticated; set request.jwt.claims = '{json.dumps(claims)}'; " + sql


def check(name, db, who, sql, expect_ok, contains=None, output=None):
    ok, out, err = psql(as_(who, sql) if who else sql, db)
    passed = ok == expect_ok
    if passed and contains:
        passed = contains.lower() in (err if not ok else out).lower()
    if passed and output is not None:
        passed = out == output
    results.append((passed, name, out if ok else err))
    return out


def fresh_db(name):
    subprocess.run(["dropdb", "--if-exists", name], capture_output=True)
    subprocess.run(["createdb", name], check=True)
    for f in (STUB, *SCHEMAS):
        p = subprocess.run(["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-d", name, "-f", str(f)],
                           capture_output=True, text=True)
        if p.returncode:
            sys.exit(f"Couldn't load {f.name}:\n{p.stderr}")
    users = ", ".join(f"('{IDS[n]}', '{e}', {'now()' if c else 'null'})" for n, (e, c) in USERS.items())
    psql(f"insert into auth.users (id, email, email_confirmed_at) values {users};", name)
    psql("insert into public.council_domains (lpa, domain) values ('CMD', 'camden.gov.uk'), ('SHR', 'shropshire.gov.uk');", name)
    for n in USERS:
        if n not in ("D",):
            psql(as_(n, "insert into public.terms_acceptances (version) values ('x');"), name)
    return name


def mark(lpa="SHR", status="human-verified", extra_cols="", extra_vals=""):
    return ("insert into public.marks (lpa, file, cell, status" + extra_cols + ") values "
            f"('{lpa}', 'site-plan', 'required-if', '{status}'" + extra_vals + ");")


def main():
    db = fresh_db("ov_security_test")

    # --- Not signed in ---------------------------------------------------------------------
    check("anon can't add a check", db, "anon", mark(), False, "permission denied")
    check("anon can't read checks", db, "anon", "select count(*) from public.marks;", False, "permission denied")
    check("anon can read the council email domains", db, "anon",
          "select count(*) from public.council_domains;", True, output="2")
    check("anon can read the terms version", db, "anon",
          "select count(*) from public.settings where key = 'terms_version';", True, output="1")
    check("anon can't read the speed limits", db, "anon",
          "select count(*) from public.settings where key <> 'terms_version';", True, output="0")
    check("a volunteer can't read the speed limits or ban rules", db, "A",
          "select count(*) from public.settings where key <> 'terms_version';", True, output="0")
    for fn in ("setting_int('limit_per_day')", "current_email_domain()", "is_council_domain('CMD', 'camden.gov.uk')"):
        check(f"a volunteer can't call the helper {fn.split('(')[0]} directly", db, "A",
              f"select public.{fn};", False, "permission denied")
    check("a token for an account that doesn't exist can't add checks", db, "ghost", mark(), False, "no profile")

    # --- Normal use --------------------------------------------------------------------------
    check("a volunteer can add a check", db, "A", mark(), True)
    check("...and it is stamped with their own account", db, None,
          f"select count(*) from public.marks where user_id = '{IDS['A']}';", True, output="1")
    check("...with their confirmed email domain", db, None,
          f"select email_domain from public.marks where user_id = '{IDS['A']}';", True, output="example.com")
    check("B adds a check too", db, "B", mark(), True)

    # --- Pretending to be someone else ---------------------------------------------------------
    check("A can't post a check as B (user_id)", db, "A",
          mark(extra_cols=", user_id", extra_vals=f", '{IDS['B']}'"), False, "permission denied")
    check("A can't set their own email domain", db, "A",
          mark(extra_cols=", email_domain", extra_vals=", 'camden.gov.uk'"), False, "permission denied")
    check("A can't backdate a check", db, "A",
          mark(extra_cols=", created_at", extra_vals=", '2020-01-01'"), False, "permission denied")
    check("A can't mark a check as already exported", db, "A",
          mark(extra_cols=", exported_at", extra_vals=", now()"), False, "permission denied")
    check("A can't un-hold a check", db, "A",
          mark(extra_cols=", held", extra_vals=", false"), False, "permission denied")
    check("A can't read B's checks", db, "A",
          f"select count(*) from public.marks where user_id = '{IDS['B']}';", True, output="0")
    check("A can't change any check", db, "A", "update public.marks set status = 'incorrect';", False, "permission denied")
    check("A can't delete any check", db, "A", "delete from public.marks;", False, "permission denied")
    check("A's terms acceptance is stamped as A and the current version", db, None,
          f"select version from public.terms_acceptances where user_id = '{IDS['A']}';", True, output="2026-11-09")
    check("A can't accept terms on B's behalf", db, "A",
          f"insert into public.terms_acceptances (user_id, version) values ('{IDS['B']}', 'x');", False, "duplicate key")

    # --- Council confirmed ---------------------------------------------------------------------
    check("a volunteer can't mark council confirmed", db, "A",
          mark("CMD", "council-verified", ", evidence", ", 'email'"), False, "only staff")
    check("Camden staff can mark Camden council confirmed", db, "C",
          mark("CMD", "council-verified", ", evidence", ", 'email'"), True)
    check("Camden staff can't confirm another council", db, "C",
          mark("SHR", "council-verified", ", evidence", ", 'email'"), False, "only staff")
    check("'camden.gov.uk.evil.com' is not Camden", db, "S1",
          mark("CMD", "council-verified", ", evidence", ", 'email'"), False, "only staff")
    check("'notcamden.gov.uk' is not Camden", db, "S2",
          mark("CMD", "council-verified", ", evidence", ", 'email'"), False, "only staff")
    check("a real Camden subdomain counts as Camden", db, "S3",
          mark("CMD", "council-verified", ", evidence", ", 'email'"), True)
    check("council confirmed needs evidence", db, "C", mark("CMD", "council-verified"), False, "council_marks_need_evidence")

    # --- Accounts that aren't ready ---------------------------------------------------------------
    check("an unconfirmed email can't add checks", db, "U", mark(), False, "confirm your email")
    check("an account that hasn't accepted the terms can't add checks", db, "D", mark(), False, "accept the current checker terms")
    check("...until it accepts them", db, "D", "insert into public.terms_acceptances (version) values ('x'); " + mark(), True)

    # --- Bad input -----------------------------------------------------------------------------
    check("'incorrect' needs a note", db, "A", mark(status="incorrect"), False, "incorrect_needs_note")
    check("an unknown cell is refused", db, "A",
          "insert into public.marks (lpa, file, cell, status) values ('SHR', 'site-plan', 'secret', 'human-verified');", False, "violates check")
    check("an unknown status is refused", db, "A", mark(status="approved"), False, "violates check")
    check("a bad council code is refused", db, "A", mark(lpa="shr; drop table marks"), False, "violates check")

    # --- Own profile ---------------------------------------------------------------------------
    check("A can change their display name", db, "A",
          f"update public.profiles set display_name = 'Alice' where id = '{IDS['A']}';", True)
    check("A can't lift their own suspension status", db, "A",
          f"update public.profiles set status = 'active' where id = '{IDS['A']}';", False, "permission denied")
    check("A can't rename B", db, "A",
          f"update public.profiles set display_name = 'x' where id = '{IDS['B']}' returning id;", True, output="")
    check("A can't read B's profile", db, "A",
          f"select count(*) from public.profiles where id = '{IDS['B']}';", True, output="0")

    # --- Maintainer tools ------------------------------------------------------------------------
    for fn in (f"public.lift_suspension('{IDS['A']}', 'me')", f"public.suspend_account('{IDS['B']}', 'x')",
               f"public.hold_user_marks('{IDS['B']}', 'x')", "public.mark_exported(array[1,2,3]::bigint[])",
               "public.hold_marks(array[1]::bigint[], 'x')"):
        check(f"a volunteer can't run {fn.split('(')[0]}", db, "A", f"select {fn};", False, "permission denied")
    check("a volunteer can't change the limits", db, "A",
          "update public.settings set value = '100000' where key = 'limit_per_minute';", False, "permission denied")

    # --- Speed limits, suspension, ban ---------------------------------------------------------------
    psql("update public.settings set value = '30' where key = 'limit_per_minute';", db)  # small, for the test
    burst = " ".join(mark() for _ in range(31))
    check("31 checks in a minute: the 31st is kept but held", db, "E", burst, True)
    check("...the account is suspended", db, None,
          f"select status from public.profiles where id = '{IDS['E']}';", True, output="suspended")
    check("...and all its recent checks are held", db, None,
          f"select count(*) filter (where held), count(*) from public.marks where user_id = '{IDS['E']}';", True, output="31|31")
    check("a suspended account can't add checks", db, "E", mark(), False, "suspended until")
    psql(f"update public.profiles set suspended_until = now() - interval '1 minute' where id = '{IDS['E']}';", db)
    check("once the suspension ends, the account can add checks again", db, "E", mark(), True)

    psql(as_("service", f"select public.suspend_account('{IDS['F']}', 'test'); select public.lift_suspension('{IDS['F']}', 'test'); "
                        f"select public.suspend_account('{IDS['F']}', 'test'); select public.lift_suspension('{IDS['F']}', 'test');"), db)
    check("a third suspension within 30 days bans the account", db, "F", burst, True)
    check("...it is banned", db, None, f"select status from public.profiles where id = '{IDS['F']}';", True, output="banned")
    check("a banned account can't add checks", db, "F", mark(), False, "banned")

    hops = " ".join(mark(c) for c in ("AAA", "BBB", "CCC", "DDD", "EEE", "FFF"))
    check("checks for 6 councils in an hour: the 6th is held", db, "G", hops, True)
    check("...and the account is suspended", db, None,
          f"select status from public.profiles where id = '{IDS['G']}';", True, output="suspended")

    # --- The GitHub job (service role) -----------------------------------------------------------------
    check("the job can read every check", db, "service", "select count(*) > 10 from public.marks;", True, output="t")
    check("the job's export skips held checks", db, "service",
          "select public.mark_exported(array_agg(id)) from public.marks;", True)
    check("...held checks are never marked exported", db, None,
          "select count(*) from public.marks where held and exported_at is not null;", True, output="0")
    check("a maintainer can lift a ban", db, "service", f"select public.lift_suspension('{IDS['F']}', 'maintainer');", True)
    check("...and the account can add checks again", db, "F", mark(), True)
    check("...which are not held (its old held checks don't count towards the limits)", db, None,
          f"select held from public.marks where user_id = '{IDS['F']}' order by id desc limit 1;", True, output="f")
    check("the job can hold one check it can't use", db, "service",
          f"select public.hold_marks(array_agg(id), 'cell is empty') from public.marks "
          f"where user_id = '{IDS['F']}' and exported_at is null and not held;", True, output="1")
    check("...and that check is never exported", db, "service",
          f"select public.mark_exported(array_agg(id)) from public.marks where user_id = '{IDS['F']}';",
          True, output="0")

    if not os.environ.get("OV_KEEP_DB"):
        subprocess.run(["dropdb", "--if-exists", db], capture_output=True)

    width = max(len(n) for _, n, _ in results)
    for passed, name, detail in results:
        print(("PASS  " if passed else "FAIL  ") + name.ljust(width) + ("" if passed else "   -> " + detail[:200]))
    failed = sum(1 for p, _, _ in results if not p)
    print(f"\n{len(results) - failed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
