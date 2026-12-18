# Frontend setup (Phase 1)

Stack: Vite + React + TypeScript in `frontend/`, next to the Python app, which keeps serving `/api` and `/img` on
port 8000. Rules: `/DESIGN.md`. Run everything from the repo root. Needs Node 20.19+ or 22.12+.

Checked on 2026-12-18 in a scratch copy: steps 1, 2, 4 and 6 install and `npm run build` passes with the theme
(Vite 8.4, Tailwind 4.3, React 19.3). **Steps 3 and 5 (the shadcn commands) were not run**: the build machine can't
reach ui.shadcn.com yet.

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
npx shadcn@latest init
```

Pick the New York style and the Zinc base color if asked. Then the components the shell and the later phases need:

```bash
npx shadcn@latest add sidebar breadcrumb button dropdown-menu separator tooltip avatar \
  input select badge card tabs table chart sheet command dialog skeleton
```

## 4. Tables, charts, icons, fonts

```bash
npm install @tanstack/react-table@^8 recharts lucide-react
npm install tw-animate-css @fontsource-variable/inter @fontsource/instrument-serif
```

TanStack Table is pinned to version 8 on purpose: npm's latest is 9.3, and shadcn's DataTable pattern is written for
8. `shadcn add chart` installs the Recharts version it supports; keep that one if it differs.

## 5. The theme

Copy `docs/frontend/globals.css` over `frontend/src/index.css` (it replaces the colors `shadcn init` wrote).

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
