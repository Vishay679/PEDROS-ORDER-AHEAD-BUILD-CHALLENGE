# AI Log

I used AI for the entire frontend react build and for building template code for the backend and understanding the backend. I then used a stronger model like claude code to run tests and try and fault the system. Then went in and tried and break the system on my own. All ai code along the way needs to be vetted before it is pushed to GitHub. Saved chats in `.logs/ai/` as the evidence.

**Vishay Rajcoomar**

## Tools I used
ChatGPT
Claude Code
Copilot Autocomplete
Google Gemini

## Sessions

**Day 1, Claude chat** (`.logs/ai/claude_day_1.md`)
- Asked for: how to start the challenge, a Day 1 learning plan, a full start-to-finish plan, and help creating the Supabase database.
- Kept: the overall plan: FastAPI + React + Postgres, polling instead of websockets, short per-store order numbers, a random tracking token for customers, an idempotency key against double taps, and sold-out stored per store. I put it in `Pedros Plan.md`.
- Changed: money is `Numeric(10, 2)` in the models rather than the integer cents it suggested. Its hosting advice (Render) did not work out; see "wrong" no. 3.
- Checked by: connecting to Supabase with a small `check_db.py` script.

**Day 1, ChatGPT** (`.logs/ai/Day_1_ChatGPT.md`)
- Asked for: which database and stack to use, then the backend step by step with each decision explained (Supabase, a staff PIN, polling, a simple order workflow).
- Kept: the SQLAlchemy engine, session and `get_db` setup, settings in `config.py`, and the models for stores, menu categories, menu items, per-store availability, orders, order items and status history.
- Changed: I got an error loading `.env`, moved it into `backend/`, and `config.py` now finds it with an absolute path. I had added an import that caused a circular import between `store.py` and `menu.py`; it was replaced with a `TYPE_CHECKING` import.
- Checked by: `check_db.py` printing the Postgres version, and importing every model from the command line.

**Day 2, Claude** (`.logs/ai/day_2_claude.md`)
- Asked for: a review of what I had built and help finishing it: the order routes, staff PIN, kitchen and manager APIs, the React screens, deployment, tracking several orders from one phone, then stress and edge-case testing to try to break it.
- Kept: the work came in four chunks, which I reviewed, tested and committed one at a time: order routes with per-store order numbers and a tracking token; the PIN (Argon2 hashes, lockout stored in the database); the kitchen and manager APIs; the React screens; the Vercel deploy as two services.
- Changed / decided: chose a 4-digit store PIN over open staff links; moved hosting from Render to Vercel because Render asked for my card; accepted Vercel's two-service setup after checking the names, routes and that no bindings were needed; asked for the "ready" SMS to stay as a console print instead of a real Twilio SMS; asked for a way to track several orders from one phone after noticing only the last one could be tracked.
- Checked by: running `pytest` myself after every chunk, which caught failures that Claude's own runs missed; opening the live site on my phone; the stress and edge-case testing, which found 8 problems (7 fixed with 25 new tests, 1 documented); and a re-test of every fix on the live site.

## Three times the AI was wrong

1. **The tests passed for Claude but not for me.** When I ran `pytest`, 15 tests failed with `no such table: stores`. My project has a `backend/__init__.py`, so pytest loaded `conftest.py` under one name and the test file imported it again under another, which created a second, empty database. Fixed by not importing from `conftest.py` and pointing the app at the test database inside the fixture. I caught it by running the tests myself (`day_2_claude.md`).
2. **A change was made after the last test run.** Claude added connection-pool settings to `session.py` for Vercel and only checked them against Postgres. Every test then failed for me with `Invalid argument(s) 'max_overflow'`, because the tests use SQLite. Fixed in `conftest.py`. I caught it by running `pytest`; the lesson is to re-run the tests after every change (`day_2_claude.md`).
3. **"Free" hosting that wasn't.** Both Claude chats planned the deploy on Render's free plan, but Render asked for my card. I asked for options without a card, and we moved to Vercel's free Hobby plan (`claude_day_1.md`, `day_2_claude.md`).
4. **ChatGPT money as float** ChatGPT initially stored money as a float value which I then changed to decimal to avoid the cents floating. 

Also found: ChatGPT's `pip freeze > requirements.txt` in PowerShell saved the file as UTF-16, which would not install on a Linux host; and ID numbers were only checked as "greater than 0", so a huge ID crashed 12 endpoints with a 500 error until the break-testing found it.

## Reflection (100 to 200 words)

AI helped most with speed and with explaining things I had not used before, like SQLAlchemy relationships, Alembic migrations, row locks and idempotency keys. Asking for one piece at a time and reading it before moving on meant I could follow what was built and why. It really helped since i have not worked with this architecture in university and it helped me grow my understanding on each of these topics.

It misled me when its output looked finished but was not. Tests that passed on its side failed on my machine, a late change broke every test, and the hosting it planned asked for a card. Each time, I only found out by running the code myself, on my own machine and on the live site.

Next time I would set up the test command on Day 1 and run it after every change, check the hosting limits before building around them, and try to break the app earlier instead of near the end. I would also save each AI chat as soon as a session ends, so the log is complete without relying on memory.
