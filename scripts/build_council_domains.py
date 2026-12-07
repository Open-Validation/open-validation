"""Build supabase/migrations/20261207000100_council_domains.sql: which email domains count as staff of which council.

Run:  python scripts/build_council_domains.py

"Council confirmed" is only accepted from an account whose confirmed email address is at the
council's own domain (see supabase/migrations/20261207000000_accounts.sql). This script makes a first list from the web
address of each council's own validation list, e.g. www.camden.gov.uk -> camden.gov.uk.

  * Only .gov.uk domains are used. Lists hosted elsewhere (cloud storage, consultation portals,
    planning services) say nothing about staff email addresses, so those councils need a row
    adding by hand.
  * A domain that turns up for more than one council (a shared website, or one council hosting
    another's list) is written out but commented out, so a maintainer decides. Enabling it lets
    staff at that domain confirm every council it is listed for.

Supabase applies it after the accounts migration. It is safe to run again.
"""

import re
from urllib.parse import urlparse

from common import DATA, ROOT, SPEC, load_yaml, read_csv

OUT = ROOT / "supabase" / "migrations" / "20261207000100_council_domains.sql"
SECOND_LEVEL = ("gov.uk", "org.uk", "co.uk", "ac.uk", "nhs.uk")


def registrable(host):
    """www.planning.camden.gov.uk -> camden.gov.uk"""
    host = (host or "").lower().strip(".")
    parts = host.split(".")
    keep = 3 if any(host.endswith("." + s) for s in SECOND_LEVEL) else 2
    return ".".join(parts[-keep:]) if len(parts) >= keep else ""


def main():
    by_council = {}
    for row in read_csv(DATA / "lpa.csv"):
        urls = [row.get("validation-list-url", "")]
        lpa_file = SPEC / row["code"] / "_lpa.yaml"
        if lpa_file.exists():
            urls.append(((load_yaml(lpa_file) or {}).get("validation-list") or {}).get("url") or "")
        domains = {registrable(urlparse(u).hostname) for u in urls if u}
        by_council[row["code"]] = sorted(d for d in domains if d.endswith(".gov.uk") and d != "gov.uk"
                                         and d not in ("planning.data.gov.uk", "data.gov.uk"))
    uses = {}
    for code, domains in by_council.items():
        for d in domains:
            uses.setdefault(d, []).append(code)

    lines = ["-- Council staff email domains, made by scripts/build_council_domains.py from each council's",
             "-- validation list address. Check and correct by hand; add councils that are missing.",
             "-- Rows starting with '--' are domains used for more than one council: enable one only if",
             "-- staff at that domain really work for that council.", ""]
    single = [(c, d) for c, ds in sorted(by_council.items()) for d in ds if len(uses[d]) == 1]
    shared = [(c, d) for c, ds in sorted(by_council.items()) for d in ds if len(uses[d]) > 1]
    for c, d in single + shared:   # these go into SQL, so allow only plain codes and domain names
        if not re.fullmatch(r"[A-Z0-9]+", c) or not re.fullmatch(r"[a-z0-9.-]+", d):
            raise SystemExit(f"unexpected council code or domain: {c!r} {d!r}")
    lines.append("insert into public.council_domains (lpa, domain) values")
    lines.append(",\n".join(f"  ('{c}', '{d}')" for c, d in single))
    lines.append("on conflict (lpa, domain) do nothing;")
    lines.append("")
    lines.append(f"-- {len(shared)} shared domains (not enabled):")
    for c, d in shared:
        others = ", ".join(x for x in uses[d] if x != c)
        lines.append(f"-- insert into public.council_domains (lpa, domain, shared) values ('{c}', '{d}', true) "
                     f"on conflict do nothing;  -- also used for {others}")  # values checked above  # nosec B608
    missing = [c for c, ds in sorted(by_council.items()) if not ds]
    lines.append("")
    lines.append(f"-- {len(missing)} councils have no .gov.uk list address, so need a row added by hand:")
    for i in range(0, len(missing), 16):
        lines.append("--   " + " ".join(missing[i:i + 16]))
    OUT.write_text("\n".join(lines) + "\n")
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(single)} domains, {len(shared)} shared (commented out), "
          f"{len(missing)} councils to add by hand.")


if __name__ == "__main__":
    main()
