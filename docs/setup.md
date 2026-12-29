# Setup

Needs [uv](https://docs.astral.sh/uv/) (the API uses Python 3.13) and Node 22.12 or newer.

## Run

The [quick start](../README.md#quick-start) builds the site and serves it with the API. For development use two terminals:

```bash
cd api && uv run uvicorn main:app --port 8000
```

```bash
cd web && npm install && npm run dev
```

The dev server forwards `/v1` to port 8000.

## Checks

```bash
./scripts/check.sh
```

Runs formatting, linting, type checks, tests and the accuracy report. GitHub Actions runs it on every push.

## Environment variables

See [.env.example](../.env.example). `RATE_LIMIT_PER_MINUTE` defaults to 120.

## Correct or add a word

1. Edit `data/words.psv`.
2. In `api/`, run `uv run python ../scripts/import_sources.py`, then `uv run python ../scripts/build_db.py`.
3. Open a pull request.

To mark an entry as checked by a fluent reader, list it in `data/verified.txt`.

## Common problems

| What you see | Cause and fix |
| --- | --- |
| Search in `npm run dev` shows only simple matches | The API is not running on port 8000 |
| A test says the data is out of date | Run `build_db.py` and commit its output |
| `429` | Wait the number of seconds in `Retry-After` |
| Fast scripts against the live site are challenged | Vercel's bot protection, separate from Sher's limit |
