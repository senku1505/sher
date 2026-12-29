# API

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

## Search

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

## Explain a line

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

## Errors

```json
{"error": {"code": "not_found", "message": "No word 'nope'. Try /v1/search?q= for other spellings."}}
```

`422` `invalid_request` for bad parameters. `429` `rate_limited` after 120 requests a minute, with `Retry-After`.
