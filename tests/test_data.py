"""The committed database and website data must match the files people edit."""

import json

from accuracy import ROOT
from build_db import load_words

from main import dictionary
from normalise import fold_urdu


def test_generated_files_are_up_to_date() -> None:
    words = load_words()
    assert dictionary.entries == words
    site = json.loads((ROOT / "web/src/data/words.json").read_text("utf-8"))
    assert site == words, "run scripts/build_db.py"


def test_every_example_contains_its_word() -> None:
    for word in dictionary.entries:
        if word["example"]:
            assert fold_urdu(word["urdu"]) in fold_urdu(" ".join(word["example"]["lines"]))


def test_related_words_exist() -> None:
    for word in dictionary.entries:
        assert word["related"]
        assert all(slug in dictionary.by_slug for slug in word["related"])
