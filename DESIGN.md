# One Shot — design rules for the new frontend

The look is modeled on Slash.com: near-black surfaces, hairline borders, tight geometry, numbers that line up.
These rules cover the React frontend in `frontend/`. The old page in `web/` keeps its own CSS until each screen is
replaced. The values live in `frontend/src/index.css` (source: `docs/frontend/globals.css`): **change this file and
the CSS together.**

## Stack (not negotiable)

| Job | Use | Rule |
|---|---|---|
| Styling | Tailwind CSS v4 | Theme tokens only. No hex colors, pixel radii or one-off shadows in components. |
| Components | shadcn/ui | If shadcn has it (input, select, dialog, dropdown, sheet, tabs, tooltip...), use it. Never a raw HTML control. |
| Tables | TanStack Table in the shadcn DataTable pattern | Every table, even a short one. |
| Charts | Recharts through shadcn Charts | Colors from `--chart-1` to `--chart-5` only. |
| Icons | Lucide React | Always `strokeWidth={1.5}`. Sizes 16px (inline, buttons, nav) or 20px (headers). |
| Fonts | Inter (UI and body), Instrument Serif (display only) | Self-hosted through Fontsource, no font CDN. |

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

## Color with meaning

The interface is neutral. Color is only ever a signal:

| Token | Value | Means |
|---|---|---|
| `--look` | `#FFC21A` (text on it: `#09090B`) | **"Look here" and nothing else**: a number outside its range, a rule warning, a finding to open. Carried over from the current app. Never decoration, never a brand color, never a hover. |
| `--destructive` | `#F87171` dark, `#DC2626` light | Errors, deleting, an illegal card |
| `--positive` | `#4ADE80` dark, `#15803D` light | A check that passed. Use sparingly: passing is the quiet state. |

Charts are grayscale (`--chart-1` to `--chart-4`) with `--chart-5` = the yellow for the one series or bar that needs
attention.

## Geometry

- **10px** (`rounded-xl` or `rounded-lg`, both map to `--radius: 0.625rem`): cards, panels, dialogs, sheets, table wrappers.
- **6px** (`rounded-md`): buttons, badges, inputs, selects, menu items, nav items.
- **4px** (`rounded-sm`): checkboxes, tiny chips inside a row.
- Nothing else. No `rounded-full` except avatars and status dots.
- Borders are 1px. No 2px borders, no outlines as decoration (focus rings are the exception).

## Spacing and density

4px grid. Use Tailwind's scale, no arbitrary values.

| Where | Value |
|---|---|
| Page padding | 24px (`p-6`), 16px under 768px |
| Gap between cards | 16px (`gap-4`) |
| Card padding | 20px (`p-5`); 16px for dense cards |
| Header bar height | 48px (`h-12`) |
| Sidebar | 256px open, 48px collapsed to icons |
| Table row | 40px (`h-10`), cell padding `px-3` |
| Controls | 32px high (`h-8`) by default, 36px for the primary action in a form |

## Type

Base size is 14px. Weights 400, 500 and 600 only.

| Role | Font | Size / line | Weight | Notes |
|---|---|---|---|---|
| Display (page hero, empty states, big verdicts) | Instrument Serif | 36 / 40 or 30 / 36 | 400 | Tracking `-0.01em`. Never under 24px, never in tables, buttons or nav. |
| Page title | Inter | 20 / 28 | 600 | Tracking `-0.01em` |
| Section and card title | Inter | 14 / 20 | 500 | |
| Body, table cells, controls | Inter | 14 / 20 | 400 | |
| Labels, column heads, captions | Inter | 12 / 16 | 500 | `text-muted-foreground`. Sentence case, no all-caps tracking tricks. |
| KPI value | Inter | 24 / 32 or 30 / 36 | 600 | Tracking `-0.02em` |

**Numbers:** `tabular-nums` is set on `body`, so every count, mana value, percentage, price and table column lines
up without opting in. Never turn it off. Number columns are right-aligned; units and signs sit in muted text.

## Icons and motion

- Lucide only, `strokeWidth={1.5}`, color inherited from text. No filled icons, no emoji as icons.
- Motion is 150ms for hover and press, 200ms for sheets and dialogs, ease-out. No bounce, no glow, no shimmer
  except the Skeleton loader.

## Hard bans

1. **No drop shadows in dark mode.** `index.css` zeroes Tailwind's shadow variables under `.dark`, so a stray
   `shadow-*` class does nothing. Light mode may use `shadow-xs` on popovers and nothing heavier.
2. **No gradients, no glow, no neon.** No purple or blue "AI" gradients, no blurred color blobs, no glassmorphism.
3. **No raw controls.** No hand-rolled `<input>`, `<select>`, modal or dropdown when shadcn has one.
4. **No styling and data wiring in the same step.** A screen is built static with realistic mock data first, reviewed,
   and only then connected to `/api`. Mock data lives in `frontend/src/mocks/`, never inline in a component.
5. **No color outside the tokens.** No hex values or `bg-zinc-*` style palette classes in components.
6. **No yellow that doesn't mean "look here".**

## Layout of the code

```
frontend/src/
  components/ui/     shadcn components, edited only to meet this file
  components/        the shell and shared pieces (data-table, kpi, page-header)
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
- Yellow appears only where the player should look.
