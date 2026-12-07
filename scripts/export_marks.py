"""Copy checks made while signed in (the accounts database) into reviews/pending/.

Run by the export-marks workflow every night. You can run it by hand too:

  export SUPABASE_URL=https://<project>.supabase.co
  export SUPABASE_SERVICE_ROLE_KEY=sb_secret_...  # the secret key: never commit it or paste it anywhere
  python scripts/export_marks.py                  # writes reviews/pending/<stamp>-accounts.yaml
  python scripts/apply_reviews.py --from-accounts
  python scripts/export_marks.py --confirm reviews/applied/<stamp>-accounts.yaml

What it does:
  1. Fetches every check that is not held and not yet exported, oldest first.
  2. Checks each one exactly as apply_reviews.py will. A check that can't be used (for example
     the cell has since been emptied) is held in the database with the reason, so one bad check
     never blocks the rest.
  3. Writes the good ones to one file in reviews/pending/. Each carries 'account' (the sign-in
     account's id, which the database took from the signed login, not from anything the person
     typed) and 'mark-id' (its row in the database).
  4. With --confirm, after the pull request is open, records those rows as exported so they are
     never copied twice.

'by' is the name the person chose, followed by the start of their account id, for example
'Sam Jones (account 1a2b3c4d)', so two people who pick the same name can always be told apart.
For the two council statuses the evidence also says which email domain they signed in with.
"""

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from common import ROOT, load_yaml, write_yaml
import apply_reviews

PENDING = ROOT / "reviews" / "pending"
PAGE = 1000


class Supabase:
    """The few calls we need from Supabase's REST API, made with the service role key."""

    def __init__(self, url, key):
        if not url.startswith("https://"):
            raise SystemExit("SUPABASE_URL must start with https://")
        self.url = url.rstrip("/")
        self.headers = {"apikey": key, "Content-Type": "application/json", "Accept": "application/json"}
        if not key.startswith("sb_"):   # an older JWT-style service_role key also goes here
            self.headers["Authorization"] = f"Bearer {key}"

    def _call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.url + path, data=data, method=method, headers=self.headers)
        with urllib.request.urlopen(req, timeout=60) as r:  # https checked in __init__  # nosec B310
            text = r.read().decode()
        return json.loads(text) if text else None

    def waiting_marks(self):
        """Every check that is not held and not exported, oldest first, with the person's name."""
        out, last = [], 0
        while True:
            q = urllib.parse.urlencode({
                "select": "*,profiles(display_name)", "held": "eq.false", "exported_at": "is.null",
                "id": f"gt.{last}", "order": "id.asc", "limit": str(PAGE)})
            rows = self._call("GET", "/rest/v1/marks?" + q) or []
            out += rows
            if len(rows) < PAGE:
                return out
            last = rows[-1]["id"]

    def rpc(self, name, **args):
        return self._call("POST", f"/rest/v1/rpc/{name}", args)


def clean_name(name):
    """A chosen name on one line, at most 60 characters."""
    return " ".join(str(name or "").split())[:60]


def to_mark(row):
    """One database row as a reviews/pending mark."""
    account = row["user_id"]
    name = clean_name((row.get("profiles") or {}).get("display_name")) or "Volunteer"
    m = {"lpa": row["lpa"], "file": row["file"], "cell": row["cell"], "status": row["status"],
         "by": f"{name} (account {account[:8]})", "date": str(row["created_at"])[:10],
         "account": account, "mark-id": row["id"]}
    evidence = (row.get("evidence") or "").strip()
    if row["status"] in ("council-verified", "council-updated"):
        domain = row.get("email_domain") or "?"
        evidence = f"{evidence} (signed in with an email address at {domain})".strip()
    if evidence:
        m["evidence"] = evidence
    for key in ("note", "suggested"):
        if (row.get(key) or "").strip():
            m[key] = row[key].strip()
    if row.get("checked_against_url"):
        m["checked-against"] = {"url": row["checked_against_url"]}
        if row.get("checked_against_date"):
            m["checked-against"]["date"] = str(row["checked_against_date"])
    return m


def export(db, out_name):
    """Fetch, check, hold the bad ones, write the good ones. Returns the file written (or None)."""
    rows = db.waiting_marks()
    if not rows:
        print("No checks are waiting.")
        return None
    reverted = apply_reviews.reverted_identities()
    good, bad = [], {}
    for row in rows:
        m = to_mark(row)
        problems = apply_reviews.check_mark(m, f"check {row['id']}", from_accounts=True, reverted=reverted)
        if problems:
            bad.setdefault("; ".join(problems)[:500], []).append(row["id"])
        else:
            good.append(m)
    for reason, ids in bad.items():
        db.rpc("hold_marks", p_ids=ids, p_reason=reason)
        print(f"Held {len(ids)} check(s) that can't be used: {reason}")
    if not good:
        print("Nothing to export after holding the checks that can't be used.")
        return None
    PENDING.mkdir(parents=True, exist_ok=True)
    path = PENDING / out_name
    write_yaml(path, good)
    accounts = {m["account"] for m in good}
    print(f"Wrote {len(good)} check(s) from {len(accounts)} account(s) to {path.relative_to(ROOT)}")
    return path


def confirm(db, path):
    """Record the checks in an applied file as exported."""
    ids = [m["mark-id"] for m in (load_yaml(path) or []) if isinstance(m, dict) and m.get("mark-id")]
    if not ids:
        print("No mark-ids in that file.")
        return
    n = db.rpc("mark_exported", p_ids=ids)
    print(f"Recorded {n} check(s) as exported.")


def main():
    p = argparse.ArgumentParser(description="Copy checks from the accounts database into reviews/pending/.")
    p.add_argument("--out-name", default=datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + "-accounts.yaml",
                   help="file name to write in reviews/pending/")
    p.add_argument("--confirm", metavar="APPLIED_FILE",
                   help="record the checks in this file (from reviews/applied/) as exported")
    a = p.parse_args()
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        print("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set (see supabase/README.md).")
        sys.exit(2)
    db = Supabase(url, key)
    if a.confirm:
        confirm(db, a.confirm)
    else:
        path = export(db, a.out_name)
        if path and os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"file={path.name}\n")


if __name__ == "__main__":
    main()
