"""Spelling-tolerant search over the word database.

The whole dictionary is a few hundred words, so we score every word for every query.
That is simple, exact and takes a few milliseconds. SQLite's full-text
index is used for searching by meaning ("sorrow", "दुख").
"""

import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rapidfuzz.distance import DamerauLevenshtein, JaroWinkler

from normalise import fold, fold_devanagari, fold_urdu, script, skeleton, sound

Entry = dict[str, Any]
MINIMUM_SCORE = 0.62

# Everyday words that sound like an entry. Without this, "but" in a pasted English
# sentence, or "se" and "ke" in a Hindi one, would be explained as poetry words.
COMMON = frozenset(
    """
    aa aap ab aur bas bhi but dam de di do ek ga hai hain ham har ho hoon hum hun is ja jab jo ka
    kab kal kam kar ke ki ko koi kuch kya le log main mein mera mere meri mil na nahi nahin ne par
    pe phir sab sabhi se so tha the thi to toh tu tum us vo wo woh ya ye yeh yun
    """.split()  # noqa: SIM905
)


@dataclass(frozen=True)
class Match:
    entry: Entry
    score: float
    kind: str  # "exact", "spelling", "prefix", "similar" or "meaning"


@dataclass(frozen=True)
class Word:
    entry: Entry
    fold: str
    sound: str
    skeleton: str
    urdu: str
    devanagari: str


class Dictionary:
    def __init__(self, path: Path) -> None:
        # immutable=1: the file never changes, so SQLite needs no locks or journal files.
        self.db = sqlite3.connect(f"file:{path}?immutable=1", uri=True, check_same_thread=False)
        rows = self.db.execute("SELECT entry FROM words ORDER BY id").fetchall()
        self.entries: list[Entry] = [json.loads(row[0]) for row in rows]
        self.by_slug = {entry["slug"]: entry for entry in self.entries}
        self.words = [
            Word(
                entry=e,
                fold=fold(e["roman"]),
                sound=sound(e["roman"]),
                skeleton=skeleton(e["roman"]),
                urdu=fold_urdu(e["urdu"]),
                devanagari=fold_devanagari(e["devanagari"]),
            )
            for e in self.entries
        ]

    def search(self, query: str) -> list[Match]:
        """Best matches first. A word is listed once, under its strongest match."""
        kind = script(query)
        if kind == "roman":
            found = [score_roman(query, word) for word in self.words] if fold(query) else []
        elif kind == "urdu":
            wanted = fold_urdu(query)
            found = [score_native(wanted, w.urdu, w.entry) for w in self.words]
        else:
            wanted = fold_devanagari(query)
            found = [score_native(wanted, w.devanagari, w.entry) for w in self.words]

        best = {m.entry["slug"]: m for m in self.search_meaning(query)}
        for match in found:
            slug = match.entry["slug"]
            if match.score >= MINIMUM_SCORE and (
                slug not in best or match.score > best[slug].score
            ):
                best[slug] = match
        return sorted(best.values(), key=lambda m: (-m.score, len(m.entry["slug"])))

    def search_meaning(self, query: str) -> list[Match]:
        """Full-text search on the meanings. Each term is quoted, so it is never syntax."""
        terms = re.findall(r"[\w\u0900-\u097f]+", query)
        if not terms or len("".join(terms)) < 3:
            return []
        expression = " ".join(f'"{term}"' for term in terms)
        rows = self.db.execute(
            "SELECT rowid FROM meanings WHERE meanings MATCH ? ORDER BY rank", (expression,)
        ).fetchall()
        # Below an exact spelling, above a merely similar one.
        return [
            Match(self.entries[row[0] - 1], 0.9 - 0.001 * position, "meaning")
            for position, row in enumerate(rows)
        ]

    def explain(self, line: str) -> list[dict[str, Any]]:
        """Split a line into tokens and attach the entries each one could be.

        Only same-spelling or same-sound matches count here. A fuzzy guess is useful in
        a search box, but wrong in an explanation.
        """
        tokens = []
        # Hyphens split too, so "dard-e-dil" is looked up as its parts.
        for piece in re.findall(r"[^\W_][\w'’‘ʼ\u064b-\u0670\u0900-\u097f]*|[\W_]", line):
            found = self.lookup(piece) if piece[0].isalpha() else []
            tokens.append({"text": piece, "slugs": [entry["slug"] for entry in found[:3]]})
        return tokens

    def lookup(self, token: str) -> list[Entry]:
        kind = script(token)
        if kind == "urdu":
            forms = endings(fold_urdu(token), ("وں", "یں", "ئے"))
            return self.first_match("urdu", forms)
        if kind == "devanagari":
            return self.first_match("devanagari", endings(fold_devanagari(token), ("ों", "ें")))
        plain = fold(token)
        if plain in COMMON or len(plain) < 3:
            return []
        forms = endings(plain, ("on", "en", "ein"))
        return self.first_match("fold", forms) or self.first_match(
            "sound", [sound(form) for form in forms]
        )

    def first_match(self, field: str, forms: list[str]) -> list[Entry]:
        """Entries matching the first form that matches anything."""
        for form in forms:
            found = [word.entry for word in self.words if getattr(word, field) == form]
            if found:
                return found
        return []


def endings(word: str, suffixes: tuple[str, ...]) -> list[str]:
    """The word itself, then the word without a plural ending."""
    return [word] + [word[: -len(s)] for s in suffixes if word.endswith(s) and len(word) > 4]


def score_roman(query: str, word: Word) -> Match:
    plain, key = fold(query), sound(query)
    if plain == word.fold:
        return Match(word.entry, 1.0, "exact")
    if key == word.sound:
        # Several words can share a sound (alam, aalam): prefer the closer spelling.
        closeness = DamerauLevenshtein.normalized_similarity(plain, word.fold)
        return Match(word.entry, 0.92 + 0.07 * closeness, "spelling")
    if word.fold.startswith(plain) or (len(key) > 1 and word.sound.startswith(key)):
        return Match(word.entry, 0.8 + 0.1 * len(key) / len(word.sound), "prefix")
    if len(plain) < 3:
        return Match(word.entry, 0.0, "similar")
    by_sound = DamerauLevenshtein.normalized_similarity(key, word.sound)
    by_start = JaroWinkler.similarity(key, word.sound)
    by_bones = DamerauLevenshtein.normalized_similarity(skeleton(query), word.skeleton)
    return Match(word.entry, 0.88 * (0.45 * by_sound + 0.3 * by_start + 0.25 * by_bones), "similar")


def score_native(query: str, target: str, entry: Entry) -> Match:
    if query == target:
        return Match(entry, 1.0, "exact")
    if target.startswith(query):
        return Match(entry, 0.8 + 0.1 * len(query) / len(target), "prefix")
    if len(query) < 3:
        return Match(entry, 0.0, "similar")
    return Match(entry, 0.88 * DamerauLevenshtein.normalized_similarity(query, target), "similar")
