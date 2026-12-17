# Denim Dot — Implementation Plan

Source designs: `docs/Denim Dot Store.html` (storefront) and `docs/Denim Dot Admin.html` (admin).
Stack: Django 5.2 + DRF + Celery + Postgres + Redis (API), Next.js App Router (storefront and admin as two apps).

Status key: ✅ done · 🔄 in progress · ⬜ not started

## Working agreements

- Branches: `main` (stable) ← `develop` ← `feature/*`. One PR per slice into `develop`.
- Prices are whole rupees (integers). The server decides all prices, discounts and shipping. The frontend only displays them.
- Stock is tracked per product × waist × length cell. Stock is locked when an order is placed. There is no cart hold at launch.
- New COD orders start as **To confirm**. Staff call the customer before dispatch.
- Admin users are created in Django Admin. They sign in with **email + one-time code**, not a password.
- Every phase ends with tests passing and a short demo of what works.

## Phase 0 — Foundations ✅

- ✅ `catalog` app: departments, categories, size systems, fits, washes, products, images, per-size stock.
- ✅ Public catalog API (`/api/v1/catalog/`): lists, filters (including in-stock waist × length), search, ordering, pagination, product detail with size availability.
- ✅ Repo layout and branching (`main`, `develop`, feature branches). Pillow added to dependencies.

## Phase 1 — Staff authentication and catalog management API 🔄

Goal: staff can sign in and manage the catalog through an API the admin app will use.

1. 🔄 **Email OTP login** for staff (`/api/v1/users/otp/request/`, `/verify/`)
   - Only active staff users can sign in. Staff are added in Django Admin.
   - The code is 6 digits, expires in 10 minutes, allows 5 attempts and a 60-second resend wait. Only a hash is stored.
   - The response is the same whether or not the email exists.
   - Returns JWT access and refresh tokens.
2. ⬜ **Roles and permissions:** Owner (everything), Manager (orders, catalog, content), Staff (orders and stock only). Enforce with DRF permission classes.
3. ⬜ **Admin catalog API** (staff only): create, edit and delete products, categories, departments, fits, washes and size systems.
4. ⬜ **Stock grid API:** read and update the W × L matrix in one call, plus "+N to every size".
5. ⬜ **Image uploads:** validate type and size, then generate WebP/AVIF sizes in Celery. Store in S3.
6. ⬜ **Product SEO fields** and template fallback (`{name} – {wash}`), with a uniqueness check on generated titles.

Done when: a staff member can request a code, sign in, create a product with photos and fill its stock grid, and the public API shows it.

## Phase 2 — Cart pricing, checkout and orders ⬜

Goal: a guest can place a COD order, and staff can process it.

1. **Pricing engine:** bundle tiers (10% / 14% / 20%), coupons (type, value, minimum spend, usage count), flat shipping and the free-shipping threshold. The cart response includes progress toward the next tier and toward free shipping.
2. **Cart API:** stateless validation of lines (product, waist, length, quantity) against live stock and price.
3. **Guest checkout:** name, phone (normalised Pakistani format), city, area, address, notes. Creates the order in one transaction with row locks, so the last W32 × L32 cannot be sold twice. Rate limits and basic abuse checks on the endpoint.
4. **Order model and states:** To confirm → Confirmed → Dispatched → Delivered, plus Cancelled and Returned. Courier name and tracking number. Status history with who changed it and when.
5. **Customers:** grouped by phone number, with order count, spend, returns and usual size.
6. **Public tracking:** order number + phone returns status and timeline only.
7. **Admin orders API:** list with status tabs and filters (status, city, date), detail, mark confirmed, book or record courier, dispatch, deliver, cancel, log return. Returns put stock back.
8. **Dashboard numbers:** to confirm, ready to ship, COD in transit, delivered this week, 14-day sales, low-stock styles.

Done when: a test order goes from checkout to delivered and stock moves correctly at each step, including cancellation and return.

## Phase 3 — Storefront (Next.js) ⬜

Goal: the public store from the design, fast and indexable.

1. **App setup:** Next.js App Router, TypeScript, generated API types (OpenAPI → TypeScript), design tokens from the design (denim blue, copper, stitched borders, Inter).
2. **Pages:** home, category / fit / wash listing, product page, cart, checkout, order confirmation, track order, search, static pages (about, size guide, FAQ, contact).
3. **Rendering:** server components with ISR. Django calls a revalidate webhook when a product, stock or content changes. Client components only for cart, size picker, filters and checkout.
4. **Size picker:** unavailable W × L combinations are crossed out and explained.
5. **Product page:** a real image gallery with zoom (replaces the single illustration).
6. **Cart and checkout:** free-shipping progress bar, bundle progress, COD summary.
7. **Images:** `next/image` with fixed dimensions from the CDN.
8. **Mobile first:** every page tested at 360 px width.

Done when: a customer can browse, pick a size, order and track on a phone, and Lighthouse mobile is above 90 for performance on the home and product pages.

## Phase 4 — Admin app (Next.js) ⬜

Goal: the admin from the design, using the Phase 1 and 2 APIs.

1. Login with email + code, session handling, role-based menu.
2. Dashboard with the setup guide, KPI cards, sales chart and low-stock list.
3. Orders: status tabs, detail panel, bulk actions (confirm, book courier), city and date filters.
4. Products: editor with photos, pricing, attributes, Google preview and the W × L stock grid.
5. Inventory grid, categories, departments, fits, washes and size systems.
6. Customers, discounts (coupons and bundle tiers), staff list.
7. Settings: store details, shipping, return window.

Done when: the owner can run daily operations without opening Django Admin.

## Phase 5 — Content and SEO ⬜

1. Homepage editor (hero, pick of the week, announcement bar, section order) and navigation menu editor.
2. Pages editor (about, FAQ, returns, contact) and SEO per page with a live Google preview.
3. SEO output in Next.js: `generateMetadata` from the templates, JSON-LD (Product, Offer, AggregateRating, Breadcrumb), sitemap, robots, canonical tags, Open Graph share image. Filter combinations are `noindex`.
4. Indexable landing pages for each fit and wash.
5. Google Merchant Center product feed.

## Phase 6 — Integrations ⬜

1. **Couriers:** Leopards, TCS or the first chosen courier. Booking, tracking and COD reconciliation.
2. **Notifications:** SMS and WhatsApp order messages (`wa.me` links first, Business API templates later).
3. **Google reviews:** manual import or curated reviews first. Full sync needs Business Profile API approval.
4. **Analytics and ads:** GA4, Meta Pixel and Conversions API.
5. **Payment gateway** behind an abstraction (Safepay, JazzCash or Easypaisa) when needed.

## Phase 7 — Launch hardening ⬜

1. Cloudflare in front of both apps, edge caching for anonymous pages, security headers, CORS and CSRF settings.
2. Postgres tuning and indexes from real query plans, Redis caching for hot reads.
3. Monitoring (Sentry, uptime checks), structured logs, database backups and a restore drill.
4. Load test of the catalog and checkout paths.
5. Accessibility pass (contrast, keyboard use) and a security review.
6. Production deployment through Docker Compose and Traefik, with a rollback procedure.

## Design issues and where they are resolved

| Issue from design review | Resolved in |
|---|---|
| Illustrations instead of real photos | Phase 3 (gallery and image pipeline). Real photography needed from the business |
| Free-shipping threshold not shown in cart | Phase 2 (pricing) and Phase 3 (cart) |
| "Reserved for 60 minutes" claim | Remove from the cart copy. Stock is locked at order time (Phase 2) |
| Fake COD orders | Phase 2 (To confirm status, rate limits). OTP at checkout can be added later |
| Low-stock KPI counts every cell | Phase 2 (dashboard counts styles with a problem) |
| Admin orders panel cramped on laptops, no bulk actions | Phase 4 |
| Product SEO titles may repeat | Phase 1 (uniqueness check) |
| Missing screens: login, 404, errors, returns flow | Phases 2, 3 and 4 |
| Mobile and accessibility not reviewed | Phases 3 and 7 |

## Open decisions

1. First courier (Leopards, TCS, Trax or PostEx)?
2. Launch catalogue size and who does the photography?
3. Hosting: Vercel for Next.js, or self-hosted with Docker and Traefik?
4. Who needs which role (Owner, Manager, Staff)?
