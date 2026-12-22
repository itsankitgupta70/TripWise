# TripWise AI — Responsive Guidelines

> **Approach:** Editorial desktop craft paired with calm, thumb-friendly mobile ergonomics.  
> **Breakpoints:** `mobile` `< 640px` · `tablet` `640px–1023px` · `desktop` `1024px–1279px` · `wide` `>= 1280px`

---

## 1. Layout & Container Rules
| Viewport | Max Width | Outer Padding | Grid Columns | Gutter |
| :--- | :--- | :--- | :--- | :--- |
| **Mobile (`< 640px`)** | `100%` | `16px` (`px-4`) | 4 | `16px` |
| **Tablet (`640–1023px`)** | `100%` | `24px` (`px-6`) | 8 | `20px` |
| **Desktop (`1024–1279px`)** | `1280px` | `32px–48px` | 12 | `24px` |
| **Wide (`>= 1280px`)** | `1280px` | `48px` (`px-12`) | 12 | `32px` |

---

## 2. Page-by-Page Adaptive Behavior
| Page | Desktop (`>= 1024px`) | Tablet (`640–1023px`) | Mobile (`< 640px`) |
| :--- | :--- | :--- | :--- |
| **Landing (`/`)** | Full-bleed hero (`82vh`), asymmetric `4:5` + stacked `16:10` showcase, Forest Green tabbed agent walkthrough. | Balanced 2-col showcase, horizontal tabs. | Compact hero (`70vh`), single-col vertical stack, slide-over nav menu. |
| **Auth (`/login`, `/register`)** | 50/50 split (editorial photo left, `400px` form right). | Centered form card on ivory (photo hidden). | Full-width form with compact logo header. |
| **Dashboard (`/dashboard`)** | Greeting + horizontal resume card + `8/4` lower grid. | Stacked resume card, `12`-col lower grid. | Single-column cards, sticky compact *New Trip* action. |
| **Trip Wizard (`/trips/new`)** | `7/5` split with sticky **Trip Brief** rail. | Top stepper + stacked Trip Brief below. | Step form + collapsible bottom **Trip Summary** drawer. |
| **AI Planning (`/trips/[id]/planning`)** | 4-lane parallel agent row inside pipeline board. | 2×2 parallel grid. | Vertical sequential status timeline. |
| **Itinerary (`/trips/[id]`)** | `60%` timeline left + `40%` sticky MapLibre right. | Full timeline + *View Map* drawer button. | Full timeline + floating *View Map* pill opening bottom/full sheet. |
| **Interactive Map (`/trips/[id]/map`)** | Full viewport + floating filter bar + right slide-over drawer. | Full viewport + right drawer (`360px`). | Full viewport + draggable bottom sheet for selected pin. |
| **Budget Explorer (`/trips/[id]/budget`)** | 4-col KPI strip + `7/5` breakdown/optimizer split. | 2×2 KPI strip + stacked breakdown/optimizer. | Stacked KPI rows + horizontal scroll wrapper for day-by-day table. |
| **Saved Trips (`/trips`)** | 3-column card grid. | 2-column card grid. | 1-column card grid with `16:9` covers. |
| **Settings (`/settings`)** | Left vertical sub-nav + `720px` form column. | Horizontal pill sub-nav + form column. | Scrollable pill sub-nav + full-width inputs. |

---

## 3. Touch, Overflow & Typography Rules
- **Minimum Touch Target:** `44px × 44px` on all interactive buttons, tabs, and filter pills on mobile.
- **Zero Horizontal Scroll:** Always set `overflow-x: hidden` at `body` and wrap data tables inside explicit `overflow-x-auto` containers.
- **Fluid Typography:** `DM Serif Display` hero scales cleanly from `64px` desktop → `40px` mobile; body copy stays `14px–15px` minimum for effortless legibility.
- **Sticky Safe Areas:** Bottom sheets and floating mobile CTAs include `pb-[env(safe-area-inset-bottom)]`.
