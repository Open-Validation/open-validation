"""Apply cell marks submitted from the explorer's review mode.

Run:  python scripts/apply_reviews.py

Each file in reviews/pending/ is a list of marks like this:

  - lpa: SHR
    file: site-plan          # or _lpa
    cell: required-if
    status: human-verified
    by: Jake White
    github: Open-Validation  # replaced by the account that opened the pull request (see below)
    date: 2026-11-06
    evidence: ""             # needed for the two council statuses
    note: ""                 # needed for 'incorrect': what's wrong
    suggested: ""            # optional, for 'incorrect': what the cell should say instead
    checked-against:         # optional; default is the council's current list
      url: https://...
      date: 2022-05-01

In GitHub Actions the workflow passes --github-user with the account that opened
the pull request, and that account is recorded on every mark (whatever the file
says), so a mark can't claim to be from someone else. When you apply marks by hand
from a 'cell-marks' issue, pass --github-user <the issue author>.

Marks made while signed in (the accounts database) also carry 'account' (the
sign-in account's id) and 'mark-id' (the row in the database). Only the accounts
export may set those: run with --from-accounts, which scripts/export_marks.py's
workflow does. In any other pull request a mark with 'account' is refused, so
nobody can post under someone else's account by writing its id into a file.

Marks from an account or GitHub user listed in reviews/reverts.csv (their work
was undone with scripts/revert_user.py) are refused.

All marks in all pending files are checked first. If any is wrong, nothing is
changed and you get a clear message. Otherwise they're applied, every status is
recomputed and a summary printed. Each file is then saved to reviews/applied/
with what was actually recorded (the submitting GitHub account, the cell's
fingerprint when it was marked, and the date applied) and removed from pending.
reviews/applied/ is the permanent history: scripts/check_history.py makes sure
nothing in it is ever changed or deleted, and scripts/revert_user.py uses it.
"""

import argparse
import sys
from datetime import date

from common import ROOT, SPEC, load_yaml, read_csv, write_yaml
import review

PENDING = ROOT / "reviews" / "pending"
APPLIED = ROOT / "reviews" / "applied"
REVERTS = ROOT / "reviews" / "reverts.csv"


def reverted_identities():
    """(set of account ids, set of lower-case GitHub logins) whose work has been undone."""
    accounts, logins = set(), set()
    for r in (read_csv(REVERTS) if REVERTS.exists() else []):
        if r.get("account"):
            accounts.add(r["account"])
        if r.get("github"):
            logins.add(r["github"].lstrip("@").lower())
    return accounts, logins


def check_mark(m, where, from_accounts=False, reverted=(set(), set()), github_user=""):
    """Return a list of problems with one mark (empty list = fine)."""
    if not isinstance(m, dict):
        return [f"{where}: each mark must be a set of keys (lpa, file, cell, status, by, date)"]
    problems = []
    for key in ("lpa", "file", "cell", "status", "by", "date"):
        if not m.get(key):
            problems.append(f"{where}: missing '{key}'")
    if problems:
        return problems
    path = SPEC / str(m["lpa"]) / f"{m['file']}.yaml"
    if not path.exists():
        problems.append(f"{where}: there is no file {m['lpa']}/{m['file']}.yaml")
    elif m["cell"] not in review.cells_for(m["file"]):
        problems.append(f"{where}: '{m['cell']}' is not a cell of {m['file']}")
    elif review.is_empty(review.cell_value(load_yaml(path), m["cell"])):
        problems.append(f"{where}: {m['lpa']}/{m['file']} '{m['cell']}' is empty, so it can't be marked")
    if m["status"] not in review.STATUSES:
        problems.append(f"{where}: '{m['status']}' is not a status ({', '.join(review.STATUSES)})")
    if m["status"] in review.NEEDS_EVIDENCE and not m.get("evidence"):
        problems.append(f"{where}: '{m['status']}' needs evidence")
    if m["status"] in review.NEEDS_NOTE and not m.get("note"):
        problems.append(f"{where}: '{m['status']}' needs a note saying what's wrong")
    if from_accounts and not m.get("account"):
        problems.append(f"{where}: a mark from the accounts export must have 'account'")
    if not from_accounts and (m.get("account") or m.get("mark-id")):
        problems.append(f"{where}: 'account' and 'mark-id' can only be set by the accounts export "
                        "(scripts/export_marks.py); remove them")
    accounts, logins = reverted
    who = (github_user or str(m.get("github") or "")).lstrip("@").lower()
    if (m.get("account") and m["account"] in accounts) or (who and who in logins):
        problems.append(f"{where}: this account's work was undone (reviews/reverts.csv), so its marks "
                        "are not accepted")
    return problems


def main():
    p = argparse.ArgumentParser(description="Apply cell marks waiting in reviews/pending/.")
    p.add_argument("--github-user", default="",
                   help="the GitHub account that submitted the marks (recorded on every mark)")
    p.add_argument("--from-accounts", action="store_true",
                   help="the marks come from the accounts database (scripts/export_marks.py): they must "
                   "carry 'account', and that account is recorded")
    p.add_argument("--summary", help="write a summary of the marks (cells, councils, statuses) to this JSON "
                   "file; the workflow uses it to decide whether the pull request can merge itself")
    a = p.parse_args()
    files = sorted(PENDING.glob("*.yaml"))
    if not files:
        print("Nothing to apply: reviews/pending/ has no .yaml files.")
        return

    reverted = reverted_identities()
    batches, problems = [], []
    for f in files:
        if (APPLIED / f.name).exists():
            problems.append(f"{f.name}: reviews/applied/ already has a file with this name; rename it")
            continue
        try:
            marks = load_yaml(f) or []
        except Exception as e:  # a YAML syntax error
            problems.append(f"{f.name}: can't be read as YAML ({e})")
            continue
        if not isinstance(marks, list):
            problems.append(f"{f.name}: should be a list of marks (each starting with '- lpa:')")
            continue
        for i, m in enumerate(marks, 1):
            problems += check_mark(m, f"{f.name} mark {i}", from_accounts=a.from_accounts,
                                   reverted=reverted, github_user=a.github_user)
        batches.append((f, marks))
    if problems:
        print("Nothing was changed, because of these problems:")
        for msg in problems:
            print("  -", msg)
        sys.exit(1)

    if a.summary:
        import json
        all_marks = [m for _, marks in batches for m in marks]
        with open(a.summary, "w") as f:
            json.dump({"cells": len(all_marks), "councils": sorted({m["lpa"] for m in all_marks}),
                       "statuses": sorted({m["status"] for m in all_marks})}, f)

    councils, count, today = set(), 0, date.today().isoformat()
    for f, marks in batches:
        history = []
        for m in marks:
            path = SPEC / m["lpa"] / f"{m['file']}.yaml"
            data = load_yaml(path)
            github = "" if a.from_accounts else (a.github_user or m.get("github") or "")
            review.mark_cell(data, m["file"], m["cell"], m["status"], m["by"],
                             when=m["date"], evidence=m.get("evidence") or "", note=m.get("note") or "",
                             checked_against=m.get("checked-against"), github=github,
                             account=m.get("account") or "", suggested=m.get("suggested") or "")
            claimed = str(m.get("github") or "").lstrip("@")
            if a.github_user and claimed and claimed.lower() != a.github_user.lstrip("@").lower():
                print(f"  note: a mark said github '{claimed}', but it was submitted by "
                      f"'{a.github_user}', so '{a.github_user}' was recorded")
            write_yaml(path, data)
            councils.add(m["lpa"])
            count += 1
            # What was actually recorded, for the permanent history.
            record = dict(m)
            record.pop("github", None)
            if github:
                record["github"] = github.lstrip("@")
            record["hash"] = review.cell_hash(review.cell_value(data, m["cell"]))
            record["applied"] = today
            history.append(record)
        APPLIED.mkdir(parents=True, exist_ok=True)
        write_yaml(APPLIED / f.name, history)
        f.unlink()
        print(f"Applied {len(marks)} mark(s) from {f.name} and moved it to reviews/applied/")

    for code in sorted(councils):
        status = review.recompute_council(code, reset_stale=True)
        print(f"  {code} is now '{status}' overall")
    review.sync_lpa_csv(sorted(councils))
    from data_index import rebuild_index
    rebuild_index()   # data/local-planning-requirement.csv shows each file's review-status
    print(f"Done: {count} cell(s) marked across {len(councils)} council(s).")


if __name__ == "__main__":
    main()
