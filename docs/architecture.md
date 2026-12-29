# Architecture

```mermaid
flowchart LR
    T[data/words.psv, sources.json, verified.txt] --> B[build_db.py]
    B --> DB[(api/sher.db)]
    B --> J[web/src/data/words.json]
    DB --> API[FastAPI /v1]
    J --> SITE[Astro static pages]
    U[Browser] --> SITE
    U -->|/v1| API
```

People edit text files. A script turns them into a read-only SQLite file for the API and a JSON file for the website. Both are committed, and a test fails if they are out of date. Vercel serves the pages and one Python function from the same address, so no cross-site setup is needed.

## How a search moves through

1. The page shows simple prefix matches from a small file at once.
2. `GET /v1/search` arrives. The rate limiter checks the visitor.
3. The query is folded: lower-case, accents and apostrophes removed. `Qana'at` becomes `qanaat`.
4. Letters that sound alike are rewritten to one form (q to k, w to v, long vowels to short), so `qanaat` and `kanaat` become `kanat`.
5. Every word is scored:

| Match | Score |
| --- | --- |
| Same folded spelling | 1.0 |
| Same sound | 0.92 to 0.99 |
| Meaning (SQLite full-text search) | about 0.9 |
| Starts with the query | 0.8 to 0.9 |
| Similar (edit distance, Jaro-Winkler, consonants) | up to 0.88 |

6. Results under 0.62 are dropped, and the answer replaces the simple matches. If the API is down, the simple matches stay.

## Why this design

- **Compare against every word.** There are 338, so it takes milliseconds and there is no index to keep in step.
- **Read-only data.** No database server and no keys.
- **Static word pages.** Plain HTML that runs no script.
- **Edge caching.** Answers are cached at Vercel for a day, so repeated searches run no Python.
- **Mumbai region.** Close to most readers.
