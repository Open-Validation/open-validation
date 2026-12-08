# Privacy policy

Version 2026-12-07. This covers the open-validation explorer
(https://open-validation.github.io/open-validation/docs/), its sign-in for volunteer checkers and
council staff, and this repository.

**In short:** you can browse without an account, and browsing collects nothing about you. There are
no cookies, no analytics, no adverts and no tracking. If you sign in to check data, we keep your email
address privately so you can sign in, and we publish the name you choose with the checks you make.

## Who is responsible

open-validation is an independent volunteer project, run by its maintainers through the
[Open-Validation GitHub organisation](https://github.com/Open-Validation). They decide how the
personal data described here is used (the "controller" under UK data protection law). To contact them
about privacy, including to use any of your rights below, open an issue at
https://github.com/Open-Validation/open-validation/issues (don't put personal details in it; say
that you'd like to be contacted privately).

## If you only browse

- **No cookies and no tracking.** The explorer sets no cookies and uses no analytics or tracking tools.
- **Settings kept in your own browser.** The explorer remembers a few things in your browser's
  storage on your own device, so it works as you'd expect. They are never sent to us: that you
  accepted the terms and when, your column widths, marks you have made but not yet sent, and data it
  has already downloaded (kept only until you close the tab). You can clear them at any time in your browser's settings.
- **Hosting.** The site is hosted on GitHub Pages. Like any website host, GitHub receives your IP
  address and browser details when you load the pages, and may keep them in its server logs for
  security. See [GitHub's privacy statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).
  We don't receive these logs.
- **Nothing else is contacted.** Fonts and code libraries are served from the site itself, so loading
  the explorer doesn't contact any font, code delivery or analytics service.
- **Links to GitHub.** Links such as "view on GitHub" take you to github.com, where GitHub's own
  privacy statement applies. Maintainers who choose to submit checks with a GitHub token send them to
  GitHub's API instead of the accounts database.

## If you sign in to check data (volunteers and council staff)

Signing in is only needed to mark data as checked. We use [Supabase](https://supabase.com) to
run the sign-in and store checks. Its servers for this project are in the EU (Ireland).

**What we keep:**

| What | Why |
|---|---|
| Your email address | To send you sign-in links, and, for council staff, to confirm that the address is at that council's own domain |
| An account number made up by the system | To link your checks to your account |
| The name you choose | Published with your checks, so people can see who checked what |
| Which version of the checker terms you accepted, and when | A record that you agreed to them |
| Each check you make (the council, the cell, your status, note and suggestion, and the time) | That is the contribution itself |
| Speed-limit records (suspensions and their reasons) | To stop misuse and protect the data |
| Technical sign-in records kept by Supabase (such as the time and IP address of sign-ins) | Security and fixing problems |

Your browser also keeps your sign-in session (a token) in its own storage until you sign out. This is
not a cookie and is not used for anything else.

**What is published:** your checks go into the open data on GitHub, under the CC BY 4.0 licence, with
the name you chose and the first 8 characters of your account number. If you confirm data as council
staff, the domain of your email address is shown too (for example `camden.gov.uk`), but never the
address itself. Your email address is never published or shared.

**Emails:** sign-in links are sent by Supabase's email service (or an email delivery service the
maintainers set up for it). They contain only the link.

**Robot check:** if the maintainers switch on the robot check, the sign-in box loads Cloudflare
Turnstile to stop automated sign-ups. Cloudflare then sees your IP address and some browser details
while the check runs. It is only loaded when you open the sign-in box, never while you browse.

## Why we may use it (lawful basis)

- **Browsing:** we don't collect personal data. Storage on your device is only what is needed for the
  explorer to work.
- **Signing in and checking:** to run the volunteer checking you asked to take part in, under the
  checker terms you accept (contract), and our legitimate interest in keeping the data accurate and
  protecting it from misuse (the speed limits and records of who checked what).

## How long we keep it

- **Your account and email address:** until you ask us to delete your account.
- **Checks not yet published:** deleted with your account.
- **Published checks:** these are part of the open data and its public history on GitHub. If you
  delete your account, we stop publishing your name with future copies of the data on request. Copies
  already in the public history and in other people's copies can't be recalled. The checker terms say
  this before you start.
- **Sign-in and security records:** as long as Supabase keeps them (usually days to weeks).

## Who else handles it

- **Supabase:** stores accounts and checks and sends sign-in emails, on our behalf.
- **GitHub:** hosts the site and the repository, including the published data.
- **Cloudflare (only if the robot check is switched on):** runs the robot check in the sign-in box.

We don't sell or share personal data with anyone else, and we don't use it for marketing.

## Your rights

Under UK data protection law you can ask to see the personal data we hold about you, have it
corrected or deleted, object to how we use it, or ask us to restrict it. Contact us as above, including
to change the name published with your checks. If you're unhappy with how we've handled your
data, you can complain to the Information Commissioner's Office (https://ico.org.uk).

## Children

The explorer is meant for people working on planning applications. Signing in is not meant for
children under 16.

## Changes

If this policy changes, the new version and its date will be published here. The repository's history
shows every earlier version.
