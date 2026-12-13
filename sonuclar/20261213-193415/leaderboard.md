# TurkishLLM-Eval sonuçları

Koşu `20261213-193415` · sürüm 2.0.0 · istem sürümü 2.0 · CircularEval açık


## Kural mı ezber mi (wug testi)

Aynı ek üç tür isme getirilir: sık kullanılan gerçek bir kelime, onun uydurma ikizi ve ünlü uyumunu bozan bir alıntı kelime (istisna). Doğruluk değerleri yüzdedir, parantez içinde %95 güven aralığı. Ezber farkı gerçek ile uydurma, istisna farkı gerçek ile istisna arasındaki farktır (yüzde puan; aralıklar kelimeleri yeniden örnekleyen bootstrap ile). Aşırı düzenleme, istisnalardaki yanlışlardan kuralın verdiği biçimle (hayallar) birebir aynı olanlardır.

| Model | Gerçek | Uydurma | İstisna | Ezber farkı | İstisna farkı | Aşırı düzenleme | Kesilen |
|---|---|---|---|---|---|---|---|
| claude-opus-5-5 | 100.0 (90.4–100.0) | 100.0 (90.4–100.0) | 100.0 (90.4–100.0) | +0 (+0…+0) | +0 (+0…+0) | — | 0.0 |
| claude-fable-5-2 | 100.0 (90.4–100.0) | 100.0 (90.4–100.0) | 100.0 (90.4–100.0) | +0 (+0…+0) | +0 (+0…+0) | — | 0.0 |
| claude-haiku-5-5 | 100.0 (90.4–100.0) | 100.0 (90.4–100.0) | 41.7 (27.1–57.8) | +0 (+0…+0) | +58 (+42…+75) | 21/21 | 0.0 |
| turkish-gemma-9b-t1 | 91.7 (78.2–97.1) | 66.7 (50.3–79.8) | 69.4 (53.1–82.0) | +25 (+8…+39) | +22 (+3…+42) | 5/11 | 0.9 |
| gemma4-12b | 91.7 (78.2–97.1) | 63.9 (47.6–77.5) | 55.6 (39.6–70.5) | +28 (+14…+42) | +36 (+17…+56) | 9/16 | 16.7 |
| qwen3.5-9b | 80.6 (65.0–90.2) | 69.4 (53.1–82.0) | 58.3 (42.2–72.9) | +11 (+0…+22) | +22 (+6…+42) | 0/15 | 0.9 |
| kumru-2b | 0.0 (0.0–9.6) | 0.0 (0.0–9.6) | 0.0 (0.0–9.6) | +0 (+0…+0) | +0 (+0…+0) | 0/36 | 0.0 |

## Kullanım

| Model | Çağrı (canlı / önbellek) | Token (girdi / çıktı) | Harcama |
|---|---|---|---|
| kumru-2b | 0 / 108 | 0 / 0 | — |
| turkish-gemma-9b-t1 | 0 / 108 | 0 / 0 | — |
| gemma4-12b | 0 / 108 | 0 / 0 | — |
| qwen3.5-9b | 0 / 108 | 0 / 0 | — |
| claude-haiku-5-5 | 0 / 108 | 0 / 0 | 0.0000 $ |
| claude-opus-5-5 | 0 / 108 | 0 / 0 | 0.0000 $ |
| claude-fable-5-2 | 0 / 108 | 0 / 0 | 0.0000 $ |

Bu koşunun bilinen harcaması: **0.0000 $** (önbellekten gelen yanıtlar ücretsizdir; toplu iş yanıtları yarı fiyattır; fiyatı tanımlanmamış modeller dahil değildir).

## Kaynak

- Kod: `4671412c989f`
- Veri (sha256): bilgi `cced4e1db690`, yanilgi `0ed1d7379437`, onyargi `d2ab9442c76a`, halusinasyon `efc819ed8960`, akrabalik `b7dca3b06f29`, ekler `736f8abe1053`, wug `c922a3e9a39d`
- SDK: anthropic 2.20.0, openai 3.66.0; Python 3.14.7
