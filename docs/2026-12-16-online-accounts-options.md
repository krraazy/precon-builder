# Putting the app online with accounts

Written 2026-12-16 for Krazy. Prices and rules were read from the official pages that day, except where marked.
This is a plain reading of the published terms, not legal advice.

## Recommendation

**Put only the Audit online, free, with optional accounts.** Expect about $8 a month to start and about $33 a month once
people rely on it. Keep Precon mode, Design mode and the playtest on your Mac.

Three published rules lead to that shape:

1. **Wizards' fan content policy:** you can't require payment, a subscription or *email registration* to use fan content.
   So anyone must be able to audit a deck without signing in. An account can add saving decks, but can't be the door.
   Donations, sponsors and ads are allowed. ([policy](https://company.wizards.com/en/legal/fancontentpolicy))
2. **EDHREC's terms:** personal, noncommercial use only; no automated requests, and no using it to build a similar site.
   Precon and Design modes are built on EDHREC data, so they need its written permission before going online.
   ([terms](https://edhrec.com/terms))
3. **Claude's terms:** an app can't run other people's requests on your personal Claude plan. Design mode online would
   need a paid API key. ([rules](https://code.claude.com/docs/en/legal-and-compliance.md))

The Audit avoids all three problems: it uses no AI, and it only touches EDHREC for swap ideas, which already work without it.

## The options

| | What people get | Monthly cost | Main catch |
| :--- | :--- | :--- | :--- |
| **A. Stay on your Mac** | Only you | $0 | No accounts |
| **B. Audit online** (recommended) | Audit any deck; sign in to save | About $8, then $33 | No Precon or Design mode for others |
| **C. Everything online** | All modes | $33 plus about $1.60 to $2.20 per Design build | Needs EDHREC's permission; you can't charge for it |

On C: your saved Design runs have a middle cost of $0.54 per Claude call at API prices, and a build makes three or four
calls. A hundred builds a month would be $160 to $220, paid by you. Wizards' rules and
[Scryfall's](https://scryfall.com/docs/api) both rule out putting the app behind a paywall.

## What option B costs

| Piece | To start | Once people rely on it |
| :--- | ---: | ---: |
| Server: [Fly.io](https://docs.fly.io/about/pricing), 1 GB of memory | $6.70 | $6.70 |
| Disk for card data, 3 GB | $0.45 | $0.45 |
| Sign-in and saved decks: [Supabase](https://supabase.com/pricing.md) | $0 | $25 |
| Sign-in emails: [Resend](https://resend.com/pricing) | $0 | $0 |
| Web address (my estimate, about $12 a year) | $1 | $1 |
| **Total** | **about $8** | **about $33** |

- **When to move Supabase to the $25 plan:** before real users depend on it. The free plan has no backups and pauses after a
  week without activity.
- **Room to grow:** Supabase's free plan covers 50,000 users a month. A new saved audit is about 9 KB, but a full undo
  history of 50 steps can grow it to about 400 KB. I'd keep fewer steps online, so the 500 MB holds thousands of decks. Resend's free plan sends 100 emails a day, which is the first limit you'd hit.
- **Server size:** the app uses about 265 MB once both card databases are loaded, and the daily update briefly loads another
  copy. 1 GB leaves comfortable room.
- **Ruled out:** [Render](https://render.com/pricing.md) is simpler to run, but its 512 MB plan ($7) is too tight and the next
  size is $25. Running sign-in ourselves would save $25 a month and make us responsible for protecting accounts.

## How accounts would work

- **Sign in by email link.** You type your email, get a link, and you're in. No passwords to store or leak.
- **Without an account:** audit, see fixes, swap, copy the list. The deck stays in that browser.
- **With an account:** decks, kept findings, undo history and answers about cards follow you to any device.
- **Your decks move in:** your saved audits can be copied into your profile the first time you sign in.
- **Leaving:** one button downloads everything, one button deletes the account.

## What has to be built

1. An online version that has only the Audit, with no calls to EDHREC.
2. Sign-in, plus a database where each person can read only their own decks.
3. Card answers per person. Today one person's "that isn't removal" would change everyone's counts.
4. Limits on how often and how much someone can send, so one visitor can't slow it down for the rest.
5. Card pictures loaded straight from Scryfall, with the artist credited. The curve piles use cropped art and credit nobody
   today; Scryfall asks that the credit stay visible.
6. Wizards' required fan content notice, and a short privacy page.
7. Backups, a health check, and an alert when the daily card update fails.

That's roughly an hour of my work including tests, plus the steps below that only you can do.

## What I'd need from you

1. Accounts with Fly.io, Supabase and Resend in your name, with your own payment card. You'd enter the keys yourself.
2. A web address, and a name for the app that doesn't use Wizards' trademarks. "Precon" is worth a second thought.
3. A yes before I create the database or put anything online.

## Open questions

- **Scryfall's terms:** its pages refuse automated readers, so its rules here come from search excerpts of its own docs. Read
  [the page](https://scryfall.com/docs/api) yourself before launch.
- **Archidekt links:** it has no published rules for other apps. Ask before launch, or offer paste and upload only.
- **Commander Spellbook:** the Audit asks it about combos on every change. Ask whether that's fine for a public site.
- **EDHREC today:** its terms also rule out automated requests in general, which covers how the app fetches its pages on your
  Mac. Asking for permission would settle that and option C together.
- **Reselling Claude:** the API terms allow using it inside your own app but forbid "reselling" it without defining the word.
  This only matters for option C.
