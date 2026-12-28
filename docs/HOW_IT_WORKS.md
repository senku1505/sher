# How Sher works

## The shape of it

```
data/words.psv ──┐
data/sources.json ├─ build_db.py ─┬─ api/sher.db ───────── FastAPI  (/v1/...)
data/verified.txt ┘               └─ web/src/data/words.json ─ Astro (static pages)
```

People edit text files. A script turns them into a read-only SQLite file for the API and a JSON file
for the website. Both are committed, and a test fails if they are out of date.

Vercel serves the static pages and one Python function from the same address, so the browser needs
no cross-site setup and one deploy updates both.

## Search

People romanise by ear, so *qanaat* may arrive as *kanaat*, *qanat* or *kana'at*. Each query goes
through these steps (`api/normalise.py`, `api/search.py`):

1. **Fold**: lower-case, drop accents and apostrophes. `Qana'at` becomes `qanaat`.
2. **Sound**: rewrite letters that sound alike to one form: q→k, z/j→z, kh→k, gh→g, w→v, and long
   vowels to short. `qanaat` and `kanaat` both become `kanat`.
3. **Score every word** and sort:

   | Match | Score |
   |---|---|
   | Same folded spelling | 1.0 |
   | Same sound | 0.92 to 0.99, higher when the spelling is closer |
   | Meaning (SQLite full-text search) | about 0.9 |
   | Starts with the query | 0.8 to 0.9 |
   | Similar: edit distance, Jaro-Winkler and consonants, mixed | up to 0.88 |

Results under 0.62 are dropped, so nonsense returns nothing instead of a bad guess.

**Why compare against every word?** There are 338. It takes a few milliseconds and needs no index to
understand or keep in step. At tens of thousands of words I would first narrow the candidates with an
index on the sound column.

**What the sound step costs.** Different words can collapse together: *alam* (grief) and *aalam*
(world) sound the same to it. Spelling closeness breaks the tie, and "explain a line" shows both.

## Measuring accuracy

`tests/misspellings.txt` has 338 misspellings, written by hand rather than generated from the rules,
because generated ones would only test the rules against themselves. Half are for tuning. The other
half are held out.

The held-out set isn't perfectly clean. One rule change lowered its score by one case, and I narrowed
that rule in response. One person's idea of likely misspellings is also not the same as real search
logs.

## Explain a line

This uses only exact and same-sound matches. A fuzzy guess helps in a search box, where you choose
from a list, but in an explanation it would state something false. Common words such as *hai* and
*but* are skipped. Plural endings are removed. There is no real grammar behind it.

## Data and honesty

- Words are those that appear in Ghalib's ghazals, plus a few common ones.
- `import_sources.py` finds each word on Wiktionary. It accepts an entry only if the meanings overlap,
  because the same letters can be different words: *daam* is both "snare" and "price".
- Example couplets come from Urdu Wikisource and link to the exact revision used.
- Hindi meanings and Roman spellings were drafted with AI help. Every entry says "Unverified" until a
  fluent reader adds it to `data/verified.txt`.

## Speed and cost

- Word pages are plain HTML. They run no script.
- Search shows simple prefix matches at once from a small file, then replaces them with the API's
  answer. If the API is down, the simple matches stay and the page says so.
- API answers are cached at Vercel's edge for a day, so repeated searches don't run Python.
- The function runs in Mumbai, near most of its readers.
- Everything fits Vercel's free plan. There is no database server and there are no keys.

## Rate limiting

Each visitor gets 120 requests a minute, counted in memory. Every server instance counts separately,
so this slows abuse but isn't an exact limit. An exact one needs shared storage such as Redis, which
isn't worth the extra moving part for read-only data. Vercel's own protection sits in front, and it
may ask fast scripts to prove they are browsers.
