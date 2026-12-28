import pytest
from accuracy import load, ranks, share

from main import dictionary
from normalise import fold, fold_devanagari, fold_urdu, sound


def slugs(query: str) -> list[str]:
    return [m.entry["slug"] for m in dictionary.search(query)]


@pytest.mark.parametrize("spelling", ["qanaat", "kanaat", "qana'at", "QANAAT", "qanā'at"])
def test_the_spellings_from_the_brief(spelling: str) -> None:
    assert slugs(spelling)[0] == "qanaat"


def test_accuracy_does_not_slip() -> None:
    cases = load()
    assert sum(map(len, cases.values())) >= 200
    held_out = ranks(dictionary, cases["held out"])
    assert share(held_out, 1) >= 0.95
    assert share(held_out, 5) >= 0.98


def test_sounds() -> None:
    assert sound("khwaab") == sound("khaab")
    assert sound("zindagi") == sound("jindagee")
    assert sound("wafa") == sound("vafaa")
    assert sound("gham") != sound("jaam")


def test_scripts_are_compared_without_optional_marks() -> None:
    assert fold_devanagari("ग़म") == fold_devanagari("गम")
    assert fold_urdu("غَم") == fold_urdu("غم")
    assert slugs("गम")[0] == "gham"
    assert slugs("غَم")[0] == "gham"


def test_search_by_meaning() -> None:
    assert "qanaat" in slugs("contentment")
    assert "qanaat" in slugs("संतोष")


@pytest.mark.parametrize("query", ['"', "' OR 1=1 --", "NEAR(", "*", "a AND", "🙂", "   ", "xyzzy"])
def test_odd_queries_do_not_break_search(query: str) -> None:
    dictionary.search(query)


def test_explain_gives_back_the_text() -> None:
    line = "Dard-e-dil likhuun kab tak?\nدلِ ناداں، غَم — ज़ख़्म!"
    tokens = dictionary.explain(line)
    assert "".join(t["text"] for t in tokens) == line
    found = {slug for t in tokens for slug in t["slugs"]}
    assert {"dard", "gham", "zakhm"} <= found


def test_explain_handles_plurals_and_skips_everyday_words() -> None:
    def known(text: str) -> list[str]:
        return [slug for t in dictionary.explain(text) for slug in t["slugs"]]

    assert known("khwabon") == ["khwaab"]
    assert known("ज़ख़्मों") == ["zakhm"]
    assert known("but the hai aur") == []


def test_fold_keeps_only_letters() -> None:
    assert fold("Qanā'at!") == "qanaat"
