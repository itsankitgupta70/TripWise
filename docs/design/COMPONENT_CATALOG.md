# TripWise AI — Component Catalog

> **Authoritative Source of Truth:** [DESIGN_SYSTEM.md](./DESIGN_SYSTEM.md)  
> Palette: Ivory `#F5F2EB` · Forest Green `#203C34` · Terracotta `#D98C58` · Charcoal `#252A28`  
> Typography: `DM Serif Display` · `Manrope` · `Inter` (`tabular-nums` on numeric figures)

---

## Component Anatomy & Interactive State Matrix

| Component | Variants / Sizes | Default | Hover | Active / Pressed | Disabled | Focus Visible |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Button** | `default` (Forest), `accent` (Terracotta `#D98C58` + `#1D1B18` ink), `outline`, `secondary`, `ghost`, `destructive`, `link`; `sm/default/lg/icon` | Crisp hairline or solid fill, `rounded-lg`, `h-11` default | Subtle darken (`#182E28` / `#C97B47` / `#E3EBE7`), `-1px` desktop lift on primary | `translateY(1px)` tactile press | `opacity: 0.5`, `pointer-events: none` | `2px solid #203C34`, `2px` offset |
| **Input / Textarea** | Text, Number (`tabular-nums`), Search, Password | `#FBF9F5` bg, `1px solid #DED8CB`, `h-11`, `rounded-lg` | Border darkens to `#C9D3CE` | Border `#203C34` | `opacity: 0.55`, `#ECE7DC` bg | `border-[#203C34]` + `3px` soft ring `rgba(32,60,52,0.12)` |
| **Select / Dropdown** | Radix `DropdownMenu` / `Select` | Hairline `#DED8CB`, `#FBF9F5` elevated panel, `shadow-editorial-lg` | Item highlight `#ECE7DC` | Forest text tint on selected | `opacity: 0.5` | Keyboard ring on trigger & active item |
| **Dialog / Sheet** | Centered modal (`max-w-lg`) & mobile bottom sheet | `#FBF9F5`, `rounded-2xl`, `bg-charcoal/45` scrim | Close button `#ECE7DC` | Escape closes cleanly | — | Auto-focus first action; trap focus |
| **Tabs** | Editorial underline (`layoutId`) & Segmented rail | Muted `#5B5F5C` labels | `#252A28` text | `#203C34` label + Forest underline or `#FBF9F5` pill | `opacity: 0.45` | `2px` outline on trigger |
| **Badge / Provenance** | `web_researched` (Forest), `rag_seeded` (Sage), `estimated` (Terracotta Ink), `user_added` (Ivory Muted), `within_budget`, `over_budget` | `rounded-full`, `11px` `Manrope` 600 + `12px` Lucide icon | Static (informative, non-interactive) | — | — | Only focusable if filter pill |
| **Editorial Card** | Destination (`4:3` photo), Trip Library, Itinerary Timeline Row, Budget KPI | `#FBF9F5`, `1px solid #DED8CB`, `rounded-xl`, `shadow-none` | Subtle `shadow-editorial-sm`; photo scales `1.03` | Slight border `#C9D3CE` | `opacity: 0.6` | Ring on card link wrapper |
| **Charts (Budget)** | Horizontal allocation bar + clean tabular day spend breakdown | Forest `#203C34` (stay), Terracotta `#D98C58` (food), Sage `#7A8F86` (activities), Warm Gray `#9E998E` (transit) | Tooltip reveals exact INR amount & % share | Click filters day/category | — | Accessible legend + screen-reader table |
| **Skeleton** | Card skeleton, Timeline row skeleton, KPI strip skeleton | `#ECE7DC` warm ivory pulse (never harsh gray) | — | — | — | `aria-hidden="true"` |
| **Empty State** | Dashed hairline container + Forest-soft icon circle + Serif prompt + CTA | Calm whitespace (`py-14`) | CTA hover standard | — | — | Standard button focus |
| **Error State** | Soft terracotta-red tint `#F7E4E2/70`, `AlertTriangle` icon, concise message, optional *Try Again* | `role="alert"` | Retry button hover | — | — | Standard focus |

---

## Domain-Specific Component Inventory
1. **`BrandLogo`** — Full lockup, compact mark-only, and inverted (on Forest Green).
2. **`TripBriefRail`** — Sticky right-hand wizard card dynamically summarizing destination, nights, travelers, budget/person (`INR`), and dietary tags.
3. **`AgentPipelineBoard`** — Visualizes `Supervisor` → `Requirement` → `Research` → parallel 4-lane (`Transport`, `Accommodation`, `Food`, `Activity`) → deterministic `Budget Engine` → conditional `Optimizer` loop.
4. **`SseEventLog`** — `aria-live="polite"` chronological stream displaying `event_seq`, agent, provider used (e.g. `Groq`, fallback `Gemini`), duration `ms`, and provenance summary.
5. **`ItineraryTimelineRow`** — Time gutter (`tabular-nums`), vertical connector rule with category node dot, title/location/provenance, cost, lock toggle (`is_locked`), and inline edit/delete/move actions.
6. **`ProvenanceLegend`** — Compact footer/modal legend clarifying `web_researched` vs. `rag_seeded` vs. `estimated` vs. `user_added`.
7. **`BudgetSummaryStrip`** — 4-column hairline metric strip (`Target`, `Estimated`, `Variance`, `Per Person`) with Total / Per-Person toggle and `5%` contingency row.
8. **`SwapAuditCard`** — Shows *Before → After* optimization swap with exact saved INR amount and reason.
9. **`MapFilterBar`** — Floating translucent ivory bar (`All Days` + `Day 1..N` + category toggles) over MapLibre GL.

---

## Rejected Anti-Patterns
- Generic 3-column icon-box feature grids.
- Heavy drop shadows or glowing neon card borders.
- Purple/indigo AI gradients or excessive glassmorphism.
- Floating emoji icons in place of Lucide vector icons.
- Decorative fake sparklines or ungrounded "live booking" buttons.
