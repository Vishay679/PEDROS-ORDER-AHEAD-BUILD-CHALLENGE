**You:**

what is the best database to use if i was making a web application that is mobile friendly. this app is for a restaurant, it allows users to order food and tells them when their food is ready and it notifies the chefs on what to cook and then notifies the manager as to what is going on and allows them to change prices and add or remove items.

* * *

**ChatGPT:**

For this type of application, **I would recommend PostgreSQL as your main database, paired with Supabase as your backend platform.**

Your application is more than just a food-ordering website. It is effectively a small restaurant management system with three different user interfaces:

1. **Customer interface:** Customers browse the menu, place orders, pay (if you implement online payments), and receive notifications when their food is ready.
2. **Kitchen/chef interface:** Chefs receive incoming orders, see what needs to be prepared, update preparation statuses, and mark orders as ready.
3. **Manager interface:** Managers monitor orders, view restaurant activity, add or remove menu items, change prices, and manage availability.

The important thing is that all three interfaces need to communicate with the same database, with updates appearing in real time.

## 1. My recommended technology: PostgreSQL + Supabase

![Homepage | DAO Systems Latino América](https://images.openai.com/static-rsc-4/S5rfUWpdahNrwuWj5WLrEglYfYQvGIihldTZtMXN3rhPAz_mzayK7AxRC9-_byOkD6dL65Y3EHx7iVS75PihiX34gaj0l8Dg2MOftoc5qTVT_Yie_nrO0ZAKPUEmmZ0hNjxtiqFUvnpqbHXBoJrQDmWvrpzzPSZUtb2UU8KpMPw?purpose=inline) · **PostgreSQL**

(My first choice)

A powerful relational database that stores your customers, menu items, orders, payments and order statuses.

Handles structured data and relationships between tables.

[PostgreSQL official website](https://www.postgresql.org/?utm_source=chatgpt.com)

![Vercel: Qué es, cómo funciona y para qué sirve en Vibe Coding](https://images.openai.com/static-rsc-4/aK3jlgb5koW8jvp9csdHApJIyRVc7aIX0rGbUfl1r9wb0KL55TAHB71QfhKpLr9GNeYQdC_B-MBye4IOKTJhH_gCEoYBCeA29ZRUVe_V3yW0wmgIhOtq2Pcjnytlmxl7ngmFU8NKi2N7g4kqGGHoVlZkXMiwo3gqsWgztUr7TYw?purpose=inline) · **Supabase**

A backend platform built around PostgreSQL. It gives you database hosting, authentication, APIs and real-time functionality without having to build everything yourself.

[Supabase official website](https://supabase.com/?utm_source=chatgpt.com)

Why I recommend this combination:

- **Relational data:** Orders contain multiple food items, customers place multiple orders, and menu items belong to categories. PostgreSQL handles these relationships very well.
- **Real-time updates:** When a customer places an order, the kitchen screen can update automatically.
- **Authentication:** You can create separate customer, chef and manager accounts.
- **Security:** You can control which users can access or modify particular information.
- **Scalability:** You can expand the application as the restaurant grows.
- **Less backend development:** Supabase provides many of the services you would otherwise have to implement yourself.

## 2. How I would structure your database

I would start with the following tables.

**Proposed database structure**

**users**

Stores user profiles and their roles.

`id`, `name`, `email`, `role`

Roles: customer, chef, manager

**menu_items**

Stores the restaurant's food and drink menu.

`id`, `name`, `description`, `price`, `category_id`, `is_available`

**categories**

`id`, `name`

Examples: Burgers, Pizza, Drinks, Desserts.

**orders**

One record per customer order.

`id`, `customer_id`, `order_number`, `status`, `total`, `created_at`

**order_items**

The individual products within each order.

`id`, `order_id`, `menu_item_id`, `quantity`, `unit_price`, `notes`

**notifications**

Tracks notifications sent to customers, chefs and managers.

`id`, `user_id`, `order_id`, `message`, `is_read`, `created_at`

**order_status_history**

Records changes to an order's status.

`id`, `order_id`, `status`, `changed_by`, `created_at`

### How the tables relate

Here is the basic relationship structure:

```mermaid

erDiagram
    USERS ||--o{ ORDERS : places
    ORDERS ||--|{ ORDER_ITEMS : contains
    MENU_ITEMS ||--o{ ORDER_ITEMS : referenced_by
    CATEGORIES ||--o{ MENU_ITEMS : contains
    ORDERS ||--o{ ORDER_STATUS_HISTORY : tracks
    ORDERS ||--o{ NOTIFICATIONS : generates
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ ORDER_STATUS_HISTORY : updates

    USERS {
        uuid id PK
        string name
        string email
        string role
    }
    ORDERS {
        uuid id PK
        uuid customer_id FK
        string status
        decimal total
    }
    ORDER_ITEMS {
        uuid id PK
        uuid order_id FK
        uuid menu_item_id FK
        integer quantity
        decimal unit_price
    }
    MENU_ITEMS {
        uuid id PK
        string name
        decimal price
        boolean is_available
    }
    CATEGORIES {
        uuid id PK
        string name
    }

```

One important design decision: **store the price of each item at the time the order is placed.**

For example, if a customer orders a burger for R85 and the manager changes the price to R95 five minutes later, the original order must still show R85.

That's why `order_items` should have its own `unit_price` column rather than relying on the current price in `menu_items`.

Also, don't delete menu items that have been used in historical orders. Rather, mark them as unavailable or archived.

## 3. How the real-time communication would work

This is probably the most important feature of your application.

Imagine a customer places an order.

1. **Customer places an order**
  The application saves the order and its items in PostgreSQL.
2. **Kitchen receives the order**
  Supabase Realtime detects the new order and updates the chef's screen.
  (Live update)
3. **Chef starts preparing**
  Chef changes the status to `PREPARING`.
4. **Manager receives an update**
  The manager's dashboard displays the new status and current workload.
5. **Food is ready**
  Chef changes the status to `READY`.
6. **Customer gets notified**
  The customer's screen updates, and optionally receives a push notification.
7. **Order completed**
  Customer collects the food and the order is marked `COMPLETED`.

Supabase Realtime supports listening for database changes over WebSockets, which is useful for updating the kitchen and manager dashboards without constantly refreshing the page. 

[Supabase Docs](https://supabase.com/docs/guides/realtime/postgres-changes?utm_source=chatgpt.com) · [Supabase](https://supabase.com/database?utm_source=chatgpt.com)

You could use these order statuses:

| Status | Meaning |
| --- | --- |
| `PENDING` | Order received |
| `ACCEPTED` | Kitchen accepted order |
| `PREPARING` | Food being prepared |
| `READY` | Food ready for collection |
| `COMPLETED` | Customer collected order |
| `CANCELLED` | Order cancelled |

## 4. What about security?

Because customers, chefs and managers have different permissions, you need role-based access control.

I would implement permissions like this:

| Function | Customer | Chef | Manager |
| --- | --- | --- | --- |
| View menu |  |  |  |
| Place orders |  |  |  |
| View kitchen orders |  |  |  |
| Update preparation status |  |  |  |
| Change menu prices |  |  |  |
| Add/remove menu items |  |  |  |
| View restaurant statistics |  |  |  |

Supabase provides something called **Row Level Security (RLS)**.

This allows you to enforce permissions at the database level, rather than relying only on hiding buttons in your frontend. For example, a customer shouldn't be able to change an item's price simply by manipulating a browser request. 

[Supabase Docs](https://supabase.com/docs/guides/database/secure-data?utm_source=chatgpt.com) · [Supabase Docs](https://supabase.com/docs/guides/database/postgres/row-level-security?utm_source=chatgpt.com)

You should also:

- Use Supabase Authentication for account management.
- Keep administrative credentials on the backend.
- Validate order totals and prices on the server.
- Record important manager actions in an audit log.
- Back up the database regularly.

## 5. What should your overall technology stack look like?

I would suggest the following:

(Frontend)

**React + Tailwind CSS**

Responsive website that works on phones, tablets and computers.

↓

(Backend)

**Supabase**

Authentication, APIs, business logic and real-time communication.

↓

(Database)

**PostgreSQL**

Customers, orders, menu, payments and notifications.

---

**Additional services**

- Push notifications: Firebase Cloud Messaging.
- Payments: A payment gateway such as PayFast or Yoco (if online payments are required).
- Hosting: Vercel or another suitable hosting provider.

You don't necessarily need a separate traditional backend server initially. Supabase can handle a lot of the backend functionality. You can introduce server-side functions for sensitive operations such as calculating order totals, processing payments and validating manager actions.

## 6. Are there any alternatives?

There are other good databases, but here's how I would compare them for this project:

| Database | Advantages | My opinion |
| --- | --- | --- |
| PostgreSQL | Relational, reliable, powerful queries | (Best choice) |
| MySQL | Mature relational database, widely used | Excellent alternative |
| Firebase Firestore | Real-time features, easy integration | Good, but less natural for relational orders |
| MongoDB | Flexible document-based storage | Not my first choice here |

Firebase is particularly useful for real-time applications, but your restaurant system has many interconnected entities. Customers, orders, order items, menu items and employees have clear relationships. A relational database is a natural fit.

---

## 7. My final recommendation

I would build this using:

- **React** – frontend.
- **Tailwind CSS** – mobile-friendly styling.
- **Supabase** – backend platform.
- **PostgreSQL** – database.
- **Supabase Realtime** – live order updates.
- **Supabase Auth** – user accounts and authentication.

Useful starting resources:

1. [Supabase database documentation](https://supabase.com/docs/guides/database/overview?utm_source=chatgpt.com)
2. [Supabase Realtime documentation](https://supabase.com/docs/guides/realtime?utm_source=chatgpt.com)
3. [Supabase Authentication documentation](https://supabase.com/docs/guides/auth?utm_source=chatgpt.com)

**One important question before deciding on the architecture:** Is this application intended for just one restaurant, or should it eventually support multiple restaurants, each with its own menu, chefs, managers and orders?

That decision will influence how we design the database from the beginning.

* * *

**You:**

here is the full project brief provided to give you more context. PEDROS ORDER-AHEAD BUILD CHALLENGE
Candidate brief · Graduate Developer Programme
Pedros Group · Technology & Innovation · December 2026
TIME
3 days, from home
1 The challenge
AI TOOLS
Allowed and
encouraged
YOU SUBMIT
GitHub repo + 2 short
videos
DEADLINE
In your invitation email
At lunchtime, Pedros customers queue to order and then queue again to collect. Build a web app that
lets them order ahead on their phone and collect when their order is ready. It will be piloted at two
stores, Umhlanga and Pinetown (examples). You are building for three people:
Thandi, customer: on her lunch break, with a mid-range Android phone and patchy data. She won't
install an app or create an account, and she wants to know when to walk to the counter.
Sipho, kitchen: busy at the grill with a tablet nearby, often with greasy hands. He needs to know what
to cook next without reading much.
Priya, store manager: updates the menu, marks items sold out, and wants a quick summary at
closing time.
This is a practice scenario. Use the public Pedros menu or make one up. Your code stays yours, and we won't use it in
any Pedros product. We only use what you put in your repo to assess this challenge, and we delete it once decisions are
made.
2 What to build
There are no logins. Some details are deliberately left for you to decide. Make sensible choices for the
three people above, and mention them in your video.
Part
It must
Customer ordering
Kitchen screen
Let the customer pick a store, browse the menu (prices in rand), add items to a cart,
and order with only a first name and mobile number. Give them an order number and
let them follow the order until it's ready to collect.
Manager screen
Two stores
Show the store's open orders and let staff move each one along until it has been
collected.
Edit menu items and prices, mark items sold out for their store, and show a simple end
of-day summary.
Share one menu and price list, but give each store its own orders, kitchen screen and
sold-out list. Each store's screens only ever show that store's data.
1 / 3
Pedros Order-Ahead Build Challenge · Candidate Brief
Server-side rules
Live and tested
Don't trust the browser. The server works out totals from database prices, validates
every input, refuses sold-out items, and never creates two orders from a double tap on
"Place order".
Use a real database, run on a public HTTPS link on free hosting, and work on a phone.
Include automated tests for the most important rules that run with one command.
Nice to have, only once the above works: a collection board for a TV at the counter, item choices (for
example a basting), a "your order is ready" SMS (just print the message to the server console), and
offline-friendly pages.
Don't build: payments, customer accounts, delivery or native apps.
3 Rules
Use any AI tools you like, such as ChatGPT, Claude, Copilot, Cursor or coding agents. But you must
understand every line you submit and be able to explain it.
Review AI code as if a stranger wrote it. AI tools often miss input validation and edge cases. Catching
that is your job.
Work alone. No other person may write code or prompts for you. Tutorials, docs and libraries are fine.
Use a Python backend and a React frontend. That's our team's tech stack, so it's what we prefer. If you
want to use something else, email us first and explain why. Use free hosting and services only.
Questions? Email suhailh@pedroschicken.co.za.
UNDERSTANDING COMES FIRST
We're looking for developers who understand what they build. If your code video shows you don't
really know how your own app works, we won't be able to pass the submission, however polished it
looks. A smaller app you understand inside out will always beat a bigger one you can't explain.
4 Save your AI chats
We want to see how you build, not just the result. Save every AI conversation you have for this challenge
into a 
.logs/ai/ folder in your repo, using the tool's export or share option, or by copying it into a
Markdown file. In Claude Code, run 
/export before closing each session. Don't edit them, and leave out
any passwords or API keys. Then fill in 
AI_LOG.md (template attached) briefly: what you asked AI, what
you changed, and three times it was wrong.
Commit as you go and push at least once a day. Please don't squash or force-push. Honest gaps are
fine, but hidden AI use is not.
2 / 3
Pedros Order-Ahead Build Challenge · Candidate Brief
Pedros Order-Ahead Build Challenge · Candidate Brief 3 / 3
5Record two short videos
Use any free screen recorder. Loom's free plan stops each recording at 5 minutes, so record the code
video in two parts or use a recorder like OBS Studio. Talk us through it in your own voice; showing your
face is optional.
Video Show us
1. The app
max 5 minutes
Use the live app as Thandi on a phone-sized screen, as Sipho on the kitchen screen
and as Priya on the manager screen. Show an order going from placed to collected,
show that the two stores' orders stay separate, and point out the choices you made for
each person.
2. The code
max 10 minutes
Walk through how your project is laid out, where the order total is calculated, how you
keep the two stores' data separate, how you stop double orders, and your tests. Point
out one piece of code AI wrote and explain it. Finish with one time AI got something
wrong and what you'd improve with another day.
6Submit
1. Put your code on GitHub. Make the repo public, or keep it private and add
suhailh@pedroschicken.co.za as a collaborator (Settings, Collaborators, Add people).
2. Fill in the top of README.md (template attached): the live app link, both video links, how to open each
screen for each store, how to run it and the tests, and what's done.
3. Check your repo and .logs/ai/ contain no passwords or API keys, then commit and push.
4. Before the deadline, email the repo link to suhailh@pedroschicken.co.za. Keep the app live until you
hear back from us.
7How we'll judge it
Area Weight What we look for
It works for real users 25% Everything in section 2 works on the live link, on a phone and a
tablet.
Code quality and security 20% Clear structure, sensible database, and it survives us trying to break
it.
Using AI well 20% You plan first, check AI output, catch its mistakes, and learn from it.
Your explanation 15% The videos show you understand your code and your choices.
Tests 10% Tests that matter, pass, and were run while you built.
AI chats and honesty 10% Your saved AI chats are complete and AI_LOG.md matches them.
To pass, we need three things: a working live link, your saved AI chats, and videos that show you
understand your code.

I want to first work on the backend before working on the frontend. the backend will be built in entirely python and the frontend will use react.

* * *

**ChatGPT:**

Having read the full brief, I would slightly adjust my original recommendation. We should design the backend specifically around the Pedros challenge rather than building a general restaurant management system.

**My recommendation is Python + FastAPI + PostgreSQL (hosted through Supabase).**

I also agree with your decision to build the backend first. It is a good approach for this challenge because the backend contains the most important business rules, and the React frontend can later communicate with it through API endpoints.

There is one particularly important detail in the brief:

**This application has one shared menu, but two independent stores.**

That means we need to design the database so that:

- Both stores see the same menu and prices.
- Each store has its own orders.
- Each store has its own sold-out items.
- A kitchen screen at Umhlanga cannot see Pinetown orders.
- A manager at Pinetown cannot accidentally change Umhlanga's sold-out list.

We should get this architecture right before writing the API.

# 1. Recommended backend technology stack

![GitHub - thevkrant/morse_code: Morse code is a method of transmitting text information as a series of on-off tones lights or clicks that can be directly understood by a skilled listener or observer without special equipment. It is named for Samuel F. B. Morse. Every character in the English language is substituted by a series of dots and dashes or something just singular dot or dash. · GitHub](https://images.openai.com/static-rsc-4/urfnHK6zfHhc4B3R1e0oqA7y8Vz4MVLbH4OkbEzp4ebiLf4GTPEzcrMq0g_u9dOKD9WtiCsX1xicbi1zCOCmsU7j0U2CpN8O76md71nd7cu1RcWbDdn6SDRiXMKinT5IfvrkoqB5kmNDq66qlVhyACf4H_8owV3q1znxDE3C7JE?purpose=inline) · **Python**

Main backend programming language

---

![FastAPI 422? 라우팅 순서부터 확인하기 | dontech](https://images.openai.com/static-rsc-4/Y7GMfkhvXDZkM80YHXEC3HqQPykiOqx_rEyOHtCoiJS-aMEFI0NdaVPJys3SaSCN77c1efQZW-RBtba8W80DlrEy5c5_Vj-izpK6J_-Jd87LwZmPBsoUczE_7NZ9w9KyXe9uUBcFTI0FaKuKHxIS9rMAmsuS3DEO2O0i8y8Axsc?purpose=inline) · **FastAPI**

REST API, request validation and server-side business logic

[Documentation](https://fastapi.tiangolo.com/?utm_source=chatgpt.com)

---

![Docker Hub Container Image Library | App Containerization](https://images.openai.com/static-rsc-4/Pole4xk5FkyhFJxxWDBh3yHjF1pQlxteoZyEQA0ykJQSPxLpLcdTrKWhkIQ2-SeCQp9ObINiyVMBFzoUkAM9P9RUAWW761nUuSEzxGOPsF9Keb0OX7HGw8IiQD84tSEoRfxnWrmYPSxGM1Bq9IBWZrT-EGb7Ta0uoZ1t6-qsVoY?purpose=inline) · **PostgreSQL**

Relational database

[Documentation](https://www.postgresql.org/docs/?utm_source=chatgpt.com)

---

![SqlAlchemy Logo PNG Vector (SVG) Free Download](https://images.openai.com/static-rsc-4/ug9T8UXhR8IvXZ7n46_aR-unEJ0Pt_htwUQlitOMLijOpJ_Y-xB7AFmmUPpapEJGDXzwQ0YD6xwZr5DQRmXXdJfFYN8a9sVw2QJoaScu7VoR9XNln_4p3oJ5mL0NLW3rbkxIJn8G6qdOY8l2ERv8q6YVm84TzuRNrYdyIasGUVg?purpose=inline) · **SQLAlchemy**

Python ORM for communicating with PostgreSQL

[Documentation](https://www.sqlalchemy.org/?utm_source=chatgpt.com)

---

![Alembic + SQL Alchemy – combinação mágica na criação de migrações em banco de dados](https://images.openai.com/static-rsc-4/3iCFRqxuiczLPb4IAkMsXahFpQ_nu5BBqteHXJRDGcAvT4tnQDzmHFUrKfSp2_OEfoBs5NjGQziAgwmfI6ADHzv8bI8sfWdcuDDEldgpIht06s2IIhFiPjrvX-LxRWnSnxto4H7oDbgK12xUlRskebUpSfdVr-j-zjsL5YqeBYo?purpose=inline) · **Alembic**

Database migrations and schema versioning

[Documentation](https://alembic.sqlalchemy.org/?utm_source=chatgpt.com)

---

![File:Pytest logo.svg - Wikimedia Commons](https://images.openai.com/static-rsc-4/HAbymyVnhv5o_ebIXc4fnTb7BKnDLOAg3IrHBMGLugeZsZ_DD95aCJk4cpoukhHgjWexEl-IOVbGA5l3qKyXdAj0qMQXNlCzY74ZBmVs5WPSVuHPR36dWmFW_-eW8gEefy3f3SVBx_uRc8c7yqGtSO9oWud3HFuw-W6-Eoy29bk?purpose=inline) · **Pytest**

Automated backend testing

[Documentation](https://docs.pytest.org/?utm_source=chatgpt.com)

I would use Supabase primarily for hosting the PostgreSQL database, rather than relying on its authentication or frontend-specific features. The brief explicitly says there are no logins, so we don't need customer authentication.

We can implement the API ourselves in Python.

# 2. Backend architecture

I suggest using a layered architecture. This separates the API, business logic and database operations.

**React frontend**

Customer · Kitchen · Manager

↓

HTTP requests / JSON responses

**FastAPI – API layer**

Receives requests, validates inputs and returns responses

↓

**Service layer**

Order creation · Pricing · Availability · Status changes · Reports

↓

**Repository / ORM layer**

SQLAlchemy handles database queries and transactions

↓

**PostgreSQL database**

Persistent application data

Here's what each layer does:

| Layer | Responsibility |
| --- | --- |
| API | Defines endpoints and handles HTTP requests |
| Schemas | Validates incoming and outgoing data |
| Services | Implements restaurant business rules |
| Models | Defines database tables |
| Repositories | Handles database queries |
| Tests | Checks that everything behaves correctly |

For a three-day challenge, we don't need to overcomplicate this. We can keep the repository layer relatively lightweight and use SQLAlchemy directly where appropriate.

# 3. Database design

This is where I would spend some time planning before coding.

I would use seven main tables.

## Table 1: `stores`

Contains the two restaurant locations.

| Column | Data type | Example |
| --- | --- | --- |
| id | Integer | 1 |
| name | String | Umhlanga |
| location | String | Umhlanga, Durban |
| is_active | Boolean | True |

Example records:

| ID | Store |
| --- | --- |
| 1 | Umhlanga |
| 2 | Pinetown |

## Table 2: `menu_categories`

Stores categories shared by both stores.

| Column | Data type | Example |
| --- | --- | --- |
| id | Integer | 1 |
| name | String | Burgers |

## Table 3: `menu_items`

Stores the shared menu and prices.

| Column | Data type | Example |
| --- | --- | --- |
| id | Integer | 1 |
| category_id | Integer | 1 |
| name | String | Chicken Burger |
| description | String | Grilled chicken burger |
| price | Numeric(10,2) | 89.90 |
| is_active | Boolean | True |

Notice that there is no `store_id` here.

This is intentional. The menu and prices are shared between stores. If the manager changes the price, it changes for both locations.

## Table 4: `store_item_availability`

This is one of the most important tables.

It tracks which menu items are sold out at individual stores.

| id | store_id | menu_item_id | is_available |
| --- | --- | --- | --- |
| 1 | 1 | 1 | True |
| 2 | 2 | 1 | False |
| 3 | 1 | 2 | False |
| 4 | 2 | 2 | True |

For example:

- Umhlanga has Chicken Burger available.
- Pinetown has Chicken Burger sold out.
- Umhlanga has another item sold out.
- Pinetown still has that item available.

This table should have a unique constraint on `(store_id, menu_item_id)` so you cannot accidentally create duplicate availability records.

## Table 5: `orders`

Stores the actual customer orders.

| Column | Data type | Example |
| --- | --- | --- |
| id | Integer | 1001 |
| store_id | Integer | 1 |
| order_number | String | U001 |
| customer_name | String | Thandi |
| mobile_number | String | 0821234567 |
| status | String | PREPARING |
| total | Numeric(10,2) | 179.80 |
| idempotency_key | UUID | Unique request ID |
| created_at | DateTime | Timestamp |

The `store_id` is essential because every order belongs to one store.

The mobile number should be stored as a string, not an integer. You don't want to lose the leading zero.

## Table 6: `order_items`

Stores the individual items in each order.

| Column | Data type | Example |
| --- | --- | --- |
| id | Integer | 1 |
| order_id | Integer | 1001 |
| menu_item_id | Integer | 1 |
| item_name | String | Chicken Burger |
| quantity | Integer | 2 |
| unit_price | Numeric(10,2) | 89.90 |
| subtotal | Numeric(10,2) | 179.80 |

I would store both the item name and price as snapshots.

This is important because the menu might change after the order is placed. Historical orders must retain their original details.

## Table 7: `order_status_history`

Keeps track of order progress.

| Column | Data type | Example |
| --- | --- | --- |
| id | Integer | 1 |
| order_id | Integer | 1001 |
| old_status | String | PENDING |
| new_status | String | PREPARING |
| changed_at | DateTime | Timestamp |

This will be useful for understanding how long orders take and producing more useful manager summaries.

### Database relationships

```mermaid

erDiagram
    STORES ||--o{ ORDERS : receives
    STORES ||--o{ STORE_ITEM_AVAILABILITY : has
    MENU_CATEGORIES ||--o{ MENU_ITEMS : groups
    MENU_ITEMS ||--o{ STORE_ITEM_AVAILABILITY : availability
    MENU_ITEMS ||--o{ ORDER_ITEMS : ordered_as
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--o{ ORDER_STATUS_HISTORY : tracks

    STORES {
        int id PK
        string name
    }
    MENU_ITEMS {
        int id PK
        int category_id FK
        string name
        decimal price
        boolean is_active
    }
    STORE_ITEM_AVAILABILITY {
        int id PK
        int store_id FK
        int menu_item_id FK
        boolean is_available
    }
    ORDERS {
        int id PK
        int store_id FK
        string order_number
        string customer_name
        string mobile_number
        string status
        decimal total
        uuid idempotency_key
    }
    ORDER_ITEMS {
        int id PK
        int order_id FK
        int menu_item_id FK
        string item_name
        int quantity
        decimal unit_price
    }
    ORDER_STATUS_HISTORY {
        int id PK
        int order_id FK
        string old_status
        string new_status
    }

```

# 4. How we will enforce the two-store separation

This is a major part of the challenge, and something the assessors will likely test.

We must enforce store separation in the backend, not just in React.

For example, suppose the kitchen screen requests:

```http
GET /api/stores/1/orders
```

The backend must query:

```python
orders = db.query(Order).filter(
    Order.store_id == 1
).all()
```

It must never retrieve all orders and rely on the frontend to filter them.

Similarly, if the Umhlanga kitchen tries to update an order belonging to Pinetown, the backend must reject the request.

I would create store-specific endpoints:

```text
/api/stores/1/orders
/api/stores/1/orders/1001
/api/stores/2/orders
/api/stores/2/orders/1001
```

Every endpoint that accesses store-specific data must check the store ID against the actual record.

**An important security consideration:** The brief says there are no logins. I would respect that and avoid customer accounts. However, a public manager endpoint that can change prices is a security risk. We should consider a simple shared staff access code per store, without creating individual user accounts, and document that design choice. If the assessors interpret "no logins" as no staff authentication either, we should explain the limitation rather than pretend public admin endpoints are secure.

# 5. API endpoints we need to build

FastAPI makes it relatively straightforward to organise endpoints into separate routers.

Here is the API design I would aim for.

## Customer endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/stores` | Get available stores |
| GET | `/api/stores/{id}/menu` | Get menu for selected store |
| POST | `/api/orders` | Place an order |
| GET | `/api/orders/{id}` | Track an order |

The menu endpoint should return the shared menu, combined with that store's availability.

For example:

```json
{
  "id": 1,
  "name": "Chicken Burger",
  "price": 89.90,
  "is_available": true
}
```

## Kitchen endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/stores/{id}/orders` | Get active orders |
| PATCH | `/api/stores/{id}/orders/{order_id}/status` | Update order status |

The kitchen screen only needs to see the information necessary to prepare orders.

## Manager endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/stores/{id}/summary` | Get store summary |
| POST | `/api/menu` | Add menu item |
| PATCH | `/api/menu/{id}` | Edit item or price |
| PATCH | `/api/menu/{id}/availability/{store_id}` | Update store availability |
| GET | `/api/menu` | View all menu items |

Notice that menu editing is global, while availability editing is store-specific.

## Example API workflow

A customer submits:

```http
POST /api/orders
```

With this request:

```json
{
  "store_id": 1,
  "customer_name": "Thandi",
  "mobile_number": "0821234567",
  "idempotency_key": "a-unique-uuid",
  "items": [
    {
      "menu_item_id": 1,
      "quantity": 2
    },
    {
      "menu_item_id": 3,
      "quantity": 1
    }
  ]
}
```

Notice that the frontend does not submit prices or totals.

The backend retrieves the prices from PostgreSQL and calculates the total itself.

For example:

$$
Total = \sum_{i=1}^{n}(Price_i \times Quantity_i)
$$

This prevents someone from manipulating the browser request and ordering an R89.90 burger for R1.

# 6. The three most important server-side rules

These are the areas I would prioritise because they are explicitly mentioned in the brief.

## A. Preventing double orders

Imagine Thandi presses Place Order twice because the page freezes.

We don't want two identical orders.

I would implement an **idempotency key**.

The process:

1. React generates a UUID when the customer starts submitting an order.
2. The UUID is sent with the order request.
3. The backend checks whether that UUID has already been used.
4. If it has, the backend returns the original order instead of creating another.
5. If it hasn't, the backend creates the order and saves the UUID.

Crucially, we also enforce a unique constraint on `idempotency_key` in PostgreSQL.

Why? Because two requests might arrive almost simultaneously. Checking the database first is not sufficient to prevent that race condition.

We should handle the uniqueness conflict and return the original order.

## B. Preventing orders for sold-out items

Imagine Pinetown sells out of Chicken Burgers.

The customer might still have the item in their cart from before it sold out.

The backend must check availability again when the order is submitted.

Conceptually:

```python
availability = db.query(StoreItemAvailability).filter(
    StoreItemAvailability.store_id == store_id,
    StoreItemAvailability.menu_item_id == item_id
).first()

if not availability or not availability.is_available:
    raise HTTPException(
        status_code=409,
        detail="This item is currently unavailable"
    )
```

We will eventually make this part of the order-creation transaction so availability cannot change between validation and order creation.

## C. Calculating totals on the server

Never accept the price or total from the frontend.

Instead:

```python
total = Decimal("0.00")

for item in requested_items:
    menu_item = get_menu_item(item.menu_item_id)

    subtotal = menu_item.price * item.quantity
    total += subtotal
```

We will use Python's `Decimal` type and PostgreSQL `NUMERIC` rather than floating-point numbers for money.

The backend then saves the calculated total and the individual price snapshots.

These three rules should have dedicated automated tests.

# 7. Real-time updates: what should we use?

One thing I would change from my original recommendation is that I wouldn't immediately implement WebSockets or Supabase Realtime.

Remember, you only have three days.

For this application, **simple polling is probably sufficient**.

The kitchen screen could request new orders every 3 seconds:

```text
Every 3 seconds:
    GET /api/stores/1/orders
    Update kitchen screen
```

The customer tracking page could do the same:

```text
Every 5 seconds:
    GET /api/orders/1001
    Update order status
```

This is easier to implement, debug and explain.

It also works well with a basic Python REST API.

You can improve it later with WebSockets if you have time.

# 8. Suggested Python project structure

I would organise the backend like this:

**pedros-order-ahead/**

backend/

app/

main.py 

Application entry point

api/ 

HTTP endpoints

models/ 

SQLAlchemy database models

schemas/ 

Pydantic request/response schemas

services/ 

Business logic

database/ 

Connection and sessions

config.py 

Configuration

migrations/ 

Alembic migrations

tests/ 

Automated tests

requirements.txt

.env.example

frontend/ 

React application (later)

README.md

.logs/ai/

AI_LOG.md

This is enough structure to keep the application organised without introducing unnecessary complexity.

# 9. What I would build first: backend development roadmap

I would break the backend into six stages. We should finish and test each stage before moving on.

1. **Project setup**
  - Create Python virtual environment.
  - Install FastAPI, SQLAlchemy, Pydantic, PostgreSQL driver and Pytest.
  - Configure database connection.
  - Set up the folder structure.
  - Create a basic FastAPI application.
  (Foundation)
2. **Database implementation**
  - Create all seven database tables.
  - Define primary and foreign keys.
  - Define relationships.
  - Add unique constraints.
  - Populate Umhlanga, Pinetown and sample menu items.
  - Test database connections and queries.
3. **Menu management API**
  - Retrieve menu.
  - Retrieve menu by store, including availability.
  - Add menu items.
  - Edit menu items and prices.
  - Mark items sold out per store.
  - Reactivate sold-out items.
4. **Ordering system**
  - Accept customer orders.
  - Validate customer details and quantities.
  - Calculate totals using database prices.
  - Check store-specific availability.
  - Save order and order items.
  - Implement idempotency.
  (Most important backend functionality)
5. **Kitchen and manager functionality**
  - Retrieve open orders by store.
  - Update order statuses.
  - Enforce valid status transitions.
  - Generate end-of-day summaries.
  - Implement store-specific data filtering.
6. **Testing and deployment**
  - Write automated tests.
  - Test simultaneous order submissions.
  - Test sold-out items.
  - Test store isolation.
  - Test price manipulation.
  - Deploy backend to public HTTPS hosting.
  - Connect React frontend afterwards.

## 10. Tests we absolutely need

The brief specifically mentions automated tests, and testing carries 10% of the assessment.

These are the tests I would prioritise:

| Test | Expected result |
| --- | --- |
| Valid order | Order successfully created |
| Invalid quantity | Request rejected |
| Invalid mobile number | Request rejected |
| Sold-out item | Order rejected |
| Incorrect frontend price | Database price used |
| Double submission | Only one order created |
| Umhlanga isolation | Cannot retrieve Pinetown orders |
| Invalid order status | Update rejected |
| Price modification | Existing orders retain original prices |
| End-of-day summary | Correct totals and counts |

We should use a separate test database so that running tests never damages the actual application data.

---

# 11. Three-day development priorities

Given the time limit, I would avoid spending too long on optional features.

| Priority | Feature |
| --- | --- |
| Critical | Database and store separation |
| Critical | Ordering and server-side pricing |
| Critical | Kitchen order management |
| Critical | Manager menu management |
| Critical | Automated tests |
| Critical | Public deployment |
| Secondary | End-of-day summary |
| Optional | Collection TV board |
| Optional | SMS simulation |
| Optional | Item choices |
| Optional | Offline-friendly pages |

One additional recommendation: don't implement WebSockets, SMS integrations, complicated authentication systems or payment processing unless the core application is already working.

## 12. A few architectural decisions to settle

There are a few details worth deciding before we start writing code.

**1. Database hosting**

- [ ] Supabase PostgreSQL – my recommendation

- [ ] Neon PostgreSQL – another good hosted option

- [ ] Local PostgreSQL during development, choose hosting later

---

**2. Staff access**

- [ ] Shared staff PIN per store, no individual accounts

- [ ] No authentication at all, as a strict interpretation of the brief

A staff PIN is a lightweight access-control mechanism, not individual user accounts. We should make the assumption explicit.

---

**3. Live updates**

- [ ] Polling every few seconds – simpler and recommended

- [ ] WebSockets – more complex, instant updates

---

**4. Order workflow**

- [ ] PENDING → PREPARING → READY → COLLECTED

- [ ] PENDING → ACCEPTED → PREPARING → READY → COLLECTED

---

Confirm architecture and start backend

**My overall advice:** Build a small, well-structured FastAPI application that you understand completely. The assessors are explicitly evaluating whether you understand your code, not how many technologies you can fit into three days.

I would particularly focus on being able to explain SQLAlchemy relationships, database transactions, idempotency, Pydantic validation and how store isolation works. Those are excellent opportunities to demonstrate your backend development knowledge in the code video.

* * *

**You:**

Let's proceed with the backend architecture using these decisions: Database hosting: supabase. Staff access: pin. Live updates: poll. Order workflow: simple. Help me implement the backend step by step, explaining the Python code and every important decision.

* * *

**ChatGPT:**

Excellent. We'll build this as a proper backend project, not just a collection of Python scripts.

I'll take you through the implementation in stages. For every important piece of code, I'll explain:

- What the code does.
- Why we're implementing it this way.
- What each important function, class and variable means.
- How the different components communicate.
- What you should be able to explain to the Pedros assessors.

We'll also make sure that you understand the code rather than blindly copying it. I'll give you the implementation, explain it, and then we'll test it before moving on.

# Backend development – Stage 1: Project setup

## 1. Confirmed architecture

This is the architecture we'll work towards.

(Frontend – later)

**React**

Customer · Kitchen · Manager

↓

(Backend – Python)

**FastAPI**

REST API and request handling

↓

**SQLAlchemy + Pydantic**

Database operations and data validation

↓

(Cloud database)

**Supabase PostgreSQL**

Persistent application data

---

**Other components**

- Alembic – database migrations.
- Pytest – automated testing.
- Polling – periodic updates to the frontend.
- PIN authentication – manager and kitchen access.

A few design decisions are important from the beginning:

1. We will use PostgreSQL as the actual database. Supabase is the hosting platform.
2. We will use SQLAlchemy 2.0 rather than writing all SQL queries manually.
3. We will use Pydantic for validating incoming API requests.
4. We will use `Decimal` for monetary calculations.
5. We will keep the business logic separate from the API endpoints.
6. Staff PINs will be hashed, never stored as plain text. We will also avoid exposing PINs in API responses or logs.

## 2. Create the project

I'm assuming you're using Windows and VS Code.

First, create a folder called:

`pedros-order-ahead`

Open that folder in VS Code.

Open the terminal:

`Terminal → New Terminal`

Make sure you're in the project root.

Run:

```powershell
mkdir backend
cd backend
```

We will work inside the `backend` folder for now. The React frontend will eventually sit alongside it in the main project directory.

## 3. Create a Python virtual environment

Run:

```powershell
python -m venv .venv
```

This creates an isolated Python environment for our project.

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Your terminal should now show something similar to:

```text
(.venv) PS C:\...\pedros-order-ahead\backend>
```

### Why use a virtual environment?

Python packages are normally installed into a Python environment.

Without a virtual environment, installing packages for one project can affect other projects on your computer.

A virtual environment gives us:

- Independent package installations.
- Control over dependency versions.
- A reproducible development environment.
- Cleaner deployment later.

You should activate this environment whenever you work on the backend.

If PowerShell blocks activation, you can temporarily run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate it again.

## 4. Install the required libraries

We'll use the following packages.

| Package | Purpose |
| --- | --- |
| `fastapi` | Builds our REST API |
| `uvicorn` | Runs the Python web server |
| `sqlalchemy` | Communicates with PostgreSQL |
| `psycopg` | PostgreSQL database driver |
| `pydantic-settings` | Manages configuration and environment variables |
| `alembic` | Manages database schema migrations |
| `pytest` | Runs automated tests |
| `httpx` | Allows us to test HTTP endpoints |

Install them:

```powershell
pip install fastapi "uvicorn[standard]" "sqlalchemy>=2.0,<3.0" "psycopg[binary]" pydantic-settings alembic pytest httpx
```

Once installation finishes, generate a dependency file:

```powershell
pip freeze > requirements.txt
```

This records the installed package versions.

**Important:** `requirements.txt` is what allows us to recreate the Python environment on another computer or deployment server.

For this challenge, we want the environment to be reproducible.

## 5. Create the folder structure

Inside `backend`, create the following structure:

**backend/**

.venv/ · Virtual environment (automatically generated)

app/

main.py

api/

core/

db/

models/

schemas/

services/

migrations/

tests/

.env

.env.example

.gitignore

requirements.txt

You can create these manually in VS Code or use PowerShell:

```powershell
mkdir app
mkdir app\api
mkdir app\core
mkdir app\db
mkdir app\models
mkdir app\schemas
mkdir app\services
mkdir migrations
mkdir tests

New-Item app\__init__.py
New-Item app\api\__init__.py
New-Item app\core\__init__.py
New-Item app\db\__init__.py
New-Item app\models\__init__.py
New-Item app\schemas\__init__.py
New-Item app\services\__init__.py
```

### Why organise the project this way?

We are separating different responsibilities.

| Folder | What will go inside |
| --- | --- |
| `api` | Endpoints such as creating orders and retrieving menus |
| `core` | Application configuration and security utilities |
| `db` | Database connection and SQLAlchemy sessions |
| `models` | Python classes representing database tables |
| `schemas` | Pydantic classes for validating API data |
| `services` | Actual restaurant business logic |
| `migrations` | Database schema changes |
| `tests` | Automated tests |

For example, when a customer places an order:

1. The API receives the request.
2. A Pydantic schema validates the submitted information.
3. The order service checks availability and calculates the price.
4. SQLAlchemy saves the order.
5. The API returns the result.

Each component has a specific responsibility.

This separation will make it much easier to explain your code in the assessment video.

## 6. Create the first FastAPI application

Create:

`app/main.py`

Add this code:

```python

from fastapi import FastAPI

# Create the FastAPI application
app = FastAPI(
    title="Pedros Order Ahead API",
    description="Backend API for the Pedros Order Ahead application",
    version="1.0.0"
)

# Root endpoint
@app.get("/")
def root():
    return {
        "message": "Pedros Order Ahead API is running"
    }

# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

```

Let's understand this code.

### A. Import FastAPI

```python
from fastapi import FastAPI
```

We import the `FastAPI` class from the FastAPI library.

A class is essentially a blueprint for creating objects.

Here, we use that class to create our application object.

### B. Create the application

```python
app = FastAPI(
    title="Pedros Order Ahead API",
    description="Backend API for the Pedros Order Ahead application",
    version="1.0.0"
)
```

We instantiate the `FastAPI` class and assign the resulting object to a variable called `app`.

The three arguments configure the application:

- `title`: The name displayed in the API documentation.
- `description`: A short explanation of the API.
- `version`: The API version.

The variable `app` is important because Uvicorn will use it to locate and run our application.

### C. Create an endpoint

```python
@app.get("/")
```

This is a Python decorator.

A decorator modifies or registers a function with another piece of functionality.

In this case, `@app.get("/")` tells FastAPI:

"When somebody sends an HTTP GET request to the root URL `/`, execute the function below."

The function:

```python
def root():
    return {
        "message": "Pedros Order Ahead API is running"
    }
```

returns a Python dictionary.

FastAPI automatically converts that dictionary into a JSON HTTP response.

The client will receive:

```json
{
    "message": "Pedros Order Ahead API is running"
}
```

### D. Health check

```python
@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
```

This creates another endpoint.

A health check allows us to quickly determine whether our backend is running.

Eventually, we can extend this to check whether the PostgreSQL database is reachable too.

For now, it simply checks that the API responds.

## 7. Run your first backend server

From the `backend` directory, run:

```powershell
uvicorn app.main:app --reload
```

Let's break that command down:

| Part | Meaning |
| --- | --- |
| `uvicorn` | Starts the ASGI web server |
| `app.main` | Looks for `main.py` inside the `app` package |
| `:app` | Uses the FastAPI object named `app` |
| `--reload` | Automatically restarts the server when code changes |

You should see something similar to:

```text
INFO: Uvicorn running on http://127.0.0.1:8000
INFO: Application startup complete.
```

Open your browser and visit:

**Your first API endpoints**

**Root endpoint**

127.0.0.1 · Open

---

**Health endpoint**

127.0.0.1 · Open

---

**Interactive API documentation**

127.0.0.1 · Open

The `/docs` page is particularly useful.

FastAPI automatically generates interactive documentation using OpenAPI. Later, we will be able to test our endpoints directly from this page without needing React.

## 8. Write your first automated test

Before connecting the database, let's establish that our API can be tested.

Create:

`tests/test_health.py`

Add:

```python

from fastapi.testclient import TestClient

from app.main import app

# Create a test client for our application
client = TestClient(app)

def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Pedros Order Ahead API is running"
    }

```

### Understanding the test

Let's look at:

```python
client = TestClient(app)
```

`TestClient` allows us to send simulated HTTP requests to our FastAPI application.

We don't need to start a real server to test the endpoints.

Next:

```python
response = client.get("/health")
```

This sends a GET request to our health endpoint and stores the response.

Then:

```python
assert response.status_code == 200
```

We check that the server returned HTTP status code 200, meaning the request succeeded.

Finally:

```python
assert response.json() == {"status": "healthy"}
```

We check that the actual response contains the expected JSON data.

If any assertion fails, Pytest reports a failed test.

Run the tests from the backend directory:

```powershell
python -m pytest -v
```

You should see two passing tests.

## 9. Create your `.gitignore`

This is particularly important because we will eventually have database credentials and staff PIN configuration.

Create `.gitignore` in the main project root (not just inside `backend`):

```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/

# Virtual environments
.venv/
venv/

# Environment variables and secrets
.env
.env.*
!.env.example

# Testing
.pytest_cache/
.coverage
htmlcov/

# IDE
.vscode/

# Operating system
.DS_Store
Thumbs.db
```

We will create `.env` when connecting to Supabase.

Never commit your real database connection string or other secrets to GitHub.

Also, remember that the challenge requires you to preserve your AI conversations in `.logs/ai/` and complete `AI_LOG.md`. Don't forget to save this conversation using the chat export or copying it into the required log format. Keep the logs unedited and remove any credentials if they accidentally appear.

---

# Stage 1 completion checklist

**Your progress** · **0/9**

- [ ] Created the pedros-order-ahead project

- [ ] Created and activated the Python virtual environment

- [ ] Installed the Python dependencies

- [ ] Created the backend folder structure

- [ ] Created app/main.py

- [ ] Successfully started the FastAPI server

- [ ] Opened the interactive /docs page

- [ ] Created and passed both Pytest tests

- [ ] Created the root .gitignore

# What comes next: Stage 2 – Supabase and database connection

Once this stage works, we'll move on to the actual database.

We'll do the following:

1. Create a Supabase project.
2. Configure the PostgreSQL connection.
3. Create our SQLAlchemy database engine.
4. Understand database sessions and connection pooling.
5. Create our first SQLAlchemy model.
6. Configure Alembic.
7. Create the seven main database tables.
8. Populate the two stores and sample menu data.

One thing I particularly want to teach you in Stage 2 is the difference between a **database engine, a database connection and a database session**. These concepts are important when building real Python backend applications.

(Next milestone)  **Connect Python to Supabase PostgreSQL.**

For now, complete Stage 1 and tell me whether both tests pass. If you encounter an error, send me the full terminal output. We'll resolve it before moving forward.

* * *

**You:**

so this is what i did so far. i created the supabase database and connected it using the url. the .env.example has this DATABASE_URL=postgresql+psycopg://postgres.[PROJECT-REF]:[YOUR-PASSWORD]@aws-0-[REGION].pooler.supabase.com:5432/postgres. but it has all the correct information in the brackets in the .env. i then created this small test # backend/check_db.py (throwaway test file)
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])

with engine.connect() as conn:
    print(conn.execute(text("select version()")).scalar()) 

This printed the version succesfully indicating that it is connected. Now i just need to go from here. should we work on the sqlalchemy or start making the tables

* * *

**ChatGPT:**

You're in a good position. Since your connection test successfully returned the PostgreSQL version, we've confirmed that:

- Your Supabase PostgreSQL database is running.
- Your connection string is valid.
- Your Python environment can communicate with Supabase.
- SQLAlchemy can establish a database connection using the Psycopg driver.

**My recommendation: configure SQLAlchemy properly first, then create the tables using SQLAlchemy models.**

I would not start writing raw SQL to create the tables. We want SQLAlchemy to define the database structure so that our Python code and PostgreSQL schema stay consistent.

The workflow will be:

**1. Configure SQLAlchemy**

Engine, session factory and database dependencies

↓

**2. Create SQLAlchemy models**

Define Python classes representing database tables

↓

**3. Configure Alembic**

Track and apply database schema changes

↓

**4. Create database tables**

Apply migrations to Supabase PostgreSQL

There is a good reason for this order: SQLAlchemy models describe what the tables should look like, while Alembic manages how those tables are created and changed over time.

Let's implement this properly.

# Stage 2 – SQLAlchemy database configuration

## 1. Install the missing package

Your test uses:

```python
from dotenv import load_dotenv
```

That comes from `python-dotenv`, which is separate from `pydantic-settings`.

Install it:

```powershell
pip install python-dotenv
```

Update your requirements:

```powershell
pip freeze > requirements.txt
```

You can actually remove `python-dotenv` later if we decide to use only Pydantic Settings to load environment variables. For now, let's keep your existing setup working.

## 2. Understand the three main SQLAlchemy components

Before writing code, I want you to understand three concepts.

### A. Database engine

The engine is the central object SQLAlchemy uses to manage connections to the database.

```python
engine = create_engine(DATABASE_URL)
```

Think of it as the component responsible for managing communication between your Python application and PostgreSQL.

It handles things like:

- Creating database connections.
- Managing connection pooling.
- Establishing connections when required.
- Sending SQL statements to PostgreSQL.

One important detail: creating an engine does not necessarily open a database connection immediately. It normally establishes connections when they are first requested.

### B. Database session

A session represents a unit of interaction with the database.

For example, imagine creating a customer order.

Your Python code might:

1. Create an order object.
2. Add it to the session.
3. Add the order items.
4. Commit the transaction.

The session tracks these operations and coordinates the database transaction.

```python
db.add(order)
db.commit()
```

The `commit()` operation tells PostgreSQL to permanently save the transaction.

If something goes wrong, we can use:

```python
db.rollback()
```

This reverses the uncommitted changes in the current transaction.

### C. Session factory

We don't want to manually configure a new session every time we need database access.

Instead, we create a session factory:

```python
SessionLocal = sessionmaker(bind=engine)
```

Whenever we need to interact with the database, we call:

```python
db = SessionLocal()
```

This creates a new session.

Each incoming API request will eventually get its own database session, which will be closed when the request finishes.

This is important because we don't want different customer requests accidentally sharing the same session.

## 3. Create the database configuration

Let's create two files inside `app/db/`:

- `base.py` – defines the foundation for all database models.
- `session.py` – configures the database engine and sessions.

We also need a configuration file inside `app/core/`.

### A. Configure environment variables

Create:

`app/core/config.py`

```python

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )

settings = Settings()

```

**What's happening here?**

`BaseSettings` is a Pydantic class designed to load and validate application configuration.

```python
class Settings(BaseSettings):
    DATABASE_URL: str
```

We define `DATABASE_URL` as a required string.

Pydantic Settings automatically looks for an environment variable called `DATABASE_URL`. It can also load it from our `.env` file because we specified:

```python
model_config = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8"
)
```

Finally:

```python
settings = Settings()
```

Creates an instance of our configuration class.

We can now access the database URL anywhere in our application using:

```python
settings.DATABASE_URL
```

**Why use this instead of `os.environ`?**

It gives us centralised configuration and automatic validation. If the database URL is missing, the application will fail immediately with a useful configuration error rather than failing later when we attempt a query.

Your `.env` should contain:

```env
DATABASE_URL=postgresql+psycopg://your-actual-connection-string
```

Your `.env.example` should contain the placeholder version, never the actual password.

### B. Create the SQLAlchemy base class

Create:

`app/db/base.py`

```python

from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

```

This is a very small file, but it is important.

`DeclarativeBase` is provided by SQLAlchemy 2.0.

We inherit from it to create our own base class called `Base`.

All our database models will inherit from this class.

For example, later we will create:

```python
class Store(Base):
    ...
```

SQLAlchemy uses this inheritance to recognise the class as a database model.

It also registers the model's table information in:

```python
Base.metadata
```

The metadata object contains information about all the tables, columns, constraints and relationships defined by our models.

This is how SQLAlchemy knows what database structure should exist.

### C. Create the database engine and session factory

Create:

`app/db/session.py`

```python

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# Create the database engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True
)

# Create the session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False
)

# Dependency for providing database sessions
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()

```

Let's break this down carefully.

**1. Creating the engine**

```python
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True
)
```

We create the engine using the connection string loaded from our configuration.

The interesting parameter here is:

```python
pool_pre_ping=True
```

SQLAlchemy uses a connection pool to reuse database connections rather than opening a completely new connection for every query.

However, database connections can sometimes become stale.

`pool_pre_ping=True` tells SQLAlchemy to check whether a pooled connection is still alive before using it. If the connection is no longer valid, SQLAlchemy attempts to obtain a working one.

This is useful for an application hosted online, where database connections might be interrupted.

**2. Creating the session factory**

```python
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False
)
```

`sessionmaker` is a factory that creates SQLAlchemy sessions.

Let's examine the arguments.

| Parameter | Meaning |
| --- | --- |
| `bind=engine` | Connects sessions to our PostgreSQL engine |
| `autoflush=False` | Prevents automatic flushing before queries |
| `autocommit=False` | Requires explicit transaction commits |
| `expire_on_commit=False` | Keeps loaded object attributes accessible after committing |

The last parameter is particularly useful when returning an order after saving it.

Without it, SQLAlchemy normally expires loaded object attributes after a commit, meaning it may need to query the database again to retrieve them.

**3. The `get_db()` function**

This is going to be used by FastAPI.

```python
def get_db():
    db = SessionLocal()
```

Creates a new database session.

Now look at:

```python
try:
    yield db
finally:
    db.close()
```

This is an example of a Python generator being used as a dependency.

The `yield` statement temporarily provides the database session to the API endpoint.

After the endpoint finishes, the `finally` block runs and closes the session, including when an exception occurs.

We will eventually use it like this:

```python
@app.get("/orders")
def get_orders(db: Session = Depends(get_db)):
    ...
```

FastAPI handles calling `get_db()` and cleaning up the session after the request.

This is much safer than creating one global database session and sharing it across requests.

## 4. Test the new database configuration

Before creating any tables, let's verify that our new configuration works.

You can keep your `check_db.py` temporarily, but update it to use our new configuration.

`backend/check_db.py`

```python

from sqlalchemy import text

from app.db.session import engine

def check_database_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("SELECT version()")
            )

            print("Database connection successful!")
            print(result.scalar())

    except Exception as error:
        print("Database connection failed!")
        print(error)

if __name__ == "__main__":
    check_database_connection()

```

Run:

```powershell
python check_db.py
```

You should get the PostgreSQL version again.

Notice how we no longer need:

```python
import os
from dotenv import load_dotenv
```

Our `config.py` now handles environment variables centrally.

We also use:

```python
from app.db.session import engine
```

This means every part of our application can import and reuse the same engine configuration.

We should eventually remove this throwaway script once we've integrated proper database health checks and tests.

---

# 5. Understand how everything fits together

At this point, our database architecture looks like this:

**config.py**

Loads DATABASE_URL from .env

↓

**session.py**

Creates the engine and session factory

↓

**base.py**

Provides the base class and metadata for database models

↓

**SQLAlchemy models**

Define stores, menu items, orders, order items, etc.

↓

**Supabase PostgreSQL**

Stores the actual data

One distinction worth remembering for your code video:

- The **engine** manages database connectivity.
- The **session factory** creates database sessions.
- A **session** manages a particular unit of database work.
- The **Base class** provides the foundation for our ORM models.
- The **models** define the actual database structure.

## 6. One more important thing: Supabase connection pooling

Your connection string uses:

```text
pooler.supabase.com:5432
```

That's the Supabase session pooler, assuming you selected the session-mode connection string.

Supabase offers different connection methods:

| Connection | Typical port | Purpose |
| --- | --- | --- |
| Direct connection | 5432 | Direct database access |
| Session pooler | 5432 | Persistent client connections |
| Transaction pooler | 6543 | Short-lived transaction-level connections |

For our SQLAlchemy application, the session pooler is a reasonable choice, especially if your hosting environment cannot use Supabase's direct IPv6 connection.

We can keep your existing connection since it has already worked. We'll also use a separate migration connection strategy if needed when configuring Alembic.

Supabase connection information: [Database connection documentation](https://supabase.com/docs/guides/database/connecting-to-postgres?utm_source=chatgpt.com).

---

# 7. What we're building next: SQLAlchemy models

Now we can move to the interesting part: actually designing the database.

I want to build the models in a deliberate order because some tables depend on others.

(Next implementation stage)

| Order | Model | Purpose |
| --- | --- | --- |
| 1 | Store | Umhlanga and Pinetown |
| 2 | MenuCategory | Food categories |
| 3 | MenuItem | Shared menu and prices |
| 4 | StoreItemAvailability | Store-specific sold-out status |
| 5 | Order | Customer orders |
| 6 | OrderItem | Individual items in orders |
| 7 | OrderStatusHistory | Tracks order progress |

We'll cover:

- SQLAlchemy columns and data types.
- Primary keys and foreign keys.
- One-to-many relationships.
- `relationship()` versus `ForeignKey`.
- Unique constraints and indexes.
- Cascading behaviour.
- Handling monetary values using `Numeric` and `Decimal`.
- Why order items need historical price snapshots.

After that, we'll use Alembic to create the actual PostgreSQL tables.

**Before we move on, complete this checkpoint:**

1. Create `app/core/config.py`.
2. Create `app/db/base.py`.
3. Create `app/db/session.py`.
4. Update and run `check_db.py`.

Tell me whether the new connection test succeeds. Then we'll start with our first SQLAlchemy model: `Store`.

I recommend doing the models one at a time, so you understand the database design rather than ending up with seven large classes that you can't explain.

* * *

**You:**

yes the new check_db.py works and the files are created. this is the current directory organisation: Pedros challenge/
├── .env
├── .env.example
├── Pedros Plan.md
├── Pedros Plan.txt
├── README.md
├── requirements.txt
├── backend/
│   ├── __init__.py
│   ├── check_db.py
│   └── app/
│       ├── main.py
│       ├── api/
│       │   └── __init__.py
│       ├── core/
│       │   ├── __init__.py
│       │   └── config.py
│       ├── db/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   └── session.py
│       ├── models/
│       │   └── __init__.py
│       ├── schemas/
│       │   └── __init__.py
│       └── services/
│           └── __init__.py
├── migrations/  (currently empty)
└── backend/tests/  (currently empty)

I had an error so i moved .env to inside the backend.

* * *

**ChatGPT:**

Excellent. Your database connection is now working, and your directory structure is organised well. We can move on to building the actual database structure.

There is just one thing I want to fix before we continue: **how your application locates the `.env` file.**

## 1. Your `.env` file location

Moving `.env` into `backend/` is perfectly fine. The problem is that your current configuration uses:

```python
model_config = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8"
)
```

The path `.env` is relative to the directory from which you run Python, not necessarily the directory containing `config.py`.

For example:

- Running Python from `backend/` will find `backend/.env`.
- Running Python from the project root will look for `.env` in the project root.

Let's make the path reliable regardless of where you run the application.

Replace your `backend/app/core/config.py` with:

```python

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Find the backend directory, then locate its .env file.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

class Settings(BaseSettings):
    DATABASE_URL: str

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8"
    )

settings = Settings()

```

**What changed?**

- `Path(__file__)` identifies the location of `config.py`.
- `.resolve()` converts it into an absolute path.
- `.parents[2]` moves up from `core/` to `backend/`.
- ` / ".env"` constructs the path to your environment file.

This means the application will consistently find `backend/.env`.

Keep `.env.example` in the same `backend/` directory, containing the example connection string but never your actual password.

## 2. Your directory structure

Your current structure is good. I would keep it mostly as it is:

```text

Pedros challenge/
├── .gitignore
├── README.md
├── requirements.txt
├── Pedros Plan.md
├── Pedros Plan.txt
│
├── backend/
│   ├── .env
│   ├── .env.example
│   ├── __init__.py
│   ├── check_db.py
│   │
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── core/
│   │   │   └── config.py
│   │   ├── db/
│   │   │   ├── base.py
│   │   │   └── session.py
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   │
│   ├── migrations/
│   └── tests/

```

I suggest moving your currently empty `migrations/` and `backend/tests/` directories together under `backend/`. This keeps the backend self-contained. We'll configure Alembic to use that migration directory when we reach it.

Also, make sure your root `.gitignore` includes:

```gitignore
# Environment variables and secrets
.env
.env.*
!.env.example

# Python
__pycache__/
*.py[cod]
.venv/
venv/

# Testing
.pytest_cache/
.coverage
htmlcov/

# IDE
.vscode/
```

The `.env.example` exception is important: we want Git to track the example configuration, but never the real credentials.

---

## 3. What we're building next: the database models

Now that SQLAlchemy can connect to PostgreSQL, we can start defining the database tables.

Remember, we're using SQLAlchemy's ORM. Instead of manually writing SQL statements to create tables, we define Python classes. SQLAlchemy translates these classes into database tables through Alembic migrations.

Our initial database will have these tables:

**Initial database design**

**Stores**

Umhlanga and Pinetown.

**Menu categories and menu items**

Shared menu, descriptions and prices.

**Store item availability**

Whether each menu item is available at each store.

**Orders and order items**

Customer details, order totals and snapshots of item prices.

**Order status history**

Records when an order moves between statuses.

**Staff credentials**

Securely stored PIN hashes and staff permissions.

We'll build these in a sensible order, explain every SQLAlchemy concept as we encounter it, and then use Alembic to generate the tables in Supabase.

**One important design decision:** the menu and prices will be shared between both stores, but availability and orders will be store-specific. This will be enforced by the backend and database, not just by the React frontend.

## 4. First step: create the Store model

Let's start with the simplest table: `stores`.

Create a new file:

`backend/app/models/store.py`

We'll use SQLAlchemy 2.0's typed ORM syntax. Here is the first model:

```python

from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

class Store(Base):
    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    location: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

```

A few concepts we'll explore as we build this:

- `__tablename__` specifies the PostgreSQL table name.
- `Mapped[int]` tells SQLAlchemy that this attribute represents an integer database field.
- `mapped_column()` defines the column's database properties.
- `primary_key=True` makes `id` the primary key.
- `unique=True` prevents two stores from having the same name.
- `nullable=False` means the database requires a value.
- `default=True` makes a new store active by default.

For now, don't create the other models or tables yet. I want to build and understand each part properly before connecting all the relationships.

**Your next task:** create `store.py` with the code above. Then we'll work through the model line by line, add it to the models package, and build the menu models next.

* * *

**You:**

done

* * *

**ChatGPT:**

Great. We now have our first SQLAlchemy model: `Store`.

Before creating the next model, let's make sure you understand what we've just created and how SQLAlchemy uses it.

## 1. Register the Store model

Open:

`backend/app/models/__init__.py`

Add:

```python
from app.models.store import Store
```

This makes it easier to import all our models from one place later, particularly when configuring Alembic.

For example, instead of importing every model individually throughout the application, we can eventually use:

```python
from app.models import Store, MenuItem, Order
```

We'll add each new model to this file as we create it.

## 2. Understand how the model works

Your `Store` class inherits from `Base`:

```python
class Store(Base):
```

Remember the `Base` class we created earlier?

```python
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass
```

`DeclarativeBase` provides SQLAlchemy with the functionality to interpret Python classes as database table definitions.

When `Store` inherits from `Base`, SQLAlchemy registers its table information in:

```python
Base.metadata
```

This metadata is essentially a collection of information about all the tables in your application.

It describes:

- Table names.
- Column names and data types.
- Primary keys.
- Foreign keys.
- Constraints and relationships.

Alembic will eventually inspect this metadata to determine which tables need to be created or changed in PostgreSQL.

### Understanding `Mapped` and `mapped_column`

Consider:

```python
id: Mapped[int] = mapped_column(primary_key=True)
```

There are two separate things happening here.

**First: `Mapped[int]`**

This is a Python type annotation that tells SQLAlchemy this attribute represents a mapped integer value.

It also helps your IDE understand what type of value should be assigned to `id`.

**Second: `mapped_column()`**

This defines the actual database column.

In this case, we're telling SQLAlchemy:

- Create a column called `id`.
- Store integer values.
- Use it as the primary key.

The same principle applies to the other columns.

## 3. Next model: MenuCategory

We need categories to organise the menu, for example:

- Burgers
- Chicken
- Wraps
- Sides
- Drinks

Rather than storing the category name repeatedly for every menu item, we'll create a separate table.

Create:

`backend/app/models/menu.py`

Add the following:

```python

from sqlalchemy import String, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class MenuCategory(Base):
    __tablename__ = "menu_categories"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    items: Mapped[list["MenuItem"]] = relationship(
        back_populates="category"
    )

class MenuItem(Base):
    __tablename__ = "menu_items"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    category_id: Mapped[int] = mapped_column(
        ForeignKey("menu_categories.id"),
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    price: Mapped[float] = mapped_column(
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    category: Mapped["MenuCategory"] = relationship(
        back_populates="items"
    )

```

**Important:** There is one deliberate issue in this first draft that we should correct before using it: prices should not use `float`. Financial values need exact decimal representation. We'll use `Decimal` and PostgreSQL `NUMERIC(10, 2)` in the corrected version, rather than leave this as written.

Also, `ForeignKey` establishes the database constraint, while `relationship()` gives SQLAlchemy an object-level way to navigate between related records. We'll explore both when we finish this model.

## 4. Your next task

Let's make the following changes:

1. Add the `MenuCategory` and `MenuItem` classes to `menu.py`.
2. Correct the price field to use `Decimal` and `Numeric(10, 2)`:

```python
from decimal import Decimal
from sqlalchemy import Numeric
```

Then define the price as:

```python
price: Mapped[Decimal] = mapped_column(
    Numeric(10, 2),
    nullable=False
)
```

3. Update `models/__init__.py`:

```python
from app.models.store import Store
from app.models.menu import MenuCategory, MenuItem
```

We'll then move on to store-specific item availability, which is an important part of ensuring Umhlanga and Pinetown can independently mark items as sold out.

Take your time with this one. The relationship between categories and menu items is one of the most important ORM concepts in this project.

* * *

**You:**

done

* * *

**ChatGPT:**

Excellent. We now have three models defined:

1. `Store`
2. `MenuCategory`
3. `MenuItem`

The next step is particularly important for the challenge because **each Pedro's store must be able to manage its own stock availability without changing the shared menu.**

## 1. Understanding the relationship we need

Imagine that Pedro's has the following shared menu:

| Menu item | Price |
| --- | --- |
| Chicken Burger | R65.00 |
| Chicken Wrap | R59.00 |
| Chips | R25.00 |
| Coke | R20.00 |

Both Umhlanga and Pinetown use this exact menu and price list.

However, imagine Umhlanga runs out of chips while Pinetown still has chips available.

We don't want to change `MenuItem.is_active` to false because that would disable chips for both stores.

Instead, we'll create a separate table:

**`store_item_availability`**

**Shared menu**

**Chips — R25.00**

One shared menu item

**Umhlanga**

(Sold out)

is_available = False

**Pinetown**

(Available)

is_available = True

This is an example of a many-to-many relationship:

- One store has many menu items.
- One menu item can be available at many stores.
- Each store-item combination has its own availability record.

This is why we use a separate table rather than putting a `store_id` directly inside `menu_items`.

## 2. Create the StoreItemAvailability model

Open:

`backend/app/models/menu.py`

Add the following imports:

```python
from sqlalchemy import UniqueConstraint
```

Then add this class underneath `MenuItem`:

```python

class StoreItemAvailability(Base):
    __tablename__ = "store_item_availability"

    __table_args__ = (
        UniqueConstraint(
            "store_id",
            "menu_item_id",
            name="uq_store_menu_item"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    store_id: Mapped[int] = mapped_column(
        ForeignKey("stores.id"),
        nullable=False
    )

    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id"),
        nullable=False
    )

    is_available: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    store: Mapped["Store"] = relationship()

    menu_item: Mapped["MenuItem"] = relationship()

```

Add the following to the imports at the top of `menu.py`:

```python
from app.models.store import Store
```

And update `backend/app/models/__init__.py`:

```python
from app.models.store import Store
from app.models.menu import (
    MenuCategory,
    MenuItem,
    StoreItemAvailability
)
```

## 3. Let's understand the important parts

**A. Foreign keys**

```python
store_id: Mapped[int] = mapped_column(
    ForeignKey("stores.id"),
    nullable=False
)
```

This creates a foreign key pointing to the `id` column in the `stores` table.

It means an availability record cannot refer to a store that doesn't exist.

The same applies to `menu_item_id`, which references `menu_items.id`.

**B. UniqueConstraint**

```python
__table_args__ = (
    UniqueConstraint(
        "store_id",
        "menu_item_id",
        name="uq_store_menu_item"
    ),
)
```

This is particularly important.

Suppose we accidentally try to create two availability records for:

- Store ID: 1
- Menu Item ID: 3

The database will reject the second record.

Why? Because we only want one availability setting for each store-menu item combination.

This is called a *composite unique constraint*: the combination of two columns must be unique.

**C. Relationships**

```python
store: Mapped["Store"] = relationship()
menu_item: Mapped["MenuItem"] = relationship()
```

These allow SQLAlchemy to navigate between related Python objects.

For example, if `availability` is an instance of `StoreItemAvailability`, we can access:

```python
availability.store.name
availability.menu_item.name
```

SQLAlchemy will retrieve the associated records when needed.

Notice that `ForeignKey` and `relationship()` do different jobs:

| Feature | Purpose |
| --- | --- |
| `ForeignKey` | Enforces the relationship in PostgreSQL |
| `relationship()` | Allows navigation between Python objects through SQLAlchemy |

## 4. One small improvement to make now

We should also add relationships in the `Store` and `MenuItem` models so we can navigate in both directions.

In `store.py`, add:

```python
from sqlalchemy.orm import relationship
```

Then inside `Store`:

```python
availability: Mapped[list["StoreItemAvailability"]] = relationship(
    back_populates="store"
)
```

In `menu.py`, change the `store` relationship inside `StoreItemAvailability` to:

```python
store: Mapped["Store"] = relationship(
    back_populates="availability"
)
```

Also inside `MenuItem`, add:

```python
availability: Mapped[list["StoreItemAvailability"]] = relationship(
    back_populates="menu_item"
)
```

And change the relationship inside `StoreItemAvailability` to:

```python
menu_item: Mapped["MenuItem"] = relationship(
    back_populates="availability"
)
```

This gives us bidirectional relationships.

For example:

```python
store.availability
availability.store
```

Both directions work.

---

## 5. What comes next?

Once you've completed this, we'll move on to the most important part of the database: **orders and order items**.

That is where we'll introduce:

- SQLAlchemy relationships between orders and their items.
- `Decimal` and `Numeric` for accurate order totals.
- Order status management.
- Price snapshots so historical orders retain the price charged even if the shared menu price changes later.
- Database constraints to protect against invalid data.

Don't create the order models just yet. Get the availability model working first, and let me know when you're done.

* * *

**You:**

when i added availability: Mapped[list["StoreItemAvailability"]] = relationship(
    back_populates="store"
) to the Store class the StoreItemAvailability had a yellow line so i added from backend.app.models.menu import StoreItemAvailability. now store.py looks like this: 
from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from sqlalchemy.orm import relationship

from backend.app.models.menu import StoreItemAvailability


class Store(Base):
    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    location: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )
    
    availability: Mapped[list["StoreItemAvailability"]] = relationship(
    back_populates="store"
    )

* * *

**ChatGPT:**

Good catch. The yellow line was most likely your IDE warning that it couldn't resolve the `StoreItemAvailability` type annotation.

However, **the import you added introduces a circular import**, which we should avoid.

Let's look at why.

## 1. Why the circular import happens

Currently:

- `store.py` needs `StoreItemAvailability` from `menu.py`.
- `menu.py` needs `Store` from `store.py`.

This creates a circular dependency:

**store.py**

Needs `StoreItemAvailability`

↓

**menu.py**

Needs `Store`

Python may try to load one module before the other has finished initialising. This can cause import errors.

## 2. The correct solution: use TYPE_CHECKING

Python provides a special mechanism for imports that are only needed for type checking.

In `store.py`, remove:

```python
from backend.app.models.menu import StoreItemAvailability
```

Then update your imports and class as follows:

```python

from typing import TYPE_CHECKING

from sqlalchemy import String, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.menu import StoreItemAvailability

class Store(Base):
    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    location: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    availability: Mapped[list["StoreItemAvailability"]] = relationship(
        back_populates="store"
    )

```

### What does TYPE_CHECKING do?

```python
from typing import TYPE_CHECKING
```

`TYPE_CHECKING` is a special constant from Python's typing module.

It is:

- `True` when a static type checker analyses your code.
- `False` when Python runs your application normally.

Therefore:

```python
if TYPE_CHECKING:
    from app.models.menu import StoreItemAvailability
```

Your IDE can see the class and understand its type, but Python doesn't execute that import at runtime.

The quotation marks around `"StoreItemAvailability"` are also important. They make it a forward reference: Python treats it as a type name to be resolved later rather than immediately evaluating the class.

SQLAlchemy can resolve the relationship using the mapped class registry once all the models have been imported.

## 3. Important: keep your imports consistent

I noticed you used:

```python
from backend.app.models.menu import StoreItemAvailability
```

But elsewhere you've been using:

```python
from app.db.base import Base
```

When running your backend from the `backend` directory, use `app` consistently:

```python
from app.models.store import Store
from app.models.menu import MenuItem
```

Avoid mixing `backend.app` and `app` imports. Python can potentially treat them as two different module paths, which can cause duplicate model registrations and other problems.

## 4. One more thing in menu.py

In `menu.py`, you can use the same approach for the `Store` type:

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.store import Store
```

This avoids the circular import in the other direction too.

Your relationship definitions should now be:

**In `Store`:**

```python
availability: Mapped[list["StoreItemAvailability"]] = relationship(
    back_populates="store"
)
```

**In `StoreItemAvailability`:**

```python
store: Mapped["Store"] = relationship(
    back_populates="availability"
)
```

---

## 5. Let's test the models before moving on

After making these changes, run this command from your `backend/` directory:

```powershell
python -c "from app.models import Store, MenuCategory, MenuItem, StoreItemAvailability; print('All models imported successfully')"
```

For this to work, your `app/models/__init__.py` must export all four classes.

(Expected output)

```text
All models imported successfully
```

If it works, we've confirmed that Python can import the models without the circular import preventing initialisation.

**Send me the result before we continue to the order models.**

* * *

**You:**

it works (.venv) PS C:\Users\Vishay\Documents\Pedros challenge\backend> python -c "from app.models import Store, MenuCategory, MenuItem, StoreItemAvailability; print('All models imported successfully')"
All models imported successfully

* * *

**ChatGPT:**

Perfect!  (All models imported successfully)

That confirms a few important things:

1. Python can import all four models.
2. Your `app.models` package is exporting the classes correctly.
3. The circular import issue has been resolved.
4. SQLAlchemy can load the model definitions without an import failure.

We're making good progress. Now let's build the order system.

# Next stage: Orders and Order Items

This is arguably the most important part of the database because it handles the actual customer transactions.

## 1. Understand the relationship

An order can contain multiple items.

For example, a customer might place this order:

**Order U001** · (PENDING)

Umhlanga · Customer: John

---

**Chicken Burger × 2**
R130.00

**Chips × 1**
R25.00

**Coke × 2**
R40.00

---

**Total** · **R195.00**

We don't want to store all these items in a single column in the `orders` table.

Instead, we'll use two tables:

- `orders`: stores the general order information.
- `order_items`: stores each individual item belonging to that order.

The relationship is:

**orders**

id · store_id · order_number · customer_name · status · total

↓ · One-to-many relationship

**order_items**

id · order_id · menu_item_id · item_name · quantity · unit_price

One order can have many order items, but each order item belongs to one order.

## 2. Important design decision: price snapshots

There's something important we need to account for.

Imagine a customer orders a Chicken Burger for R65 today.

Next week, the manager increases the price to R70.

We must ensure that the customer's historical order still shows R65.

Therefore, `order_items` will store a snapshot of:

- The item name at the time of ordering.
- The unit price at the time of ordering.
- The quantity ordered.

This means historical orders won't change when the shared menu changes.

We will also store the order total calculated by the backend, using the database prices.

## 3. Create order.py

Create:

`backend/app/models/order.py`

Add the following code:

```python

from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    String,
    Integer,
    ForeignKey,
    Numeric,
    DateTime,
    UniqueConstraint,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.store import Store
    from app.models.menu import MenuItem

class Order(Base):
    __tablename__ = "orders"

    __table_args__ = (
        UniqueConstraint(
            "store_id",
            "order_number",
            name="uq_store_order_number"
        ),
        CheckConstraint(
            "total >= 0",
            name="ck_order_total_nonnegative"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    store_id: Mapped[int] = mapped_column(
        ForeignKey("stores.id"),
        nullable=False
    )

    order_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    customer_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    mobile_number: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="PENDING",
        nullable=False
    )

    total: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    idempotency_key: Mapped[UUID] = mapped_column(
        unique=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    store: Mapped["Store"] = relationship()

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan"
    )

class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False
    )

    menu_item_id: Mapped[int] = mapped_column(
        ForeignKey("menu_items.id"),
        nullable=False
    )

    item_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False
    )

    order: Mapped["Order"] = relationship(
        back_populates="items"
    )

    menu_item: Mapped["MenuItem"] = relationship()

```

## 4. Understand some important decisions

There are several new concepts here.

**A. UUID and idempotency**

```python
idempotency_key: Mapped[UUID] = mapped_column(
    unique=True,
    nullable=False
)
```

This helps prevent duplicate orders.

Imagine a customer presses the order button twice because the page appears frozen.

The frontend will generate a UUID for the order attempt and send it with the request. If the same request reaches the server twice, the backend can recognise that it has already processed that key.

The unique database constraint protects against two simultaneous requests creating duplicate orders. We'll implement the full behaviour in the service layer later.

**B. Why mobile_number is a String**

Phone numbers aren't quantities.

For example, a South African number might be stored as:

`+27821234567`

We don't want Python or PostgreSQL treating this as a number and removing the `+` or leading zero.

**C. Why Decimal instead of float**

We previously corrected your menu price to use `Decimal`.

We're doing the same here:

```python
total: Mapped[Decimal] = mapped_column(
    Numeric(10, 2),
    nullable=False
)
```

`Numeric(10, 2)` allows up to ten digits in total, with two digits after the decimal point.

For example:

- `65.00`
- `1250.50`
- `99999999.99`

This avoids floating-point rounding problems when calculating money.

**D. Why cascade is used**

```python
cascade="all, delete-orphan"
```

This tells SQLAlchemy that order items belong to their parent order.

If an order is deleted through the ORM, its associated order items are deleted too. We should generally avoid deleting completed orders in this application, but the relationship behaviour is useful when managing dependent records.

**E. Why we have both menu_item_id and item_name**

`menu_item_id` links the order item to the original menu item.

`item_name` preserves what the item was called when the order was placed.

This is useful for historical records and reporting.

## 5. Add the models to your package

Open:

`backend/app/models/__init__.py`

Add:

```python
from app.models.order import Order, OrderItem
```

Your file should now contain:

```python
from app.models.store import Store

from app.models.menu import (
    MenuCategory,
    MenuItem,
    StoreItemAvailability
)

from app.models.order import (
    Order,
    OrderItem
)
```

## 6. Test the imports

Run this from your `backend/` directory:

```powershell
python -c "from app.models import Store, MenuCategory, MenuItem, StoreItemAvailability, Order, OrderItem; print('All models imported successfully')"
```

Expected output:

```text
All models imported successfully
```

---

**One note:** we're deliberately not creating the tables in Supabase yet. We still need to add status history and staff credentials, review the model constraints, and configure Alembic. That way, our first migration creates a coherent database rather than requiring lots of corrective migrations immediately afterwards.

Once the imports work, we'll build the order status history table and examine how to enforce the `PENDING → PREPARING → READY → COLLECTED` workflow.

* * *

**You:**

done (.venv) PS C:\Users\Vishay\Documents\Pedros challenge\backend> python -c "from app.models import Store, MenuCategory, MenuItem, StoreItemAvailability, Order, OrderItem; print('All models imported successfully')"
All models imported successfully

* * *

**ChatGPT:**

Excellent. All six models are now importing successfully.

We've established the main database structure for stores, menus, availability and orders. Now we need to handle something important for the kitchen workflow: **tracking changes to an order's status.**

# 1. Order status history

Remember our order workflow:

1. **PENDING**
  Customer has placed the order.
2. **PREPARING**
  Kitchen staff have started preparing it.
3. **READY**
  The order is ready for collection.
4. **COLLECTED**
  Customer has collected the order.

Currently, our `orders` table only stores the current status.

For example:

| Order | Current status |
| --- | --- |
| U001 | PREPARING |
| U002 | READY |
| U003 | PENDING |

But what if the manager wants to know how long orders took to prepare? Or when an order was marked ready?

We need a history of status changes.

## 2. Create OrderStatusHistory

Create a new file:

`backend/app/models/order_status_history.py`

Add:

```python

from datetime import datetime, timezone

from sqlalchemy import String, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

class OrderStatusHistory(Base):
    __tablename__ = "order_status_history"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False
    )

    old_status: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    new_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    order: Mapped["Order"] = relationship(
        back_populates="status_history"
    )

```

### Understanding the fields

- `order_id`: Identifies which order was updated.
- `old_status`: The status before the change.
- `new_status`: The status after the change.
- `changed_at`: Records when the change occurred.
- `order`: Allows SQLAlchemy to navigate back to the associated order.

Notice that `old_status` allows `None`.

This is because when an order is first created, it doesn't have a previous status. Its first history record will look like:

| old_status | new_status |
| --- | --- |
| NULL | PENDING |

Subsequent records might look like:

| old_status | new_status |
| --- | --- |
| PENDING | PREPARING |
| PREPARING | READY |
| READY | COLLECTED |

This gives us a complete audit trail.

## 3. Connect the history to Order

Open `backend/app/models/order.py`.

Add this inside the `TYPE_CHECKING` block:

```python
from app.models.order_status_history import OrderStatusHistory
```

Then add this relationship inside the `Order` class:

```python
status_history: Mapped[list["OrderStatusHistory"]] = relationship(
    back_populates="order",
    cascade="all, delete-orphan",
    order_by="OrderStatusHistory.changed_at"
)
```

The `order_by` argument means that when we retrieve the history, it will be ordered by the time each status change occurred.

Now, inside `OrderStatusHistory`, the existing relationship:

```python
order: Mapped["Order"] = relationship(
    back_populates="status_history"
)
```

connects the other direction.

**Important:** Because `OrderStatusHistory` is only imported inside `TYPE_CHECKING`, SQLAlchemy must also have the class registered at runtime. We'll ensure that by importing all models in `models/__init__.py`.

## 4. Update models/**init**.py

Your file should now look like this:

```python
from app.models.store import Store

from app.models.menu import (
    MenuCategory,
    MenuItem,
    StoreItemAvailability
)

from app.models.order import (
    Order,
    OrderItem
)

from app.models.order_status_history import OrderStatusHistory
```

This makes all seven models available through the `app.models` package.

---

# 5. One important improvement: enforce valid statuses

At the moment, our `status` column accepts any string.

For example, someone could accidentally save:

`status = "BANANA"`

We don't want that.

We should add a database-level constraint to the `Order` model.

In `order.py`, update your imports to include `CheckConstraint` (if it isn't already there).

Then update `Order.__table_args__`:

```python
__table_args__ = (
    UniqueConstraint(
        "store_id",
        "order_number",
        name="uq_store_order_number"
    ),
    CheckConstraint(
        "total >= 0",
        name="ck_order_total_nonnegative"
    ),
    CheckConstraint(
        "status IN ('PENDING', 'PREPARING', 'READY', 'COLLECTED')",
        name="ck_order_valid_status"
    ),
)
```

This protects the database against invalid status values.

One distinction: this constraint prevents invalid status names, but it doesn't prevent someone from jumping directly from `PENDING` to `COLLECTED`. We'll enforce valid transitions in the service layer later.

---

# 6. Test all your models

Run:

```powershell
python -c "from app.models import Store, MenuCategory, MenuItem, StoreItemAvailability, Order, OrderItem, OrderStatusHistory; print('All models imported successfully')"
```

Expected:

```text
All models imported successfully
```

## Where we are in the project

**Database models** · (7 of 8 planned)

Store

MenuCategory

MenuItem

StoreItemAvailability

Order

OrderItem

OrderStatusHistory

Staff credentials

Our next model will handle staff PIN authentication. We need to make sure kitchen staff can access their own store's orders and managers can edit the menu without exposing one store's data to the other.

**Complete the status-history model and import test first.** Then we'll design the staff credentials carefully before creating our first database migration.