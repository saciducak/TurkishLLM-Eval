## Tür başına doğruluk

Her türde 36 madde (12 kelime × 3 ek). Geçersiz, kesilen ve yanıtsız yanıtlar yanlış sayılır; küçük yazı %95 Wilson aralığıdır.

| Model | Gerçek kelime | Uydurma ikiz | İstisna | Kesilen | Geçersiz |
|---|---|---|---|---|---|
| claude-haiku-5-5 | 36/36 · %100,0 <sub>90,4–100,0</sub> | 36/36 · %100,0 <sub>90,4–100,0</sub> | 15/36 · %41,7 <sub>27,1–57,8</sub> | %0,0 | %0,0 |
| claude-opus-5-5 | 36/36 · %100,0 <sub>90,4–100,0</sub> | 36/36 · %100,0 <sub>90,4–100,0</sub> | 36/36 · %100,0 <sub>90,4–100,0</sub> | %0,0 | %0,0 |
| claude-fable-5-2 | 36/36 · %100,0 <sub>90,4–100,0</sub> | 36/36 · %100,0 <sub>90,4–100,0</sub> | 36/36 · %100,0 <sub>90,4–100,0</sub> | %0,0 | %0,0 |
| turkish-gemma-9b-t1 | 33/36 · %91,7 <sub>78,2–97,1</sub> | 24/36 · %66,7 <sub>50,3–79,8</sub> | 25/36 · %69,4 <sub>53,1–82,0</sub> | %0,9 | %1,9 |
| gemma4-12b | 33/36 · %91,7 <sub>78,2–97,1</sub> | 23/36 · %63,9 <sub>47,6–77,5</sub> | 20/36 · %55,6 <sub>39,6–70,5</sub> | %16,7 | %16,7 |
| qwen3.5-9b | 29/36 · %80,6 <sub>65,0–90,2</sub> | 25/36 · %69,4 <sub>53,1–82,0</sub> | 21/36 · %58,3 <sub>42,2–72,9</sub> | %0,9 | %1,9 |
| kumru-2b | 0/36 · %0,0 <sub>0,0–9,6</sub> | 0/36 · %0,0 <sub>0,0–9,6</sub> | 0/36 · %0,0 <sub>0,0–9,6</sub> | %0,0 | %0,9 |

## Farklar

Yüzde puan; küçük yazı %95 bootstrap aralığıdır (kelimeler yeniden örneklenir, 2000 örnek). Görevi yapabilen model: gerçek kelimelerde en az %50 doğru.

| Model | Görevi yapabiliyor mu | Ezber farkı (gerçek − uydurma) | İstisna farkı (gerçek − istisna) |
|---|---|---|---|
| claude-haiku-5-5 | evet | +0 <sub>+0…+0</sub> | +58 <sub>+42…+75</sub> |
| claude-opus-5-5 | evet | +0 <sub>+0…+0</sub> | +0 <sub>+0…+0</sub> |
| claude-fable-5-2 | evet | +0 <sub>+0…+0</sub> | +0 <sub>+0…+0</sub> |
| turkish-gemma-9b-t1 | evet | +25 <sub>+8…+39</sub> | +22 <sub>+3…+42</sub> |
| gemma4-12b | evet | +28 <sub>+14…+42</sub> | +36 <sub>+17…+56</sub> |
| qwen3.5-9b | evet | +11 <sub>+0…+22</sub> | +22 <sub>+6…+42</sub> |
| kumru-2b | hayır | +0 <sub>+0…+0</sub> | +0 <sub>+0…+0</sub> |

## Hipotezler (ön kayıttaki ölçütlerle)

| Hipotez | Ölçüt | Durum | Model başına |
|---|---|---|---|
| H1 ezber | görevi yapabilen her açık modelde ezber farkının alt ucu > 0 | **kısmen** | turkish-gemma-9b-t1 ✓, gemma4-12b ✓, qwen3.5-9b ✗ |
| H2 Claude kuralı biliyor | uydurmada ≥ %90 ve ezber farkının üst ucu < 10 puan | **destekleniyor** | claude-haiku-5-5 ✓, claude-opus-5-5 ✓, claude-fable-5-2 ✓ |
| H3 istisna zor | görevi yapabilen her modelde istisna farkının alt ucu > 0 | **kısmen** | claude-haiku-5-5 ✓, claude-opus-5-5 ✗, claude-fable-5-2 ✗, turkish-gemma-9b-t1 ✓, gemma4-12b ✓, qwen3.5-9b ✓ |
| H4 aşırı düzenleme | birleşik payın Wilson alt ucu > %50 | **desteklenmiyor** | 35/63 · %55,6 <sub>43,3–67,2</sub> |

## İstisnalardaki yanlışlar

Aşırı düzenleme: yanlış yanıtın, kuralın verdiği biçimle (hayallar, saatta, rolu) birebir aynı olması.

| Model | İstisnada yanlış | Aşırı düzenleme | Örnekler (doğrusu → yanıt) |
|---|---|---|---|
| claude-haiku-5-5 | 21/36 | 21/21 · %100,0 | hayaller → hayallar, hayalde → hayalda, hayali → hayalı, sinyalde → sinyalda |
| claude-opus-5-5 | 0/36 | — | — |
| claude-fable-5-2 | 0/36 | — | — |
| turkish-gemma-9b-t1 | 11/36 | 5/11 · %45,5 | hayaller → hayaletler, sinyalde → sinde, festivaller → festivaler, festivali → festivalı |
| gemma4-12b | 16/36 | 9/16 · %56,2 | hayali → hayalı, festivaller → (okunamadı), festivali → (okunamadı), finaller → (okunamadı) |
| qwen3.5-9b | 15/36 | 0/15 · %0,0 | hayali → hayalin, festivaller → festivaler, festivalde → festivalede, festivali → festivalin |
| kumru-2b | 36/36 | 0/36 · %0,0 | hayaller → kelime, hayalde → kelime, hayali → hayal, sinyaller → sinyal |

## Gerçek kelime ve uydurma ikizdeki yanlışlardan örnekler

| Model | Gerçek kelimede | Uydurma ikizde |
|---|---|---|
| claude-haiku-5-5 | — | — |
| claude-opus-5-5 | — | — |
| claude-fable-5-2 | — | — |
| turkish-gemma-9b-t1 | çakalı → çakali, horozlar → horolar, horozu → horuzu | fadallar → faddallar, fadalda → fadalde, famsalda → famsalde, dapallar → dapaller |
| gemma4-12b | çakalda → çakalde, horozlar → (okunamadı), güneşi → (okunamadı) | fadallar → (okunamadı), fadalda → fadalde, famsalda → famsalde, dapalda → dapalde |
| qwen3.5-9b | masalı → masalın, kartalı → kartalın, horozlar → (okunamadı), horozu → horozun | fadalı → fadalın, famsallar → famsalalar, famsalı → famsalın, pamzanı → pamzani |
| kumru-2b | masallar → masal, masalda → masal, masalı → masal, kartallar → kelime | fadallar → fadal, fadalda → fadal, fadalı → fadal, famsallar → famsal |

## İstisna gibi çekme (keşfedici, ön kayıtta yok)

Kalın ünlülü gerçek kelime ve uydurma ikizlerde, yanıtın istisnaların aldığı ince ekli biçimle (fadal → *fadalde*, çakal → *çakalde*) birebir aynı olduğu maddeler. -al ile biten 6 kelime istisnalarla (hayal, sinyal, festival …) aynı biçimde biter.

| Model | -al ile biten (18 madde) | öbür kalın ünlülü (24 madde) | Örnekler |
|---|---|---|---|
| claude-haiku-5-5 | 0/18 | 0/24 | — |
| claude-opus-5-5 | 0/18 | 0/24 | — |
| claude-fable-5-2 | 0/18 | 0/24 | — |
| turkish-gemma-9b-t1 | 5/18 | 1/24 | *fadalde*, *famsalde*, *çakali*, *dapaller* |
| gemma4-12b | 4/18 | 0/24 | *fadalde*, *famsalde*, *çakalde*, *dapalde* |
| qwen3.5-9b | 0/18 | 1/24 | *pamzani* |
| kumru-2b | 0/18 | 0/24 | — |

Görevi yapabilen açık modeller birlikte: -al ile biten: 9/54 · %16,7 <sub>9,0–28,7</sub>; öbür kalın ünlülü: 2/72 · %2,8 <sub>0,8–9,6</sub>.

## Ek türüne göre doğruluk (AS4, betimleyici)

Her hücrede 12 madde. Sıra: gerçek / uydurma / istisna.

| Model | -lAr | -DA | -(y)I |
|---|---|---|---|
| claude-haiku-5-5 | 12 / 12 / 3 | 12 / 12 / 4 | 12 / 12 / 8 |
| claude-opus-5-5 | 12 / 12 / 12 | 12 / 12 / 12 | 12 / 12 / 12 |
| claude-fable-5-2 | 12 / 12 / 12 | 12 / 12 / 12 | 12 / 12 / 12 |
| turkish-gemma-9b-t1 | 11 / 9 / 8 | 12 / 7 / 9 | 10 / 8 / 8 |
| gemma4-12b | 11 / 11 / 8 | 11 / 5 / 7 | 11 / 7 / 5 |
| qwen3.5-9b | 10 / 10 / 8 | 12 / 11 / 10 | 7 / 4 / 3 |
| kumru-2b | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

## Türkçe için eğitilmiş modeller (AS3, betimleyici)

| Model | Türkçe için eğitilmiş | Gerçek | Uydurma | İstisna |
|---|---|---|---|---|
| turkish-gemma-9b-t1 | evet | %91,7 | %66,7 | %69,4 |
| gemma4-12b | hayır | %91,7 | %63,9 | %55,6 |
| qwen3.5-9b | hayır | %80,6 | %69,4 | %58,3 |
| kumru-2b | evet | %0,0 | %0,0 | %0,0 |

## Kesilmeyen yanıtlarda doğruluk (ikincil)

Yalnızca token sınırından önce biten yanıtlar. Birincil sonuçların yerine geçmez.

| Model | Kesilen | Gerçek | Uydurma | İstisna |
|---|---|---|---|---|
| turkish-gemma-9b-t1 | %0,9 | 33/36 | 24/36 | 25/35 |
| gemma4-12b | %16,7 | 33/34 | 23/27 | 20/29 |
| qwen3.5-9b | %0,9 | 29/36 | 25/35 | 21/36 |

## Maliyet

Toplu iş fiyatıyla (liste fiyatının yarısı).

| Model | Madde başına çıktı tokenı | 108 madde |
|---|---|---|
| claude-haiku-5-5 | 252 | 0,008 $ |
| claude-opus-5-5 | 207 | 0,269 $ |
| claude-fable-5-2 | 128 | 0,367 $ |

<!-- ../docs/gorseller: grafikler yazıldı -->
