# One Shot — design rules for the new frontend

The look is modeled on Slash.com: near-black surfaces, hairline borders, tight geometry, numbers that line up.
These rules cover the React frontend in `frontend/`. The old page in `web/` keeps its own CSS until each screen is
replaced. The values live in `frontend/src/index.css`: **change this file and the CSS together.**

Revised 2026-12-18 on the user's review of the first theme check: no pills, no serif inside the app, no yellow
accent, 40px click targets.

## Stack (not negotiable)

| Job | Use | Rule |
|---|---|---|
| Styling | Tailwind CSS v4 | Theme tokens only. No hex colors, pixel radii or one-off shadows in components. |
| Components | shadcn/ui | If shadcn has it (input, select, dialog, dropdown, sheet, tabs, tooltip...), use it. Never a raw HTML control. |
| Tables | TanStack Table in the shadcn DataTable pattern | Every table, even a short one. |
| Charts | Recharts through shadcn Charts | Colors from `--chart-1` to `--chart-5` only. |
| Icons | Lucide React | Always `strokeWidth={1.5}`. Sizes 16px (inline, buttons, nav) or 20px (headers). |
| Fonts | Inter for everything in the app | Self-hosted through Fontsource, no font CDN. Display serifs are for marketing pages only, never the app. |

## Surfaces

Dark is the default. Light is the clean alternative behind the toggle. Depth comes from the next surface up plus a
1px border, never from a shadow.

| Token | Tailwind | Dark | Light | Used for |
|---|---|---|---|---|
| `--background` | `bg-background` | `#09090B` | `#FAFAFA` | The page, the sidebar |
| `--card` | `bg-card` | `#111113` | `#FFFFFF` | Cards, panels, popovers, sheets, dialogs |
| `--elevated` | `bg-elevated` | `#18181B` | `#F4F4F5` | Hover, selected row, active nav item, secondary button |
| `--border` | `border` | `rgba(255,255,255,0.08)` | `rgba(0,0,0,0.08)` | Every border and divider, always 1px |
| `--input` | `border-input` | `rgba(255,255,255,0.12)` | `rgba(0,0,0,0.12)` | Field outlines |
| `--foreground` | `text-foreground` | `#FAFAFA` | `#09090B` | Text, values |
| `--muted-foreground` | `text-muted-foreground` | `#A1A1AA` | `#71717A` | Labels, captions, column heads |
| `--primary` | `bg-primary` | `#FAFAFA` on `#09090B` text | `#09090B` on `#FAFAFA` text | The one primary button per view |

`--muted`, `--accent` and `--secondary` (shadcn's names) all equal `--elevated`, so stock components land on the
three-step ladder without edits.

## Color: monochrome, with muted status tints

The app is monochrome: the three dark surfaces, crisp white primary text, muted gray secondary text, hairline
borders. There is **no accent color**. The primary button is white on black (black on white in light mode).

Color appears only as a status indicator, and only in muted, low-saturation tints:

| Status | Text / icon | Tint behind it | Dark | Light |
|---|---|---|---|---|
| Pass | `text-pass` | `bg-pass-surface` | `#86B89A` on 12% of itself | `#3F7A57` on 10% |
| Warning | `text-warn` | `bg-warn-surface` | `#C9B27C` on 12% | `#8A6D1F` on 10% |
| Fail | `text-fail` (= `--destructive`) | `bg-fail-surface` | `#D08C8C` on 12% | `#A64545` on 10% |

- A status is a small dot or icon plus a word, or a tinted rectangular badge. Never a bright filled chip.
- Never use a status color for decoration, navigation, selection, links or a brand moment.
- Passing is the quiet state: show it plainly, or not at all.
- Charts are grayscale (`--chart-1` to `--chart-5`). A bar that needs attention takes a status tint, nothing brighter.

## Geometry

- **10px** (`rounded-xl` or `rounded-lg`, both map to `--radius: 0.625rem`): cards, panels, dialogs, sheets, table wrappers.
- **6px** (`rounded-md`, and `rounded-lg`, which is mapped to 6px because shadcn's controls use it): buttons, badges,
  inputs, selects, tabs, menu items, nav rows.
- **4px** (`rounded-sm`): checkboxes, tiny chips inside a row.
- Nothing else. **No pills:** `rounded-full` is for avatars and 8px status dots only, never for badges, nav,
  filters, tabs or anything clickable.
- Borders are 1px. No 2px borders, no outlines as decoration (focus rings are the exception).

## Meter bars

Where a number is shown against its target in the audit, use `MeterBar` (`frontend/src/components/meter-bar.tsx`): a
glass bar that fills with how close the number is. Full and green on target, short and red far below it, shades in
between mixed from the three status colors. No marker line and no "on target" words. Too many shows a full bar in the
warning shade. The soft sheen on these bars is the one allowed gradient in the app, apart from the playtest table's
card light below.

## The playtest table

The table is a game surface, and the user asked for two exceptions there (2026-12-21). Both stay on the table.

- **Next turn is blue** (`--turn` in `index.css`): the one accent color in the app.
- **Cards light up** (`.card-glass` in `index.css`, `CardGlass` in `screens/playtest/card-tile.tsx`), after MTG Arena,
  "premium and kinda glassy", on the border only ("we are just focusing on the border"): a thin rim, brightest at the
  top left, a band of clear glass round it and a soft bloom. No sheen or glint over the card's face. The same full
  light on the card under the pointer, on the battlefield and in the hand ("it needs to highlight when the mouse
  hovers"), on highlighted cards (clicked, or caught once the box covers half of them) and on the copy being dragged.
  In light mode it is a gap the color of the table, a dark rim and a soft shadow.
  With a drawn card's brief glow (`.hand-arriving`), it is the only glow and the only shadow in dark mode in the app.
  Reduced motion keeps the light and drops the fade.

## Click targets

Every interactive thing gets a generous, deliberate target.

- **40px high at least** (`h-10`): buttons, nav rows, view tabs, inputs, the search bar, selects, menu rows.
  44px (`h-11`) for the main action of a form.
- Rectangular, 6px corners, with a visible hover fill (`bg-elevated`). No bare text links as navigation.
- A filter or a toggle is a 40px rectangular button or tab, not a small chip.
- The stock shadcn sizes are already changed to this (`button.tsx`, `input.tsx`, `input-group.tsx`, `sidebar.tsx`).
  `size="sm"` and `size="xs"` exist only for controls inside a dense table row.
- Badges are labels, not buttons: 6px corners, never clickable.

## Spacing and density

4px grid. Use Tailwind's scale, no arbitrary values.

| Where | Value |
|---|---|
| Page padding | 24px (`p-6`), 16px under 768px |
| Gap between cards | 16px (`gap-4`) |
| Card padding | 20px (`p-5`); 16px for dense cards |
| Header | Title row 64px (`h-16`), then the view tabs row (40px tabs) |
| Sidebar | 256px open, 56px collapsed to icons; rows 40px with 4px between |
| Table row | 40px (`h-10`), cell padding `px-3` |

## The shell

- **Sidebar** (shadcn Sidebar, collapses to icons): brand, then one full-width primary button (Audit a Deck), then
  the sections (My Decks, Deck Audit, Playtest, Card Search & Recs, Game Logs), and Settings plus the dark/light
  toggle at the bottom. Keep the nav to these: a new feature becomes a view tab inside a section first.
- **My Decks** is a grid of deck tiles (the commander's art under a flat veil, the name, the commander, color letters,
  card count) with no view tabs; a tile with art keeps the dark tokens in light mode. An open deck (`#deck`) has the
  deck tabs.
- **Header**: the page or deck title on the left, one search bar (`Search cards or decks...`, `⌘K`) and a secondary
  Import button on the right, and under the title a single layer of rectangular view tabs. Never a second tab row.
- Sections and their tabs are listed in `frontend/src/components/nav.ts`.

## Type

Inter only. Base size is 14px. Weights 400, 500 and 600 only.

| Role | Size / line | Weight | Notes |
|---|---|---|---|
| Page or deck title | 18 / 28 | 600 | Tracking `-0.015em` |
| Big verdicts, empty states | 24 / 32 or 30 / 36 | 600 | Tracking `-0.02em`. Still Inter. |
| Section and card title | 14 / 20 | 500 | |
| Body, nav, tabs, table cells, controls | 14 / 20 | 400 (500 when active) | |
| Labels, column heads, captions | 12 / 16 | 500 | `text-muted-foreground`. Sentence case, no all-caps tracking tricks. |
| KPI value | 24 / 32 or 30 / 36 | 600 | Tracking `-0.02em` |

**Numbers:** `tabular-nums` is set on `body`, so every count, mana value, percentage, price and table column lines
up without opting in. Never turn it off. Number columns are right-aligned; units and signs sit in muted text.

## Icons and motion

- Lucide only, `strokeWidth={1.5}` (also set once in `index.css` for every `.lucide` icon, so shadcn's own icons
  match), color inherited from text. No filled icons, no emoji as icons.
- Motion is 150ms for hover and press, 200ms for sheets and dialogs, ease-out. No bounce, no glow, no shimmer
  except the Skeleton loader (and the playtest table's card light, above, which glows but never shimmers).

## Hard bans

1. **No drop shadows in dark mode.** `index.css` zeroes Tailwind's shadow variables under `.dark`, so a stray
   `shadow-*` class does nothing. Light mode may use `shadow-xs` on popovers and nothing heavier.
2. **No gradients, no glow, no neon.** No purple or blue "AI" gradients, no blurred color blobs, no glassmorphism.
   The user's two exceptions (the meter bars' sheen, the playtest table's card light) stay where they are.
3. **No raw controls.** No hand-rolled `<input>`, `<select>`, modal or dropdown when shadcn has one.
4. **No styling and data wiring in the same step.** A screen is built static with realistic mock data first, reviewed,
   and only then connected to `/api`. Mock data lives in `frontend/src/mocks/`, never inline in a component.
5. **No color outside the tokens.** No hex values or `bg-zinc-*` style palette classes in components.
6. **No accent color.** No yellow, no brand hue, no neon. Status tints only, and only muted.
7. **No pills and no small targets.** Nothing clickable under 40px high, nothing clickable with `rounded-full`.
8. **No serif inside the app.**

## Layout of the code

```
frontend/src/
  components/ui/     shadcn components, edited only to meet this file
  components/        the shell (app-sidebar, app-header, nav, theme-provider) and shared pieces
  screens/           one folder per screen
  mocks/             hardcoded data for static-first screens
  lib/               utils, later the /api client
  index.css          the tokens above
```

## Review checklist for every screen

- Dark and light both checked.
- Every surface is one of the three steps, every border the hairline.
- Radii are only 10, 6 or 4.
- Digits line up in every column and KPI row.
- No shadow in dark, no gradient, at most one primary button per view.
- Monochrome apart from muted status tints.
- Every button, tab, nav row and field is at least 40px high and rectangular.
