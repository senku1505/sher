"""Turn the many ways people spell a word into one comparable form.

Two levels for Roman text:
  fold("Qana'at")  -> "qanaat"   same letters, no case, marks or punctuation
  sound("Qana'at") -> "kanat"    same sound, however it was romanised
"""

import re
import unicodedata

# Order matters: longer spellings are rewritten before the letters inside them.
SOUND_RULES = [
    (r"kh|x", "k"),  # khwab, xwab, kwab
    (r"gh", "g"),  # gham, gam
    (r"zh", "z"),
    (r"ph", "f"),
    (r"th", "t"),
    (r"q|ck|c(?!h)", "k"),  # qanaat, kanaat
    (r"j|z", "z"),  # zindagi, jindagi
    (r"w", "v"),  # wafa, vafa
    (r"kv(?=[aeiou])", "k"),  # khwaab is said "khaab"
    (r"ee|ii|ea|y(?![aeiou])|ie", "i"),
    (r"oo|uu|ou", "u"),
    (r"a+", "a"),
    (r"(?<=k)ahi", "ai"),  # khwahish is often said and typed "khwaish"
    (r"ai|ay|ei|ey", "e"),
    (r"au|aw|av(?=[^aeiou])", "o"),
    (r"(.)\1+", r"\1"),  # doubled letters
    (r"(?<=[aeiou])h(?=[^aeiou]|$)", ""),  # silent h: mehfil, nigah
]
SOUND = [(re.compile(pattern), replacement) for pattern, replacement in SOUND_RULES]

URDU_MARKS = re.compile("[\u064b-\u065f\u0670\u0640\u200b-\u200f]")
URDU_LETTERS = str.maketrans("يىكةأإٱۀۂ", "ییکہاااہہ")
NUKTA = "\u093c"


def fold(text: str) -> str:
    """Lower-case Roman text and drop accents, apostrophes and other punctuation."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in decomposed if "a" <= c <= "z")


def sound(text: str) -> str:
    """Reduce Roman text to roughly how it is said."""
    key = fold(text)
    for pattern, replacement in SOUND:
        key = pattern.sub(replacement, key)
    return key


def skeleton(text: str) -> str:
    """The consonants of the sound. Vowels are where spellings differ most."""
    key = sound(text)
    return key[:1] + re.sub("[aeiouy]", "", key[1:])


def fold_urdu(text: str) -> str:
    """Drop vowel marks and unify Arabic and Urdu forms of the same letter."""
    text = unicodedata.normalize("NFC", text).translate(URDU_LETTERS)
    text = text.replace("\u06d3", "ے").replace("\u0626\u06d2", "ئے")
    return URDU_MARKS.sub("", text).strip()


def fold_devanagari(text: str) -> str:
    """Drop the nukta dot, which is often left out, and unify nasal marks."""
    text = unicodedata.normalize("NFD", text).replace(NUKTA, "")
    return text.replace("\u0901", "\u0902").replace("\u200d", "").strip()


def script(text: str) -> str:
    """Which script a piece of text is written in: urdu, devanagari or roman."""
    if re.search("[\u0600-\u06ff]", text):
        return "urdu"
    if re.search("[\u0900-\u097f]", text):
        return "devanagari"
    return "roman"
