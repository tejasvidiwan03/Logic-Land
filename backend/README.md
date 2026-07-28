# LogicLand API

FastAPI backend for **LogicLand** — turns a plain-English prompt into a playable,
single-file HTML5 canvas game via Google Gemini, validates the output for safety
and structure, and persists everything to SQLite.

```
User → React Frontend → FastAPI Backend → Prompt Engineering Layer
     → Google Gemini API → Streaming Engine → Validation Engine
     → SQLite Database → Frontend
```

> This is the backend only. The frontend (a separate React/Vite artifact) is not
> touched by anything here. Docker files are intentionally **not** included yet —
> they'll be added once you confirm.

---

## 1. Project structure

```
logicland-backend/
├── app/
│   ├── main.py                     # FastAPI app, lifespan, CORS, router registration
│   ├── config.py                   # pydantic-settings config (reads .env)
│   ├── database.py                 # async SQLAlchemy engine/session, init_db()
│   ├── logging_config.py           # console + rotating file logging setup
│   ├── exceptions.py               # LogicLandError hierarchy -> HTTP status codes
│   │
│   ├── models/                     # SQLAlchemy ORM tables
│   │   ├── user.py                 # Users
│   │   ├── game.py                 # Games (every saved, validated game)
│   │   ├── prompt_log.py           # PromptLogs (every attempt, success or not)
│   │   ├── game_history.py         # GameHistory (generated/replayed activity feed)
│   │   └── favorite.py             # Favorites
│   │
│   ├── schemas/                    # Pydantic request/response models
│   │   ├── auth.py  game.py  history.py  favorite.py
│   │
│   ├── core/
│   │   ├── security.py             # password hashing (bcrypt) + JWT issue/verify
│   │   └── deps.py                 # get_db, get_current_user dependencies
│   │
│   ├── services/                   # business logic ("Controllers" live in routers/,
│   │   │                           #  actual logic lives here)
│   │   ├── prompt_engineering.py   # strict system prompt + repair-prompt builder
│   │   ├── gemini_service.py       # Streaming Engine: talks to Gemini
│   │   ├── validation_service.py   # Validation Engine: security + structure checks
│   │   ├── generation_orchestrator.py  # wires the two together + persistence + SSE
│   │   ├── auth_service.py         # register / login
│   │   └── game_service.py         # save/list/get/delete games, favorites, history
│   │
│   ├── routers/                    # Controllers / HTTP routes
│   │   ├── auth.py                 # /api/auth/*
│   │   ├── games.py                # /api/generate-game, /api/games*
│   │   ├── history.py              # /api/history
│   │   └── favorites.py            # /api/favorites*
│   │
│   ├── middleware/
│   │   ├── logging_middleware.py   # access log: method, path, status, duration
│   │   └── error_handler.py        # unified JSON error envelope
│   │
│   └── utils/
│       ├── retry.py                # async exponential-backoff retry decorator
│       ├── timing.py               # Stopwatch for response-time logging
│       └── tokens.py               # rough token estimator (fallback)
│
├── logs/                           # rotating log files land here
├── requirements.txt
├── .env.example
├── run.py                          # `python run.py` dev entrypoint
└── README.md
```

---

## 2. Setup

```bash
cd logicland-backend
python3.12 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# then edit .env and set:
#   GEMINI_API_KEY=...   (from https://aistudio.google.com/app/apikey)
#   JWT_SECRET_KEY=...   (python -c "import secrets; print(secrets.token_hex(32))")

python run.py
# → http://localhost:8000
# → interactive docs at http://localhost:8000/docs
```

The SQLite file (`logicland.db`) and all tables are created automatically on
first startup — no manual migration step needed for this stage of the project.

---

## 3. Authentication

JWT bearer auth. Passwords are hashed with bcrypt (via passlib) and never stored
or logged in plaintext.

| Method | Path                | Auth | Description                         |
|--------|---------------------|------|--------------------------------------|
| POST   | `/api/auth/register` | –    | Create an account                    |
| POST   | `/api/auth/login`    | –    | Get a JWT access token               |
| GET    | `/api/auth/me`       | ✅    | Current user profile                 |

```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","username":"ada","password":"supersecret1"}'

curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"ada@example.com","password":"supersecret1"}'
# -> {"access_token": "...", "token_type": "bearer", "expires_in": 86400}
```

Use the token as `Authorization: Bearer <token>` on every other endpoint below.

---

## 4. Game generation — `POST /api/generate-game`

This is the core endpoint. It streams **Server-Sent-Event frames** over a plain
HTTP response (not a native `EventSource`, since it's a POST with a JSON body —
designed to be read with `fetch()` + a `ReadableStream` reader, which pairs
naturally with an `AbortController`).

```bash
curl -N -X POST http://localhost:8000/api/generate-game \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"prompt":"A blue circle that collects stars while avoiding moving red enemies"}'
```

### Event stream shape

```
data: {"type": "thinking", "message": "Contacting Gemini…", "attempt": 1}

data: {"type": "chunk", "content": "<!DOCTYPE"}
data: {"type": "chunk", "content": " html><html>"}
... (token-by-token / chunk-by-chunk, as Gemini streams them) ...

data: {"type": "retry", "attempt": 2, "max_attempts": 2, "reason": ["No recognizable collision detection logic found"]}
... (only emitted if the first attempt failed validation) ...

data: {"type": "done", "game_id": 42, "title": "Blue circle collects stars", "kind": "Collector", "response_time_ms": 3120, "token_count": 812, "attempt": 1, "warnings": []}
```

or, on failure:

```
data: {"type": "error", "message": "Generated game failed validation after multiple attempts.", "code": "validation_failed", "violations": ["..."]}
```

### Example frontend consumption

```js
const controller = new AbortController();

const res = await fetch("/api/generate-game", {
  method: "POST",
  headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
  body: JSON.stringify({ prompt }),
  signal: controller.signal,          // AbortController support
});

const reader = res.body.getReader();
const decoder = new TextDecoder();
let buffer = "";

while (true) {
  const { value, done } = await reader.read();
  if (done) break;
  buffer += decoder.decode(value, { stream: true });

  let idx;
  while ((idx = buffer.indexOf("\n\n")) !== -1) {
    const frame = buffer.slice(0, idx);
    buffer = buffer.slice(idx + 2);
    if (frame.startsWith("data: ")) {
      const event = JSON.parse(frame.slice(6));
      // handle event.type: "thinking" | "chunk" | "retry" | "done" | "error"
    }
  }
}

// controller.abort() cancels the fetch; the server detects the
// disconnect via `request.is_disconnected()` and stops pulling
// tokens from Gemini immediately.
```

### Reliability behavior

- **Async, token-by-token streaming** — chunks are forwarded to the client as
  soon as Gemini emits them (`app/services/gemini_service.py`).
- **AbortController support** — every loop (connection open, per-chunk read,
  attempt loop) checks `request.is_disconnected()` and stops pulling from
  Gemini the moment the client cancels.
- **Timeout handling** — `GEMINI_TIMEOUT_SECONDS` bounds both the initial
  connection and each individual chunk read; a stall raises a `504`-style
  `generation_timeout` error event instead of hanging forever.
- **Retry mechanism** — `app/utils/retry.py` retries the *connection* step
  with exponential backoff (`GEMINI_MAX_RETRIES`) for transient failures
  (rate limits, network blips) before any content reaches the client.
  Separately, `GEMINI_MAX_VALIDATION_RETRIES` controls how many full
  generation attempts are made if the **validated** output fails checks —
  a failed attempt triggers one automatic "repair" regeneration with the
  violations fed back into the prompt.
- **Error handling** — every failure path (timeout, API error, validation
  failure, disconnect) is logged to `PromptLogs` and surfaced as a typed
  `error` event; nothing is ever left half-saved.

---

## 5. Prompt Engineering Layer

`app/services/prompt_engineering.py` defines a strict `SYSTEM_PROMPT` that
constrains Gemini to emit **one** raw, self-contained HTML document — no
markdown fences, no commentary, no external resources — implementing a
canvas game with a game loop, keyboard controls, collision detection, score,
and a restart mechanism. If a generation fails validation, `build_repair_prompt`
re-sends the original request with the specific violations listed, so the
retry attempt targets exactly what was wrong.

---

## 6. Validation Engine

`app/services/validation_service.py` runs every generated document through:

**Security blocklist** (any match rejects the output):
`eval()`, `Function()` constructor, `fetch()`, `XMLHttpRequest`, `WebSocket`,
`Worker`, external `<script src>` / `<link>` / `@import`, `document.cookie`,
`localStorage`, `sessionStorage`, `indexedDB`, `<iframe>`, `window.open`,
`top.location` / `parent.location`, `importScripts`, `navigator.sendBeacon`.

**Structural allowlist** (all must be present):
`<canvas>`, an inline `<script>` block, styling (`<style>` or `style=`), a
real game loop (`requestAnimationFrame`), score tracking, a restart/reset
function, and collision-detection logic (checked via a heuristic covering
`collide`/`collision`/`intersect`/`Math.hypot`/AABB-style checks).

A document that fails is never written to the `games` table — only the
`prompt_logs` audit trail records the attempt (with `status="validation_failed"`
and the list of violations). A valid document is what gets saved and returned
in the `done` event.

---

## 7. Data model

| Table         | Purpose                                                                 |
|---------------|--------------------------------------------------------------------------|
| `users`       | Accounts — email, username, bcrypt password hash                        |
| `games`       | Every **validated, saved** game — prompt, title, kind, full HTML, timing |
| `prompt_logs` | Every generation **attempt** — prompt, generated code, status, response time, token count, timestamp, user id |
| `game_history`| Activity feed — `generated` / `replayed` events per game                |
| `favorites`   | User ↔ Game favorites (unique per user/game)                            |

---

## 8. Other endpoints

| Method | Path                     | Auth | Description                          |
|--------|--------------------------|------|----------------------------------------|
| GET    | `/api/games`             | ✅    | Paginated list of the user's games     |
| GET    | `/api/games/{id}`        | ✅    | Full game (including HTML) + logs a "replayed" history entry |
| DELETE | `/api/games/{id}`        | ✅    | Delete a game                          |
| GET    | `/api/history`           | ✅    | Paginated activity feed                |
| GET    | `/api/favorites`         | ✅    | List favorited games                   |
| POST   | `/api/favorites/{id}`    | ✅    | Favorite a game                        |
| DELETE | `/api/favorites/{id}`    | ✅    | Unfavorite a game                      |
| GET    | `/api/health`            | –    | Liveness/readiness check               |

---

## 9. Logging

Every request logs method/path/status/duration to console + a rotating file
(`logs/logicland.log`, 5MB × 5 backups). Every generation attempt — success or
failure — is additionally persisted to `PromptLogs` with the prompt, generated
code, response time, token count, status, timestamp, and user id, independent
of the plain-text log file, so it's queryable from the database.

---

## 10. What's intentionally not included yet

- **Docker** — structure is Docker-ready (all config via env vars, no
  hardcoded paths, single `requirements.txt`) but no `Dockerfile` /
  `docker-compose.yml` will be generated until you confirm.
