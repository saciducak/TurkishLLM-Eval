## Eşikler ve eğimler

### Ek çekimi

| Model | %50 eşiği (%95 GA) | Doğruluk | Eğim (%95 GA) | Madde | Geçersiz | Kesik |
|---|---|---|---|---|---|---|
| claude-opus-5-5 | >11 (>11–>11) | %100,0 (94,5–100,0) | — | 66 | %0,0 | %0,0 |
| claude-fable-5-2 | >11 (>11–>11) | %98,5 (91,9–99,7) | 4,97 (3,76…6,18) | 66 | %0,0 | %0,0 |
| claude-haiku-5-5 | >11 (10,1–>11) | %69,7 (57,8–79,4) | -0,01 (-0,18…0,16) | 66 | %0,0 | %0,0 |
| gemma4-12b | 1,0 (<1–1,7) | %6,1 (2,4–14,6) | -2,05 (-7,47…-1,03) | 66 | %90,9 | %90,9 |
| qwen3.5-9b | <1 (<1–1,1) | %10,6 (5,2–20,3) | -0,32 (-0,78…-0,10) | 66 | %43,9 | %42,4 |
| turkish-gemma-9b-t1 | <1 (<1–<1) | %6,1 (2,4–14,6) | -0,27 (-0,40…-0,15) | 66 | %19,7 | %12,1 |
| kumru-2b | <1 (<1–<1) | %0,0 (0,0–5,5) | — | 66 | %0,0 | %0,0 |

### Akrabalık

| Model | %50 eşiği (%95 GA) | Doğruluk | Eğim (%95 GA) | Madde | Geçersiz | Kesik |
|---|---|---|---|---|---|---|
| claude-haiku-5-5 | >12 (>12–>12) | %100,0 (94,5–100,0) | — | 66 | %0,0 | %0,0 |
| claude-opus-5-5 | >12 (>12–>12) | %100,0 (88,6–100,0) | — | 30 | %0,0 | %0,0 |
| claude-fable-5-2 | >12 (>12–>12) | %100,0 (88,6–100,0) | — | 30 | %0,0 | %0,0 |
| gemma4-12b | 2,3 (<2–3,4) | %12,1 (6,3–22,1) | -0,82 (-1,65…-0,52) | 66 | %87,9 | %87,9 |
| qwen3.5-9b | 2,0 (<2–3,7) | %18,2 (10,7–29,1) | -0,39 (-0,60…-0,25) | 66 | %33,3 | %56,1 |
| turkish-gemma-9b-t1 | <2 (<2–<2) | %6,1 (2,4–14,6) | -0,47 (-3,31…-0,27) | 66 | %89,4 | %89,4 |
| kumru-2b | <2 (<2–<2) | %0,0 (0,0–5,5) | — | 66 | %100,0 | %0,0 |

Akrabalıkta hep aynı terimi söyleyen bir modelin seviye başına en yüksek skoru: S2: %16,7, S3: %16,7, S4: %16,7, S5: %16,7, S6: %16,7, S7: %16,7, S8: %16,7, S9: %16,7, S10: %16,7, S11: %16,7, S12: %16,7.

### Ek çekimi: model çiftleri (kesin McNemar, Holm düzeltmeli)

| A | B | Ortak madde | Yalnız A doğru | Yalnız B doğru | p (Holm) |
|---|---|---|---|---|---|
| kumru-2b | claude-opus-5-5 | 66 | 0 | 66 | <0,001 * |
| kumru-2b | claude-fable-5-2 | 66 | 0 | 65 | <0,001 * |
| turkish-gemma-9b-t1 | claude-opus-5-5 | 66 | 0 | 62 | <0,001 * |
| gemma4-12b | claude-opus-5-5 | 66 | 0 | 62 | <0,001 * |
| turkish-gemma-9b-t1 | claude-fable-5-2 | 66 | 0 | 61 | <0,001 * |
| gemma4-12b | claude-fable-5-2 | 66 | 0 | 61 | <0,001 * |
| qwen3.5-9b | claude-opus-5-5 | 66 | 0 | 59 | <0,001 * |
| qwen3.5-9b | claude-fable-5-2 | 66 | 0 | 58 | <0,001 * |
| kumru-2b | claude-haiku-5-5 | 66 | 0 | 46 | <0,001 * |
| turkish-gemma-9b-t1 | claude-haiku-5-5 | 66 | 0 | 42 | <0,001 * |
| gemma4-12b | claude-haiku-5-5 | 66 | 1 | 43 | <0,001 * |
| qwen3.5-9b | claude-haiku-5-5 | 66 | 2 | 41 | <0,001 * |
| claude-haiku-5-5 | claude-opus-5-5 | 66 | 0 | 20 | <0,001 * |
| claude-haiku-5-5 | claude-fable-5-2 | 66 | 0 | 19 | <0,001 * |
| kumru-2b | qwen3.5-9b | 66 | 0 | 7 | 0,109 |
| kumru-2b | turkish-gemma-9b-t1 | 66 | 0 | 4 | 0,750 |
| kumru-2b | gemma4-12b | 66 | 0 | 4 | 0,750 |
| turkish-gemma-9b-t1 | gemma4-12b | 66 | 4 | 4 | 1,000 |
| turkish-gemma-9b-t1 | qwen3.5-9b | 66 | 4 | 7 | 1,000 |
| gemma4-12b | qwen3.5-9b | 66 | 3 | 6 | 1,000 |
| claude-opus-5-5 | claude-fable-5-2 | 66 | 1 | 0 | 1,000 |

`*`: aile bazında %5 düzeyinde anlamlı.

### Akrabalık: model çiftleri (kesin McNemar, Holm düzeltmeli)

| A | B | Ortak madde | Yalnız A doğru | Yalnız B doğru | p (Holm) |
|---|---|---|---|---|---|
| kumru-2b | claude-haiku-5-5 | 66 | 0 | 66 | <0,001 * |
| turkish-gemma-9b-t1 | claude-haiku-5-5 | 66 | 0 | 62 | <0,001 * |
| gemma4-12b | claude-haiku-5-5 | 66 | 0 | 58 | <0,001 * |
| qwen3.5-9b | claude-haiku-5-5 | 66 | 0 | 54 | <0,001 * |
| kumru-2b | claude-opus-5-5 | 30 | 0 | 30 | <0,001 * |
| kumru-2b | claude-fable-5-2 | 30 | 0 | 30 | <0,001 * |
| turkish-gemma-9b-t1 | claude-opus-5-5 | 30 | 0 | 30 | <0,001 * |
| turkish-gemma-9b-t1 | claude-fable-5-2 | 30 | 0 | 30 | <0,001 * |
| gemma4-12b | claude-opus-5-5 | 30 | 0 | 30 | <0,001 * |
| gemma4-12b | claude-fable-5-2 | 30 | 0 | 30 | <0,001 * |
| qwen3.5-9b | claude-opus-5-5 | 30 | 0 | 30 | <0,001 * |
| qwen3.5-9b | claude-fable-5-2 | 30 | 0 | 30 | <0,001 * |
| kumru-2b | qwen3.5-9b | 66 | 0 | 12 | 0,004 * |
| kumru-2b | gemma4-12b | 66 | 0 | 8 | 0,062 |
| turkish-gemma-9b-t1 | qwen3.5-9b | 66 | 0 | 8 | 0,062 |
| kumru-2b | turkish-gemma-9b-t1 | 66 | 0 | 4 | 0,750 |
| turkish-gemma-9b-t1 | gemma4-12b | 66 | 1 | 5 | 1,000 |
| gemma4-12b | qwen3.5-9b | 66 | 3 | 7 | 1,000 |
| claude-haiku-5-5 | claude-opus-5-5 | 30 | 0 | 0 | 1,000 |
| claude-haiku-5-5 | claude-fable-5-2 | 30 | 0 | 0 | 1,000 |
| claude-opus-5-5 | claude-fable-5-2 | 30 | 0 | 0 | 1,000 |

`*`: aile bazında %5 düzeyinde anlamlı.

### Ek çekimi: ses kuralına göre hata oranı

Hücre: kuralın işlediği maddelerde yanlış yanıt yüzdesi. Bir maddede birden çok kural işleyebilir; bu bir nedensellik ölçüsü değil, hataların nerede yoğunlaştığının betimlemesidir.

| Model | -ki sonrası uyum (n=40) | alıntı uyumu (n=14) | benzeşme (n=16) | ikizleşme (n=1) | yumuşama (n=8) | zamir n'si (n=17) | ünlü düşmesi (n=4) |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| claude-fable-5-2 | 0,0 | 7,1 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| claude-haiku-5-5 | 32,5 | 92,9 | 25,0 | 100,0 | 25,0 | 52,9 | 0,0 |
| gemma4-12b | 100,0 | 100,0 | 100,0 | 100,0 | 87,5 | 100,0 | 100,0 |
| qwen3.5-9b | 97,5 | 92,9 | 100,0 | 100,0 | 100,0 | 100,0 | 75,0 |
| turkish-gemma-9b-t1 | 100,0 | 100,0 | 93,8 | 100,0 | 87,5 | 100,0 | 100,0 |
| kumru-2b | 100,0 | 100,0 | 100,0 | 100,0 | 100,0 | 100,0 | 100,0 |

### Ek çekimi: kök türüne göre hata oranı

Hücre: o türden köklerle kurulan maddelerde yanlış yanıt yüzdesi.

| Model | alıntı (n=11) | ikizleşen (n=11) | yumuşamayan (n=11) | yumuşayan (n=11) | ünlü düşmesi (n=11) | ünlüyle biten (n=11) |
|---|---|---|---|---|---|---|
| claude-opus-5-5 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| claude-fable-5-2 | 0,0 | 9,1 | 0,0 | 0,0 | 0,0 | 0,0 |
| claude-haiku-5-5 | 90,9 | 45,5 | 18,2 | 27,3 | 0,0 | 0,0 |
| gemma4-12b | 100,0 | 100,0 | 90,9 | 90,9 | 100,0 | 81,8 |
| qwen3.5-9b | 90,9 | 100,0 | 81,8 | 90,9 | 72,7 | 100,0 |
| turkish-gemma-9b-t1 | 100,0 | 81,8 | 90,9 | 100,0 | 100,0 | 90,9 |
| kumru-2b | 100,0 | 100,0 | 100,0 | 100,0 | 100,0 | 100,0 |

### Düşünme maliyeti

Madde başına ortalama çıktı tokenı (düşünme dahil) ve liste fiyatıyla doğru yanıt başına maliyet. Toplu iş (Batches API) bu maliyeti yarıya indirir.

| Model | Görev | Çıktı tokenı / madde | En kolay seviye | En zor seviye | Doğru yanıt başına |
|---|---|---|---|---|---|
| kumru-2b | Ek çekimi | 6 | S1: 6 | S11: 6 | yerel |
| turkish-gemma-9b-t1 | Ek çekimi | 1.562 | S1: 1.351 | S11: 1.802 | yerel |
| gemma4-12b | Ek çekimi | 3.803 | S1: 1.984 | S11: 4.096 | yerel |
| qwen3.5-9b | Ek çekimi | 2.822 | S1: 1.466 | S11: 3.760 | yerel |
| claude-haiku-5-5 | Ek çekimi | 1.087 | S1: 456 | S11: 2.549 | 0,84 $ / 1000 |
| claude-opus-5-5 | Ek çekimi | 615 | S1: 351 | S11: 785 | 13,93 $ / 1000 |
| claude-fable-5-2 | Ek çekimi | 258 | S1: 150 | S11: 454 | 13,80 $ / 1000 |
| kumru-2b | Akrabalık | 7 | S2: 7 | S12: 7 | yerel |
| turkish-gemma-9b-t1 | Akrabalık | 4.029 | S2: 3.977 | S12: 4.096 | yerel |
| gemma4-12b | Akrabalık | 3.783 | S2: 2.965 | S12: 4.096 | yerel |
| qwen3.5-9b | Akrabalık | 2.978 | S2: 1.047 | S12: 4.096 | yerel |
| claude-haiku-5-5 | Akrabalık | 1.246 | S2: 569 | S12: 1.951 | 0,67 $ / 1000 |
| claude-opus-5-5 | Akrabalık | 755 | S8: 643 | S12: 924 | 17,34 $ / 1000 |
| claude-fable-5-2 | Akrabalık | 379 | S8: 252 | S12: 469 | 19,62 $ / 1000 |

### Token sınırı: kesilmeyen yanıtlarda doğruluk (keşfedici)

Ön kayıtta yoktur. Kesilen yanıtlar yanlış sayılır; bu tablo, kesilmeyen yanıtların doğruluğunu gösterir. Kolay maddeler daha sık tamamlandığı için bu oran, kesilen maddelerde beklenecek doğruluğun iyimser bir üst tahminidir.

| Model | Görev | Kesilen | Kesilmeyenlerde doğru | Tamamlanan en zor seviye |
|---|---|---|---|---|
| turkish-gemma-9b-t1 | Ek çekimi | 8/66 | 4/58 · %6,9 <sub>2,7–16,4</sub> | S11 |
| gemma4-12b | Ek çekimi | 60/66 | 4/6 · %66,7 <sub>30,0–90,3</sub> | S2 |
| qwen3.5-9b | Ek çekimi | 28/66 | 7/38 · %18,4 <sub>9,2–33,4</sub> | S11 |
| turkish-gemma-9b-t1 | Akrabalık | 59/66 | 4/7 · %57,1 <sub>25,0–84,2</sub> | S5 |
| gemma4-12b | Akrabalık | 58/66 | 8/8 · %100,0 <sub>67,6–100,0</sub> | S5 |
| qwen3.5-9b | Akrabalık | 37/66 | 12/29 · %41,4 <sub>25,5–59,3</sub> | S9 |

