# TripWise AI — Frontend (`frontend/`)

Next.js App Router frontend foundation implementing the approved TripWise AI design system (`docs/design/DESIGN_SYSTEM.md`).

## Quick Start
```bash
cp .env.example .env.local
npm install
npm run dev
```
Open `http://localhost:3000`.

## Scripts
- `npm run dev` — Start local development server
- `npm run build` — Production build (`next build`)
- `npm run start` — Serve production build
- `npm run lint` — ESLint validation
- `npx tsc --noEmit` — Strict TypeScript check

## Key Environment Variables
See `.env.example`:
- `NEXT_PUBLIC_API_URL` — FastAPI `/api/v1` base URL (default: `http://localhost:8000/api/v1`)
- `NEXT_PUBLIC_APP_NAME` — Brand display name (default: `TripWise AI`)
- `NEXT_PUBLIC_LOGO_VARIANT` — `A` (Compass Pin) | `B` (Meridian Arc, current owner preference) | `C` (Folded Folio)

> Never place backend secrets or third-party API keys in `NEXT_PUBLIC_*` variables.

## Documentation
- [FRONTEND_ARCHITECTURE.md](../docs/architecture/FRONTEND_ARCHITECTURE.md)
- [FRONTEND_SETUP.md](../docs/architecture/FRONTEND_SETUP.md)
- [DESIGN_SYSTEM.md](../docs/design/DESIGN_SYSTEM.md)
