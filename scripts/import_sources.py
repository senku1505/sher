"""Look up each word in data/words.psv in our openly licensed sources.

Writes data/sources.json: where the word is documented (Wiktionary), its origin,
and an example couplet by Ghalib (Urdu Wikisource). Run it only when words change:

    cd api && uv run python ../scripts/import_sources.py

Downloads are cached in raw/ (about 200 MB, not committed).
"""

import json
import re
import shutil
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))

from normalise import fold_devanagari, fold_urdu  # noqa: E402

RAW = ROOT / "raw"
KAIKKI = "https://kaikki.org/dictionary/{0}/kaikki.org-dictionary-{0}.jsonl"
WIKISOURCE = "https://ur.wikisource.org/w/api.php"
HEADERS = {"User-Agent": "sher-dictionary-build/1.0"}

# Words spelled like another word. We name the couplet we want by a phrase in it.
PREFERRED_COUPLET: dict[str, str] = json.loads(
    (ROOT / "data" / "preferred_couplets.json").read_text("utf-8")
)


def fetch(url: str, target: Path) -> None:
    if target.exists():
        return
    print("downloading", target.name)
    part = target.with_suffix(".part")
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request) as response, part.open("wb") as out:
        shutil.copyfileobj(response, out)
    part.rename(target)


def fetch_divan() -> list[dict[str, Any]]:
    """Two requests in total: list the pages, then fetch them all in one batch."""
    listing, pages = RAW / "divan-list.json", RAW / "divan.json"
    params = {"action": "query", "list": "allpages", "apprefix": "دیوان غالب/غزلیات/"}
    params |= {"aplimit": "50", "format": "json"}
    fetch(f"{WIKISOURCE}?{urllib.parse.urlencode(params)}", listing)
    titles = [p["title"] for p in json.loads(listing.read_text("utf-8"))["query"]["allpages"]]
    params = {"action": "query", "titles": "|".join(titles), "prop": "revisions"}
    params |= {"rvprop": "content|ids", "rvslots": "main", "format": "json"}
    fetch(f"{WIKISOURCE}?{urllib.parse.urlencode(params)}", pages)
    return list(json.loads(pages.read_text("utf-8"))["query"]["pages"].values())


def couplets(pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A couplet is a paragraph of exactly two lines of Urdu."""
    found = []
    for page in pages:
        revision = page["revisions"][0]
        url = "https://ur.wikisource.org/w/index.php?" + urllib.parse.urlencode(
            {"title": page["title"], "oldid": revision["revid"]}
        )
        for block in re.split(r"\n\s*\n", revision["slots"]["main"]["*"]):
            lines = [re.sub(r"<[^>]+>|'{2,}", "", line).strip(" :") for line in block.split("\n")]
            lines = [line for line in lines if line]
            if len(lines) == 2 and not re.search(r"[\[\]{}|=*#0-9A-Za-z]", "".join(lines)):
                tokens = [set(re.findall(r"[ء-ۓ]+", fold_urdu(line))) for line in lines]
                found.append({"lines": lines, "url": url, "tokens": tokens[0] | tokens[1]})
    return found


def origin(etymology: str) -> str | None:
    """Reduce an etymology paragraph to the chain of languages people care about."""
    persian, arabic = "Persian" in etymology, "Arabic" in etymology
    if persian and arabic:
        return "Arabic, through Persian"
    if persian:
        return "Persian"
    if arabic:
        return "Arabic"
    return "Sanskrit" if "Sanskrit" in etymology else None


def meaning_words(text: str) -> set[str]:
    return set(re.findall("[a-z]{3,}", text.lower())) - {"the", "and", "for", "with", "one"}


def glosses(entry: dict[str, Any]) -> set[str]:
    senses = entry.get("senses") or []
    return meaning_words(" ".join(g for sense in senses for g in sense.get("glosses") or []))


def main() -> None:
    RAW.mkdir(exist_ok=True)
    for language in ("Urdu", "Hindi"):
        fetch(KAIKKI.format(language), RAW / f"{language}.jsonl")

    # (urdu, devanagari) spellings -> dictionary entries
    entries: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for language, fold in (("Urdu", fold_urdu), ("Hindi", fold_devanagari)):
        with (RAW / f"{language}.jsonl").open(encoding="utf-8") as file:
            for line in file:
                entry = json.loads(line)
                entries[fold(entry["word"])].append(entry | {"language": language})

    verses = couplets(fetch_divan())
    result = {}
    rows = (ROOT / "data" / "words.psv").read_text("utf-8").splitlines()[1:]
    for row in rows:
        roman, urdu, devanagari, _, english, *_ = row.split("|")
        # The same letters can spell different words (daam: "snare" or "price"), so the
        # dictionary entry must share a word of meaning with ours.
        same_spelling = entries[fold_urdu(urdu)] + entries[fold_devanagari(devanagari)]
        matches = [e for e in same_spelling if meaning_words(english) & glosses(e)]
        entry = next((e for e in matches if origin(e.get("etymology_text") or "")), None)
        entry = entry or next(iter(matches), None)

        wanted = PREFERRED_COUPLET.get(roman)
        options = [v for v in verses if fold_urdu(urdu) in v["tokens"]]
        if wanted is not None:
            options = [v for v in options if wanted and wanted in " ".join(v["lines"])]
        verse = min(options, key=lambda v: len("".join(v["lines"])), default=None)
        result[roman] = {
            "wiktionary": entry
            and "https://en.wiktionary.org/wiki/"
            + urllib.parse.quote(entry["word"])
            + "#"
            + entry["language"],
            "origin": entry and origin(entry.get("etymology_text") or ""),
            "example": verse and {"lines": verse["lines"], "url": verse["url"]},
        }

    text = json.dumps(result, ensure_ascii=False, indent=1)
    (ROOT / "data" / "sources.json").write_text(text + "\n", "utf-8")
    for field in ("wiktionary", "origin", "example"):
        missing = [roman for roman, r in result.items() if not r[field]]
        print(f"{field}: {len(result) - len(missing)}/{len(result)}; missing {missing}")


if __name__ == "__main__":
    main()
