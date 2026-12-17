# Pedros Order Ahead

Order on your phone at lunchtime, walk to the counter only when your food is ready. No app, no account.

## Submission

- **Live app:** https://pedros-order-ahead-build-challenge.vercel.app
- **Video 1, the app in use (max 5 min):** _add link_
- **Video 2, the code (max 10 min, link both parts if you split it):** _add link(s)_

### Screens

Store 1 is Umhlanga, store 2 is Pinetown. Every staff link has the store in it, and each store has its own PINs.

| Screen | Link | How to choose the store |
|--------|------|-------------------------|
| Customer ordering | [/](https://pedros-order-ahead-build-challenge.vercel.app/) | Tap **Umhlanga** or **Pinetown** on the first page |
| Kitchen screen | [/kitchen/1](https://pedros-order-ahead-build-challenge.vercel.app/kitchen/1) · [/kitchen/2](https://pedros-order-ahead-build-challenge.vercel.app/kitchen/2) | The number in the link. PIN: Umhlanga **1111**, Pinetown **2222** |
| Manager screen | [/manager/1](https://pedros-order-ahead-build-challenge.vercel.app/manager/1) · [/manager/2](https://pedros-order-ahead-build-challenge.vercel.app/manager/2) | The number in the link. PIN: Umhlanga **9111**, Pinetown **9222** |
| Counter TV (extra) | [/board/1](https://pedros-order-ahead-build-challenge.vercel.app/board/1) · [/board/2](https://pedros-order-ahead-build-challenge.vercel.app/board/2) | The number in the link. No PIN (shows order numbers only) |

The staff links are also under **Staff screens** at the bottom of the first page. The manager PIN also opens the kitchen screen; the kitchen PIN does not open the manager screen.

### Run it locally

Needs Python 3.14 (3.13 also works), Node.js 22 and a Postgres database (I use a free Supabase project).

```
# 1. Backend (from the repo root)
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example backend\.env    # then put your real DATABASE_URL in backend\.env
cd backend
alembic upgrade head              # create the tables
python seed_stores.py             # Umhlanga and Pinetown
python seed_menu.py               # the menu from data/pedros_meals.csv
python seed_staff.py              # the demo PINs above
python seed_choices.py            # basting choices for the chicken items
uvicorn app.main:app --reload     # API on http://localhost:8000 (docs at /docs)

# 2. Frontend (second terminal, from the repo root)
cd frontend
npm install
npm run dev                       # open http://localhost:5173
```

### Run the tests

```
cd backend && pytest
```

108 tests run on an in-memory SQLite database, so no setup is needed and your real database is never touched. To run them against Postgres instead (this also runs the test that fires 5 identical orders at the same moment), set `TEST_DATABASE_URL` to an **empty** test database first, e.g. `TEST_DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/pedros_test`.

### What is done

| Requirement | Done / Partly / Not done | Notes |
|-------------|--------------------------|-------|
| Customer ordering and live status | Done | Store → menu in rand → cart → first name + SA mobile → order number → tracking page that updates every 10 s |
| Kitchen screen | Done | Open orders per store, oldest first, one tap moves an order to the next step until collected |
| Manager: menu, sold out, day summary | Done | Edit prices, add items or take them off the menu, sold out per store, end-of-day summary for any date |
| Two stores kept separate | Done | Shared menu and prices; orders, kitchen, sold out, summary and PINs are per store |
| Server-side rules (totals, validation, sold out, no double orders) | Done | Total from database prices; every input validated; sold-out refused; idempotency key + row lock stop double orders |
| Deployed, works on a phone | Done | Vercel Hobby (free) + Supabase (free), one HTTPS link |
| Automated tests | Done | 108 pytest tests (109 on Postgres), one command |
| Nice-to-haves (list) | Partly | Done: counter TV board, "ready" SMS printed to the server console, item choices (a basting for every chicken item: Lemon & Herb, Mild, Hot, Extra Hot), beep on the kitchen screen for new orders. Partly: works on patchy data (timeouts, saved cart, safe retries) but there is no full offline mode |

### Choices I made

- **Staff screens have a 4-digit store PIN, not a login.** The brief says no logins, but with no protection at all anyone could change prices. A PIN per store and role (kitchen / manager) is quick for staff, is not an account, and is checked on the server for every request. PINs are stored as Argon2 hashes, and 5 wrong tries from one IP address lock that store's PIN entry for that IP for 5 minutes. Wrong tries are saved in the database (`pin_attempts`), so the limit holds even when Vercel runs several copies of the app.
- **Customers pay at the counter.** Payments are out of scope, so the tracking page says "pay when you collect".
- **Short order numbers per store (U-001, P-001).** Easy to shout across the counter and to show on the TV. The number counter lives on the store row and is only changed while that row is locked.
- **The tracking link uses a random token, not the order number.** Order numbers are sequential, so U-002 would be easy to guess. The customer's link is `/order/<random UUID>`, and it never shows the mobile number.
- **No websockets: screens check for updates.** Tracking every 10 s, kitchen and TV every 5 s. Simpler, works through patchy mobile data, and it pauses while the tab is hidden to save data.
- **Built for Thandi's patchy data.** Small download (about 90 KB), every request gives up after 10 s with a clear message, the cart is saved on the phone, and if the signal drops after "Place order" a retry reuses the same key so it can't create a second order. The phone also remembers her last 10 orders from the past 24 hours, so she can track more than one.
- **Checkout starts with empty name and number fields.** They are never saved on the phone, so the next person on a shared or borrowed phone can't see them.
- **Status only moves forward, one step at a time** (Received → Cooking → Ready → Collected). The kitchen button sends the status it was showing; if the order already moved (double tap, second tablet) the server refuses instead of skipping a step.
- **Menu and prices are shared; a price change never changes old orders**, because each order line stores the price it was sold at.
- **"Sold out" is per store; "Off menu (all stores)" is for everyone**, because the menu is shared. The screen says so and asks before taking a meal off, pointing to Sold out for "only my store". At closing time the summary lists what is still sold out, with one button to make it all available again.
- **Item choices are free and checked on the server.** A chicken item needs exactly one real basting; the same item with two bastings is two order lines; the basting is saved on the order line and shown in bold on the kitchen ticket.
- **The day summary uses South African time** (midnight to midnight, Africa/Johannesburg), because the database stores times in UTC.
- **Mobile numbers must be South African** (06/07/08 + 8 digits; +27 accepted) and are stored in one format.

### Known issues

- Database migrations are not run by the deploy; I run `alembic upgrade head` against Supabase myself before pushing a change that needs one.
- The free Supabase plan pauses a project after a week with no activity; it needs to be opened in the Supabase dashboard to wake it.
- The PIN lockout is per IP address, so someone using many IP addresses could still make more guesses (5 per IP every 5 minutes). Many wrong PINs sent at exactly the same moment can also slip a few extra guesses in before the lockout starts (9 instead of 5 in my stress test), because they are all checked before any of them is recorded.
- The demo PINs are in this README on purpose so reviewers can get in. A real store would set its own with `python seed_staff.py <Store> <KITCHEN|MANAGER> <PIN>`.
- Any store manager can edit the shared menu (prices, adding items, taking items off), which changes it for both stores, as the brief's shared menu requires.
- Bastings are set by `seed_choices.py`; the manager screen can't edit them yet.
- No rate limit on placing orders.
- No full offline mode (no service worker).

### Declaration

I confirm that no other person wrote code or prompts for this, that all my AI chats are saved in `.logs/ai/` and summarised in AI_LOG.md, and that I can explain every part of this code.

**Name: Vishay Rajcoomar**  &nbsp;&nbsp; **Date: 18/12/26**

---

## About the app

### How it is built

- **Backend:** Python, FastAPI, SQLAlchemy 2, Alembic migrations, Pydantic validation, PostgreSQL (Supabase).
- **Frontend:** React 19 + Vite, React Router, plain CSS. No UI library, to keep the download small.
- **Hosting:** Vercel (free Hobby plan) in the Dublin region, next to the Supabase database in Ireland, as one project with two services (`vercel.json`): `web` is the React app built by Vite, and `api` is FastAPI (entry point `index.py`). Requests to `/api/...` go to `api`; every other address goes to `web`, which answers page addresses like `/kitchen/1` with `index.html`. Both are on the same domain, so there is no CORS setup. The database password is a Vercel environment variable, never in the repo.

### Project layout

```
backend/
  app/
    main.py            FastAPI app and routers (can also serve the React build locally)
    api/               Routes: stores, menu, orders, kitchen, manager, staff PIN check
      deps.py          PIN check for the staff routes (per store)
    services/          The rules: order_service (totals, sold out, double orders),
                       kitchen_service (status changes), manager_service (menu, summary)
    models/            Database tables (SQLAlchemy)
    schemas/           Request/response shapes and input validation (Pydantic)
    core/              Settings, PIN hashing and lockout
  migrations/          Alembic database migrations
  tests/               pytest tests
  seed_*.py            Load the stores, menu, demo PINs and bastings
frontend/
  src/pages/           Home, StoreMenu, TrackOrder, Kitchen, Manager, Board
  src/api.js           Every call to the backend (timeouts, readable errors)
  src/storage.js       What is saved on the phone (cart, retry key, recent orders, PINs per tab)
index.py, vercel.json  Deployment (Vercel)
```

### Where the important rules live

| Rule | Where |
|------|-------|
| Order total from database prices | `backend/app/services/order_service.py`, `create_order` step 7 |
| Refuse sold-out items | same function, step 6–7 (availability rows are locked while the order is made) |
| No double orders | `create_order` steps 1–2 (store row lock + idempotency key), plus the unique constraint on `orders.idempotency_key` |
| Keep stores apart | Every staff URL has `{store_id}`; `api/deps.py` checks the PIN against that store only; every query filters on `store_id` |
| Input validation | `backend/app/schemas/` |
| Status can only move forward | `backend/app/services/kitchen_service.py`, `advance_order` |
