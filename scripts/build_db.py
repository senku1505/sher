"""Build the read-only database and the website's word file from data/.

cd api && uv run python ../scripts/build_db.py
"""

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))

from normalise import fold, sound  # noqa: E402

FIELDS = ["roman", "urdu", "devanagari", "part_of_speech", "english", "hindi", "theme"]
CC = "CC BY-SA 4.0"


def load_words() -> list[dict[str, Any]]:
    """Join the hand-edited word list with the looked-up sources, checking both."""
    data = ROOT / "data"
    sources = json.loads((data / "sources.json").read_text("utf-8"))
    verified = {
        line.strip()
        for line in (data / "verified.txt").read_text("utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }
    words: list[dict[str, Any]] = []
    seen: set[str] = set()
    for number, row in enumerate((data / "words.psv").read_text("utf-8").splitlines()[1:], 2):
        values = [value.strip() for value in row.split("|")]
        if len(values) != len(FIELDS) or not all(values):
            raise ValueError(f"words.psv line {number}: expected {len(FIELDS)} filled fields")
        word: dict[str, Any] = dict(zip(FIELDS, values, strict=True))
        slug = fold(word["roman"])
        if slug in seen:
            raise ValueError(f"words.psv line {number}: {slug} appears twice")
        seen.add(slug)
        found = sources.get(word["roman"])
        if found is None:
            raise ValueError(f"{word['roman']}: run scripts/import_sources.py first")

        listed = []
        if found["wiktionary"]:
            listed.append(
                {"name": "Wiktionary", "url": found["wiktionary"], "licence": CC,
                 "covers": "spelling, meaning in English, origin"}
            )  # fmt: skip
        example = found["example"]
        if example:
            listed.append(
                {"name": "Urdu Wikisource, Divan-e-Ghalib", "url": example["url"], "licence": CC,
                 "covers": "example couplet"}
            )  # fmt: skip
            example = {"lines": example["lines"], "poet": "Mirza Ghalib", "url": example["url"]}
        words.append(
            {"slug": slug} | word
            | {"origin": found["origin"], "example": example, "sources": listed,
               "verified": word["roman"] in verified}
        )  # fmt: skip
    unknown = verified - {w["roman"] for w in words}
    if unknown:
        raise ValueError(f"verified.txt names unknown words: {sorted(unknown)}")
    for word in words:
        word["related"] = [
            w["slug"] for w in nearest(word, [w for w in words if w["theme"] == word["theme"]])
        ]
    return words


def nearest(word: dict[str, Any], theme: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The six closest words in the same theme. The list keeps similar words side by side."""
    here = theme.index(word)
    others = [w for w in theme if w is not word]
    return sorted(others, key=lambda w: abs(theme.index(w) - here))[:6]


def main() -> None:
    words = load_words()
    target = ROOT / "api" / "sher.db"
    target.unlink(missing_ok=True)
    db = sqlite3.connect(target)
    db.executescript("""
        CREATE TABLE words (
            id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, roman TEXT NOT NULL,
            sound TEXT NOT NULL, urdu TEXT NOT NULL, devanagari TEXT NOT NULL,
            theme TEXT NOT NULL, entry TEXT NOT NULL
        );
        CREATE VIRTUAL TABLE meanings USING fts5(english, hindi, tokenize = 'porter unicode61');
    """)
    for number, w in enumerate(words, 1):
        entry = json.dumps(w, ensure_ascii=False)
        db.execute(
            "INSERT INTO words VALUES (?,?,?,?,?,?,?,?)",
            (number, w["slug"], w["roman"], sound(w["roman"]), w["urdu"], w["devanagari"],
             w["theme"], entry),
        )  # fmt: skip
        db.execute(
            "INSERT INTO meanings(rowid, english, hindi) VALUES (?,?,?)",
            (number, w["english"], w["hindi"]),
        )
    db.commit()
    db.execute("VACUUM")
    db.close()
    site = ROOT / "web" / "src" / "data"
    site.mkdir(parents=True, exist_ok=True)
    (site / "words.json").write_text(
        json.dumps(words, ensure_ascii=False, indent=1) + "\n", "utf-8"
    )
    print(f"{len(words)} words, {target.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
