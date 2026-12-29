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

## Quick start

Needs [uv](https://docs.astral.sh/uv/) and Node 22.12 or newer.

```bash
git clone https://github.com/senku1505/sher.git
cd sher/web && npm install && npm run build
cd ../api && uv run python ../scripts/preview.py
```

Open http://127.0.0.1:4400.

## Docs

- [Architecture](docs/architecture.md)
- [Setup](docs/setup.md)
- [API](docs/api.md)
- [Decisions](docs/decisions.md)

## License

Code is [MIT](LICENSE). Word data in `data/` is [CC BY-SA 4.0](data/LICENSE), from [Wiktionary](https://en.wiktionary.org) (through [Kaikki](https://kaikki.org)) and [Urdu Wikisource](https://ur.wikisource.org).
