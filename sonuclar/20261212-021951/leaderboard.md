# TurkishLLM-Eval sonuçları

Koşu `20261212-021951` · sürüm 2.0.0 · istem sürümü 2.0 · CircularEval açık


## Akrabalık akıl yürütmesi

Eşik: modelin doğruluğunun %50'ye indiği seviye (lojistik eğri, %95 bootstrap aralığı). ">12", modelin sorulan en zor seviyede bile %50'nin üstünde kaldığını gösterir. Seviye sütunları o seviyedeki doğruluktur (%); "—" o seviyenin modele sorulmadığını gösterir.

| Model | Eşik | Doğruluk | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | S11 | S12 | Geçersiz | Kesilen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | >12 (>12–>12) | 100.0 (88.6–100.0) | — | — | — | — | — | — | 100 | 100 | 100 | 100 | 100 | 0.0 | 0.0 |
| claude-fable-5-2 | >12 (>12–>12) | 100.0 (88.6–100.0) | — | — | — | — | — | — | 100 | 100 | 100 | 100 | 100 | 0.0 | 0.0 |
| claude-haiku-5-5 | >12 (>12–>12) | 100.0 (94.5–100.0) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0.0 | 0.0 |
| qwen3.5-9b | 2,0 (<2–3,7) | 18.2 (10.7–29.1) | 50 | 0 | 50 | 33 | 50 | 17 | 0 | 0 | 0 | 0 | 0 | 33.3 | 56.1 |
| gemma4-12b | 2,3 (<2–3,4) | 12.1 (6.3–22.1) | 50 | 33 | 33 | 17 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 87.9 | 87.9 |
| turkish-gemma-9b-t1 | <2 (<2–<2) | 6.1 (2.4–14.6) | 17 | 0 | 33 | 17 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 89.4 | 89.4 |
| kumru-2b | <2 (<2–<2) | 0.0 (0.0–5.5) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 100.0 | 0.0 |

## Ek dizme (biçimbilim)

Eşik: modelin doğruluğunun %50'ye indiği seviye (lojistik eğri, %95 bootstrap aralığı). ">11", modelin sorulan en zor seviyede bile %50'nin üstünde kaldığını gösterir. Seviye sütunları o seviyedeki doğruluktur (%); "—" o seviyenin modele sorulmadığını gösterir.

| Model | Eşik | Doğruluk | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | S10 | S11 | Geçersiz | Kesilen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | >11 (>11–>11) | 100.0 (94.5–100.0) | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0.0 | 0.0 |
| claude-fable-5-2 | >11 (>11–>11) | 98.5 (91.9–99.7) | 83 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 0.0 | 0.0 |
| claude-haiku-5-5 | >11 (10,1–>11) | 69.7 (57.8–79.4) | 50 | 67 | 83 | 83 | 83 | 50 | 83 | 83 | 50 | 67 | 67 | 0.0 | 0.0 |
| qwen3.5-9b | <1 (<1–1,1) | 10.6 (5.2–20.3) | 33 | 0 | 17 | 33 | 17 | 0 | 17 | 0 | 0 | 0 | 0 | 43.9 | 42.4 |
| gemma4-12b | 1,0 (<1–1,7) | 6.1 (2.4–14.6) | 50 | 17 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 90.9 | 90.9 |
| turkish-gemma-9b-t1 | <1 (<1–<1) | 6.1 (2.4–14.6) | 0 | 0 | 33 | 17 | 17 | 0 | 0 | 0 | 0 | 0 | 0 | 19.7 | 12.1 |
| kumru-2b | <1 (<1–<1) | 0.0 (0.0–5.5) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0.0 | 0.0 |

## Kullanım

| Model | Çağrı (canlı / önbellek) | Token (girdi / çıktı) | Harcama |
|---|---|---|---|
| kumru-2b | 0 / 132 | 0 / 0 | — |
| turkish-gemma-9b-t1 | 0 / 132 | 0 / 0 | — |
| gemma4-12b | 0 / 132 | 0 / 0 | — |
| qwen3.5-9b | 0 / 132 | 0 / 0 | — |
| claude-haiku-5-5 | 0 / 132 | 0 / 0 | 0.0000 $ |
| claude-opus-5-5 | 0 / 96 | 0 / 0 | 0.0000 $ |
| claude-fable-5-2 | 0 / 96 | 0 / 0 | 0.0000 $ |

Bu koşunun bilinen harcaması: **0.0000 $** (önbellekten gelen yanıtlar ücretsizdir; toplu iş yanıtları yarı fiyattır; fiyatı tanımlanmamış modeller dahil değildir).

## Kaynak

- Kod: `6e02e30df3c3`
- Veri (sha256): bilgi `cced4e1db690`, yanilgi `0ed1d7379437`, onyargi `d2ab9442c76a`, halusinasyon `efc819ed8960`, akrabalik `b7dca3b06f29`, ekler `736f8abe1053`
- SDK: anthropic 2.20.0, openai 3.66.0; Python 3.14.7
