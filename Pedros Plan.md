Pedros Plan

Day 1) Phase 1 -

Problem definition and understanding.

problem: users want to know when the food is ready but dont want to download an app for this simple purpose.

need software to handle the communication between the customer, chef and manager to manage each order and inform the customer.



Build: Mobile + pc web app (no standalone app). 2 shops and 3 users.

3 users and use cases:

a) Thandi, customer: mid-range Android phone, patchy data, won't install an app or create an account, wants to know when to walk to the counter.



b) Sipho, kitchen:  tablet nearby. He needs to know what to cook next without reading much or having to touch the screen.



c) Priya, store manager: updates the menu, marks items sold out, and wants a quick summary at closing time. summary (sales made etc..)



&#x20; Building steps (already defined in the brief)

(nice to have is easy to implement once the fundamentals are built)



Work on building the backend first then work on frontend and cohesion in day 2. Since we will work with a database there needs to be security measures (sql injections... sanitize all inputs.. user enters -1 items and gets a refund... etc) rate limiting..



PostgreSQL RLS (row level security)



&#x09;***DATABASE***

Work on the database and database structure, define the tables and datatypes and how each thing needs to be stored.



PostgreSQL + Supabase is the chosen db. postgre has strict data integrity (acid), many different data types, ability for devs to add custom functions, uses MVCC for concurrency so there can be multiple reads and writes concurrently.

it is a relational database which makes sense for this use case since orders are relational. User will place an order and the order will have menu items which can be updated by a manager... using the relational tables also prevent data duplication. there is no need for any intentional duplication in this use case.



Supabase will be used. basically it provides a ready to use backend toolkit similar to google firebase but it is open source. it fits because it provides a PostgreSQL server, API, login system and has built in websockets support which is needed to communicate between the client and a server. I only need to use websockets for the real time information like if the manager is changing something or pushing live updates on a screen. Normal HTTP requests are fine for the ordering and things like that.



FRAMEWORK

Python backend and react frontend.

Ill use the python FastAPI. datavalidation (Pydantic)

to stay true to the python nature of the backend ill use something like sqlalchemy to use python instead of raw sql to work with the relational database.



AI usage

Ill use AI for the entire frontend react build. and for building the templates and understanding the backend. Ill then use a stronger model like claude code to run tests and try and fault the system, ill then go in and try and break the system on my own. All ai code along the way needs to be vetted before it is pushed to GitHub. 





day 1: backend

day 2: frontend

day 3: testing + video

submit on Friday or Thursday night

