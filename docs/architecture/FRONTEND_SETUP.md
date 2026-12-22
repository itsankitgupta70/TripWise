# TripWise AI — Frontend Setup Guide

## Installed Dependencies (`frontend/package.json`)
| Package | Version | Purpose |
| :--- | :--- | :--- |
| `next` | `16.5.3` | App Router framework |
| `react` / `react-dom` | `19.3.1` | UI runtime |
| `typescript` | `^5` | Strict static typing |
| `tailwindcss` / `@tailwindcss/turbopack` | `4.3.3` | Utility CSS & `@theme inline` tokens |
| `eslint` | `^9.39.5` | Pinned to match `eslint-config-next@16.5.3` plugin peer ranges (eliminates ESLint 10 `ERESOLVE` warnings) |
| `eslint-config-next` | `16.5.3` | Next.js ESLint preset |
| `@fontsource/dm-serif-display` | installed | Self-hosted `DM Serif Display` (400 normal/italic) — 100% offline builds |
| `@fontsource/manrope` | installed | Self-hosted `Manrope` (400–700) — 100% offline builds |
| `@fontsource/inter` | installed | Self-hosted `Inter` (400–600) — 100% offline builds |
| `lucide-react` | `^1.94.0` | Exclusive icon library |
| `motion` | `^15.0.3` | Motion for React (`motion/react`) |
| `react-hook-form` | `^7.94.0` | Performant form state management |
| `zod` | `^4.6.7` | Runtime schema & env validation |
| `@hookform/resolvers` | `^7.0.24` | Zod resolver for React Hook Form |
| `sonner` | `^2.0.8` | Accessible toast notification system |
| `class-variance-authority` | `^0.7.1` | Component variant typing |
| `clsx` / `tailwind-merge` | `^2.1.1` / `^3.7.3` | Conditional class merging (`cn`) |
| `@radix-ui/react-{dialog,dropdown-menu,label,slot,tabs}` | `^1.x–2.x` | Accessible headless primitives |

## Environment Configuration
Copy `frontend/.env.example` to `frontend/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_APP_NAME=TripWise AI
NEXT_PUBLIC_LOGO_VARIANT=B
```

## Commands
```bash
# Install dependencies
npm --prefix frontend install

# Start local dev server (http://localhost:3000)
npm --prefix frontend run dev

# Strict TypeScript validation
./frontend/node_modules/.bin/tsc -p frontend/tsconfig.json --noEmit

# ESLint
npm --prefix frontend run lint

# Production build
npm --prefix frontend run build
```

## Fonts & Offline Build Strategy (Phase 03.1)
Switched from `next/font/google` to self-hosted **`@fontsource/dm-serif-display`**, **`@fontsource/manrope`**, and **`@fontsource/inter`** imported in `src/app/layout.tsx`.
- **Advantage:** Zero outbound network calls during `next build`; guaranteed identical rendering offline, behind proxies, or during academic viva demos.
- **Trade-off:** Slightly larger static CSS/font asset bundle served locally from Next.js instead of Google's CDN (acceptable for our subset weights).

## Design Token Mapping (`src/app/globals.css`)
- `--ivory-canvas`: `#F5F2EB`
- `--ivory-elevated`: `#FBF9F5`
- `--ivory-muted`: `#ECE7DC`
- `--forest-primary`: `#203C34`
- `--terracotta`: `#D98C58` (AA-safe text variants `--terracotta-deep: #B86A36`, `--terracotta-ink: #8F4B1E`)
- `--charcoal-ink`: `#252A28`
- `--sage-muted`: `#7A8F86`
- `--warm-gray-200`: `#DED8CB` / `--warm-gray-700`: `#5B5F5C`
