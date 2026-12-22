# TripWise AI — Frontend Architecture

> **Phase:** 03 — Frontend Foundation & Project Initialization  
> **Authoritative Visual Source:** [DESIGN_SYSTEM.md](../design/DESIGN_SYSTEM.md)  
> **API Contract Source:** [API_SPECIFICATION.md](./API_SPECIFICATION.md)

## Folder Responsibilities

```text
frontend/
  public/
    images/              # Local static images (optimized WebP)
    icons/               # Favicon & standalone SVG marks
  src/
    app/
      (public)/          # Public routes (/, /destinations) with editorial Navbar + Footer
      (auth)/            # Split-screen editorial Auth shell (/login, /register)
      (workspace)/       # Authenticated shell (WorkspaceNavbar) for dashboard/trips/settings
      layout.tsx         # Root layout: Google Fonts, MotionConfig, Sonner Toaster
      globals.css        # Authoritative design tokens, Tailwind v4 @theme, reduced-motion
      loading.tsx        # Global route loading skeleton foundation
      not-found.tsx      # Editorial 404 foundation
    components/
      ui/                # Accessible re-themed shadcn/ui primitives (Radix + cva)
      layout/            # Configurable BrandLogo (A/B/C), Navbar, WorkspaceNavbar, Footer, PageContainer
      shared/            # Cross-feature UI helpers (added as feature phases start)
    features/            # Domain-oriented feature modules (auth, trips, itinerary, budget, agents, destinations)
    hooks/               # Shared React hooks (e.g., useScrolled)
    lib/                 # Zod env validation (env.ts), error helpers (errors.ts), formatting (utils.ts)
    services/            # Typed HTTP client (api-client.ts) aligned with FastAPI /api/v1
    schemas/             # Zod validation schemas mirroring backend Pydantic contracts
    types/               # Strict TypeScript interfaces mirroring backend responses
    constants/           # Centralized app config, nav arrays, locked defaults (INR, 5%, logoVariant)
```

## Architectural Decisions
1. **Light-Only Editorial Theme:** Warm Ivory (`#F5F2EB`) canvas with Forest Green (`#203C34`) contrast bands — no dark-mode toggle added to preserve editorial travel-magazine identity.
2. **Configurable Brand Logo:** `BrandLogo` (`src/components/layout/logo.tsx`) switches cleanly between Direction `A` (Compass Pin), `B` (Meridian Arc), and `C` (Folded Folio) via `NEXT_PUBLIC_LOGO_VARIANT` or the `variant` prop — pending final owner selection.
3. **Strict Env Separation:** `src/lib/env.ts` validates only `NEXT_PUBLIC_*` settings with Zod. All third-party LLM, search, and imagery secrets stay strictly on the FastAPI backend.
4. **No Fake Production Services:** `src/services/api-client.ts` anticipates the real FastAPI `/api/v1` contract without fabricating API responses. Sample destination cards used on the foundation preview live strictly in `src/lib/mock-data.ts`.
5. **Authenticated SSE Preparation:** When Phase 06/08 integrates live agent streaming, the client will use `fetch()` + `ReadableStream` + `Authorization: Bearer` (not native `EventSource`), matching `API_SPECIFICATION.md`.

## Known Limitations (End of Phase 03)
- Feature pages (`/dashboard`, `/login`, `/register`, `/trips/*`, `/destinations`, `/settings`) are intentionally not built yet.
- Workspace nav links show honest toast notices explaining they belong to upcoming phases.
- Live FastAPI backend, PostgreSQL + `pgvector`, and LangGraph agents are not started yet.
