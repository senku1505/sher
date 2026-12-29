# Sher

Sher is a dictionary of Hindi and Urdu poetry words in three scripts, with search that copes with however you spell them.

[Live demo](https://sher-words.vercel.app) · [API reference](https://sher-words.vercel.app/v1/docs)

![The page for ishq, showing the word in Urdu, Roman and Devanagari with its meanings](docs/screenshot.png)

## Features

- *qanaat*, *kanaat* and *qana'at* all find قناعت
- 338 words with English and Hindi meanings and sources, 332 with a couplet by Ghalib
- Paste a poem and tap a word to see what it means
- A free JSON API with no key

## Tech stack

FastAPI, SQLite, RapidFuzz, Astro, TypeScript, Vercel

[Quick start](#quick-start) · [Architecture](#architecture) · [Setup](#setup) · [API](#api) · [Decisions](#decisions)

## Quick start

Needs [uv](https://docs.astral.sh/uv/) and Node 22.12 or newer.

```bash
git clone https://github.com/senku1505/sher.git
cd sher/web && npm install && npm run build
cd ../api && uv run python ../scripts/preview.py
```

Open http://127.0.0.1:4400.


## Architecture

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

### How a search moves through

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

### Why this design

- **Compare against every word.** There are 338, so it takes milliseconds and there is no index to keep in step.
- **Read-only data.** No database server and no keys.
- **Static word pages.** Plain HTML that runs no script.
- **Edge caching.** Answers are cached at Vercel for a day, so repeated searches run no Python.
- **Mumbai region.** Close to most readers.

## Setup

Needs [uv](https://docs.astral.sh/uv/) (the API uses Python 3.13) and Node 22.12 or newer.

### Run

The [quick start](#quick-start) builds the site and serves it with the API. For development use two terminals:

```bash
cd api && uv run uvicorn main:app --port 8000
```

```bash
cd web && npm install && npm run dev
```

The dev server forwards `/v1` to port 8000.

### Checks

```bash
./scripts/check.sh
```

Runs formatting, linting, type checks, tests and the accuracy report. GitHub Actions runs it on every push.

### Environment variables

See [.env.example](.env.example). `RATE_LIMIT_PER_MINUTE` defaults to 120.

### Correct or add a word

1. Edit `data/words.psv`.
2. In `api/`, run `uv run python ../scripts/import_sources.py`, then `uv run python ../scripts/build_db.py`.
3. Open a pull request.

To mark an entry as checked by a fluent reader, list it in `data/verified.txt`.

### Common problems

| What you see | Cause and fix |
| --- | --- |
| Search in `npm run dev` shows only simple matches | The API is not running on port 8000 |
| A test says the data is out of date | Run `build_db.py` and commit its output |
| `429` | Wait the number of seconds in `Retry-After` |
| Fast scripts against the live site are challenged | Vercel's bot protection, separate from Sher's limit |

## API

Base URL: `https://sher-words.vercel.app`. No key. Interactive reference: `/v1/docs`.

| Method | Path | Returns |
| --- | --- | --- |
| GET | `/v1/search?q=` | Words by spelling, script or meaning |
| GET | `/v1/words?theme=` | All words, optionally one theme |
| GET | `/v1/words/{word}` | One word |
| GET | `/v1/random` | A random word |
| GET | `/v1/word-of-the-day` | The same word for everyone, changes at midnight in India |
| POST | `/v1/explain` | The known words in a line of poetry |

`limit` is 1 to 100 and `offset` 0 to 10000. `q` is up to 80 characters.

### Search

```bash
curl 'https://sher-words.vercel.app/v1/search?q=kanaat&limit=1'
```

```json
{
  "query": "kanaat", "total": 4, "limit": 1, "offset": 0,
  "results": [{
    "word": {
      "slug": "qanaat", "roman": "qana'at", "urdu": "قناعت", "devanagari": "क़नाअत",
      "part_of_speech": "noun", "english": "contentment", "hindi": "संतोष",
      "theme": "joy", "origin": null, "related": ["suroor", "khushi"],
      "example": {"lines": ["..."], "poet": "Mirza Ghalib", "url": "..."},
      "sources": [{"name": "...", "url": "...", "licence": "CC BY-SA 4.0", "covers": "example couplet"}],
      "verified": false
    },
    "score": 0.978,
    "match": "spelling"
  }]
}
```

Long values are shortened above. `match` is `exact`, `spelling`, `prefix`, `similar` or `meaning`.

### Explain a line

```bash
curl -X POST https://sher-words.vercel.app/v1/explain \
  -H 'Content-Type: application/json' -d '{"text": "ishq par zor"}'
```

```json
{
  "tokens": [
    {"text": "ishq", "slugs": ["ishq"]}, {"text": " ", "slugs": []},
    {"text": "par", "slugs": []}, {"text": " ", "slugs": []}, {"text": "zor", "slugs": []}
  ],
  "words": {"ishq": {"slug": "ishq", "english": "love, passionate love"}}
}
```

Each entry in `words` is a full word object, shortened here. `text` is up to 5000 characters.

### Errors

```json
{"error": {"code": "not_found", "message": "No word 'nope'. Try /v1/search?q= for other spellings."}}
```

`422` `invalid_request` for bad parameters. `429` `rate_limited` after 120 requests a minute, with `Retry-After`.

## Decisions

### Hard problems and trade-offs

**Spelling by ear.** The sound step finds *kanaat* for *qanaat*, but different words can collapse together: *alam* (grief) and *aalam* (world). Spelling closeness breaks the tie.

**Explaining a line.** Only exact and same-sound matches are used. A fuzzy guess is fine in a search box, where you choose, but would state something false in an explanation. Common words such as *hai* are skipped. There is no real grammar.

**Matching sources.** A Wiktionary entry is accepted only if the meanings overlap, because the same letters can be different words.

**Rate limiting in memory.** Each server instance counts separately, so it slows abuse without being exact. Shared storage is not worth it for read-only data.

### Search accuracy

`tests/misspellings.txt` holds 338 hand-written misspellings; half are for tuning and half held out. Run `cd api && uv run python ../tests/accuracy.py`.

| Set | Cases | Right word first | In top 5 |
| --- | --- | --- | --- |
| Tuning | 168 | 98.2% | 100% |
| Held out | 170 | 98.8% | 99.4% |

The held-out set is not perfectly clean: one rule change lowered its score by one case and the rule was narrowed in response. The list is one person's idea of likely mistakes, not real search logs.

### Speed

Measured on 28 December 2026 from one Mac in India, on the live site:

| | Median | Slowest |
| --- | --- | --- |
| Cached search (15 requests) | 19 ms | 40 ms |
| API call running Python (15 requests) | 33 ms | 707 ms |

### Limits

- No entry has been checked by a fluent reader. Hindi meanings and Roman spellings were drafted with AI help.
- 43 words have no Wiktionary match and 44 no recorded origin.
- Couplets are matched by spelling, so a few may use the word in another sense. All are by Ghalib.

### What to improve next

- Have a fluent reader verify entries
- Add Mir's couplets
- At tens of thousands of words, narrow candidates with an index on the sound form first

## License

Code is [MIT](LICENSE). Word data in `data/` is [CC BY-SA 4.0](data/LICENSE), from [Wiktionary](https://en.wiktionary.org) (through [Kaikki](https://kaikki.org)) and [Urdu Wikisource](https://ur.wikisource.org).
