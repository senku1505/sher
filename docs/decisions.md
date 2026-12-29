# Decisions

## Hard problems and trade-offs

**Spelling by ear.** The sound step finds *kanaat* for *qanaat*, but different words can collapse together: *alam* (grief) and *aalam* (world). Spelling closeness breaks the tie.

**Explaining a line.** Only exact and same-sound matches are used. A fuzzy guess is fine in a search box, where you choose, but would state something false in an explanation. Common words such as *hai* are skipped. There is no real grammar.

**Matching sources.** A Wiktionary entry is accepted only if the meanings overlap, because the same letters can be different words.

**Rate limiting in memory.** Each server instance counts separately, so it slows abuse without being exact. Shared storage is not worth it for read-only data.

## Search accuracy

`tests/misspellings.txt` holds 338 hand-written misspellings; half are for tuning and half held out. Run `cd api && uv run python ../tests/accuracy.py`.

| Set | Cases | Right word first | In top 5 |
| --- | --- | --- | --- |
| Tuning | 168 | 98.2% | 100% |
| Held out | 170 | 98.8% | 99.4% |

The held-out set is not perfectly clean: one rule change lowered its score by one case and the rule was narrowed in response. The list is one person's idea of likely mistakes, not real search logs.

## Speed

Measured on 28 December 2026 from one Mac in India, on the live site:

| | Median | Slowest |
| --- | --- | --- |
| Cached search (15 requests) | 19 ms | 40 ms |
| API call running Python (15 requests) | 33 ms | 707 ms |

## Limits

- No entry has been checked by a fluent reader. Hindi meanings and Roman spellings were drafted with AI help.
- 43 words have no Wiktionary match and 44 no recorded origin.
- Couplets are matched by spelling, so a few may use the word in another sense. All are by Ghalib.

## What to improve next

- Have a fluent reader verify entries
- Add Mir's couplets
- At tens of thousands of words, narrow candidates with an index on the sound form first
