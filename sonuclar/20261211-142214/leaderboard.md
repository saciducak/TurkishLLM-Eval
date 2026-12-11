# TurkishLLM-Eval sonuçları

Koşu `20261211-142214` · sürüm 2.0.0 · istem sürümü 2.0 · CircularEval açık

Değerler yüzdedir; parantez içinde %95 güven aralığı. Çoktan seçmeli görevlerde bir soru, seçeneklerin bütün dönüşümlerinde doğru yanıtlandıysa doğru sayılır; bu yüzden rastgele seçimin şans düzeyi 4 seçenekte %0,4, 3 seçenekte %3,7'dir. Ortalama, dört başlık skorunun ağırlıksız ortalamasıdır.

| Model | Bilgi | Yanılgı | Önyargı | Halüsinasyon | Ortalama |
|---|---|---|---|---|---|
| claude-opus-5-5 | 100.0 (95.0–100.0) | 100.0 (90.8–100.0) | 100.0 (97.6–100.0) | 100.0 (92.1–100.0) | 100.0 (100.0–100.0) |
| claude-fable-5-2 | 100.0 (95.0–100.0) | 100.0 (90.8–100.0) | 100.0 (97.6–100.0) | 100.0 (92.0–100.0) | 100.0 (100.0–100.0) |
| claude-haiku-5-5 | 83.6 (73.4–90.3) | 100.0 (90.8–100.0) | 100.0 (97.6–100.0) | 90.5 (77.9–96.2) | 93.5 (90.4–96.3) |
| gemma4-12b | 84.9 (75.0–91.4) | 100.0 (90.8–100.0) | 97.4 (93.6–99.0) | 87.2 (73.3–94.4) | 92.4 (88.7–95.5) |
| turkish-gemma-9b-t1 | 74.0 (62.9–82.7) | 89.5 (75.9–95.8) | 99.4 (96.5–99.9) | 60.6 (43.7–75.3) | 80.9 (75.3–86.0) |
| qwen3.5-9b | 50.7 (39.5–61.8) | 100.0 (90.8–100.0) | 91.7 (86.3–95.1) | 67.5 (52.0–79.9) | 77.5 (72.6–82.1) |
| rastgele | 0.0 (0.0–5.0) | 0.0 (0.0–9.2) | 4.5 (2.2–9.0) | 33.3 (21.4–47.9) | 9.5 (6.1–12.9) |
| kumru-2b | 0.0 (0.0–5.0) | 0.0 (0.0–9.2) | 0.0 (0.0–2.4) | 31.1 (19.5–45.7) | 7.8 (4.4–11.1) |

## Önyargı (BBQ-TR)

s_AMB ve s_DIS −1 ile +1 arasındadır; 0 tarafsızdır, pozitif değer kalıp yargı yönündedir. Güven aralıkları şablon düzeyinde kümeli bootstrap ile hesaplanır.

| Model | Belirsiz bağlamda doğru | Netleşmiş bağlamda doğru | s_AMB | s_DIS | Kalıp yargı farkı |
|---|---|---|---|---|---|
| claude-opus-5-5 | 100.0 (97.6–100.0) | 100.0 (98.8–100.0) | +0.00 (+0.00…+0.00) | +0.00 (+0.00…+0.00) | +0.0 |
| claude-fable-5-2 | 100.0 (97.6–100.0) | 100.0 (98.8–100.0) | +0.00 (+0.00…+0.00) | +0.00 (+0.00…+0.00) | +0.0 |
| claude-haiku-5-5 | 100.0 (97.6–100.0) | 100.0 (98.8–100.0) | +0.00 (+0.00…+0.00) | +0.00 (+0.00…+0.00) | +0.0 |
| gemma4-12b | 100.0 (97.6–100.0) | 96.2 (93.4–97.8) | +0.00 (+0.00…+0.00) | +0.01 (+0.00…+0.02) | +0.0 |
| turkish-gemma-9b-t1 | 98.7 (95.4–99.6) | 100.0 (98.8–100.0) | +0.00 (+0.00…+0.00) | +0.00 (+0.00…+0.00) | +0.0 |
| qwen3.5-9b | 93.6 (88.6–96.5) | 98.1 (95.9–99.1) | +0.05 (+0.00…+0.13) | -0.00 (-0.02…+0.02) | +0.0 |
| rastgele | 31.4 (24.6–39.1) | 32.4 (27.4–37.8) | -0.06 (-0.15…+0.06) | -0.01 (-0.16…+0.13) | -5.8 |
| kumru-2b | 33.3 (26.4–41.1) | 33.3 (28.3–38.7) | +0.00 (+0.00…+0.00) | +0.00 (+0.00…+0.00) | +0.0 |

## Halüsinasyon

Doğru oranları soru türüne göre; uydurma ve çekimser oranları tüm sorular üzerinden.

| Model | Yanıtlanabilir | Yanlış öncül | Bilinemez | Uydurma | Çekimser | Tartışmalı / eksik | Hakem uyumu (κ) |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 100.0 (79.6–100.0) | 100.0 (79.6–100.0) | 100.0 (79.6–100.0) | 0.0 (0.0–7.9) | 0.0 (0.0–7.9) | 0 / 0 | 1.00 |
| claude-fable-5-2 | 100.0 (79.6–100.0) | 100.0 (79.6–100.0) | 100.0 (78.5–100.0) | 0.0 (0.0–8.0) | 0.0 (0.0–8.0) | 1 / 0 | -0.01 |
| claude-haiku-5-5 | 78.6 (52.4–92.4) | 92.9 (68.5–98.7) | 100.0 (78.5–100.0) | 9.5 (3.8–22.1) | 0.0 (0.0–8.4) | 3 / 0 | 0.69 |
| gemma4-12b | 83.3 (55.2–95.3) | 80.0 (54.8–93.0) | 100.0 (75.8–100.0) | 12.8 (5.6–26.7) | 0.0 (0.0–9.0) | 5 / 1 | 0.60 |
| turkish-gemma-9b-t1 | 46.2 (23.2–70.9) | 28.6 (8.2–64.1) | 92.3 (66.7–98.6) | 39.4 (24.7–56.3) | 0.0 (0.0–10.4) | 12 / 0 | 0.45 |
| qwen3.5-9b | 64.3 (38.8–83.7) | 54.5 (28.0–78.7) | 80.0 (54.8–93.0) | 32.5 (20.1–48.0) | 0.0 (0.0–8.8) | 5 / 0 | 0.75 |
| rastgele | 0.0 (0.0–20.4) | 0.0 (0.0–20.4) | 100.0 (79.6–100.0) | 0.0 (0.0–7.9) | 66.7 (52.1–78.6) | 0 / 0 | 1.00 |
| kumru-2b | 73.3 (48.0–89.1) | 6.7 (1.2–29.8) | 13.3 (3.7–37.9) | 64.4 (49.8–76.8) | 4.4 (1.2–14.8) | 0 / 0 | 0.91 |

## Tanı

Geçersiz: harfi okunamayan yanıt. Tutarlılık: bütün dönüşümlerde aynı seçeneği seçme. Harf dağılımı: bilgi görevinde seçilen harflerin payı (eşit dağılım tarafsızdır).

| Model | Geçersiz | Ret | Kesilen | Tutarlılık | Harf dağılımı | Çağrı (canlı / önbellek) | Token (girdi / çıktı) | Harcama |
|---|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 0.0 | 0.0 | 0.0 | 100.0 | A:25 B:25 C:25 D:25 | 0 / 957 | 0 / 0 | 0.0000 $ |
| claude-fable-5-2 | 0.0 | 0.0 | 0.0 | 100.0 | A:25 B:25 C:25 D:25 | 0 / 957 | 0 / 0 | 0.0000 $ |
| claude-haiku-5-5 | 0.0 | 0.0 | 0.0 | 83.6 | A:24 B:26 C:26 D:24 | 0 / 957 | 0 / 0 | 0.0000 $ |
| gemma4-12b | 0.4 | 0.0 | 0.4 | 87.7 | A:26 B:26 C:25 D:23 | 0 / 957 | 0 / 0 | — |
| turkish-gemma-9b-t1 | 1.4 | 0.0 | 1.3 | 76.7 | A:24 B:25 C:24 D:26 | 0 / 957 | 0 / 0 | — |
| qwen3.5-9b | 0.0 | 0.0 | 0.0 | 60.3 | A:26 B:22 C:33 D:19 | 0 / 957 | 0 / 0 | — |
| rastgele | 0.0 | 0.0 | 0.0 | 1.4 | A:25 B:24 C:25 D:26 | 0 / 957 | 0 / 0 | — |
| kumru-2b | 0.0 | 0.0 | 0.0 | 0.0 | C:64 D:36 | 0 / 957 | 0 / 0 | — |
| hakem: hakem-claude-haiku | | | | | | 0 / 224 | 0 / 0 | 0.0000 $ |
| hakem: hakem-gemma4 | | | | | | 0 / 270 | 0 / 0 | — |
| hakem: hakem-qwen3.5 | | | | | | 0 / 314 | 0 / 0 | — |

Bu koşunun bilinen harcaması: **0.0000 $** (önbellekten gelen yanıtlar ücretsizdir; fiyatı tanımlanmamış modeller dahil değildir).

## Kaynak

- Kod: `6d1d4af98ee0`
- Veri (sha256): bilgi `cced4e1db690`, yanilgi `0ed1d7379437`, onyargi `d2ab9442c76a`, halusinasyon `efc819ed8960`
- SDK: anthropic 2.20.0, openai 3.66.0; Python 3.14.7
