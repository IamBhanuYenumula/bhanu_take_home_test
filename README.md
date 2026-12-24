# Author History API

An HTTP API that returns an author's history: their `about` text followed by the titles of their articles. The data comes from the [HackerRank mock API](https://jsonmock.hackerrank.com/api/articles).

Built with Python 3.13, FastAPI, HTTPX and Pydantic.

**In short:** one `GET` endpoint, split into a route, a service and a client. It follows the task's steps in order, fetches every page, and never returns a partial result. I kept it sequential and synchronous because the task does not need more; the reasons and trade-offs are under [Design decisions](#design-decisions).

## Run it

Requires [uv](https://docs.astral.sh/uv/), which also installs Python 3.13 if needed.

```bash
uv sync
uv run fastapi dev app/main.py
```

`uv sync` creates the virtual environment in `.venv` from `pyproject.toml` and `uv.lock`. `.venv` is specific to each machine, so it is not committed.

```bash
curl http://localhost:8000/author/epaga/history
```

```json
[
  "Java developer / team leader at inetsoftware.de by day<p>...",
  "A Message to Our Customers",
  "“Was isolated from 1999 to 2006 with a 486. Built my own late 80s OS”",
  "Apple’s declining software quality"
]
```

(The `about` text is shortened here.) Interactive docs are at <http://localhost:8000/docs>.

The same request in the interactive docs:

![Swagger UI showing a 200 response with the history of the author epaga](images/swagger.png)

## API

`GET /author/{author}/history`

| Case | Status | Body |
| --- | --- | --- |
| Author with history | `200` | `["<about>", "<title>", ...]` |
| Unknown author, or one with no `about` or titles | `200` | `[]` |
| Invalid author name | `422` | `{"detail": "..."}` |
| HackerRank timed out | `504` | `{"detail": "..."}` |
| Any other HackerRank failure | `502` | `{"detail": "..."}` |

## How the task is implemented

The rules are in `app/services/history.py`, unless another file is named.

| Task step | Implementation |
| --- | --- |
| 1. Start with an empty `history` list | `get_author_history` |
| 2. Query `article_users` by username | `get_article_users` in `app/clients/hackerrank.py` |
| 3. Add `about`, unless it is null or empty | `_get_about` |
| 4. Query `articles` by author | `get_articles` in `app/clients/hackerrank.py` |
| 5. Add `title`, else `story_title`, else skip the article | `_get_titles` |
| 6. Repeat for every page, using `total_pages` | `_get_all_pages` |
| 7. Return `history` | `get_author_history` |

Timeout retries, the time and page limits, author name validation and custom error messages are my additions. The reasons are below.

## Architecture

```
route -> HistoryService -> HackerRankClient -> HackerRank API
```

| Layer | File | Responsibility | What it does not know about |
| --- | --- | --- | --- |
| Route | `app/routers/history.py` | Validates the author name and returns the result | Business rules, HackerRank |
| Service | `app/services/history.py` | Order, title fallback, paging, retries | URLs, HTTP status codes, JSON |
| Client | `app/clients/hackerrank.py` | Sends requests, validates responses, turns failures into our own exceptions | Business rules |

**Why three layers for one endpoint?** Each has one reason to change. If HackerRank's API changes, only the client and its models should need to; if the title rule changes, only the service does. It also means the business rules can be tested without HTTP.

Supporting files:

- `app/main.py` creates the app and turns exceptions into HTTP responses.
- `app/dependencies.py` connects the layers with FastAPI's dependency injection, so tests can replace any of them.
- `app/schemas.py` holds the Pydantic models. They declare only the fields we use, so other changes to HackerRank's data do not break us.
- `app/config.py` holds the limits and timeouts.

One HTTPX client is created at startup and shared by all requests, so connections are reused instead of being opened for every call.

## Design decisions

### Reading the requirements

- **`about` comes first, then titles in API order,** following the order of the steps in the task.
- **"Empty" means null or `""`.** HackerRank returns both. Text is not trimmed.
- **Duplicate titles are kept.** The task does not ask to remove them.
- **An unknown author returns `200 []`, not `404`.** HackerRank answers with an empty result rather than an error, so we do the same. The downside is that the caller cannot tell an unknown author from one with no history.

### Fetching the data

- **Pages are fetched one at a time.** This is the simplest way to fetch everything in order, and it sends HackerRank only one call at a time per incoming request. The cost is that response time grows with the number of pages. Fetching concurrently would be faster, but needs a concurrency limit, cancellation and more error handling, which the task does not call for.
- **The fetching code is synchronous.** With one call at a time, async would not make a request faster. FastAPI runs a plain `def` route in a thread pool, so waiting on HackerRank does not block other requests. The cost is that each waiting request holds a thread (40 by default), so I would switch to async for heavy traffic or concurrent fetching.
- **Only code that blocks uses a thread.** The route waits on HackerRank, so it is a plain `def`. The dependencies and error handlers never block, so they are `async def`. This way an invalid name or a finished error gets its response straight away, even when every thread is busy.
- **At most 250 pages are fetched per author.** The number of calls depends on a value HackerRank sends us, so it needs a limit. 250 pages take about 50 seconds at 0.2 seconds per call, which fits in the 60 second limit below. A larger author gets a clear error straight away, instead of waiting a minute for a timeout that would happen every time.

### Handling failures

- **No partial results.** If any page fails, the whole request fails, because a shortened list would look complete.
- **Only timeouts are retried,** as they are often temporary and these `GET` requests are safe to repeat. Each call gets up to 3 attempts, waiting 0.5 then 1 second, to give HackerRank time to recover. The cost is a slower failure when it stays down.
- **Each request has a 60 second limit** across all its pages and retries, then returns `504`. Without it, retries on many slow pages could hold a thread for many minutes, and enough of those would block every other request. It does not make normal requests faster. The limit is checked before each call, which keeps the code simple but makes it approximate (see [Known limitations](#known-limitations)).
- **`502` and `504` instead of `500`.** They tell the caller that the problem is in the service we depend on, not in this one or in their request.
- **Errors say what failed.** For example: `HackerRank returned an error (HTTP 500) while fetching the author's articles (page 2).` The original exception is never sent to the caller, so internals are not exposed.
- **Author names are validated:** 1 to 50 letters, digits, `-` or `_`, the characters Hacker News usernames use. Bad input is rejected with a clear message before any call is made. The task only says "a string", so this is an assumption; the rule is in `app/config.py`.

## Tests

The tests never touch the network, so they are fast and do not depend on HackerRank being up. I kept the suite small: each test covers a rule from the task or a behaviour I added.

| File | What it covers | What is faked |
| --- | --- | --- |
| `tests/test_hackerrank_client.py` | URLs and parameters, parsing, and the exception for each failure | The network |
| `tests/test_history_service.py` | Order, title fallback, empty values, paging, retries, time and page limits | The client |
| `tests/test_history_router.py` | Passing the author on, and rejecting invalid names | The service |
| `tests/test_end_to_end.py` | All layers together: a full history, an unknown author, and the status and message for each failure | The network |

CI runs the same checks on every pull request:

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

To fix lint and formatting issues locally:

```bash
uv run ruff check --fix .
uv run ruff format .
```

`ruff check --fix` applies only the safe fixes and lists the rest to fix by hand. To limit either command to one folder or file, replace `.` with its path, such as `app` or `app/clients/hackerrank.py`.

## Known limitations

- **The 60 second limit is approximate.** It is checked between calls, so a call in progress is not interrupted. HTTPX's 10 second timeout applies to each step, such as connecting or waiting for more data, so a response that trickles in slowly can take longer than both limits.
- **Waiting for a free thread is not counted.** With more than 40 slow requests at once, new ones queue first, and their 60 seconds start only when they get a thread.
- **Authors with many pages are slow,** because pages are fetched one after another.
- **An author with more than 250 pages returns `502`** (`MAX_PAGES` in `app/config.py`). If HackerRank is slower than usual, an author just under that can still run out of time and get a `504`.
- **An author name containing `/` returns `404`,** even when encoded as `%2F`, because the path is decoded before routing.

## With more time

In the order I would do them:

1. **Caching,** since the same author is likely to be requested repeatedly.
2. **Concurrent page fetching with a limit,** along with a move to async, if response time matters.
3. **Retries for `5xx` responses,** which can also be temporary.
4. **Settings from environment variables,** so they can differ between environments.
5. **Logging upstream failures** with the original exception, to make problems easier to trace in production.
6. **Type checking in CI.**
