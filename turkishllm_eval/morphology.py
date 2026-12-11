"""Generated Turkish word formation: attach a chain of suffixes to a root.

Turkish builds words by stacking suffixes, and every suffix changes shape with the word it
joins: vowel harmony (A = a/e, I = ı/i/u/ü), voicing assimilation (D = d/t, C = c/ç),
softening of a final p/ç/t/k before a vowel, buffer consonants (y, n, s), the pronominal
n after a third person possessive or -ki, vowel loss in words like ağız -> ağzı, doubling
of the final consonant in loanwords like hak -> hakkı or ret -> reddi, and loanwords that
take front vowels (saat -> saati). The model gets the root and the suffixes
in their abstract form and must write the single resulting word. The number of suffixes is
the difficulty level; the gold word comes from the rules below and a hand-checked lexicon.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

VOWELS = "aıoueiöü"
BACK = "aıou"
ROUNDED = "oöuü"
VOICELESS = "çfhkpsşt"
SOFTEN = {"p": "b", "ç": "c", "t": "d", "k": "ğ"}


@dataclass(frozen=True)
class Root:
    word: str
    soft: bool = False  # final p/ç/t/k softens before a vowel (kitap -> kitabı)
    drop: bool = False  # last vowel drops before a vowel (ağız -> ağzı)
    double: bool = False  # final consonant doubles before a vowel (hak -> hakkı)
    harmony: str | None = None  # vowel that suffixes harmonise with, for loanwords


# Grouped by behaviour; tests/test_morphology.py pins each root's possessive form.
LEXICON = (
    # final consonant softens: kitabı, ağacı, çocuğu, rengi
    Root("kitap", soft=True),
    Root("ağaç", soft=True),
    Root("çocuk", soft=True),
    Root("kulak", soft=True),
    Root("yaprak", soft=True),
    Root("bıçak", soft=True),
    Root("sokak", soft=True),
    Root("dolap", soft=True),
    Root("mektup", soft=True),
    Root("renk", soft=True),
    Root("köpek", soft=True),
    Root("ekmek", soft=True),
    Root("bardak", soft=True),
    Root("çiçek", soft=True),
    Root("ayak", soft=True),
    Root("tabak", soft=True),
    Root("yatak", soft=True),
    Root("oyuncak", soft=True),
    # final consonant stays: evi, gözü, sepeti, bileti, topu, sütü
    Root("ev"),
    Root("göz"),
    Root("kol"),  # not "el": el + -CI is the lexicalised "elçi", against the rule
    Root("yol"),
    Root("kuş"),
    Root("taş"),
    Root("gün"),
    Root("okul"),
    Root("kalem"),
    Root("deniz"),
    Root("göl"),
    Root("ses"),
    Root("iş"),
    Root("sepet"),
    Root("bilet"),
    Root("devlet"),
    Root("top"),
    Root("süt"),
    # vowel-final: kapısı, arabası
    Root("araba"),
    Root("kapı"),
    Root("masa"),
    Root("oda"),
    Root("kedi"),
    Root("köprü"),
    Root("kutu"),
    Root("bahçe"),
    Root("pencere"),
    # vowel loss before a vowel: ağzı, burnu, oğlu, aklı, ismi, şehri, beyni
    Root("ağız", drop=True),
    Root("burun", drop=True),
    Root("oğul", drop=True),
    Root("akıl", drop=True),
    Root("isim", drop=True),
    Root("resim", drop=True),
    Root("şehir", drop=True),
    Root("beyin", drop=True),
    Root("boyun", drop=True),
    Root("gönül", drop=True),
    # final consonant doubles before a vowel: hakkı, hissi, affı, reddi, tıbbı, zıddı
    Root("hak", double=True),
    Root("his", double=True),
    Root("af", double=True),
    Root("zan", double=True),
    Root("hat", double=True),
    Root("üs", double=True),
    Root("had", double=True, harmony="e"),  # haddi: doubling and front harmony
    Root("ret", soft=True, double=True),
    Root("tıp", soft=True, double=True),
    Root("zıt", soft=True, double=True),
    # loanwords with front harmony: saati, dikkati, kalbi, rolü, golü, alkolü, hali, kabulü
    Root("saat", harmony="e"),
    Root("dikkat", harmony="e"),
    Root("kalp", soft=True, harmony="e"),
    Root("rol", harmony="ü"),
    Root("gol", harmony="ü"),
    Root("alkol", harmony="ü"),
    Root("hal", harmony="e"),
    Root("hayal", harmony="e"),
    Root("istiklal", harmony="e"),
    Root("kabul", harmony="ü"),
    Root("petrol", harmony="ü"),
)


@dataclass(frozen=True)
class Suffix:
    key: str
    form: str  # abstract form shown to the model
    label: str  # grammatical name shown to the model
    slot: str


SUFFIXES = {
    s.key: s
    for s in (
        Suffix("lik", "-lIk", "yapım eki, ad yapan", "der"),
        Suffix("ci", "-CI", "yapım eki, meslek/uğraş", "der"),
        Suffix("li", "-lI", "yapım eki, sahip olma", "der"),
        Suffix("siz", "-sIz", "yapım eki, yokluk", "der"),
        Suffix("pl", "-lAr", "çokluk eki", "pl"),
        Suffix("p1s", "-(I)m", "1. tekil kişi iyelik eki", "poss"),
        Suffix("p2s", "-(I)n", "2. tekil kişi iyelik eki", "poss"),
        Suffix("p3s", "-(s)I", "3. tekil kişi iyelik eki", "poss"),
        Suffix("p1p", "-(I)mIz", "1. çoğul kişi iyelik eki", "poss"),
        Suffix("p2p", "-(I)nIz", "2. çoğul kişi iyelik eki", "poss"),
        Suffix("p3p", "-lArI", "3. çoğul kişi iyelik eki", "poss"),
        Suffix("acc", "-(y)I", "belirtme hâli eki", "case"),
        Suffix("dat", "-(y)A", "yönelme hâli eki", "case"),
        Suffix("loc", "-DA", "bulunma hâli eki", "case"),
        Suffix("abl", "-DAn", "ayrılma hâli eki", "case"),
        Suffix("gen", "-(n)In", "ilgi hâli eki", "case"),
        Suffix("ins", "-(y)lA", "vasıta hâli eki", "case"),
        Suffix("ki", "-ki", "aitlik eki", "ki"),
    )
}

# After a third person possessive or -ki the case suffixes take the pronominal n.
_PRONOMINAL = {
    "acc": "nI",
    "dat": "nA",
    "loc": "ndA",
    "abl": "ndAn",
    "gen": "nIn",
    "ins": "(y)lA",
}
_DERIVATION_CHAINS = (
    ("lik",),
    ("ci",),
    ("li",),
    ("siz",),
    ("lik", "ci"),
    ("ci", "lik"),
    ("li", "lik"),
    ("siz", "lik"),
)


def _last_vowel(text: str) -> str | None:
    return next((ch for ch in reversed(text) if ch in VOWELS), None)


def _harmonise(archiphoneme: str, vowel: str) -> str:
    if archiphoneme == "A":
        return "a" if vowel in BACK else "e"
    if vowel in BACK:
        return "u" if vowel in ROUNDED else "ı"
    return "ü" if vowel in ROUNDED else "i"


STEM_RULES = {"yumuşama", "ünlü düşmesi", "ikizleşme"}
RULES = (
    "benzeşme",
    "yumuşama",
    "ikizleşme",
    "kaynaştırma",
    "zamir n'si",
    "ünlü düşmesi",
    "alıntı uyumu",
    "-ki sonrası uyum",
)


def analyse(root: Root, keys: list[str]) -> tuple[str, set[str]]:
    """The surface word for ``root`` followed by the suffixes ``keys``, and the sound rules
    that shaped it (a subset of ``RULES``)."""
    word = root.word
    harmony = root.harmony or _last_vowel(word)
    rules: set[str] = set()
    if root.harmony:
        rules.add("alıntı uyumu")
    bare = True  # vowel loss applies only to the root itself
    soft = root.soft
    pronominal = after_ki = False
    for key in keys:
        template = SUFFIXES[key].form.lstrip("-")
        if pronominal and key in _PRONOMINAL:
            template = _PRONOMINAL[key]
            rules.add("zamir n'si")
        ends_in_vowel = word[-1] in VOWELS
        # Optional first segment: (y)/(n)/(s) after a vowel, (I) after a consonant.
        if template.startswith("("):
            optional, template = template[1], template[3:]
            if (optional == "I") != ends_in_vowel:
                template = optional + template
                if optional != "I":
                    rules.add("kaynaştırma")
        starts_with_vowel = template[0] in "AI" or template[0] in VOWELS
        if starts_with_vowel and not ends_in_vowel:
            if bare and root.drop:
                last = max(i for i, ch in enumerate(word) if ch in VOWELS)
                word = word[:last] + word[last + 1 :]
                rules.add("ünlü düşmesi")
            if soft:
                if word.endswith("nk"):
                    word = word[:-1] + "g"
                    rules.add("yumuşama")
                elif word[-1] in SOFTEN:
                    word = word[:-1] + SOFTEN[word[-1]]
                    rules.add("yumuşama")
            if bare and root.double:
                word += word[-1]
                rules.add("ikizleşme")
        out = []
        for ch in template:
            previous = (word + "".join(out))[-1]
            if ch in "AI":
                ch = _harmonise(ch, harmony)
                if after_ki:
                    rules.add("-ki sonrası uyum")
            elif ch in "DC":
                voiceless = previous in VOICELESS
                if voiceless:
                    rules.add("benzeşme")
                ch = {"D": "td", "C": "çc"}[ch][0 if voiceless else 1]
            if ch in VOWELS and key != "ki":
                harmony = ch
            out.append(ch)
        word += "".join(out)
        if key == "ki":
            harmony = "i"
        after_ki = key == "ki"
        bare = False
        soft = key == "lik"  # -lIk ends in a k that softens: gözlüğü, kitaplığı
        pronominal = key in ("p3s", "p3p", "ki")
    return word, rules


def inflect(root: Root, keys: list[str]) -> str:
    """The surface word for ``root`` followed by the suffixes ``keys``, in order."""
    return analyse(root, keys)[0]


CASES = ("acc", "dat", "loc", "abl", "gen", "ins")
MAX_LEVEL = 11  # two derivations, plural, possessive, case, then twice -ki, plural, case


def random_chain(rng: random.Random, length: int) -> list[str] | None:
    """A grammatical suffix chain of exactly ``length`` suffixes, or None for this draw."""
    chain: list[str] = []
    if rng.random() < 0.5:
        chain += rng.choice(_DERIVATION_CHAINS)
    if rng.random() < 0.6:
        chain.append("pl")
    if rng.random() < 0.7:
        options = ["p1s", "p2s", "p3s", "p1p", "p2p", "p3p"]
        if "pl" in chain:
            options.remove("p3p")  # -lAr + -lArI is written -lArI
        chain.append(rng.choice(options))
    if rng.random() < 0.8:
        case = rng.choice(CASES)
        chain.append(case)
        # -ki turns a locative or genitive into a noun again, which takes its own plural and
        # case, and may take -ki once more: evdekilerinkini.
        cycles = 0
        while case in ("loc", "gen") and cycles < 2 and rng.random() < 0.7:
            chain.append("ki")
            cycles += 1
            if rng.random() < 0.6:
                chain.append("pl")
            if rng.random() >= 0.7:
                break
            case = rng.choice(CASES)
            chain.append(case)
    return chain if len(chain) == length else None


@dataclass(frozen=True)
class MorphologyItem:
    id: str
    level: int
    root: str
    suffixes: tuple[str, ...]
    answer: str
    rules: tuple[str, ...]
    kind: str


def _kind(root: Root) -> str:
    if root.double:
        return "ikizleşen"
    if root.harmony:
        return "alıntı"
    if root.drop:
        return "ünlü düşmesi"
    if root.word[-1] in VOWELS:
        return "ünlüyle biten"
    return "yumuşayan" if root.soft else "yumuşamayan"


ROOT_KINDS: dict[str, list[Root]] = {}
for _root in LEXICON:
    ROOT_KINDS.setdefault(_kind(_root), []).append(_root)


def _chain_for(rng: random.Random, root: Root, level: int) -> list[str]:
    while True:
        chain = random_chain(rng, level)
        if chain is None:
            continue
        # The root's own change (kitabı, ağzı, hakkı) needs a vowel right after it; most
        # chains start with a consonant, so for these roots keep only a few of those that
        # leave the root alone: about half the chains then change the root.
        changes = root.soft or root.drop or root.double
        untouched = changes and not analyse(root, chain[:1])[1] & STEM_RULES
        if untouched and rng.random() < 0.85:
            continue
        return chain


def generate(seed: int, levels: list[int], per_level: int) -> list[MorphologyItem]:
    """``per_level`` items per level. Root kinds (softening, doubling, vowel loss,
    vowel-final, loanword, plain) are taken in turn, so rare behaviours are not drowned out
    by the many plain roots and every level has the same mix."""
    rng = random.Random(seed)
    items: list[MorphologyItem] = []
    for level in levels:
        if not 1 <= level <= MAX_LEVEL:
            raise ValueError(f"ek zinciri 1 ile {MAX_LEVEL} ek arasında olabilir: {level}")
        kinds = sorted(ROOT_KINDS)
        rng.shuffle(kinds)
        seen: set[tuple[str, tuple[str, ...]]] = set()
        number = 0
        while number < per_level:
            root = rng.choice(ROOT_KINDS[kinds[number % len(kinds)]])
            chain = _chain_for(rng, root, level)
            if (root.word, tuple(chain)) in seen:
                continue
            seen.add((root.word, tuple(chain)))
            number += 1
            items.append(
                MorphologyItem(
                    id=f"ekler-{level}-{number:02d}",
                    level=level,
                    root=root.word,
                    suffixes=tuple(chain),
                    answer=inflect(root, chain),
                    rules=tuple(r for r in RULES if r in analyse(root, chain)[1]),
                    kind=_kind(root),
                )
            )
    return items
