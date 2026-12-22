# TripWise AI — Detailed Page Visual Specifications

> **Phase:** 02 — Visual Identity & Design System  
> **Companion Doc:** [DESIGN_SYSTEM.md](file:///c:/Users/ankit/Desktop/college%20projects/miniproject%20new/docs/design/DESIGN_SYSTEM.md)  
> Covers all 10 core screens with layout structure, component hierarchy, visual priorities, interactions, and responsive behavior. No code written yet.

---

## 1. Landing Page (`/`)
- **Layout:** Alternating editorial magazine rhythm on Warm Ivory (`#F5F2EB`) with one rich Forest Green (`#203C34`) contrast band.
  1. **Full-bleed Hero (`min-h-[82vh]`):** Atmospheric travel photograph with warm charcoal bottom scrim, sticky transparent→ivory navbar, large `DM Serif Display` headline (*"Journeys planned with quiet intelligence."*), concise 2-line subtitle, primary *Plan a Trip* button + ghost *Explore Destinations* link.
  2. **Editorial Promise Strip:** 3 spacious typographic columns separated by hairline vertical dividers (Multi-Agent Planning · Deterministic Python Budgets · Grounded RAG Research) — **no boxed icon-card grid**.
  3. **Asymmetric Destination Showcase:** Large `4:5` hero card paired with two stacked `16:10` cards (real travel photography, serif titles, daily spend ranges).
  4. **How the 8 Agents Collaborate (Forest Green `#203C34` Band):** Interactive tabbed walkthrough clearly labeled *"Illustrative Example Workflow"* showing Supervisor → Parallel Research/Transit/Stay/Food/Activity → Python Budget Check → Optimizer Loop.
  5. **Minimal Closing CTA & Footer:** Single serif callout on ivory + refined multi-column footer noting academic project attribution and out-of-scope transparency.
- **Visual Priority:** 1. Hero photograph & headline · 2. Primary CTA · 3. Destination craft · 4. Multi-agent differentiation.
- **Interactions:** Subtle GSAP scroll parallax on hero photo; staggered editorial reveal; interactive agent-stage tabs using Motion `layoutId`.
- **Responsive:** Hero drops to `min-h-[70vh]` on mobile; asymmetric showcase stacks cleanly into single-column cards; navbar collapses to slide-over sheet.

---

## 2. Authentication (`/login` & `/register`)
- **Layout:** Clean 50/50 split screen on desktop (`min-h-screen`).
  - **Left Panel:** Full-bleed vertical editorial travel photograph with dark gradient scrim, `TripWise AI` lockup top-left, subtle single-line travel quote in `DM Serif Display` italic at bottom.
  - **Right Panel:** Pure `#F5F2EB` canvas centering a `max-w-[400px]` form block.
- **Component Hierarchy:** Editorial eyebrow → `DM Serif Display` title (*"Welcome back."* / *"Start your next journey."*) → labeled inputs (`Email`, `Password`, `Full Name`) → inline error banner slot → full-width `#203C34` submit button → subtle toggle link between Sign In / Register.
- **Visual Priority:** Form clarity, effortless readability, calm editorial warmth.
- **Interactions:** Password visibility toggle, inline blur validation, button loading spinner, smooth route transition after auth.
- **Responsive:** Photo panel hides on `< 1024px` (replaced by subtle compact ivory header with logo lockup).

---

## 3. User Dashboard (`/dashboard`)
- **Layout:** Spacious single-column editorial workspace (`max-w-7xl`).
  - **Greeting Band:** Left: `DM Serif Display` greeting + date/context eyebrow; Right: prominent *Plan New Trip* primary CTA.
  - **Hero Resume Card (if active draft/planned trip exists):** Horizontal split card (cover photo left, trip title/dates/budget status/quick links right).
  - **Two-Column Lower Grid (`8 / 4` split):**
    - Left (`8 col`): *Your Trips* (clean compact horizontal cards with status badge, dates, budget variance `tabular-nums`, open action).
    - Right (`4 col`): *Curated Picks* rail + compact *Default Preferences* summary card linking to `/settings`.
- **Visual Priority:** Immediate path to *Plan New Trip* or resume active itinerary.
- **Interactions:** Quick filter pills, hover elevation (`shadow-sm`), direct jump to Itinerary / Map / Budget.
- **Responsive:** `8/4` split stacks vertically on tablet/mobile; hero resume card stacks photo above details.

---

## 4. Trip Creation Wizard (`/trips/new`)
- **Layout:** Focused 2-column planning studio (`max-w-6xl`).
  - **Top Horizontal Step Indicator:** `01 Destination & Dates` → `02 Travelers & Budget` → `03 Style & Dietary` → `04 Review & Launch` with animated Forest Green progress rule.
  - **Left Column (`7 col`):** Clean ivory step canvas with generous whitespace and clear form groups.
  - **Right Column (`5 col`, sticky):** Live **Trip Brief Card** (`#FBF9F5`, hairline border) dynamically previewing chosen destination photo, date count/nights, traveler count, target budget per person (`tabular-nums`), and selected dietary tags.
- **Visual Priority:** Never overwhelm — one clear decision cluster per step.
- **Interactions:** Photon-powered destination autocomplete (debounced), calendar date-range picker, selectable editorial interest/dietary tiles, numeric budget + quiet slider, instant Pydantic-aligned validation before advancing, `sessionStorage` draft persistence.
- **Responsive:** Sticky Trip Brief collapses into an expandable summary drawer at the bottom on mobile (`< 1024px`).

---

## 5. AI Planning Screen (`/trips/[id]/planning`)
- **Layout:** Centered orchestration view (`max-w-5xl`) designed to make **real LangGraph execution** visually compelling for both users and academic evaluators.
  - **Top Status Header:** Trip title, live overall state pill (*Planning · Iteration 1 of 3*), elapsed clock (`tabular-nums`), *Cancel* outline button.
  - **Interactive Agent Pipeline Diagram (Primary Visual):**
    - Tier 1: `Supervisor` → `Trip Requirement` → `Destination Research`.
    - Tier 2 (Parallel 4-column lane): `Transportation` · `Accommodation` · `Food` · `Activity`.
    - Tier 3: `Budget Engine (Deterministic Python)` → conditional branch → `Itinerary Optimizer` (highlights in **Terracotta `#D98C58`** only when actually triggered!).
  - **Live Event Transcript Panel:** Chronological SSE log showing real node start/completion, duration (`ms`), provenance count, retry notices, and budget evaluation deltas.
  - **Completion Action Bar:** Slides smoothly into view when `run_completed` fires with budget status badge and primary *Open Itinerary* CTA.
- **Visual Priority:** Live pipeline clarity and honest status transparency (zero fake timers).
- **Interactions:** Live SSE updates, expandable node output preview, retry button on failed runs.
- **Responsive:** Parallel 4-column lane shifts to a 2×2 grid on tablet and a clean vertical step stack on mobile.

---

## 6. Generated Itinerary (`/trips/[id]`)
- **Layout:** Split-pane flagship workspace.
  - **Compact Editorial Trip Header:** Cover banner with scrim, `DM Serif Display` trip title, date/traveler/origin metadata, sticky budget status pill (`Within Budget` in Forest / `Over Budget by ₹X` in Terracotta tint), and sub-nav tabs (**Itinerary · Map · Budget · Agent Log**).
  - **Left Pane (`60%` desktop):**
    - Horizontally scrollable **Day Tabs** (`Day 1` · `Day 2` · `Day 3`...).
    - Day editorial theme heading + day spend subtotal (`tabular-nums`).
    - Vertical **Timeline List** of itinerary item cards (`transport`, `accommodation`, `food`, `activity`) showing start time, category dot, title, neighborhood, provenance badge, cost, lock toggle, and inline hover actions (Edit / Delete / Move).
    - Quiet *+ Add Item* dashed hairline row at bottom of day.
  - **Right Pane (`40%` desktop, sticky):** Embedded **MapLibre preview** synced to the active day's pins + compact category budget bar + *Re-optimize Budget* action.
- **Visual Priority:** Scannable day schedule first, instant cost awareness second, spatial context third.
- **Interactions:** Day switching (`Motion` crossfade), drag/move reorder buttons, click pin ↔ highlight timeline card, lock/unlock must-do items, slide-over modal for adding/editing items with instant backend budget recalculation.
- **Responsive:** Right map pane hides behind a floating **View Map** pill button on `< 1024px`, opening as a full-height sheet.

---

## 7. Interactive Map (`/trips/[id]/map`)
- **Layout:** Full-viewport canvas (`h-[calc(100vh-64px)]`) with zero clutter.
  - **MapLibre GL Base:** OpenFreeMap `Positron` or `Liberty` style harmonized with muted sage/ivory aesthetic; mandatory OSM attribution in bottom-right corner.
  - **Floating Top-Left Filter Bar:** Clean `#FBF9F5/95` hairline bar with *All Days* + `Day 1..N` pills and category toggles (`Stay`, `Food`, `Activities`, `Transit`).
  - **Custom Markers:** Numbered circular pins color-coded subtly (`#203C34` stay/default, `#D98C58` food/highlight, `#7A8F86` activity) with connecting dashed route polyline per day.
  - **Slide-Over Item Detail Drawer (Right/Bottom):** Opens when clicking any marker — displays title, day/time, estimated cost, provenance badge, location notes, and *Edit in Itinerary* link.
- **Visual Priority:** Clean cartography, clear daily route order, legible markers.
- **Interactions:** Smooth camera `fitBounds` on day change, pin hover tooltip, reset-view button, category filtering.
- **Responsive:** Item detail drawer converts to a bottom sheet on mobile (`< 768px`).

---

## 8. Budget Explorer (`/trips/[id]/budget`)
- **Layout:** Financial clarity meets editorial restraint (`max-w-6xl`).
  - **Top Summary Strip (3–4 calm columns separated by hairlines):** *Target Budget* · *Estimated Total* · *Variance (Under/Over)* · *Per Person* (all large `tabular-nums`, `Manrope` 600). Toggle between **Total** and **Per Person** views.
  - **Honesty Banner:** Subtle footnote explaining *"All figures calculated deterministically in Python (`Decimal`). Clearly marked items reflect seeded/estimated ranges — not live booking prices."*
  - **Two-Column Breakdown (`7 / 5` split):**
    - Left (`7 col`): Clean horizontal category allocation bars (Forest Green, Terracotta, Muted Sage, Warm Gray) + expandable **Day-by-Day Spend Table**.
    - Right (`5 col`): **Optimization Control Panel** (adjust target budget, set contingency %, respect locked items, trigger *Re-optimize*) + **Swap Audit Log** (*Before → After* item replacements showing exact savings).
- **Visual Priority:** Instant answer to *"Am I within budget, and where is the money going?"*
- **Interactions:** Total / Per-person toggle, inline target budget update + deterministic recalculation, expandable category rows, version history selector.
- **Responsive:** `7/5` split stacks cleanly on tablet/mobile; tables scroll horizontally gracefully inside hairline wrappers.

---

## 9. Saved Trips (`/trips`)
- **Layout:** Refined editorial library (`max-w-7xl`).
  - **Header & Utility Bar:** `DM Serif Display` title (*"Your Journeys"*), *New Trip* button, status filter underline tabs (`All`, `Planned`, `Draft`, `Archived`), minimal search input.
  - **3-Column Responsive Card Grid:** Destination cover photo (`4:3`), subtle status pill top-left, serif trip title, date span & traveler count, bottom hairline footer with budget status (`tabular-nums`) and `•••` menu (*Open*, *Duplicate*, *Archive*, *Delete*).
  - **Empty State:** Thoughtful minimalist compass line illustration, serif prompt (*"No trips yet — where to next?"*), and *Plan Your First Trip* button.
- **Visual Priority:** Cover photography, trip status, quick management.
- **Interactions:** Instant search/filter, confirmation dialog before delete, duplicate toast notification.
- **Responsive:** 3 cols desktop → 2 cols tablet → 1 col mobile.

---

## 10. User Profile & Settings (`/settings`)
- **Layout:** Calm reading-width layout (`max-w-4xl`) with left vertical sub-navigation (`Profile`, `Travel Defaults`, `Account & Security`).
  - **Profile Section:** Full name, email (read-only indicator), avatar initials badge in `#203C34`.
  - **Travel Defaults Section:** Home city, default currency (`INR` / `USD` / `EUR`), preferred pace tiles (`Relaxed`, `Balanced`, `Packed`), dietary preference chips, interest tags — explains clearly that these prefill the Trip Creation Wizard.
  - **Account & Security Section:** Password reset placeholder/action and subtle hairline *Danger Zone* for account deletion with password confirmation modal.
- **Visual Priority:** Simplicity, explicit save feedback, low cognitive load.
- **Interactions:** Dirty-state floating *Save Changes* bar, inline success toast, destructive confirmation dialog.
- **Responsive:** Left vertical nav converts to a horizontal scrollable pill strip on `< 768px`.
