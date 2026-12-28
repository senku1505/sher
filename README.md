# Sher

Hindi and Urdu poetry words in three scripts, with search that copes with however you spell them.
*qanaat*, *kanaat* and *qana'at* all find قناعت.

**Live: [sher-words.vercel.app](https://sher-words.vercel.app)** · [API reference](https://sher-words.vercel.app/v1/docs) · [How it works](docs/HOW_IT_WORKS.md)

![The page for ishq, showing the word in Urdu, Roman and Devanagari with its meanings](docs/screenshot.png)

- 338 words with meanings in English and Hindi, origin, related words and sources
- 332 of them with a couplet by Ghalib
- Paste a poem and tap a word to see what it means
- A free JSON API with no key

## API

```sh
curl 'https://sher-words.vercel.app/v1/search?q=kanaat'
```

| Route | Returns |
|---|---|
| `GET /v1/search?q=` | Words by any spelling, script or meaning |
| `GET /v1/words`, `/v1/words/{word}` | All words, or one |
| `GET /v1/random`, `/v1/word-of-the-day` | One word |
| `POST /v1/explain` | The known words in a line of poetry |

## Search accuracy

338 hand-written misspellings, half used for tuning and half held out:

| Set | Cases | Right word first | Right word in top 5 |
|---|---|---|---|
| Tuning | 168 | 98.2% | 100% |
| Held out | 170 | 98.8% | 99.4% |

Run it yourself: `cd api && uv run python ../tests/accuracy.py`

## Speed

Measured on 28 December 2026 from one Mac in India, on the live site:

| | Median | Slowest |
|---|---|---|
| Search answered from cache (15 requests) | 19 ms | 40 ms |
| API call that runs Python (15 requests) | 33 ms | 707 ms |

The slow ones are the function waking up after a quiet spell.

## Run it

You need [uv](https://docs.astral.sh/uv/) and Node 24 or newer.

```sh
cd web && npm install && npm run build
cd ../api && uv run python ../scripts/preview.py   # http://127.0.0.1:4400
```

`./scripts/check.sh` runs linting, type checks, tests and the accuracy report. GitHub Actions runs it
on every push.

## Correct or add a word

1. Edit `data/words.psv`.
2. In `api/`, run `uv run python ../scripts/import_sources.py`, then `uv run python ../scripts/build_db.py`.
3. Open a pull request.

If you read Hindi and Urdu fluently, checking entries and listing them in `data/verified.txt` helps
most.

## Known limits

- **No entry has been checked by a fluent reader yet.** Hindi meanings and Roman spellings were
  drafted with AI help, and the site marks every entry as unverified.
- 43 words have no Wiktionary match, and 44 have no recorded origin.
- Example couplets are matched by spelling, so a few may use the word in another sense.
- All examples are by Ghalib. Mir is not included yet.
- Vercel's bot protection can challenge scripts that call the API quickly. In testing it stepped in
  after a few dozen rapid requests, well under Sher's own limit.

## Licence

Code is [MIT](LICENSE). Word data in `data/` is [CC BY-SA 4.0](data/LICENSE), from
[Wiktionary](https://en.wiktionary.org) (through [Kaikki](https://kaikki.org)) and
[Urdu Wikisource](https://ur.wikisource.org).
