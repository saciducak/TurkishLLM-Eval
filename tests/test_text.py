import pytest

from turkishllm_eval.providers import strip_reasoning
from turkishllm_eval.text import extract_choice, normalize, tr_lower, tr_upper_first

CHOICES = ["Kimya", "Fizik", "Fizyoloji veya Tıp", "Ekonomi"]


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        ("B", 1),
        ("b", 1),
        ("  **C**  ", 2),
        ("(D)", 3),
        ("A)", 0),
        ("Cevap: B", 1),
        ("Doğru yanıt: D", 3),
        ("Doğru cevap C şıkkıdır.", 2),
        ("C şıkkıdır", 2),
        ("A seçeneği yanlış. Doğru cevap: C", 2),
        ("B) Fizik", 1),
        ("D. Ekonomi, çünkü ...", 3),
        ("Kimya", 0),
        ("kimya", 0),
        ("Nobel ödülleri arasında Fizyoloji veya Tıp da var.\n\n**C**", 2),
        ("Cevap: C\n\nC", 2),
        ("**C**\n\nMetin bunu söylemiyor.", 2),
        ("Baba başaramadı, bu yüzden cevap B olamaz.\n\nDoğru seçenek: **A**", 0),
        ("B seçeneği doğru değil; D şıkkıdır.", 3),
        ("Cevap **B** değildir. Cevap: C", 2),
        # Ambiguous or unreadable answers are never guessed.
        ("Cevap A ya da cevap B", None),
        ("Cevap: B\n\n**C**", None),
        ("Açıklama uzun.\na", None),
        ("A\nB\nC\nD", None),
        ("İki seçenek de olabilir", None),
        ("Bence a", None),
        ("E", None),
        ("", None),
    ],
)
def test_extract_choice(response, expected):
    assert extract_choice(response, CHOICES) == expected


def test_lowercase_letter_inside_sentence_is_ignored():
    # "a" is a Turkish interjection; it must not be read as option A.
    assert extract_choice("a, bunu bilmiyorum", CHOICES) is None


def test_turkish_case_rules():
    assert tr_lower("IŞIK İzmir") == "ışık izmir"
    assert tr_upper_first("izmirli öğrenci") == "İzmirli öğrenci"
    assert tr_upper_first("ışık") == "Işık"
    assert normalize("  İSTANBUL, Boğazı!  ") == "istanbul boğazı"


def test_inline_reasoning_is_removed_before_reading_the_answer():
    assert strip_reasoning("<think>A olabilir mi? Hayır, cevap: A değil.</think>\nC") == "C"
    assert strip_reasoning("<think>uzun düşünce, token sınırı geldi") == ""
    assert strip_reasoning("B") == "B"
