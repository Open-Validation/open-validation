"""Make sure the review history only ever grows.

  python scripts/check_history.py <base>      # e.g. origin/main, or the commit before a push

Compares the working tree with <base> (a git commit) and fails if:
  - any file in reviews/applied/ that exists in <base> was changed or deleted, or
  - reviews/corrections.csv or reviews/reverts.csv lost or changed any line that was there in
    <base> (new lines may only be added at the end).

That history is what lets anyone see who checked what, and lets scripts/revert_user.py undo one
person's work back to the start, so nothing may quietly remove it. The check workflow runs this
on every pull request and every push to main.
"""

import subprocess
import sys

from common import ROOT

APPEND_ONLY = ["reviews/corrections.csv", "reviews/reverts.csv"]


def git(*args):
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    return p.returncode, p.stdout


def at_base(base, path):
    code, out = git("show", f"{base}:{path}")
    return out if code == 0 else None


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    base = sys.argv[1]
    if git("rev-parse", "--verify", "--quiet", f"{base}^{{commit}}")[0] != 0:
        print(f"'{base}' isn't a commit here, so the history can't be compared (nothing checked).")
        return
    problems = []
    _, listing = git("ls-tree", "-r", "--name-only", base, "--", "reviews/applied")
    for path in listing.decode().splitlines():
        if not path.endswith(".yaml"):
            continue
        now = ROOT / path
        if not now.exists():
            problems.append(f"{path} was deleted")
        elif now.read_bytes() != at_base(base, path):
            problems.append(f"{path} was changed")
    for path in APPEND_ONLY:
        old = at_base(base, path)
        if old is None:
            continue
        now = ROOT / path
        if not now.exists():
            problems.append(f"{path} was deleted")
        elif not now.read_bytes().startswith(old):
            problems.append(f"{path} lost or changed lines (new lines may only be added at the end)")
    if problems:
        print("The review history may only grow, but:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("Review history: nothing removed or changed.")


if __name__ == "__main__":
    main()
