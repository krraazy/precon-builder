# Frontend setup (Phase 1)

Stack: Vite + React + TypeScript in `frontend/`, next to the Python app, which keeps serving `/api` and `/img` on
port 8000. Rules: `/DESIGN.md`. Run everything from the repo root. Needs Node 20.19+ or 22.12+.

Checked on 2026-12-18: every step below was run in order in a scratch copy, `npm run build` passes, and the stock
Card, Button, Input and Badge were measured in a browser in dark mode (Vite 8.4, Tailwind 4.3, React 19.3,
shadcn 4.24, Recharts 3.8, TanStack Table 8.21).

## 1. Create the app

```bash
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
```

## 2. Tailwind and the `@` import alias

```bash
npm install tailwindcss @tailwindcss/vite
npm install -D @types/node
```

Replace `frontend/vite.config.ts`:

```ts
import path from "node:path"
import tailwindcss from "@tailwindcss/vite"
import react from "@vitejs/plugin-react"
import { defineConfig } from "vite"

// The Python app (python3 app.py) keeps serving the data on port 8000.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
  server: { proxy: { "/api": "http://localhost:8000", "/img": "http://localhost:8000" } },
})
```

Add to `compilerOptions` in both `frontend/tsconfig.json` and `frontend/tsconfig.app.json`:

```json
"paths": { "@/*": ["./src/*"] }
```

Leave `baseUrl` out, even if a guide says to add it: TypeScript 7 (what Vite installs now) removed it and the build
fails with it.

Replace `frontend/src/index.css` with one line so shadcn finds Tailwind: `@import "tailwindcss";`

## 3. shadcn/ui

```bash
npx shadcn@latest init -b radix -p nova
```

`-b radix` picks the Radix component base and `-p nova` the plain Lucide preset, so there are no questions to answer.
Then the components the shell and the later phases need:

```bash
npx shadcn@latest add sidebar breadcrumb button dropdown-menu separator tooltip avatar \
  input select badge card tabs table chart sheet command dialog skeleton
```

This also installs `lucide-react`, `recharts` (the version shadcn's charts support) and `tw-animate-css`.

## 4. Tables and fonts

```bash
npm install @tanstack/react-table@^8 @fontsource-variable/inter @fontsource/instrument-serif
npm uninstall @fontsource-variable/geist
```

TanStack Table is pinned to version 8 on purpose: npm's latest is 9.3, and shadcn's DataTable pattern is written for
8. Geist is the font the preset brings; the theme below uses Inter instead.

## 5. The theme

Copy `docs/frontend/globals.css` over `frontend/src/index.css` (it replaces the colors `shadcn init` wrote).

Two stock components need a one-line edit to meet `/DESIGN.md` (done in Phase 2, with the shell):
- `badge.tsx`: `rounded-4xl` becomes `rounded-md` (stock badges are pills, ours are 6px).
- `card.tsx`: `ring-1 ring-foreground/10` becomes `border` (the 8% hairline instead of a 10% ring).

Tailwind 4 has no `tailwind.config.js`: the theme is the `@theme inline` block in that CSS file.

In `frontend/index.html`, start in dark mode and name the app:

```html
<html lang="en" class="dark">
...
<title>One Shot</title>
```

## 6. Run it

```bash
python3 app.py            # terminal 1: the data, port 8000
cd frontend && npm run dev   # terminal 2: the new frontend, http://localhost:5173
```

The current page at http://localhost:8000 keeps working untouched.
