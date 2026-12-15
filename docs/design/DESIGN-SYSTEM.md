# UTS AgriFlow Design System

**Status:** Phase 1 PR-B frontend foundation (implemented and tested locally; browser visual QA against a running backend is pending PR-A integration).
**Source of truth:** CSS custom properties in `apps/frontend/app/globals.css`, mapped to Tailwind utilities in `apps/frontend/tailwind.config.ts`. Components must use the semantic utilities below and must not introduce scattered hex colours.

## 1. Principles

- Restrained agricultural technology identity: clarity, trust and legibility over decoration.
- No excessive gradients, decorative effects or generic dashboard styling.
- No fabricated statistics or placeholder data presented as live information.
- Backend remains the authority for authentication, membership and permissions; frontend checks control navigation and presentation only.

## 2. Colour tokens

Approved brand palette (ADR-0011 direction, Phase 1 decisions):

| Token | CSS variable | Hex | Primary usage |
|---|---|---|---|
| Forest | `--color-forest` | `#174B35` | Brand, headings, navigation emphasis |
| Forest dark | `--color-forest-dark` | `#0E3524` | Deep brand surfaces |
| Field | `--color-field` | `#287A50` | Primary actions, active states, focus ring |
| Field dark | `--color-field-dark` | `#1E6440` | Primary hover, links on light surfaces |
| Field light | `--color-field-light` | `#E3F0E8` | Selected navigation, subtle fills |
| Harvest gold | `--color-gold` | `#D9A52E` | Agricultural accent (dark text variant `#8A6414` for legibility) |
| Gold dark | `--color-gold-dark` | `#8A6414` | Accent text on light surfaces |
| Maize | `--color-maize` | `#F1D78A` | Secondary highlights, badge fills |
| Background | `--color-background` | `#F5F7F2` | Application background |
| Surface | `--color-surface` | `#FFFFFF` | Cards and panels |
| Ink | `--color-ink` | `#202B24` | Primary text |
| Muted | `--color-muted` | `#738075` | De-emphasised meta text, placeholders, disabled states only |
| Ink soft | `--color-ink-soft` | `#55645A` | Secondary body text |
| Border | `--color-border` | `#DCE3DA` | Card and control borders |

Implementation note: colours are stored in `globals.css` as RGB triples (for example `--color-field: 40 122 80;`) and referenced as `rgb(var(--color-field) / <alpha-value>)` in the Tailwind config, so opacity modifiers such as `bg-field/60` compile to valid CSS. The hex values above are the canonical brand values.

Contrast note: approved muted text `#738075` does not meet WCAG AA contrast for small body text on the natural background. It is retained for large/de-emphasised meta text, placeholders and disabled states. Secondary body text uses ink-soft `#55645A`, which passes AA on the application background. Brand field green `#287A50` is used for actions with white text and for focus indicators.

### Semantic state tokens

| State | Foreground token | Hex | Background token | Hex |
|---|---|---|---|---|
| Success | `success` | `#14663C` | `success-bg` | `#E7F4EC` |
| Warning | `warning` | `#7A5500` | `warning-bg` | `#FCF3D9` |
| Danger | `danger` | `#B42318` | `danger-bg` | `#FEF3F1` |
| Information | `info` | `#175CD3` | `info-bg` | `#EFF8FF` |

Semantic colours are always paired foreground/background tokens and are never used as the sole carrier of meaning: alerts also use text labels and, for errors, `role="alert"`.

## 3. Typography, spacing, radii and shadows

- Font stack: system sans (`ui-sans-serif, system-ui, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif`) via the Tailwind `font-sans` token. No webfont dependency is introduced in PR-B.
- Page titles: `PageHeader` renders a single `h1` at 2xl bold; body copy is `text-sm`/`text-base`; secondary text uses `inksoft`.
- Spacing follows the Tailwind 4px-based scale; page content is capped at `max-w-5xl` inside the workspace shell.
- Radii: controls `rounded-lg` (8px), cards `rounded-xl` (12px), badges fully rounded.
- Shadows: `shadow-card` for panels and `shadow-popover` for overlays, defined centrally in the Tailwind config.
- Focus: `:focus-visible` outline in field green on buttons/links; inputs use a 2px field-colour ring. Focus indicators must remain visible on all surfaces.

## 4. Reusable components

All components are typed React components in `apps/frontend/components/ui/` unless noted. They support disabled and loading states where applicable, keyboard operation through native elements, and accessible labels.

| Component | Purpose | Key behaviour |
|---|---|---|
| `Button` | Primary/secondary/ghost/danger actions | `type="button"` by default, `loading` disables and sets `aria-busy`, sizes `sm`/`md` |
| `Input` | Text fields | `invalid` prop applies danger border and `aria-invalid` |
| `PasswordInput` | Password entry with visibility toggle | Native `type` switch, toggle exposes `aria-pressed` and a text label |
| `FormField` | Label + control + hint/error wiring | Clones the single control and wires `id`, `aria-describedby` (hint and error) and `aria-invalid`; error uses `role="alert"` |
| `Alert` | Inline feedback | `info/success/warning/error`; errors use `role="alert"`, others `role="status"` |
| `Card` | Surface panel | Border, surface fill and card shadow |
| `Badge` | Status labels | Semantic tones (`forest`, `gold`, `success`, `warning`, `danger`, `info`, `neutral`) |
| `LoadingState` | Async placeholders | `role="status"`, `aria-live="polite"`, spinner is `aria-hidden` |
| `EmptyState` | Empty collections | Dashed panel with optional action |
| `PageHeader` | Page title block | Eyebrow, title, description, actions |
| `AppShell` (`components/layout/`) | Authenticated workspace frame | Desktop sidebar, mobile disclosure navigation, header with organisation switcher and sign-out; future modules rendered as disabled "Planned" items |
| `OrganisationSwitcher` (`components/layout/`) | Active organisation selection | Loads the caller's organisations, asks the backend to switch, leaves context unchanged on refusal |
| `AuthShell` (`components/layout/`) | Unauthenticated page frame | Centred brand and card for auth flows |

`FormField` clones its child and passes an `invalid` prop in addition to ARIA attributes; it is therefore intended for `Input`/`PasswordInput` children.

## 5. Layout and navigation

- Workspace layout (`/app/*`): 260px sidebar on desktop (`lg` breakpoint) containing brand, organisation switcher and navigation; top header with signed-in identity, email-verification badge when applicable, and sign-out.
- Mobile: sidebar collapses behind a "Menu" disclosure button (`aria-expanded`, `aria-controls`); navigation and switcher render in the expanded panel.
- Future modules (marketplace, procurement, inventory/warehousing, logistics, finance) appear as disabled, clearly labelled "Planned" navigation items. They are not presented as functional and contain no placeholder data.
- Individual identity and organisation membership are visually distinct: the header identifies the signed-in individual, while the switcher and organisation pages identify memberships and roles.

## 6. Forms and feedback

- Client validation (`lib/validation.ts`) is advisory and mirrors the backend policy at a basic level (required, email shape, minimum password length, confirmation match). The Django backend remains authoritative, and field errors returned by the API are surfaced through `ApiError.fieldMessage()`.
- Password-reset request feedback is enumeration-safe: the same confirmation is shown whether or not an account exists, matching the backend response.
- Submit buttons expose loading/disabled states; forms use `noValidate` so the shared validation and server-error presentation paths are exercised consistently.

## 7. API integration and authentication architecture (same-origin)

- Browser code calls only same-origin paths under `/api/v1/` (centralised in `lib/api.ts`, typed wrappers in `services/auth.ts` and `services/organisations.ts`, contract types in `lib/types.ts`).
- Authentication is the Django session cookie (`HttpOnly`). No bearer tokens are read, stored or sent, and `localStorage`/`sessionStorage` are never used for credentials.
- Requests use `credentials: "same-origin"`. Unsafe methods first ensure the `csrftoken` cookie exists via `GET /api/v1/auth/csrf` (backend responds `204` and sets the cookie), then send its value as the `X-CSRFToken` header.
- Errors are normalised to `ApiError { status, detail, fieldErrors }`. The backend returns `403` for anonymous DRF requests and `401` for incorrect credentials; the auth provider treats both as signed-out for session probing, and route guards redirect anonymous users from protected paths to `/login?next=...`.
- Development: `apps/frontend/next.config.mjs` rewrites `/api/v1/:path*` to `${API_ORIGIN}/api/v1/:path*` (default `http://localhost:8000`). Run Django on that origin for end-to-end flows.
- Production requirement: a reverse proxy in front of the deployment MUST serve the frontend and route `/api/v1/` to Django from the same origin, so the session and CSRF cookies remain first-party. Cross-origin cookie workarounds must not be introduced.

## 8. Responsive behaviour

- Auth pages: single centred column, max width `md`, full padding on small screens.
- Workspace: single-column content with stacked cards on mobile; two-column organisation grid at `sm`; sidebar layout at `lg`.
- Organisation forms stack on mobile and sit side-by-side at `lg`.
- Navigation collapse behaviour is covered at the logic level (guard decisions) and by component markup (`aria-expanded` disclosure); device/browser visual QA is deferred to PR-A integration (see handoff).

## 9. Governance

- Change colour values only in `globals.css` (`:root`); add Tailwind mappings in `tailwind.config.ts` if a new token is required. Do not scatter hex values in components or pages.
- New dependencies require compatibility and licence review before adoption. PR-B adds no runtime dependencies.
- Frontend permission or membership display logic is presentation only. Every organisation-scoped operation is authorised by the Django backend and PostgreSQL RLS.
- Known deferred verification: end-to-end browser testing against the PR-A backend, screen-reader testing, and visual regression checks. These are tracked in `docs/development/handoffs/PHASE1-PR-B-CONTINUITY-HANDOFF.md`.
