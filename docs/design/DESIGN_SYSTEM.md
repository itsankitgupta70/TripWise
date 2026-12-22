# TripWise AI — Visual Identity & Design System

> **Phase:** 02 — Visual Identity & Design System  
> **Creative Direction:** Editorial travel magazine (*Kinfolk* / *Cereal* / *Condé Nast Traveler*) meets a refined modern SaaS workspace (*Linear* / *Stripe* calm precision).  
> **Status:** Design specification only — no frontend code written yet.

---

## 1. Brand Identity, Logo Directions & Guidelines

- **Brand Name:** **TripWise AI** (`TripWise` wordmark in `DM Serif Display` + restrained `AI` micro-badge in uppercase `Manrope` `10px`, tracking `0.14em`).
- **Brand Personality:** Thoughtful, worldly, calm, transparent, architecturally structured — never hype-driven or gimmicky.
- **Brand Usage Rules:** Always preserve `0.5×` mark-height clear space on all sides. Minimum icon size `20px`. Never stretch, rotate, apply drop shadows, or place on busy un-scrimmed photography.

### Three Distinct Logo Directions (Refined Phase 02.1 — Pending Owner Selection)
| Direction | Concept | Refined Visual Geometry | Scale Notes (`16px` / `24px` / `48px`) |
| :--- | :--- | :--- | :--- |
| **A. Compass Pin** *(Recommended Primary)* | Destination map pin visibly integrated with a four-point compass star inside its head. | Crisp rounded teardrop pin silhouette (`stroke/fill`) housing a cut-out ivory compass diamond/needle with a tiny terracotta north-tip or center dot. | Outer pin silhouette stays unmistakable at `16px`; inner 4-point compass reads crisply at `24px+`. |
| **B. Meridian Arc** *(Owner Preference · Pending Final)* | Minimalist globe ring crossed by an intentional meridian curve and route arc ending at a poised terracotta dot. | Open/balanced circular frame (`#203C34`), subtle tilted ellipse meridian (`opacity: 0.5`), sweeping route arc, and `#D98C58` dot seated deliberately along the arc terminus. | Strong editorial *Cereal* silhouette; arc + dot balance preserved at `24px` and `48px`. |
| **C. Folded Folio** | Three bold vertical angled map folds reading as both a folded travel map and an organized day-by-day schedule. | Geometric tri-fold ribbon using `#203C34`, muted sage `#7A8F86`, and `#203C34` (with clean ivory separation creases on dark). | Built specifically for ultra-sharp legibility at `16px` favicon scale. |

- **Scale Previews Required:** `16px` favicon · `24px` app icon · `48px` standalone · Full `TripWise AI` wordmark lockup — rendered on **both** Warm Ivory (`#F5F2EB`) and Forest Green (`#203C34`).
- **Final Selection Status:** **Unfinalized** — owner currently prefers **Direction B (Meridian Arc)**; final approval remains pending.

*All refined logo directions, scale proofs, all 10 desktop screens, and 6 mobile (`390px`) previews can be inspected live in [mockups/index.html](./mockups/index.html).*

---

## 2. Color Tokens (CSS Custom Properties)

### Core Brand Palette
| Token | Hex | Role & Usage |
| :--- | :--- | :--- |
| `--ivory-canvas` | `#F5F2EB` | Primary page background (warm editorial paper feel). |
| `--ivory-elevated` | `#FBF9F5` | Primary surface for cards, modals, sheets, inputs. |
| `--ivory-muted` | `#ECE7DC` | Subtle inset backgrounds, table headers, day-tab rail. |
| `--forest-primary` | `#203C34` | Primary brand color, primary buttons, active nav, hero dark sections. |
| `--forest-hover` | `#182E28` | Hover/pressed state for primary actions. |
| `--forest-soft` | `#E3EBE7` | Soft tint background for success/active tags & highlights. |
| `--terracotta` | `#D98C58` | Warm editorial accent: highlights, active route dots, secondary CTAs, over-budget warmth cues. |
| `--terracotta-deep` | `#B86A36` | High-contrast terracotta for text links & icons on ivory (`>= 4.5:1` AA safe). |
| `--terracotta-soft` | `#F7EADF` | Subtle warm tint for callouts, `estimated` badges, active budget alerts. |
| `--charcoal-ink` | `#252A28` | Primary body text and UI headings. |

### Supporting Neutrals (Muted Sage & Warm Gray)
| Token | Hex | Role & Usage |
| :--- | :--- | :--- |
| `--sage-muted` | `#7A8F86` | Secondary botanical accent, map secondary markers, chart fills. |
| `--sage-border` | `#C9D3CE` | Soft borders inside forest-tinted surfaces. |
| `--warm-gray-900` | `#3A3D3B` | Secondary dense copy. |
| `--warm-gray-700` | `#5B5F5C` | Muted labels, timestamps, meta descriptions (AA contrast on `#F5F2EB`). |
| `--warm-gray-400` | `#9E998E` | Placeholders, disabled icons, subtle dividers. |
| `--warm-gray-200` | `#DED8CB` | Hairline card borders, section dividers, input strokes. |

### Semantic Status & Provenance Tokens
| Semantic Role | Foreground | Background | Usage |
| :--- | :--- | :--- | :--- |
| **Within Budget / Success** | `#1F4A3B` | `#E3EBE7` | Exact Python budget check passed, saved confirmations. |
| **Over Budget / Warning** | `#8F4B1E` | `#F7EADF` | Budget exceeded, fallback triggered, quota warning. |
| **Destructive / Error** | `#8C2D28` | `#F7E4E2` | Validation errors, delete confirmations, failed agent runs. |
| **Info / `web_researched`** | `#203C34` | `#E3EBE7` | Live web-researched provenance badge. |
| **Seeded / `rag_seeded`** | `#4A5D55` | `#ECECE7` | Seeded `pgvector` knowledge-base provenance badge. |
| **Estimated / `estimated`** | `#8F4B1E` | `#F7EADF` | Modeled/estimated cost provenance badge. |
| **User Added / `user_added`** | `#252A28` | `#ECE7DC` | Manually added itinerary item badge. |

> **Contrast Guardrail:** Pure `#D98C58` is reserved for **surfaces, dots, icons, borders, and dark-background accents**. Whenever terracotta is used for **small text on `#F5F2EB`**, use `--terracotta-deep` (`#B86A36`) or `--terracotta-ink` (`#8F4B1E`) to maintain WCAG AA contrast.

---

## 3. Typography Scale

**Font Pairing:**
- **Editorial Display:** `DM Serif Display` (400 regular, italic for poetic accents) — *used selectively* for hero headlines, destination titles, and section openers.
- **UI Headings & Navigation:** `Manrope` (500, 600, 700) — crisp modern SaaS clarity for card titles, tabs, buttons, nav, KPIs.
- **Body & Microcopy:** `Inter` (400, 500, 600) — optimal readability for paragraphs, descriptions, tables, and forms.
- **Numbers:** `tabular-nums lining-nums` on **every** price, budget total, duration, day count, and similarity score.

| Token | Font Family | Size (Desktop / Mobile) | Line Height | Weight | Tracking | Usage |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `display-xl` | `DM Serif Display` | `64px / 40px` | `1.05` | `400` | `-0.02em` | Landing hero headline |
| `display-lg` | `DM Serif Display` | `44px / 32px` | `1.12` | `400` | `-0.015em` | Destination hero, section titles |
| `display-md` | `DM Serif Display` | `32px / 26px` | `1.18` | `400` | `-0.01em` | Page headers (Itinerary, Budget) |
| `heading-lg` | `Manrope` | `24px / 20px` | `1.28` | `600` | `-0.015em` | Major workspace panels |
| `heading-md` | `Manrope` | `18px / 17px` | `1.35` | `600` | `-0.01em` | Card titles, day headers |
| `heading-sm` | `Manrope` | `15px / 15px` | `1.4` | `600` | `0em` | Compact rows, sub-headers |
| `body-lg` | `Inter` | `17px / 16px` | `1.65` | `400` | `0em` | Editorial lead paragraphs |
| `body-md` | `Inter` | `15px / 14px` | `1.6` | `400` | `0em` | Standard copy, itinerary notes |
| `body-sm` | `Inter` | `13px / 13px` | `1.5` | `400` | `0.005em` | Secondary metadata, helper text |
| `label-xs` | `Manrope` | `11px / 11px` | `1.2` | `600` | `0.08em` | Uppercase eyebrows, provenance tags |

---

## 4. Spacing System (4px Base Unit)

- **Micro:** `4px` (`1`), `8px` (`2`), `12px` (`3`) — icon gaps, badge padding, tight metadata stacks.
- **Component:** `16px` (`4`), `20px` (`5`), `24px` (`6`) — card inner padding, form field spacing.
- **Layout:** `32px` (`8`), `40px` (`10`), `48px` (`12`) — workspace column gaps, card grids.
- **Editorial Section Rhythm:** `64px` (`16`), `80px` (`20`), `96px` (`24`), `128px` (`32`) — generous breathing room on landing & discovery pages.

---

## 5. Grid System
- **Max Content Width:** `1280px` (`max-w-7xl`) centered for editorial & dashboard views.
- **Reading Column:** `720px` (`max-w-2xl`) for prose, guides, and settings forms.
- **Full-Bleed Workspace:** `100%` viewport width on `/trips/[id]/map` and split-pane `/trips/[id]`.
- **Columns:** 12-column grid on desktop (`24px`–`32px` gutter), 8-column on tablet (`20px` gutter), 4-column on mobile (`16px` gutter).
- **Outer Page Padding:** `48px` desktop (`lg`), `24px` tablet (`md`), `16px` mobile.

---

## 6. Border & Shadow Rules
- **Hairline-First Philosophy:** Prefer crisp `1px solid var(--warm-gray-200)` borders over heavy drop shadows.
- **Corner Radius (Restrained Editorial Geometry):**
  - Buttons & inputs: `8px` (`rounded-lg`) — tailored, not pill-blob.
  - Cards & media containers: `12px` (`rounded-xl`).
  - Modals & sheets: `16px` (`rounded-2xl`).
  - Badges & status pills: `9999px` (`rounded-full`) for micro-labels only.
  - Images inside editorial cards: `8px` or `12px`, zero neon rings.
- **Elevation Levels (Warm Charcoal Tinted, Ultra-Subtle):**
  - `shadow-none`: Default static cards (hairline border only).
  - `shadow-xs`: `0 1px 2px rgba(37, 42, 40, 0.04)` — active tabs, buttons.
  - `shadow-sm`: `0 4px 16px -4px rgba(37, 42, 40, 0.07)` — card hover, sticky summary rail.
  - `shadow-lg`: `0 20px 48px -12px rgba(32, 60, 52, 0.14)` — dialogs, popovers, map slide-over.

---

## 7. Button Styles
| Variant | Visual Spec | Hover / Active | Usage |
| :--- | :--- | :--- | :--- |
| **Primary** | `#203C34` bg, `#F5F2EB` text, `Manrope` 600, `h-11 px-5`, `rounded-lg`. | `#182E28` bg, subtle `-1px` lift on desktop. | *Plan a Trip*, *Generate Itinerary*, *Save Changes*. |
| **Accent (Editorial CTA)** | `#D98C58` bg, `#1D1B18` dark ink text (AA safe), `h-11 px-5`. | `#C97B47` bg. | Used sparingly (1 per screen max, e.g., hero or *Re-optimize Budget*). |
| **Secondary / Outline** | Transparent / `#FBF9F5` bg, `1px solid #C9D3CE`, `#203C34` text. | `#E3EBE7` bg. | *View Map*, *Duplicate Trip*, *Cancel*. |
| **Ghost** | Transparent bg, `#252A28` text. | `#ECE7DC` bg. | Navbar links, icon actions, inline edit triggers. |
| **Destructive** | `#8C2D28` text (or solid `#8C2D28` in confirm modal). | `#F7E4E2` soft bg / `#73221E` solid. | *Delete Trip*, *Remove Activity*. |
| **Focus Ring** | `2px solid #203C34` with `2px` offset (`#F5F2EB`). | — | Mandatory on all interactive controls. |

---

## 8. Input & Form Styles
- **Height & Surface:** `h-11` (`44px`), `#FBF9F5` bg, `1px solid #DED8CB`, `rounded-lg`, `Inter` `15px`.
- **Labels:** Always visible above input (never placeholder-only), `Manrope` `13px` 600, `#252A28`.
- **Focus State:** Border `#203C34`, subtle ring `0 0 0 3px rgba(32, 60, 52, 0.12)`.
- **Error State:** Border `#8C2D28`, inline message below with Lucide `AlertCircle` (`14px`).
- **Selections (Wizard):** Clean editorial radio/checkbox tiles (`rounded-xl`, `border-warm-gray-200`, selected state: `border-[#203C34]` + `#E3EBE7` tint + subtle check mark).
- **Budget Slider / Input Pair:** Combined numeric input (`tabular-nums`, currency prefix) + quiet range bar using `#203C34` fill.

---

## 9. Navigation System
- **Public Top Bar (`h-16` / `64px`):** Sticky with subtle ivory backdrop blur (`bg-[#F5F2EB]/90`) and bottom hairline `#DED8CB` on scroll.
  - Left: `TripWise AI` lockup.
  - Center: *Destinations*, *How It Works*, *Architecture*.
  - Right: *Sign In* (ghost) + *Plan a Trip* (primary).
- **Authenticated App Bar (`h-16`):**
  - Left: `TripWise AI` lockup.
  - Center: *Dashboard*, *My Trips*, *Destinations*.
  - Right: *New Trip* (compact primary) + Profile avatar dropdown (*Settings*, *Sign Out*).
- **Trip Workspace Sub-Navigation:** Thin horizontal editorial tab strip directly under trip header: **Itinerary** · **Map** · **Budget** · **Agent Log** with animated Forest Green underline indicator (`Motion` `layoutId`).
- **Mobile Navigation:** Collapsible sheet menu for global nav; compact horizontally scrollable pill/tab strip for workspace views.

---

## 10. Card Design Language
- **No Cookie-Cutter Grids:** Alternate aspect ratios and editorial rhythm (e.g., 2-col asymmetric feature + 3-col compact row on Landing/Discovery).
- **Surface:** `#FBF9F5` bg, `1px solid #DED8CB`, `rounded-xl`, `0` default shadow.
- **Destination Card:** `4:3` or `3:4` sharp-editorial photo on top (subtle scale `1.03` on hover), country eyebrow (`label-xs`), `DM Serif Display` title, single-line summary, daily spend range (`tabular-nums`), bottom hairline meta row.
- **Itinerary Item Card (Horizontal Timeline Row):** Left time column (`tabular-nums`), vertical connector rule with category node dot, center content (category icon + title + location + 1-line note + provenance badge), right column (cost `tabular-nums` + lock/edit/delete hover actions).
- **KPI / Budget Summary Card:** Restrained—large `tabular-nums` figure, short uppercase label, tiny muted delta tag. **Never** fake sparklines or glowing border gradients.

---

## 11. Image Treatment
- **Photography Direction:** Authentic natural-light travel photography (editorial architecture, landscapes, local food, quiet morning streets). Avoid oversaturated HDR stock cliches.
- **Aspect Ratios:** Hero `16:9` / `21:9` (`min-h-[78vh]`); editorial feature `4:5` or `16:10`; destination cards `4:3`; trip header banner `3:1` (desktop) / `16:9` (mobile).
- **Overlays:** Use subtle warm-charcoal bottom scrims (`linear-gradient(to top, rgba(24, 30, 27, 0.72), transparent 60%)`) only when white text sits over photography.
- **Warmth Cohesion:** Very subtle CSS warmth/contrast harmony (`saturate-[0.94] contrast-[1.03]`) so mixed photography feels curated inside one magazine.
- **Attribution:** Always display discreet photographer credit (`Photo by … via Pexels/Unsplash`) on destination detail views and imagery tooltips.

---

## 12. Icon System
- **Library:** **Lucide Icons** exclusively. **Zero emojis** as UI icons anywhere in the product.
- **Stroke Weight:** `1.75px` default (`1.5px` for large empty-state illustrations).
- **Sizes:** `14px` inline badges · `16px` buttons/inputs · `18px` nav/timeline · `20px` card headers · `32px–40px` empty states.
- **Category Mapping:**
  - `transport` → `TrainFront` / `Plane`
  - `accommodation` → `BedDouble`
  - `food` → `UtensilsCrossed`
  - `activity` → `Compass` / `Landmark`
  - `budget` → `Wallet` / `Calculator`
  - `provenance` → `Globe` (web), `Database` (RAG), `Sparkles` (estimated), `User` (manual)
  - `lock` → `Lock` / `Unlock`

---

## 13. Animation Principles
- **Temperament:** Weighted, calm, editorial paper/ink feel — **no bouncy springs or flashy neon sweeps**.
- **Default Easing:** `[0.22, 1, 0.36, 1]` (smooth cubic-bezier deceleration).
- **Durations:** Micro hover `160–200ms` · Tab/drawer transitions `280–360ms` · Editorial hero reveal `600–850ms`.
- **Library Roles:**
  - **Motion for React:** Shared-element tab underlines (`layoutId`), wizard step crossfades, accordion day panels, live agent node transitions, toast/sheet entries.
  - **GSAP (Selective):** Landing page hero staggered typography reveal + subtle scroll-linked image parallax (`ScrollTrigger`). Used *only* where Motion doesn't already cover it smoothly.
- **Reduced Motion:** Strictly honor `prefers-reduced-motion: reduce` (disable parallax/transforms, preserve instant state clarity).

---

## 14. Responsive Breakpoints
| Token | Range | Layout Behavior |
| :--- | :--- | :--- |
| `mobile` | `< 640px` | Single-column editorial stack, stacked workspace (Itinerary ↔ Map toggle button), compact top bar + sheet menu. |
| `tablet` | `640px – 1023px` | 2-column grids, collapsible map drawer on `/trips/[id]`, horizontal step indicator in wizard. |
| `desktop` | `1024px – 1279px` | Standard 12-col grid, side-by-side Itinerary (60%) + Map (40%) split pane. |
| `wide` | `>= 1280px` | Full max-width `1280px` editorial canvas with generous outer ivory margins. |

---

## 15. Accessibility Rules (WCAG 2.2 AA)
- **Color Contrast:** Minimum `4.5:1` for body/labels (`#252A28` and `#5B5F5C` on `#F5F2EB` easily pass); `3:1` for large display headings and UI borders. Never place `#D98C58` text on `#F5F2EB` (use `#8F4B1E` / `#B86A36`).
- **Keyboard Navigation:** Complete tab order across wizard, tabs, itinerary actions, map filter chips, and modals (`Escape` closes sheets/dialogs).
- **Semantic HTML & ARIA:** One `<h1>` per page, proper landmark roles (`header`, `nav`, `main`, `aside`), `aria-live="polite"` on the SSE agent planning timeline, explicit `aria-label` on icon-only buttons.
- **Touch Targets:** Minimum `44px × 44px` interactive height on mobile buttons, inputs, and tab triggers.
- **No Color-Only Status:** Every budget or agent status pairs color with **text label + Lucide icon**.

---

## Design Inspiration References (Borrow Conceptually vs. Build Originally)

| Reference | Borrow Conceptually | Implement Originally for TripWise AI |
| :--- | :--- | :--- |
| **[reactbits.dev](https://reactbits.dev/)** | Restraint in interactive text reveals, subtle scroll masks, tactile button micro-feedback. | Custom editorial serif headline reveal & quiet magnetic CTA tuned to our paper/ink easing — skip flashy particle/glitch effects. |
| **[motionsites.co](https://motionsites.co/)** | Editorial pacing, high-contrast magazine layouts, scroll-linked storytelling rhythm. | Original travel magazine hero, asymmetric destination showcase, and calm whitespace hierarchy. |
| **[21st.dev](https://21st.dev/)** | Polished modern SaaS patterns for split-pane layouts, clean steppers, and timeline cards. | Bespoke Trip Creation Wizard, multi-agent LangGraph timeline, and horizontal itinerary cards using our exact tokens. |
| **[gsap.com](https://gsap.com/)** | Smooth `ScrollTrigger` parallax and choreographed above-the-fold reveals. | Subtle hero photo parallax and editorial section stagger only — keep app workspaces snappy via Motion. |
| **[ui.shadcn.com](https://ui.shadcn.com/)** | Accessible headless primitives (Radix-backed dialogs, sheets, tabs, forms, dropdowns, tooltips). | Fully re-themed to Warm Ivory, Forest Green, Terracotta, and `DM Serif Display`/`Manrope`/`Inter` — never default gray shadcn styling. |
| **[motion.dev](https://motion.dev/)** | Shared-element `layoutId` indicators, crisp state transitions, `AnimatePresence` exits. | Active workspace sub-nav underline, wizard transitions, live SSE node cards, and budget delta number updates. |
| **[awwwards.com](https://www.awwwards.com/)** | Museum-grade whitespace, bold editorial typography scale, subtle scroll pacing. | Confident negative space around `DM Serif Display` headlines and clean hairline section openers — zero gratuitous gimmicks. |
| **[lapa.ninja](https://www.lapa.ninja/)** | High-converting SaaS landing hierarchy and clear visual storytelling flow. | Balanced hero → promise strip → asymmetric destination showcase → interactive agent walkthrough → calm closing CTA. |
