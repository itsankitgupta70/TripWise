# TripWise AI — Motion & Interaction Guidelines

> **Philosophy:** Weighted, calm, editorial paper-and-ink motion — inspired by turning a heavy magazine page, never playful bounce or neon distraction.  
> **Global Rule:** Always respect `prefers-reduced-motion: reduce` via `MotionConfig reducedMotion="user"`.

---

## 1. Timing & Easing Tokens
| Token | Value | Use Case |
| :--- | :--- | :--- |
| **Editorial Deceleration** | `cubic-bezier(0.22, 1, 0.36, 1)` | Default for reveals, drawers, step transitions. |
| **Micro Interaction** | `160ms – 200ms` | Button hover, focus ring, icon color shift, card border. |
| **Panel / Tab Transition** | `260ms – 360ms` | Day tab switch, wizard step crossfade, modal/sheet open. |
| **Editorial Reveal** | `600ms – 850ms` | Landing hero headline & image clip/scale entrance. |

---

## 2. Library Allocation (Only Where Justified)
| Library | Responsibility | Guardrail |
| :--- | :--- | :--- |
| **Motion for React** | `layoutId` active tab underlines, `AnimatePresence` wizard steps & drawers, live SSE agent node state changes, budget delta number transitions. | Default choice for all interactive UI state. |
| **GSAP + ScrollTrigger** | Landing page hero staggered display reveal and **subtle** scroll-linked photography parallax (`y: -4% → +4%`). | Reserved **strictly** for editorial landing storytelling — never inside dense app workspaces. |
| **React Bits (Conceptual)** | Refined masked text reveal for display headline & quiet hairline card hover cues. | Zero particle storms, glitch text, or distracting cursor trails. |
| **21st.dev (Conceptual)** | Split-pane polish, stepper transitions, and structured timeline choreography. | Re-implemented strictly with TripWise AI tokens. |

---

## 3. Core Signature Interactions
1. **Editorial Image Reveal (Landing & Discovery):** Image enters at `scale(1.04) → 1.0` with subtle opacity fade inside an overflow-hidden frame (`rounded-xl`), preserving layout height (zero CLS).
2. **Smooth Page & Tab Transitions:** Workspace tabs (**Itinerary · Map · Budget · Agent Log**) and day selectors share a single `layoutId` Forest Green underline gliding cleanly across labels.
3. **Interactive Itinerary Cards:** Hover gently illuminates quick actions (Lock / Edit / Delete); toggling `is_locked` animates a crisp padlock state and highlights border in `#203C34`.
4. **Live Agent Execution Visualization:** Each node in `AgentPipelineBoard` transitions cleanly through `idle` → `running` (subtle hairline pulse ring in `#203C34`) → `retrying` (amber-terracotta dot) → `completed` (crisp checkmark) → `failed`. The **Optimizer** branch visibly activates in **Terracotta `#D98C58`** only when `over_budget` actually triggers.
5. **Budget Delta Updates:** When an item is edited or optimized, `grand_total` and `variance` smoothly crossfade/update in `tabular-nums`, immediately shifting the status badge between Forest (`Within Budget`) and Terracotta Ink (`Over Budget`).
6. **Map ↔ Timeline Sync:** Hovering/clicking an itinerary card highlights its corresponding numbered pin on MapLibre; clicking a pin smoothly pans (`flyTo`/`easeTo`) and opens the detail drawer.

---

## 4. What Is Explicitly Prohibited
- Infinite floating/bobbing decorative icons or blobs.
- Aggressive parallax that causes motion sickness or obscures copy.
- Fake progress bars or simulated typing animations pretending an LLM is streaming when it isn't.
- Animations exceeding `1s` on functional workspace tasks.
