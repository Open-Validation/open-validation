"""Undo every check one person has made, as far back as their account goes.

  python scripts/revert_user.py --account 1a2b3c4d-....   --by "Jake White" --reason "Marked cells without checking"
  python scripts/revert_user.py --github some-login       --by "Jake White" --reason "..."
  python scripts/revert_user.py --account ... --dry-run   # only lists what would change

For every cell whose current mark was made by that person:
  - if someone else marked the same value earlier (found in the permanent history in
    reviews/applied/), that earlier mark comes back;
  - otherwise the cell goes back to unverified.
Cells someone else has marked since are left alone. An 'incorrect' flag the person raised is
removed and recorded in reviews/corrections.csv as 'reverted'.

The person is added to reviews/reverts.csv, so apply_reviews.py and the accounts export refuse
any more of their marks, and so a later revert never brings their marks back. Nothing in
reviews/applied/ is changed or deleted: the history of what they did stays.

This undoes marks only. If the person also changed the data itself through a pull request,
revert that pull request on GitHub. To stop their unexported checks in the accounts database
too, run in the Supabase SQL editor:  select hold_user_marks('<account id>', 'reverted');
"""

import argparse
import csv
import sys
from datetime import date

from common import ROOT, SPEC, load_yaml, lpa_folders, write_yaml
import review
from apply_reviews import APPLIED, REVERTS, reverted_identities

REVERT_COLUMNS = ["date", "account", "github", "by", "reason", "cells-reset", "cells-restored"]


def made_by(mark, accounts, logins):
    """Was this mark made by one of these accounts or GitHub logins?"""
    mark = mark or {}
    return bool((mark.get("account") and mark["account"] in accounts) or
                (mark.get("github") and str(mark["github"]).lstrip("@").lower() in logins))


def history():
    """Every applied mark, oldest first: [(lpa, file, cell) -> [marks]]."""
    out = {}
    for path in sorted(APPLIED.glob("*.yaml")):
        for m in load_yaml(path) or []:
            if isinstance(m, dict) and m.get("lpa") and m.get("hash"):
                out.setdefault((m["lpa"], m["file"], m["cell"]), []).append(m)
    for marks in out.values():
        marks.sort(key=lambda m: (str(m.get("applied") or ""), str(m.get("date") or "")))
    return out


def revert(accounts, logins, by, dry_run=False):
    """Undo the marks. Returns (cells reset, cells restored, councils touched)."""
    past = history()
    reset, restored, councils = 0, 0, set()
    for folder in lpa_folders():
        lpa_path, reqs = review.folder_files(folder.name)
        for path in reqs + [lpa_path]:
            data = load_yaml(path)
            marks = data.get("field-status") or {}
            name = path.stem
            changed = False
            for cell, mark in list(marks.items()):
                if not made_by(mark, accounts, logins):
                    continue
                value = review.cell_value(data, cell)
                now = review.cell_hash(value) if not review.is_empty(value) else None
                earlier = [m for m in past.get((folder.name, name, cell), [])
                           if m.get("hash") == now and not made_by(m, accounts, logins)]
                where = f"{folder.name}/{path.name} '{cell}'"
                if dry_run:
                    print(f"  {where}: " + ("earlier mark by " + earlier[-1]["by"] + " comes back"
                                            if earlier else "back to unverified"))
                else:
                    review.log_correction(data, name, cell, marks.pop(cell), "reverted", resolved_by=by)
                    if earlier:
                        m = earlier[-1]
                        review.mark_cell(data, name, cell, m["status"], m["by"], when=m.get("date"),
                                         evidence=m.get("evidence") or "", note=m.get("note") or "",
                                         checked_against=m.get("checked-against"),
                                         github=m.get("github") or "", account=m.get("account") or "",
                                         suggested=m.get("suggested") or "")
                changed = True
                restored += bool(earlier)
                reset += not earlier
            if changed:
                councils.add(folder.name)
                if not dry_run:
                    write_yaml(path, data)
    return reset, restored, councils


def main():
    p = argparse.ArgumentParser(description="Undo every check one person has made.")
    who = p.add_mutually_exclusive_group(required=True)
    who.add_argument("--account", help="the sign-in account id (the 'account' on their marks)")
    who.add_argument("--github", help="their GitHub login (the 'github' on their marks)")
    p.add_argument("--by", help="your name, for the record")
    p.add_argument("--reason", help="why, for the record")
    p.add_argument("--dry-run", action="store_true", help="only list what would change")
    a = p.parse_args()
    if not a.dry_run and not (a.by and a.reason):
        p.error("--by and --reason are needed (or use --dry-run to look first)")

    accounts, logins = reverted_identities()   # people undone before stay undone
    if a.account:
        accounts.add(a.account)
    if a.github:
        logins.add(a.github.lstrip("@").lower())

    reset, restored, councils = revert(accounts, logins, a.by, a.dry_run)
    if a.dry_run:
        print(f"Would reset {reset} cell(s) to unverified and bring back {restored} earlier mark(s) "
              f"in {len(councils)} council(s). Nothing was changed.")
        return

    for code in sorted(councils):
        review.recompute_council(code, reset_stale=True)
    review.sync_lpa_csv(sorted(councils))
    from data_index import rebuild_index
    rebuild_index()

    new = not REVERTS.exists()
    with open(REVERTS, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=REVERT_COLUMNS, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerow({"date": date.today().isoformat(), "account": a.account or "",
                    "github": (a.github or "").lstrip("@"), "by": a.by, "reason": a.reason,
                    "cells-reset": reset, "cells-restored": restored})
    print(f"Reset {reset} cell(s) to unverified and brought back {restored} earlier mark(s) "
          f"in {len(councils)} council(s). Recorded in reviews/reverts.csv.")
    if a.account:
        print(f"In the Supabase SQL editor, also run: select hold_user_marks('{a.account}', 'reverted');")


if __name__ == "__main__":
    main()
