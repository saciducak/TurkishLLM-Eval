import random

import pytest

from turkishllm_eval.generated import kinship_prompt, read_term
from turkishllm_eval.kinship import (
    FEMALE,
    MALE,
    TERMS,
    Family,
    _distance,
    build_family,
    generate,
    genitive,
    relation,
    solve,
)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Ali", "Ali'nin"),
        ("Burak", "Burak'ın"),
        ("Oğuz", "Oğuz'un"),
        ("Gül", "Gül'ün"),
        ("Ayşe", "Ayşe'nin"),
        ("Fatma", "Fatma'nın"),
        ("Duygu", "Duygu'nun"),
        ("Mehmet", "Mehmet'in"),
    ],
)
def test_genitive(name, expected):
    assert genitive(name) == expected


def small_family():
    """Ego (male) with father's brother, mother's sister, wife, wife's sister and her
    husband, and a married son whose wife's mother is a dünür."""
    f = Family()
    gf, gm = f.add(MALE), f.add(FEMALE)
    f.marry(gf, gm)
    mgf, mgm = f.add(MALE), f.add(FEMALE)
    f.marry(mgf, mgm)
    dad, mum = f.add(MALE, gf, gm), f.add(FEMALE, mgf, mgm)
    f.marry(dad, mum)
    uncle = f.add(MALE, gf, gm)
    uncle_wife = f.add(FEMALE)
    f.marry(uncle, uncle_wife)
    cousin = f.add(FEMALE, uncle, uncle_wife)
    aunt = f.add(FEMALE, mgf, mgm)
    ego = f.add(MALE, dad, mum)
    fil, mil = f.add(MALE), f.add(FEMALE)
    f.marry(fil, mil)
    wife = f.add(FEMALE, fil, mil)
    f.marry(ego, wife)
    sister_in_law = f.add(FEMALE, fil, mil)
    her_husband = f.add(MALE)
    f.marry(sister_in_law, her_husband)
    son = f.add(MALE, ego, wife)
    bride_mum, bride_dad = f.add(FEMALE), f.add(MALE)
    f.marry(bride_mum, bride_dad)
    bride = f.add(FEMALE, bride_dad, bride_mum)
    f.marry(son, bride)
    grandchild = f.add(FEMALE, son, bride)
    return f, ego, locals()


@pytest.mark.parametrize(
    ("who", "term"),
    [
        ("dad", "baba"),
        ("gm", "babaanne"),
        ("mgm", "anneanne"),
        ("gf", "dede"),
        ("uncle", "amca"),
        ("uncle_wife", "yenge"),
        ("cousin", "kuzen"),
        ("aunt", "teyze"),
        ("wife", "eş"),
        ("mil", "kayınvalide"),
        ("sister_in_law", "baldız"),
        ("her_husband", "bacanak"),
        ("son", "oğul"),
        ("bride", "gelin"),
        ("bride_mum", "dünür"),
        ("grandchild", "torun"),
    ],
)
def test_relation_terms(who, term):
    f, ego, people = small_family()
    assert relation(f, ego, people[who]) == term


def test_female_ego_gets_gorumce_and_elti():
    f = Family()
    fil, mil = f.add(MALE), f.add(FEMALE)
    f.marry(fil, mil)
    husband = f.add(MALE, fil, mil)
    ego = f.add(FEMALE)
    f.marry(ego, husband)
    sister = f.add(FEMALE, fil, mil)
    brother = f.add(MALE, fil, mil)
    brothers_wife = f.add(FEMALE)
    f.marry(brother, brothers_wife)
    assert relation(f, ego, sister) == "görümce"
    assert relation(f, ego, brothers_wife) == "elti"
    assert relation(f, ego, brother) == "kayınbirader"


def test_solver_reads_the_relation_from_the_facts_alone():
    # Veli is Hasan's brother; Hasan is Ali's father -> amca. Ayşe is Ali's mother; Zeynep
    # is Ayşe's sister and Murat her husband -> enişte, though no fact links Murat to Ali.
    genders = {0: MALE, 1: MALE, 2: MALE, 3: FEMALE, 4: FEMALE, 5: MALE}
    assert solve([(0, "baba", 1), (1, "erkek kardeş", 2)], genders, 0, 2) == "amca"
    facts = [(0, "anne", 3), (3, "kız kardeş", 4), (4, "eş", 5)]
    assert solve(facts, genders, 0, 5) == "enişte"
    # The child of one's father is a sibling, which has no single term.
    assert solve([(0, "baba", 1), (1, "oğul", 2)], genders, 0, 2) is None


def test_generated_items_are_answerable_and_exactly_as_deep_as_their_level():
    items = generate(seed=3, levels=[2, 4, 6], per_level=6)
    assert [i.level for i in items] == [2] * 6 + [4] * 6 + [6] * 6
    for item in items:
        assert item.answer in TERMS
        assert len(item.facts) == item.level + 3  # chain plus three distractors
        assert read_term(f"Cevap: {item.answer}") == item.answer
        assert item.target in kinship_prompt(item)


def test_families_always_have_an_ego_with_every_close_relative():
    rng = random.Random(0)
    for _ in range(20):
        f, ego = build_family(rng, rng.choice((MALE, FEMALE)))
        terms = {relation(f, ego, p) for p in range(len(f.people))}
        assert {"anne", "baba", "eş", "amca", "dayı", "kayınvalide", "dünür"} <= terms


def test_distance_counts_facts():
    assert _distance([(0, "baba", 1), (1, "eş", 2)], 0, 2) == 2
    assert _distance([(0, "baba", 1)], 0, 2) is None


@pytest.mark.parametrize(
    ("answer", "term"),
    [
        ("Cevap: amcası", "amca"),
        ("**Cevap:** Kayınbiraderidir.", "kayınbirader"),
        ("Cevap: teyze kızı", "kuzen"),
        ("Cevap: bacanağı", "bacanak"),
        ("Uzun açıklama...\nKaan, Eren'in amcasıdır", "amca"),
        ("Cevap: amca ya da dayı", None),
        ("Cevap: bilmiyorum", None),
    ],
)
def test_read_term(answer, term):
    assert read_term(answer) == term
