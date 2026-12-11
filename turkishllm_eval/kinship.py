"""Generated kinship reasoning with Turkish kinship terms (a Turkish take on CLUTRR).

Every item is built from a random family of four generations. A relative whose relation to
the ego has exactly one Turkish term (amca, dayı, baldız, elti, bacanak, dünür...) is
picked, and the story states only a chain of ``level`` basic facts (anne, baba, oğlu,
kızı, eşi, erkek/kız kardeşi) that links the two people, shuffled and mixed with
distractor facts. The model has to compose the chain into the term.

The gold term is computed twice, independently: from the hidden family graph and by a
small solver that sees nothing but the facts printed in the story (plus the stated
assumptions). An item is kept only when both agree, so every item is answerable from its
own text. A new seed gives a new set nobody has trained on.
"""

from __future__ import annotations

import itertools
import random
from collections import deque
from dataclasses import dataclass, field

MALE, FEMALE = "E", "K"

# Canonical term -> how it may appear in an answer (stems, matched at a word start).
TERMS: dict[str, tuple[str, ...]] = {
    "anne": ("anne",),
    "baba": ("baba",),
    "oğul": ("oğul", "oğlu"),
    "kız": ("kız",),
    "eş": ("eş", "karı", "koca"),
    "dede": ("dede", "büyükbaba"),
    "babaanne": ("babaanne",),
    "anneanne": ("anneanne",),
    "torun": ("torun",),
    "amca": ("amca",),
    "hala": ("hala",),
    "dayı": ("dayı",),
    "teyze": ("teyze",),
    "yenge": ("yenge",),
    "enişte": ("enişte",),
    "kuzen": (
        "kuzen",
        *(
            f"{elder}{sep}{child}"
            for elder in ("amca", "dayı", "hala", "teyze")
            for sep in ("", " ")
            for child in ("oğl", "kız")
        ),
    ),
    "yeğen": ("yeğen",),
    "kayınvalide": ("kayınvalide", "kaynana", "kayınana"),
    "kayınpeder": ("kayınpeder", "kayınbaba"),
    "kayınbirader": ("kayınbirader", "kayın"),
    "baldız": ("baldız",),
    "görümce": ("görümce",),
    "elti": ("elti",),
    "bacanak": ("bacanak", "bacanağ"),
    "gelin": ("gelin",),
    "damat": ("damat", "damad"),
    "dünür": ("dünür",),
}

ASSUMPTIONS = (
    "Farklı adlar farklı kişilerdir. Herkesin en fazla bir eşi vardır. Bir çocuğun annesi "
    "ile babası birbirinin eşidir ve kardeşler aynı anne babadan olur."
)

_MALE_NAMES = (
    "Ali Mehmet Hasan Hüseyin Mustafa Murat Emre Burak Kerem Yusuf Ömer Osman İbrahim Selim "
    "Cem Can Oğuz Tolga Serkan Volkan Okan Erdem Kaan Arda Barış Onur Halil Recep Yavuz "
    "Orhan Levent Sinan Gökhan Metin Ercan Tarık Bülent Halit Nuri Rıza Taner Uğur Yunus "
    "Kadir Doğan Furkan Eren Berk Hakan Ahmet Veli Hamza"
)
_FEMALE_NAMES = (
    "Ayşe Fatma Zeynep Elif Emine Hatice Merve Esra Büşra Selin Ebru Gül Gülay Sevgi Burcu "
    "Özlem Melek Hande Pınar Aslı Seda Duygu Ceren Damla Gizem Tuğba Yasemin Sibel Nermin "
    "Leyla Songül Filiz Hülya Sevim Nazlı Kübra Rabia Sena Eda İrem Buse Esma Meltem Canan "
    "Dilek Arzu Şule Gamze Neslihan"
)
NAMES = {MALE: tuple(_MALE_NAMES.split()), FEMALE: tuple(_FEMALE_NAMES.split())}

_BACK = {"a": "ı", "ı": "ı", "o": "u", "u": "u"}
_FRONT = {"e": "i", "i": "i", "ö": "ü", "ü": "ü"}
_VOWELS = "aıoueiöü"


def genitive(name: str) -> str:
    """Possessor form of a Turkish given name: Ali'nin, Burak'ın, Oğuz'un, Gül'ün."""
    last = next(ch for ch in reversed(name.lower()) if ch in _VOWELS)
    vowel = (_BACK | _FRONT)[last]
    buffer = "n" if name[-1].lower() in _VOWELS else ""
    return f"{name}'{buffer}{vowel}n"


@dataclass
class Person:
    gender: str
    father: int | None = None
    mother: int | None = None
    spouse: int | None = None


@dataclass
class Family:
    people: list[Person] = field(default_factory=list)

    def add(self, gender: str, father: int | None = None, mother: int | None = None) -> int:
        self.people.append(Person(gender, father, mother))
        return len(self.people) - 1

    def marry(self, a: int, b: int) -> None:
        self.people[a].spouse, self.people[b].spouse = b, a

    def gender(self, x: int) -> str:
        return self.people[x].gender

    def father(self, x: int) -> int | None:
        return self.people[x].father

    def mother(self, x: int) -> int | None:
        return self.people[x].mother

    def spouse(self, x: int) -> int | None:
        return self.people[x].spouse

    def parents(self, x: int) -> set[int]:
        return {p for p in (self.father(x), self.mother(x)) if p is not None}

    def children(self, x: int) -> set[int]:
        return {i for i, p in enumerate(self.people) if x in (p.father, p.mother)}

    def siblings(self, x: int) -> set[int]:
        f, m = self.father(x), self.mother(x)
        if f is None or m is None:
            return set()
        return {i for i, p in enumerate(self.people) if i != x and p.father == f and p.mother == m}


def relation(family: Family, ego: int, target: int) -> str | None:
    """The single Turkish term for what ``target`` is to ``ego``, or None if there is none
    (siblings need an age to choose between abla/ağabey and are left out)."""
    if target == ego:
        return None
    g, eg = family.gender(target), family.gender(ego)
    father, mother, spouse = family.father(ego), family.mother(ego), family.spouse(ego)
    if target in family.parents(ego):
        return "baba" if g == MALE else "anne"
    if target in family.children(ego):
        return "oğul" if g == MALE else "kız"
    if target == spouse:
        return "eş"
    if target in family.siblings(ego):
        return None
    if father is not None and target in family.parents(father):
        return "dede" if g == MALE else "babaanne"
    if mother is not None and target in family.parents(mother):
        return "dede" if g == MALE else "anneanne"
    if any(target in family.children(c) for c in family.children(ego)):
        return "torun"
    paternal = family.siblings(father) if father is not None else set()
    maternal = family.siblings(mother) if mother is not None else set()
    if target in paternal:
        return "amca" if g == MALE else "hala"
    if target in maternal:
        return "dayı" if g == MALE else "teyze"
    for relative in paternal | maternal | family.siblings(ego):
        if family.spouse(relative) == target:
            return "yenge" if family.gender(relative) == MALE else "enişte"
    if any(target in family.children(u) for u in paternal | maternal):
        return "kuzen"
    if any(target in family.children(s) for s in family.siblings(ego)):
        return "yeğen"
    if spouse is not None:
        if target in family.parents(spouse):
            return "kayınpeder" if g == MALE else "kayınvalide"
        if target in family.siblings(spouse):
            if g == MALE:
                return "kayınbirader"
            return "baldız" if eg == MALE else "görümce"
        for s in family.siblings(spouse):
            if family.spouse(s) == target:
                if eg == g == FEMALE and family.gender(s) == MALE:
                    return "elti"
                if eg == g == MALE and family.gender(s) == FEMALE:
                    return "bacanak"
                return None
    for child in family.children(ego):
        child_spouse = family.spouse(child)
        if child_spouse == target:
            return "gelin" if g == FEMALE else "damat"
        if child_spouse is not None and target in family.parents(child_spouse):
            return "dünür"
    return None


def _other(gender: str) -> str:
    return FEMALE if gender == MALE else MALE


def build_family(rng: random.Random, ego_gender: str) -> tuple[Family, int]:
    """Four generations around an ego: both grandparent couples with several married
    children, the ego's married siblings, the in-laws and their married children, and the
    ego's children, one of them married with children of their own. Large sibling groups
    matter: a long chain of facts can only stay free of repeats by passing through them."""
    f = Family()

    def couple() -> tuple[int, int]:
        husband, wife = f.add(MALE), f.add(FEMALE)
        f.marry(husband, wife)
        return husband, wife

    def parents_of(a: int, b: int) -> tuple[int, int]:
        return (a, b) if f.gender(a) == MALE else (b, a)

    def branch(dad: int, mum: int, gender: str, kids: tuple[int, int]) -> int:
        """A married child of ``dad`` and ``mum`` with children of their own."""
        child = f.add(gender, dad, mum)
        partner = f.add(_other(gender))
        f.marry(child, partner)
        for _ in range(rng.randint(*kids)):
            f.add(rng.choice((MALE, FEMALE)), *parents_of(child, partner))
        return child

    paternal, maternal = couple(), couple()
    father = f.add(MALE, *paternal)
    mother = f.add(FEMALE, *maternal)
    f.marry(father, mother)
    for grandparents in (paternal, maternal):
        for gender in (MALE, FEMALE, *rng.choices((MALE, FEMALE), k=2)):
            branch(*grandparents, gender, (1, 3))

    ego = f.add(ego_gender, father, mother)
    for gender in (MALE, FEMALE, *rng.choices((MALE, FEMALE), k=2)):
        branch(father, mother, gender, (1, 2))

    in_laws = couple()
    spouse = f.add(_other(ego_gender), *in_laws)
    f.marry(ego, spouse)
    for gender in (MALE, FEMALE, *rng.choices((MALE, FEMALE), k=2)):
        branch(*in_laws, gender, (0, 2))

    dad, mum = parents_of(ego, spouse)
    child_in_law_parents = couple()
    married = f.add(rng.choice((MALE, FEMALE)), dad, mum)
    child_in_law = f.add(_other(f.gender(married)), *child_in_law_parents)
    f.marry(married, child_in_law)
    for _ in range(rng.randint(1, 3)):
        f.add(rng.choice((MALE, FEMALE)), *parents_of(married, child_in_law))
    f.add(rng.choice((MALE, FEMALE)), *child_in_law_parents)  # the child-in-law's sibling
    for _ in range(rng.randint(1, 2)):
        f.add(rng.choice((MALE, FEMALE)), dad, mum)
    return f, ego


# A fact (a, kind, b) reads "b is the <kind> of a".
Fact = tuple[int, str, int]


def _neighbours(family: Family, x: int) -> list[tuple[str, int]]:
    out = []
    for p in family.parents(x):
        out.append(("baba" if family.gender(p) == MALE else "anne", p))
    for c in family.children(x):
        out.append(("oğul" if family.gender(c) == MALE else "kız", c))
    spouse = family.spouse(x)
    if spouse is not None:
        out.append(("eş", spouse))
    for s in family.siblings(x):
        out.append(("erkek kardeş" if family.gender(s) == MALE else "kız kardeş", s))
    return out


def _path(
    family: Family, start: int, goal: int, length: int, rng: random.Random, budget: int = 20000
) -> list[Fact] | None:
    """A random simple path of exactly ``length`` facts from ``start`` to ``goal``."""
    steps = [budget]
    links = {x: _neighbours(family, x) for x in range(len(family.people))}

    def walk(node: int, seen: set[int], facts: list[Fact]) -> list[Fact] | None:
        steps[0] -= 1
        if steps[0] < 0:
            return None
        if len(facts) == length:
            return facts if node == goal else None
        options = list(links[node])
        rng.shuffle(options)
        for kind, nxt in options:
            if nxt in seen or (nxt == goal and len(facts) + 1 != length):
                continue
            found = walk(nxt, seen | {nxt}, [*facts, (node, kind, nxt)])
            if found:
                return found
        return None

    return walk(start, {start}, [])


def _distance(facts: list[Fact], start: int, goal: int) -> int | None:
    links: dict[int, set[int]] = {}
    for a, _, b in facts:
        links.setdefault(a, set()).add(b)
        links.setdefault(b, set()).add(a)
    queue, seen = deque([(start, 0)]), {start}
    while queue:
        node, d = queue.popleft()
        if node == goal:
            return d
        for nxt in links.get(node, ()):
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, d + 1))
    return None


class Contradiction(ValueError):
    """The facts cannot describe one family under the stated assumptions."""


def solve(facts: list[Fact], genders: dict[int, str], ego: int, target: int) -> str | None:
    """The term derived from the stated facts and assumptions alone.

    It rebuilds the smallest family consistent with the facts: unknown parents and spouses
    become placeholders, and two people are merged whenever the assumptions force them to be
    one (a child's father must be the mother's only husband, siblings share both parents).
    """
    people = {p: Person(g) for p, g in genders.items()}
    alias: dict[int, int] = {}
    fresh = itertools.count(max(people) + 1)

    def find(x: int | None) -> int | None:
        while x in alias:
            x = alias[x]
        return x

    def new(gender: str) -> int:
        pid = next(fresh)
        people[pid] = Person(gender)
        return pid

    def unify(a: int | None, b: int | None) -> int | None:
        a, b = find(a), find(b)
        if a is None or b is None or a == b:
            return b if a is None else a
        if people[a].gender != people[b].gender or (a in genders and b in genders):
            raise Contradiction(f"{a} ve {b} aynı kişi olamaz")
        if a in genders:
            a, b = b, a
        alias[a] = b  # the placeholder a is b
        for slot in ("father", "mother", "spouse"):
            merged = unify(getattr(people[b], slot), getattr(people[a], slot))
            setattr(people[b], slot, merged)
        return find(b)

    def marry(a: int, b: int) -> None:
        a = find(a)
        people[a].spouse = unify(people[a].spouse, b)
        b = find(b)
        people[b].spouse = unify(people[b].spouse, a)

    def parent(child: int, of: int) -> None:
        slot = "father" if people[find(of)].gender == MALE else "mother"
        node = people[find(child)]
        setattr(node, slot, unify(getattr(node, slot), of))

    for a, kind, b in facts:
        if kind in ("baba", "anne"):
            parent(a, b)
        elif kind in ("oğul", "kız"):
            parent(b, a)
        elif kind == "eş":
            marry(a, b)
        else:  # siblings share both parents
            for slot, gender in (("father", MALE), ("mother", FEMALE)):
                pa, pb = people[find(a)], people[find(b)]
                shared = unify(getattr(pa, slot), getattr(pb, slot)) or new(gender)
                setattr(people[find(a)], slot, shared)
                setattr(people[find(b)], slot, shared)

    def state() -> tuple:
        return tuple(
            (p, find(n.father), find(n.mother), find(n.spouse))
            for p, n in sorted(people.items())
            if find(p) == p
        )

    # A child's parents are each other's (only) spouses. Apply until nothing changes.
    while True:
        before = state()
        for pid in [p for p in people if find(p) == p]:
            node = people[find(pid)]
            if node.father is None and node.mother is None:
                continue
            if node.father is None:
                mum = find(node.mother)
                if people[mum].spouse is None:
                    marry(mum, new(MALE))
                people[find(pid)].father = find(people[find(mum)].spouse)
            node = people[find(pid)]
            if node.mother is None:
                dad = find(node.father)
                if people[dad].spouse is None:
                    marry(dad, new(FEMALE))
                people[find(pid)].mother = find(people[find(dad)].spouse)
            node = people[find(pid)]
            marry(node.father, node.mother)
        if state() == before:
            break

    roots = [p for p in sorted(people) if find(p) == p]
    index = {p: i for i, p in enumerate(roots)}

    def at(x: int | None) -> int | None:
        return None if x is None else index[find(x)]

    rebuilt = Family()
    for p in roots:
        n = people[p]
        rebuilt.people.append(Person(n.gender, at(n.father), at(n.mother), at(n.spouse)))
    return relation(rebuilt, index[find(ego)], index[find(target)])


def _sentence(names: dict[int, str], genders: dict[int, str], fact: Fact, flip: bool) -> str:
    """ "Ayşe, Ali'nin annesi." or, read from the other side, "Ali, Ayşe'nin oğlu."."""
    a, kind, b = fact
    possessive = {
        "baba": "babası",
        "anne": "annesi",
        "oğul": "oğlu",
        "kız": "kızı",
        "eş": "eşi",
        "erkek kardeş": "erkek kardeşi",
        "kız kardeş": "kız kardeşi",
    }
    if flip:
        if kind in ("baba", "anne"):
            kind = "oğul" if genders[a] == MALE else "kız"
        elif kind in ("oğul", "kız"):
            kind = "baba" if genders[a] == MALE else "anne"
        elif kind != "eş":
            kind = "erkek kardeş" if genders[a] == MALE else "kız kardeş"
        a, b = b, a
    return f"{names[b]}, {genitive(names[a])} {possessive[kind]}."


@dataclass(frozen=True)
class KinshipItem:
    id: str
    level: int
    facts: tuple[str, ...]
    ego: str
    target: str
    answer: str


def _attempt(
    rng: random.Random, level: int, term: str, distractors: int
) -> tuple[list[Fact], dict[int, str], int, int] | None:
    """One try at a story of ``level`` facts whose answer is ``term``."""
    family, ego = build_family(rng, rng.choice((MALE, FEMALE)))
    targets = [p for p in range(len(family.people)) if relation(family, ego, p) == term]
    if not targets:
        return None
    target = rng.choice(targets)
    path = _path(family, ego, target, level, rng)
    if path is None:
        return None
    on_path = {ego} | {b for _, _, b in path}
    candidates = [
        (x, kind, y)
        for x in sorted(on_path - {target})
        for kind, y in _neighbours(family, x)
        if y not in on_path
    ]
    rng.shuffle(candidates)
    extra: list[Fact] = []
    for fact in candidates:
        if len(extra) == distractors:
            break
        if fact[2] not in {b for _, _, b in extra}:
            extra.append(fact)
    facts = path + extra
    if _distance(facts, ego, target) != level:
        return None
    people = sorted({ego} | {p for a, _, b in facts for p in (a, b)})
    genders = {p: family.gender(p) for p in people}
    try:
        derived = solve(facts, genders, ego, target)
    except Contradiction:
        return None
    if derived != term:
        return None
    return facts, genders, ego, target


def generate(
    seed: int, levels: list[int], per_level: int, distractors: int = 3, tries: int = 40
) -> list[KinshipItem]:
    """``per_level`` items for each level. Terms are taken in turn, so every level covers
    the terms it can reach evenly and difficulty is not confounded with the kind of term."""
    rng = random.Random(seed)
    items: list[KinshipItem] = []
    for level in levels:
        reachable = sorted(TERMS)
        rng.shuffle(reachable)
        turn = 0
        while sum(1 for i in items if i.level == level) < per_level:
            if not reachable:
                raise RuntimeError(f"seviye {level}: hiçbir terime ulaşılamadı")
            term = reachable[turn % len(reachable)]
            built = None
            for _ in range(tries):
                built = _attempt(rng, level, term, distractors)
                if built:
                    break
            if built is None:
                reachable.remove(term)  # not reachable in exactly `level` facts
                continue
            turn += 1
            facts, genders, ego, target = built
            pools = {g: rng.sample(NAMES[g], len(NAMES[g])) for g in (MALE, FEMALE)}
            names = {p: pools[genders[p]].pop() for p in sorted(genders)}
            rng.shuffle(facts)
            number = sum(1 for i in items if i.level == level) + 1
            items.append(
                KinshipItem(
                    id=f"akrabalik-{level}-{number:02d}",
                    level=level,
                    facts=tuple(_sentence(names, genders, f, rng.random() < 0.5) for f in facts),
                    ego=names[ego],
                    target=names[target],
                    answer=term,
                )
            )
    return items
