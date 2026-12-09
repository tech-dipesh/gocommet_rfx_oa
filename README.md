# gocomet_oa

An RFQ system with British Auction bidding. Carriers bid freight prices down, the auction stretches when there's real action near the close, and a forced close stops it no matter what.

[![Frontend](https://img.shields.io/website?url=FRONTEND_URL&label=frontend)](FRONTEND_URL) [![Backend](https://img.shields.io/website?url=BACKEND_URL%2Fhealth&label=api)](BACKEND_URL/health)

## Urls

- Frontend: `FRONTEND_URL`: [Frontend Live](FRONTEND_URL)
- Backend: `BACKEND_URL/health`: [Backend Health](BACKEND_URL/health)
- High level design: [HLD.docx](HLD.docx)
- Database model: [Database-model.docx](Database-model.docx)

## What it does

- Create an RFQ with a start, close, forced close and pickup date, plus the auction rules: trigger window (X), extension (Y), trigger type and minimum decrement.
- Carriers quote freight, origin and destination charges, transit time and quote validity.
- Bids are ranked L1, L2, L3 by total, using each carrier's latest bid.
- A qualifying bid in the last X minutes pushes the close out by Y minutes, capped at the forced close.
- The listing shows every auction's lowest bid, current close, forced close and status. The details page adds the ranking, the settings and an activity log that says why each extension happened.
- A Celery job closes finished auctions every 30 seconds.

## How it fits together

```mermaid
flowchart LR
    web[React on Netlify] ==> api[FastAPI on Render] ==> db[(Postgres on Neon)]
    beat[Celery beat] ==> redis[(Redis on Upstash)] ==> worker[Celery worker] ==> db
```

Redis sits outside the bid path on purpose. Bids and page reads never touch it, so if the worker sleeps or Redis is down, bidding still works and statuses stay correct. Celery only records the final status and the closing log entry.

## Run it locally

You'll need Node 22 or newer, Python 3.14 with [uv](https://docs.astral.sh/uv/), Postgres, and Redis on port 6379.

Set `DB_URL` in `api/.env`, then start the API:

```bash
cd api && cp .env.example .env && uv sync && uv run migrate && uv run seed
uv run dev
```

Run the worker and beat in their own terminals. Beat needs a separate terminal on Windows, since Celery's `-B` flag doesn't work there.

```bash
cd api && uv run worker
```

```bash
cd api && uv run beat
```

Then the web app:

```bash
cd web && npm i && cp .env.example .env
npm run dev
```

Open http://localhost:5173. The seed adds six auctions in every state, including one that closes about 8 minutes after you seed, so you can watch it extend and close.

## Environment

- `api/.env`: `DB_URL`, `REDIS_URL`, `WEB_URL` (the frontend origin, for CORS), `PORT`
- `web/.env`: `VITE_API`, the API's base URL

The API checks its keys on startup and stops with the name of any key that's missing.

## API

- `GET /health` returns ok
- `POST /rfqs` creates an RFQ
- `GET /rfqs` lists every auction with its lowest bid and live status
- `GET /rfqs/{id}` returns the RFQ, the ranking and the activity log
- `POST /rfqs/{id}/bids` places a bid and returns the new ranking and whether the close moved

Errors come back as `{ "error": ... }`: 422 with a message per field, 404 for an unknown RFQ, 409 when bidding isn't open.

## Auction rules

- Ranking uses each carrier's latest total, lowest first. On a tie, the earlier bid wins.
- A returning carrier must go strictly lower than their last bid, by at least the minimum decrement.
- The window is the last X minutes before the current close, so it moves with every extension.
- Triggers: any bid in the window, a ranked carrier pushed down, or a new L1.
- A bid at exactly the close time is rejected. One at exactly the window start counts.

## Trade-offs

- **Rules run in the request, not a queue.** A carrier knows straight away if the bid landed and if the clock moved. Each bid locks its RFQ row, so two bids on one auction never mix up the ranking.
- **Status is calculated on read.** The stored status can lag by up to 30 seconds. The clock can't.
- **A 30 second sweep instead of one timed task per auction.** Extensions would mean rescheduling tasks. The sweep doesn't care, and running it twice is harmless.
- **Polling over WebSockets.** A 5 second poll is plenty here and works on free hosting.
- **No auth.** A carrier is whoever types that name. Fine for the assignment, first thing to add for real use.
- **Free hosting.** Render and Neon have cold starts, and Upstash has a monthly command quota. Hitting it only pauses the close job.

## Deploy

- **API on Render:** root `api`, build `pip install uv && uv sync && uv run migrate`, start `uv run start`. Set `DB_URL` (Neon's direct URL, not the `-pooler` one), `REDIS_URL` (Upstash `rediss://`), `WEB_URL` and `PYTHON_VERSION=3.14.6`. `uv run start` runs the API, worker and beat in one service.
- **Web on Netlify:** base `web`, build `npm run build`, publish `web/dist`, and set `VITE_API` to the Render URL. `public/_redirects` handles client-side routes.

## Tech stack

- FastAPI: the API
- SQLAlchemy 2 and Alembic: models and migrations
- Postgres on Neon: the data
- Celery with Redis on Upstash: closing auctions
- React, Vite and TypeScript: the web app
- Tailwind CSS v4: styling

Thanks for taking the time to review this.
