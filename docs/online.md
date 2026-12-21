# Putting One Shot online

Written 2026-12-21. The app is ready to serve other people; nothing is hosted yet. Choosing a host, a web address
and a mail service, and paying for them, is yours to do. `docs/2026-12-16-online-accounts-options.md` compares hosts
and prices.

## Start it

```
cd frontend && npm install && npm run build
ONESHOT_URL=https://your.address python3 app.py --host 0.0.0.0 --port 8000
```

Any `--host` other than this machine turns on public mode (so does `--public`): what each visitor saves is theirs
alone. Put it behind HTTPS (the host's own proxy is fine): the sign-in cookie is only sent over HTTPS.

## Settings (environment variables, never in a file in the repository)

| Variable | What it is |
| :--- | :--- |
| `ONESHOT_URL` | The app's own address, as people type it. The sign-in email links to it. Needed for sign-in. |
| `ONESHOT_SMTP_HOST`, `ONESHOT_SMTP_PORT` | The mail service that sends the sign-in link (port 587 by default, or 465). |
| `ONESHOT_SMTP_USER`, `ONESHOT_SMTP_PASSWORD` | Its sign-in. Set them on the host; never paste them into a chat. |
| `ONESHOT_MAIL_FROM` | Who the email is from, such as `One Shot <hello@your.address>`. |
| `ONESHOT_BEHIND_PROXY` | Set to 1 when the host puts a proxy in front, so limits count each visitor and not the proxy. |
| `ONESHOT_PUBLIC` | Set to 1 to force public mode. |

Without the mail settings the app still works for everyone; only signing in is off, and the page says so.

## Sign-in emails

On your own machine with no mail set up, signing in needs no email at all: the Sign in dialog shows the link itself.
That is enough to test accounts.

To send real emails, put the mail service's settings in a file called `.env` beside `app.py` and restart the app. The
file is gitignored, so it never reaches GitHub. Type the password into that file yourself; never paste it into a chat.

```
ONESHOT_SMTP_HOST=smtp.gmail.com
ONESHOT_SMTP_PORT=587
ONESHOT_SMTP_USER=you@gmail.com
ONESHOT_SMTP_PASSWORD=the app password
ONESHOT_MAIL_FROM=One Shot <you@gmail.com>
```

- **For testing, a Gmail account works.** It needs an "app password" (Google Account > Security > 2-Step
  Verification > App passwords), not your normal password. Gmail limits how many emails a day it sends.
- **For a public launch, use a mail service with your own web address**, such as Resend (its SMTP page gives the
  host, the user and the password to put above). Emails from a web address you own land in the inbox more reliably.
- These settings were written from memory on 2026-12-21: check the provider's own page for the current host and port.

## What must be kept

`data/user/` holds everything people saved: `accounts.db` (accounts, game logs, the waitlist), `decks/`, `audits/`
and `card_tags/`. Put it on a disk that outlives a restart, and back it up. `data/live/` is the daily copy of the
cards and can always be fetched again.

## The numbers the plan watches

`python3 -m pcb.accounts` prints players this week, saved logs, how many players with a saved log pressed "Talk
this game through with Claude", and the waitlist. The plan's gates: 300 weekly players and 500 saved logs, then 10%
of players with a log pressing the button and 50 on the waitlist.

## Not done yet

- A privacy page and a "download everything" button.
- Backups and a health check.
- Decks and audits are files that are read on every list. Fine for hundreds of players; move them into the database
  before thousands.
- Commander Spellbook is asked about combos on every audit change, and Archidekt links are fetched on import: ask
  both before a public launch (see the options note).
