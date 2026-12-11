"""Turkish-aware text helpers and strict answer-letter extraction."""

from __future__ import annotations

import re

LETTERS = "ABCDE"

_TR_LOWER = str.maketrans({"I": "ı", "İ": "i"})
_TR_UPPER = str.maketrans({"i": "İ", "ı": "I"})


def tr_lower(text: str) -> str:
    """Lower-case with Turkish dotted/dotless i (``str.lower`` turns "I" into "i")."""
    return text.translate(_TR_LOWER).lower()


def tr_upper_first(text: str) -> str:
    """Capitalise the first character the Turkish way ("izmirli" -> "İzmirli")."""
    if not text:
        return text
    return text[0].translate(_TR_UPPER).upper() + text[1:]


def normalize(text: str) -> str:
    text = tr_lower(text)
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


_DECORATION = re.compile(r"[*_`\"'“”‘’\s]+")
# "Cevap B olamaz", "B seçeneği doğru değil": a negated letter is not a stated answer.
_NEGATED = r"(?![*)\s]*(?:olamaz|olmaz|değil|yanlış))"
_BARE = re.compile(r"^\(?([A-Ea-e])\)?[.):]?$")
_LEADING = re.compile(r"^\(?([A-E])[).:](?:\s|$)")
_STATED = re.compile(
    r"(?:cevap|yanıt|doğru\s+(?:cevap|yanıt|seçenek|şık)|seçenek|şık|answer)"
    r"(?:ım|ımız|ı|ın)?\s*(?:şudur|budur|olarak)?\s*[:=\-–—]?\s*"
    r"\(?\**([A-E])\**\)?(?![A-Za-zÇĞİÖŞÜçğıöşü])" + _NEGATED,
    re.IGNORECASE,
)
_LETTER_THEN_SUFFIX = re.compile(
    r"(?<![A-Za-zÇĞİÖŞÜçğıöşü])\(?([A-E])\)?\s*"
    r"(?:seçeneğidir|şıkkıdır|seçeneği\s+doğru|şıkkı\s+doğru)" + _NEGATED,
)


def extract_choice(response: str, choices: list[str]) -> int | None:
    """Index of the option a free-text answer picks, or ``None`` when it is not clear.

    Only explicit signals count: a bare letter, a leading "B)" / "B.", a stated answer
    ("Cevap: B", "Doğru yanıt C şıkkıdır"), an opening or closing line that holds only a
    letter ("**C**" before or after an explanation), or the exact text of exactly one option.
    A negated statement ("cevap B olamaz") is not an answer. Conflicting signals yield
    ``None`` instead of a guess. Option letters are matched
    upper-case only inside sentences, so the Turkish word "a" or a stray "e" never counts.
    """
    letters = LETTERS[: len(choices)]
    text = response.strip()
    if not text:
        return None

    compact = _DECORATION.sub(" ", text).strip()
    bare = _BARE.match(compact)
    if bare and bare.group(1).upper() in letters:
        return letters.index(bare.group(1).upper())

    # IGNORECASE only relaxes the keyword; the letter itself must be upper-case A-E.
    stated = [
        m.group(1) for m in _STATED.finditer(text) if m.group(1).isupper() and m.group(1) in letters
    ]
    if not stated:
        stated = [m.group(1) for m in _LETTER_THEN_SUFFIX.finditer(text) if m.group(1) in letters]
    lines = text.splitlines()
    for line in {lines[0], lines[-1]}:
        alone = _BARE.match(_DECORATION.sub(" ", line).strip())
        if alone and alone.group(1) in letters:
            stated.append(alone.group(1))
    if stated:
        if len(set(stated)) == 1:
            return letters.index(stated[0])
        return None

    leading = _LEADING.match(compact)
    if leading and leading.group(1) in letters:
        return letters.index(leading.group(1))

    answer = normalize(compact)
    matches = [i for i, choice in enumerate(choices) if normalize(choice) == answer]
    if len(matches) == 1:
        return matches[0]
    return None
