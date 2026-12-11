import random

import pytest

from turkishllm_eval.morphology import (
    LEXICON,
    ROOT_KINDS,
    Root,
    analyse,
    generate,
    inflect,
    random_chain,
)

ROOTS = {r.word: r for r in LEXICON}

THIRD_PERSON = {
    "hak": "hakkı",
    "his": "hissi",
    "af": "affı",
    "zan": "zannı",
    "hat": "hattı",
    "üs": "üssü",
    "had": "haddi",
    "ret": "reddi",
    "tıp": "tıbbı",
    "zıt": "zıddı",
    "hal": "hali",
    "hayal": "hayali",
    "istiklal": "istiklali",
    "kabul": "kabulü",
    "petrol": "petrolü",
    "kitap": "kitabı",
    "ağaç": "ağacı",
    "çocuk": "çocuğu",
    "kulak": "kulağı",
    "yaprak": "yaprağı",
    "bıçak": "bıçağı",
    "sokak": "sokağı",
    "dolap": "dolabı",
    "mektup": "mektubu",
    "renk": "rengi",
    "köpek": "köpeği",
    "ekmek": "ekmeği",
    "bardak": "bardağı",
    "çiçek": "çiçeği",
    "ayak": "ayağı",
    "tabak": "tabağı",
    "yatak": "yatağı",
    "oyuncak": "oyuncağı",
    "ev": "evi",
    "göz": "gözü",
    "kol": "kolu",
    "yol": "yolu",
    "kuş": "kuşu",
    "taş": "taşı",
    "gün": "günü",
    "okul": "okulu",
    "kalem": "kalemi",
    "deniz": "denizi",
    "göl": "gölü",
    "ses": "sesi",
    "iş": "işi",
    "sepet": "sepeti",
    "bilet": "bileti",
    "devlet": "devleti",
    "top": "topu",
    "süt": "sütü",
    "araba": "arabası",
    "kapı": "kapısı",
    "masa": "masası",
    "oda": "odası",
    "kedi": "kedisi",
    "köprü": "köprüsü",
    "kutu": "kutusu",
    "bahçe": "bahçesi",
    "pencere": "penceresi",
    "ağız": "ağzı",
    "burun": "burnu",
    "oğul": "oğlu",
    "akıl": "aklı",
    "isim": "ismi",
    "resim": "resmi",
    "şehir": "şehri",
    "beyin": "beyni",
    "boyun": "boynu",
    "gönül": "gönlü",
    "saat": "saati",
    "dikkat": "dikkati",
    "kalp": "kalbi",
    "rol": "rolü",
    "gol": "golü",
    "alkol": "alkolü",
}


def test_every_root_has_a_pinned_possessive():
    assert set(THIRD_PERSON) == set(ROOTS)
    for word, expected in THIRD_PERSON.items():
        assert inflect(ROOTS[word], ["p3s"]) == expected


@pytest.mark.parametrize(
    ("root", "chain", "expected"),
    [
        ("kitap", ["pl"], "kitaplar"),
        ("kitap", ["pl", "p1s", "loc", "ki", "pl", "abl"], "kitaplarımdakilerden"),
        # -ki again after the noun it made: evdekilerinkini, evdekindeki
        ("ev", ["loc", "ki", "pl", "gen", "ki", "acc"], "evdekilerinkini"),
        ("ev", ["loc", "ki", "loc", "ki"], "evdekindeki"),
        ("ev", ["gen", "ki", "gen", "ki", "pl"], "evinkininkiler"),
        (
            "göz",
            ["lik", "ci", "pl", "p1p", "loc", "ki", "pl", "gen", "ki", "pl", "dat"],
            "gözlükçülerimizdekilerinkilere",
        ),
        # doubling happens on the bare root only and only before a vowel
        ("hak", ["p1s", "loc"], "hakkımda"),
        ("hak", ["pl", "p1s"], "haklarım"),
        ("hak", ["li"], "haklı"),
        ("hak", ["siz", "lik", "p3s"], "haksızlığı"),
        ("his", ["pl", "p1p"], "hislerimiz"),
        ("his", ["dat"], "hisse"),
        ("ret", ["p3s", "abl"], "reddinden"),
        ("ret", ["loc"], "rette"),
        ("ret", ["ci", "pl"], "retçiler"),
        ("tıp", ["loc", "ki"], "tıptaki"),
        ("tıp", ["gen"], "tıbbın"),
        ("üs", ["p2s", "abl"], "üssünden"),
        ("zıt", ["pl", "acc"], "zıtları"),
        ("zıt", ["acc"], "zıddı"),
        ("af", ["dat"], "affa"),
        ("hat", ["ins"], "hatla"),
        ("kabul", ["pl", "dat"], "kabullere"),
        ("hayal", ["p1s", "loc", "ki"], "hayalimdeki"),
        ("hal", ["abl"], "halden"),
        ("kol", ["ci", "lik", "p2p", "loc", "ki", "pl", "acc"], "kolculuğunuzdakileri"),
        ("kitap", ["p3s", "acc"], "kitabını"),
        ("kitap", ["p3s", "loc", "ki", "acc"], "kitabındakini"),
        ("kitap", ["gen", "ki"], "kitabınki"),
        ("kitap", ["ci", "lik"], "kitapçılık"),
        ("kitap", ["lik", "p3s"], "kitaplığı"),
        ("göz", ["lik", "ci"], "gözlükçü"),
        ("göz", ["lik", "p1s", "dat"], "gözlüğüme"),
        ("ev", ["loc", "ki", "pl", "dat"], "evdekilere"),
        ("ev", ["loc", "ki", "ins"], "evdekiyle"),
        ("ev", ["p3s", "ins"], "eviyle"),
        ("ev", ["p3p", "abl"], "evlerinden"),
        ("araba", ["p1s", "acc"], "arabamı"),
        ("araba", ["gen"], "arabanın"),
        ("araba", ["ins"], "arabayla"),
        ("araba", ["p2p", "loc"], "arabanızda"),
        ("kapı", ["loc", "ki", "pl"], "kapıdakiler"),
        ("renk", ["p1s"], "rengim"),
        ("renk", ["loc"], "renkte"),
        ("renk", ["li"], "renkli"),
        ("ağaç", ["loc"], "ağaçta"),
        ("ağaç", ["pl", "dat"], "ağaçlara"),
        ("ağız", ["pl"], "ağızlar"),
        ("ağız", ["p1s", "abl"], "ağzımdan"),
        ("akıl", ["li", "lik"], "akıllılık"),
        ("akıl", ["siz", "lik", "p3s"], "akılsızlığı"),
        ("oğul", ["p3s", "dat"], "oğluna"),
        ("saat", ["pl"], "saatler"),
        ("saat", ["loc"], "saatte"),
        ("saat", ["ci"], "saatçi"),
        ("kalp", ["loc"], "kalpte"),
        ("kalp", ["siz"], "kalpsiz"),
        ("rol", ["pl", "p3s"], "rolleri"),
        ("alkol", ["siz"], "alkolsüz"),
        ("süt", ["ci"], "sütçü"),
        ("yol", ["ci", "pl"], "yolcular"),
        ("iş", ["ci", "p1p", "gen"], "işçimizin"),
        ("kuş", ["abl"], "kuştan"),
        ("top", ["p3s"], "topu"),
        ("çiçek", ["ci", "p3s", "loc", "ki"], "çiçekçisindeki"),
    ],
)
def test_inflect(root, chain, expected):
    assert inflect(ROOTS[root], chain) == expected


def test_root_without_flags_never_changes_its_body():
    assert inflect(Root("sepet"), ["p3s"]) == "sepeti"


def test_chains_are_grammatical_and_exact_length():
    rng = random.Random(0)
    for _ in range(2000):
        chain = random_chain(rng, rng.randint(1, 8))
        if chain is None:
            continue
        if "ki" in chain:
            assert chain[chain.index("ki") - 1] in ("loc", "gen")
        if "p3p" in chain:  # -lAr + -lArI is written -lArI, so plural never precedes it
            assert "pl" not in chain[: chain.index("p3p")]


def test_generate_is_deterministic_and_balanced():
    a = generate(7, [2, 5], 6)
    assert a == generate(7, [2, 5], 6)
    assert [i.level for i in a] == [2] * 6 + [5] * 6
    assert all(len(i.suffixes) == i.level for i in a)


@pytest.mark.parametrize(
    ("root", "chain", "rules"),
    [
        ("kitap", ["p3s"], {"yumuşama"}),
        ("kitap", ["loc"], {"benzeşme"}),
        ("araba", ["p3s"], {"kaynaştırma"}),
        ("ev", ["p3s", "acc"], {"zamir n'si"}),
        ("ağız", ["p1s"], {"ünlü düşmesi"}),
        ("saat", ["pl"], {"alıntı uyumu"}),
        ("ev", ["loc", "ki", "pl"], {"-ki sonrası uyum"}),
        ("göz", ["lik", "p3s"], {"yumuşama"}),
        ("ev", ["pl"], set()),
        ("hak", ["p1s"], {"ikizleşme"}),
        ("ret", ["acc"], {"yumuşama", "ikizleşme"}),
        ("ret", ["loc"], {"benzeşme"}),
        ("had", ["p3s"], {"ikizleşme", "alıntı uyumu"}),
    ],
)
def test_rules_name_what_shaped_the_word(root, chain, rules):
    assert analyse(ROOTS[root], chain)[1] == rules


def test_every_root_kind_is_used():
    assert set(ROOT_KINDS) == {
        "alıntı",
        "ikizleşen",
        "ünlü düşmesi",
        "ünlüyle biten",
        "yumuşayan",
        "yumuşamayan",
    }
    kinds = {
        next(k for k, rs in ROOT_KINDS.items() if any(r.word == i.root for r in rs))
        for i in generate(11, [3, 4], 20)
    }
    assert kinds == set(ROOT_KINDS)
