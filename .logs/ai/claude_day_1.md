# Starting a challenge project

## Human

i am working on a challenge. Tell me how i should start this project and give me a step by step on what i need to do to complete it

## Assistant

# How to approach the Pedros challenge

The brief rewards understanding over volume, so build a small app that works end to end and that you can explain line by line, then add extras only if time is left.

## Step 0: Set up your process (30 minutes, before any code)

1. Create a **public GitHub repo** and commit early. Don't squash or force-push.
2. Create the folder `.logs/ai/` and the files `AI_LOG.md` and `README.md` straight away. Fill them in as you go rather than at the end.
3. Decide your AI workflow: export every AI chat into `.logs/ai/` after each session (in Claude Code, use `/export`). Never edit the exports, and never paste secrets into a chat.
4. Keep a running note of **three times AI got something wrong**. You need these for `AI_LOG.md` and for video 2, and they're easy to forget later.
5. Write a one-page plan first (data model, API list, screens). The brief explicitly scores "you plan first".

## Step 1: Make your key decisions

Write these in the README, because you'll mention them in the videos.

| Decision | Suggested choice | Why |
|---|---|---|
| Stack | FastAPI + React (Vite) + PostgreSQL | Matches their preferred stack |
| Database | Free Postgres (Neon or Supabase) | Free hosts often wipe local disks, so SQLite files can vanish |
| Hosting | One Render web service where FastAPI also serves the built React files | One URL, HTTPS included, no CORS headaches |
| Live updates | Polling every 5–10 seconds | Simple and reliable on patchy data, and easier to explain than websockets |
| Money | Integer cents in the database, formatted as rand in the UI | Avoids floating-point errors |
| Order numbers | Per store, per day, e.g. `U-042` | Short and readable at a counter |
| Staff access | Open URLs like `/umhlanga/kitchen` (no login, as the brief says), optionally with an unguessable staff link | Explain the trade-off in your video |
| Customer tracking | Look up orders by a random public token, not a sequential ID | Stops strangers from browsing other people's orders and phone numbers |

Note that free Render services sleep after inactivity, so the first load can be slow. Open the app shortly before the reviewers might, or mention it in the README.

## Step 2: Design the data model

- **stores**: id, slug, name
- **menu_items**: id, name, description, price_cents, category, active (shared across stores)
- **store_item_status**: store_id, item_id, sold_out (this makes sold-out per store)
- **orders**: id, store_id, order_number, public_token, customer_first_name, phone, status, total_cents, **idempotency_key (unique)**, created_at
- **order_items**: order_id, item_id, name snapshot, unit_price_cents snapshot, quantity

Statuses: `placed → preparing → ready → collected`. Allow only forward moves, and consider a `cancelled` status.

## Step 3: Build the backend first (Day 1)

1. Project layout: `backend/app/` (routes, models, schemas, services), `backend/tests/`, `frontend/`.
2. Set up the database with migrations (Alembic) or at least a clean seed script.
3. Seed two stores and a made-up or public menu in rand.
4. Build the endpoints, always scoping by store:
   - `GET /api/stores`
   - `GET /api/stores/{slug}/menu` (shared menu plus that store's sold-out flags)
   - `POST /api/stores/{slug}/orders`
   - `GET /api/orders/{token}` (customer tracking)
   - `GET /api/stores/{slug}/orders` (open orders, for the kitchen)
   - `PATCH /api/stores/{slug}/orders/{id}/status`
   - Manager: edit item and price, toggle sold-out, and `GET .../summary`
5. Put the critical rules **on the server**, in one clearly named service function:
   - Ignore any prices the browser sends and look them up in the database.
   - Reject unknown items, sold-out items, quantities below 1 or above a sensible cap, an empty cart, an invalid name, and an invalid SA mobile number.
   - Compute the total from database prices.
   - Handle double taps: the client generates a UUID per checkout, and the database's unique constraint returns the existing order instead of creating a second one. Also handle the race where two requests arrive at the same moment.
   - Make sure a store's endpoints can never read or modify another store's orders (check `store_id` on every query, including status changes).
   - Validate status transitions.
6. Write tests as you build each rule, not at the end.

## Step 4: Write the tests (alongside Day 1, polish Day 2)

Use pytest, runnable with one command. Cover the rules the brief names:

- Totals come from database prices and tampered client prices are ignored.
- Sold-out items are refused, and sold-out is per store.
- Invalid input is rejected (phone, name, quantity, empty cart).
- A double submit with the same key creates one order.
- Store A cannot see or change store B's orders.
- Invalid status transitions are refused.
- The end-of-day summary adds up correctly.

## Step 5: Build the frontend (Day 2)

Build in this order and get each screen working before the next:

1. **Customer (Thandi)**: mobile-first and light, with big tap targets, choosing a store, menu, cart, then name and number, then a confirmation screen with the order number and a status page that polls. Disable the button while submitting. Show friendly errors and a sensible message when the connection drops. Keep it light for patchy data (no heavy images or libraries).
2. **Kitchen (Sipho)**: tablet layout with large cards in oldest-first order, minimal text, and one big button per order to advance it ("Start", "Ready", "Collected"). Poll automatically.
3. **Manager (Priya)**: menu and price editing, sold-out toggles, and an end-of-day summary (orders, revenue, top items).

## Step 6: Deploy early (end of Day 2, not Day 3)

1. Create the free Postgres database and set the connection string as an environment variable.
2. Build the frontend and have FastAPI serve it.
3. Deploy to Render, seed the database, and test the live link on your actual phone.
4. Don't commit secrets. Use environment variables and a `.env.example`.

## Step 7: Harden and polish (Day 3 morning)

- Try to break your own app: weird characters, huge numbers, repeated taps, using store A's order ID on store B's URL.
- Test on a phone-sized screen and a tablet.
- Review every AI-written piece as if a stranger wrote it. This is where you collect your "AI was wrong" examples.
- Only now consider a nice-to-have, such as a TV collection board (an easy win since it's just a read-only polling page) or a console-printed "order is ready" message.

## Step 8: Finish documentation and videos (Day 3 afternoon)

1. Complete `README.md`: the live link, both video links, how to open each screen for each store, how to run the app and tests, and what's done and not done.
2. Complete `AI_LOG.md` so it matches your saved chats.
3. Check `.logs/ai/` and the repo for passwords or API keys.
4. **Video 1 (max 5 minutes):** Thandi on a phone-sized screen, then Sipho, then Priya. Show an order going from placed to collected, show the two stores staying separate, and explain your choices for each person.
5. **Video 2 (max 10 minutes):** the project layout, where the total is calculated, how store data is separated, how double orders are stopped, and your tests. Point out one piece of AI-written code and explain it, then describe one time AI was wrong and what you'd improve with another day.
6. Push, email the repo link to suhailh@pedroschicken.co.za before the deadline, and keep the app live afterwards.

## Time budget

| Day | Focus |
|---|---|
| 1 | Plan, data model, backend, tests for core rules |
| 2 | All three screens, deploy to the live link |
| 3 | Break-testing, polish, extras if any, docs, AI log, videos, submit |

## Tips

- **Understanding is the pass condition.** If you can't explain a line, simplify it or rewrite it yourself.
- **Prompt AI in small pieces.** Asking for one endpoint at a time and reading the result teaches you more than generating the whole app.
- **Cut scope before cutting quality.** A working, tested core beats half-finished extras.

If you'd like, I can help with the next step, such as drafting the database schema, the order-creation service with the double-tap protection, or a folder structure. Tell me which, and I'll keep it at a level you can read and explain.

## Human

okay i set up the github. lets start with day 1. tell me an overview of what i am building. what do i need to learn, what information and tutorials do i need to watch and where do i begin

## Assistant

# Day 1 overview

## What you're building today

By tonight you want a **working backend with no frontend**. You'll test it with a browser tool (FastAPI gives you one for free at `/docs`) and with automated tests.

Here is the whole system in one picture:

```
Phone (Thandi)  ─┐
Tablet (Sipho)  ─┼──►  FastAPI server  ──►  PostgreSQL
Laptop (Priya)  ─┘     (rules live here)     (data lives here)
```

The browser only *asks*. The server *decides*. Every rule the brief lists (totals, validation, sold-out, double taps, store separation) lives in the server. That's why Day 1 is the most important day.

## What you need to learn

You don't need to master anything. You need enough to read and explain every line. In priority order:

| # | Topic | Why you need it | Depth |
|---|---|---|---|
| 1 | **How HTTP APIs work** (GET/POST/PATCH, status codes like 200, 201, 400, 404, 409, 422, JSON) | Everything is built on this | Basic concepts |
| 2 | **FastAPI** (routes, path parameters, request bodies, dependencies) | Your web framework | The official tutorial, core parts |
| 3 | **Pydantic** (validation of incoming data) | This is how you "validate every input" | Comes with FastAPI tutorial |
| 4 | **SQLAlchemy 2.0** (models, sessions, queries, relationships) | Talks to your database | Core ORM basics |
| 5 | **SQL basics** (tables, primary and foreign keys, unique constraints, transactions) | You must understand what your ORM generates, especially the unique constraint that stops double orders | Concepts, not advanced queries |
| 6 | **pytest** (fixtures, test client) | Required tests that run with one command | Basics |
| 7 | **Alembic** (migrations) | Optional today. A seed script is fine if you're short on time | Skim |

## Where to learn each one

I can't verify live links from memory, so search for these exact names. Official docs are the most reliable and are free.

- **FastAPI**: the official docs "Tutorial - User Guide" at fastapi.tiangolo.com. Read these sections in order: First Steps, Path Parameters, Query Parameters, Request Body, Query Parameters and String Validations, Handling Errors, SQL (Relational) Databases, Bigger Applications, Testing.
- **Pydantic**: the "Concepts" pages on models, validators and field constraints at docs.pydantic.dev.
- **SQLAlchemy**: the official "SQLAlchemy 2.0 Unified Tutorial" at docs.sqlalchemy.org. Focus on the engine, session, ORM mapped classes, `select()`, and relationships. Skip the Core-only sections.
- **SQL basics**: search YouTube for "SQL tutorial for beginners" (freeCodeCamp has long ones, and you only need the sections on tables, keys, constraints and transactions), or use sqlbolt.com for quick interactive practice.
- **pytest**: the "Get Started" page at docs.pytest.org, plus the FastAPI "Testing" page for `TestClient`.
- **Postgres**: the Neon or Supabase quickstart for creating a free database and getting a connection string.

On YouTube, searching "FastAPI crash course" and "SQLAlchemy 2.0 tutorial" will give you plenty of options. Pick recent ones (2024 or later), because older videos use outdated SQLAlchemy syntax.

## Suggested time split for today

| Time | Activity |
|---|---|
| 1.5 h | Learn: FastAPI tutorial basics and Pydantic |
| 1 h | Learn: SQLAlchemy and SQL concepts (keys, unique constraints, transactions) |
| 0.5 h | Write the one-page plan (data model, endpoints) in your repo |
| 1 h | Set up project, database and seed data |
| 3 h | Build endpoints one at a time, with a test for each rule |
| 0.5 h | Commit, push, export AI chats, update AI_LOG.md |

Learn and build in alternation instead of finishing all the learning first. Learn "request bodies" in FastAPI, then immediately build the menu endpoint with what you learned.

## Where to begin: your first 5 actions

1. **Install the tools**: Python 3.12 or newer, Git, a code editor, and Postgres access (use a free Neon database, or Postgres locally for now).
2. **Create the project skeleton**:
   ```
   pedros-order-ahead/
   ├── backend/
   │   ├── app/
   │   └── tests/
   ├── frontend/        (empty for now)
   ├── .logs/ai/
   ├── AI_LOG.md
   └── README.md
   ```
3. **Make a virtual environment** and install `fastapi`, `uvicorn`, `sqlalchemy`, `psycopg` (Postgres driver), `pydantic`, `pytest`, and `httpx` (needed by the test client).
4. **Get "hello world" running**: one FastAPI route that returns JSON, then open `/docs` in your browser. This confirms your setup works.
5. **Write your plan file** (`PLAN.md`) with the tables and endpoints from the previous message, in your own words.

## A rule for using AI today

Use AI as a tutor first and a code generator second. Good prompts for you:

- "Explain what a unique constraint does and how it can stop duplicate orders."
- "Write the `menu_items` SQLAlchemy model, and explain each line."
- "Review this function for missing validation and edge cases."

Then **type or rewrite** the key parts yourself. You'll be asked to explain them on camera, and the AI mistakes you catch are worth 20% of the score. Remember to export each chat into `.logs/ai/` at the end of every session.

## Checkpoint for end of Day 1

You're on track if you can say yes to these:

- [ ] I can start the server and see `/docs`
- [ ] The database has two stores and a seeded menu
- [ ] I can place an order through `/docs` and the total comes from the database
- [ ] Sold-out items and bad input are refused
- [ ] Sending the same order twice creates only one order
- [ ] I have pytest tests for those rules, and one command runs them
- [ ] Everything is committed and pushed, with AI chats saved

If you're behind, drop the manager endpoints until Day 2. The order-creation flow is the heart of the project.

Shall we start with step 1, setting up the project skeleton and the "hello world" check? I can walk you through the commands one at a time, and explain what each one does.

## Human

write out the full plan. from start to finish

## Assistant

# Pedros Order-Ahead: Full Plan (Start to Finish)

You can paste this straight into `PLAN.md` in your repo. Tick the boxes as you go.

---

## 1. Goal and scope

**Build:** a mobile-friendly order-ahead web app for two stores (Umhlanga, Pinetown) with three screens: customer, kitchen, manager.

**Pass conditions:** a working live HTTPS link, saved AI chats, and videos that show you understand your code.

**Out of scope:** payments, customer accounts, delivery, native apps.

**Nice to have (only after everything works):** TV collection board, item options (e.g. basting), console-printed "order ready" SMS, offline-friendly pages.

---

## 2. Key decisions (explain these in your videos)

| Area | Decision | Reason |
|---|---|---|
| Backend | Python, FastAPI, SQLAlchemy 2.0, Pydantic | Team's stack, built-in validation |
| Frontend | React (Vite), plain CSS | Team's stack, light for patchy data |
| Database | Free Postgres (Neon or Supabase) | Real database, survives host restarts |
| Hosting | One Render web service: FastAPI serves the built React app | One HTTPS URL, no CORS issues |
| Updates | Polling every 5-10 s | Simple, reliable on bad connections |
| Money | Integer cents, formatted as rand in the UI | No floating-point errors |
| Order number | Per store, per day: `U-001`, `P-001` | Short and readable at a counter |
| Customer tracking | Random public token in the URL | Strangers can't guess other orders |
| Double-tap protection | Client UUID + database unique constraint | Works even under race conditions |
| Time zone | Africa/Johannesburg for "today" | Correct end-of-day summaries |
| Staff access | No logins; store-specific URLs (optionally with a secret token in the link) | Matches the brief; state the trade-off |

---

## 3. Repo layout

```
pedros-order-ahead/
├── backend/
│   ├── app/
│   │   ├── main.py          # app creation, router wiring, serves frontend
│   │   ├── config.py        # env vars
│   │   ├── db.py            # engine, session
│   │   ├── models.py        # SQLAlchemy tables
│   │   ├── schemas.py       # Pydantic request/response models
│   │   ├── services/
│   │   │   └── orders.py    # ALL order rules live here
│   │   ├── routers/         # stores, orders, kitchen, manager
│   │   └── seed.py
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/                # React (Vite)
├── .logs/ai/                # exported AI chats, unedited
├── AI_LOG.md
├── PLAN.md
└── README.md
```

---

## 4. Data model

| Table | Columns | Notes |
|---|---|---|
| `stores` | id, slug, name | Seed: `umhlanga`, `pinetown` |
| `menu_items` | id, name, description, price_cents, category, active | Shared by both stores |
| `store_item_status` | store_id, item_id, sold_out | PK (store_id, item_id); sold-out per store |
| `orders` | id, store_id, order_number, public_token, first_name, phone, status, total_cents, idempotency_key, created_at, updated_at | Unique (store_id, idempotency_key); unique public_token; unique (store_id, order_number) |
| `order_items` | id, order_id, item_id, name_snapshot, unit_price_cents, quantity | Snapshots keep old orders correct if prices change later |

**Statuses:** `placed → preparing → ready → collected` (optionally `cancelled` from placed or preparing). Only forward moves allowed.

---

## 5. API design

**Customer**
- `GET /api/stores`
- `GET /api/stores/{slug}/menu` (shared menu plus that store's sold-out flags)
- `POST /api/stores/{slug}/orders` (body: first_name, phone, items [{item_id, quantity}], idempotency_key)
- `GET /api/orders/{public_token}` (status, items, total)

**Kitchen**
- `GET /api/stores/{slug}/orders?open=true` (oldest first)
- `PATCH /api/stores/{slug}/orders/{id}/status`

**Manager**
- `GET /api/menu` / `POST` / `PATCH /api/menu/{id}` (name, price, active)
- `PATCH /api/stores/{slug}/items/{item_id}/sold-out`
- `GET /api/stores/{slug}/summary?date=YYYY-MM-DD`

**Rule for every store-scoped query:** filter by `store_id` from the URL slug, including status changes. An order ID from store A used on store B's URL must return 404.

---

## 6. Server-side rules (in `services/orders.py`)

1. Ignore any price sent by the browser; read prices from the database.
2. Reject: empty cart, unknown or inactive item, sold-out item at that store, quantity under 1 or over a cap (e.g. 20), too many line items, invalid first name (length and characters), invalid SA mobile number (normalise to `+27…`).
3. Merge duplicate lines for the same item.
4. Calculate the total from database prices in cents.
5. Do the whole create inside one transaction.
6. Double tap: if `(store_id, idempotency_key)` already exists, return the existing order. If two simultaneous requests collide on the unique constraint, catch the error and return the existing order.
7. Generate the order number safely under concurrency (retry on unique-constraint conflict, or use a per-store-per-day counter row with a lock).
8. Validate status transitions; reject skips and backward moves with a clear 409.
9. Store only what's needed for the phone number, and don't expose it on public endpoints.

---

## 7. Phases

### Phase 0: Process setup (30 min)
- [ ] Repo created, first commit pushed
- [ ] `.logs/ai/`, `AI_LOG.md`, `README.md`, `PLAN.md` created
- [ ] `.gitignore` covers `.env`, `venv`, `node_modules`
- [ ] Note-taking habit: log every time AI is wrong

### Phase 1: Learn and set up (Day 1, morning)
- [ ] Learn FastAPI basics, Pydantic validation, SQLAlchemy 2.0 basics, SQL keys, constraints and transactions
- [ ] Python venv, install `fastapi uvicorn sqlalchemy psycopg[binary] pydantic pytest httpx`
- [ ] Hello-world route; open `/docs`
- [ ] Create a free Neon or Supabase database; put the URL in `.env`

### Phase 2: Database and seed (Day 1)
- [ ] Models written, tables created (Alembic optional)
- [ ] Seed script: 2 stores, about 15 menu items in rand, sold-out rows
- [ ] Verify the data in a DB viewer

### Phase 3: Backend core (Day 1)
Build in this order, one endpoint at a time, each with tests:
- [ ] Stores and menu endpoints
- [ ] Order creation service with all rules from section 6
- [ ] Customer tracking by token
- [ ] Kitchen list and status change
- [ ] Manager endpoints: menu edit, sold-out toggle, summary

### Phase 4: Tests (written alongside Phase 3, polished Day 2)
Run with one command: `pytest`.
- [ ] Total uses database prices; tampered prices ignored
- [ ] Sold-out item refused; sold-out in one store doesn't affect the other
- [ ] Invalid phone, name, quantity, empty cart, unknown item all rejected
- [ ] Same idempotency key twice gives one order (and the same response)
- [ ] Store A cannot read or change store B's orders
- [ ] Invalid status transitions refused
- [ ] Summary totals are correct
- [ ] Order numbers are unique per store and day

### Phase 5: Frontend (Day 2)
**Customer (Thandi), mobile-first**
- [ ] Store picker, menu with sold-out items shown disabled, cart, name and number form
- [ ] Generate the UUID once per checkout; disable the button while submitting
- [ ] Confirmation with big order number; status page polling; "ready" state is unmistakable
- [ ] Friendly offline and error messages; remember the order link in `localStorage` so a refresh doesn't lose it
- [ ] Small bundle, no heavy images

**Kitchen (Sipho), tablet**
- [ ] Large cards, oldest first, items and quantities only, one big action button per card
- [ ] Auto-refresh; clear sound or colour cue for new orders (optional)

**Manager (Priya)**
- [ ] Menu list with edit name and price; sold-out toggle per store
- [ ] End-of-day summary: order count, revenue, top items, collected vs cancelled

### Phase 6: Deploy (end of Day 2)
- [ ] Build the frontend; FastAPI serves `frontend/dist`
- [ ] Deploy to Render with environment variables
- [ ] Run the seed on the live database
- [ ] Test the full flow on your real phone and a tablet-sized window
- [ ] Note the cold-start delay in the README

### Phase 7: Harden (Day 3 morning)
- [ ] Try to break it: huge numbers, odd characters, replayed requests, cross-store IDs, rapid double taps
- [ ] Review every AI-written block as if a stranger wrote it; log three mistakes
- [ ] Check that error responses don't leak internals
- [ ] Check that no secrets are in the repo or chat exports
- [ ] Optional extras: TV collection board first (read-only polling page), then console "ready" message

### Phase 8: Docs and videos (Day 3 afternoon)
- [ ] `README.md` top section: live link, both video links, URLs for each screen for each store, how to run the app and tests, what's done and not done
- [ ] `AI_LOG.md` filled in and matching the saved chats
- [ ] **Video 1 (max 5 min):** Thandi on a phone-sized screen, Sipho, Priya; one order from placed to collected; both stores staying separate; the choices you made for each person
- [ ] **Video 2 (max 10 min):** project layout, where the total is calculated, how stores are separated, how double orders are stopped, your tests, one piece of AI code explained, one AI mistake, and what you'd improve with another day

### Phase 9: Submit
- [ ] Final commit and push, no squashing or force-pushing
- [ ] Repo public (or suhailh@pedroschicken.co.za added as collaborator)
- [ ] Email the repo link before the deadline
- [ ] Keep the app live until you hear back

---

## 8. Schedule

| Day | Focus | Done when |
|---|---|---|
| 1 | Learn, set up, database, backend, core tests | Order flow works in `/docs` and tests pass |
| 2 | All three screens, deploy | Full flow works on the live link on your phone |
| 3 | Break-testing, polish, docs, AI log, videos, submit | Email sent with time to spare |

**If you fall behind:** cut extras first, then manager polish, but never the tests, the AI log, or the explanation videos.

---

## 9. Daily habits

- Commit often and push at least once a day.
- Export AI chats to `.logs/ai/` at the end of every session; don't edit them.
- Update `AI_LOG.md` as you go.
- Before moving on, ask yourself whether you could explain each new file out loud. If not, simplify it or rewrite it.

---

## 10. Video 2 cheat sheet (know these answers cold)

1. Where is the total calculated, and why can't the browser change it?
2. How does the unique constraint stop a double order, and what happens in a race?
3. How does every query stay scoped to one store?
4. Why integer cents? Why a public token? Why polling?
5. Which test would fail if someone removed each rule?

---

If you'd like, I can turn this into a doc you can edit and download, or we can start on Phase 0 and Phase 1 right now, beginning with the exact commands to set up the project and get "hello world" running.

## Human

help me create the supabase database to do this step "Create a free Neon or Supabase database; put the URL in `.env`"

## Assistant

I'll check Supabase's current connection setup first, since their dashboard and connection options change often.

_[Claude used web_search]_

# Creating your Supabase database

## Step 1: Create the project

1. Go to supabase.com and sign up (GitHub login is quickest).
2. Create a new organization if asked, on the **Free** plan.
3. Click **New project** and fill in:
   - **Name:** `pedros-order-ahead`
   - **Database password:** click the generate button and **copy it into a password manager or a private note now**. You'll need it for the connection string, and it's awkward to find later (you'd have to reset it).
   - **Region:** pick the closest to South Africa that the dropdown offers (usually Europe, e.g. London or Frankfurt, though check whether an African region is listed).
4. Click **Create new project** and wait a couple of minutes while it provisions.

## Step 2: Get the right connection string

Supabase gives you several connection types, and the choice matters for your setup. The direct connection is IPv6 on the free plan, while the shared pooler is IPv4-only on every plan, so if your network (or your host) is IPv4-only, the direct connection can fail. Render's free tier and many home or mobile networks are IPv4-only, so use the **Session pooler**. Session mode suits a persistent backend on an IPv4-only network, which is what a FastAPI server on Render is. It's also better for you than transaction mode, because transaction mode loses session-level state between transactions and gives you extra things to think about.

1. In your project, click **Connect** at the top of the page.
2. Choose the **Session pooler** option.
3. Copy the URI. It looks like this:

```
postgresql://postgres.[PROJECT-REF]:[YOUR-PASSWORD]@aws-0-[REGION].pooler.supabase.com:5432/postgres
```

Note the username is `postgres.[PROJECT-REF]`, not just `postgres`. Shared pooler connections use that longer form.

## Step 3: Adapt it for SQLAlchemy and psycopg

Supabase's string starts with `postgresql://`. Because you're installing the `psycopg` (version 3) driver, SQLAlchemy needs to be told which driver to use. Change the start of the URL:

```
postgresql+psycopg://postgres.[PROJECT-REF]:[YOUR-PASSWORD]@aws-0-[REGION].pooler.supabase.com:5432/postgres
```

If your password contains special characters like `@`, `/`, `:`, `#` or `?`, the URL will break. Either regenerate a password using only letters and numbers, or URL-encode it. Python can do that for you:

```python
from urllib.parse import quote_plus
print(quote_plus("your-password-here"))
```

## Step 4: Put it in `.env`

Create `backend/.env` (this file must never be committed):

```
DATABASE_URL=postgresql+psycopg://postgres.[PROJECT-REF]:[YOUR-PASSWORD]@aws-0-[REGION].pooler.supabase.com:5432/postgres
```

Then do these two safety steps:

1. Make sure `.gitignore` contains `.env` **before** your next commit.
2. Create `backend/.env.example` with a placeholder instead of the real value, and commit that one:

```
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/postgres
```

Quick check once you've committed: run `git status` and confirm `.env` isn't listed. The brief says to check your repo for secrets, and a leaked database password is an easy way to lose marks.

## Step 5: Test the connection

Install the helpers, then run a tiny script to confirm it works:

```bash
pip install python-dotenv
```

```python
# backend/check_db.py (throwaway test file)
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])

with engine.connect() as conn:
    print(conn.execute(text("select version()")).scalar())
```

Run `python check_db.py` from the `backend` folder. If it prints a PostgreSQL version, you're connected.

**Common errors:**

| Error | Likely cause |
|---|---|
| `password authentication failed` | Wrong password, or you used `postgres` instead of `postgres.[PROJECT-REF]` as the username |
| `could not translate host name` or connection timeout | You used the direct connection (IPv6) on an IPv4 network; switch to the Session pooler string |
| `ModuleNotFoundError: psycopg` | Run `pip install "psycopg[binary]"` |
| `invalid URL` or odd parse errors | Special characters in the password need encoding |

## Step 6: Know a few Supabase quirks

- **Ignore the Supabase extras.** You don't need their API keys, Auth, or the "Data API". You're only using Supabase as a plain Postgres database. Your FastAPI server is the only thing that talks to it, which keeps your "server decides" design intact.
- **Table Editor** in the dashboard lets you view your tables and rows, which is handy for checking seed data.
- **Free projects can pause** after a period of inactivity (historically about a week). Since you have three days and the reviewers will look afterwards, open the app and check it a day or so before you submit, and if the project is paused, click **Restore** in the dashboard. I'd confirm the current pause rules on your project's dashboard, since free-tier terms change.
- **Use a second database for tests** if you can, or make sure your tests clean up after themselves. You don't want `pytest` wiping your seeded menu. A simple approach is a second Supabase project or a separate schema, or running tests against a local SQLite or local Postgres. We can decide when we get to the tests.

## Checkpoint

- [ ] Supabase project created and database password saved somewhere safe
- [ ] Session pooler URI copied and changed to `postgresql+psycopg://`
- [ ] `backend/.env` created, `.env` is in `.gitignore`, and `.env.example` exists
- [ ] `check_db.py` prints a Postgres version
- [ ] You can explain in one sentence why you chose the session pooler (IPv4 compatibility on a persistent server)

Once `check_db.py` works, delete it or keep it out of the repo, and tell me the result. Then we'll move on to writing the SQLAlchemy models. If you hit an error, paste the message (with the password removed) and I'll help you sort it out.
