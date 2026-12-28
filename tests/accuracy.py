"""Search accuracy on the hand-written misspellings. Prints a table; also used by the tests.

cd api && uv run python ../tests/accuracy.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))

from normalise import fold  # noqa: E402
from search import Dictionary  # noqa: E402

Case = tuple[str, str]


def load() -> dict[str, list[Case]]:
    lines = (ROOT / "tests" / "misspellings.txt").read_text("utf-8").splitlines()
    sets: dict[str, list[Case]] = {"tuning": [], "held out": []}
    for number, line in enumerate(line for line in lines if not line.startswith("#")):
        word, spellings = line.split(":")
        # A "misspelling" identical to the entry tests nothing, so it is left out.
        cases = [(s.strip(), fold(word)) for s in spellings.split(",") if fold(s) != fold(word)]
        sets["held out" if number % 2 else "tuning"] += cases
    return sets


def ranks(dictionary: Dictionary, cases: list[Case]) -> list[int | None]:
    result = []
    for spelling, slug in cases:
        slugs = [match.entry["slug"] for match in dictionary.search(spelling)]
        result.append(slugs.index(slug) + 1 if slug in slugs else None)
    return result


def share(found: list[int | None], top: int) -> float:
    return sum(rank is not None and rank <= top for rank in found) / len(found)


if __name__ == "__main__":
    dictionary = Dictionary(ROOT / "api" / "sher.db")
    print(f"{'set':<10}{'cases':>7}{'top-1':>8}{'top-5':>8}")
    for name, cases in load().items():
        found = ranks(dictionary, cases)
        print(f"{name:<10}{len(cases):>7}{share(found, 1):>8.1%}{share(found, 5):>8.1%}")
        if "--misses" in sys.argv and name == "tuning":
            for (spelling, slug), rank in zip(cases, found, strict=True):
                if rank != 1:
                    print("  ", spelling, "->", slug, "rank", rank)
