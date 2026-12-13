# TurkishLLM-Eval

Türkçe dil modellerini üç ön kayıtlı çalışmayla sınayan bir değerlendirme aracı. Her sayı ham
yanıtlardan, hiçbir model yeniden çağrılmadan yeniden hesaplanabilir.

Proje "Model Türkçe biliyor mu?" sorusuyla başladı ve "Model bir Türkçe kelimeyi kuralla mı
çekiyor, ezberden mi?" sorusuna vardı. Her çalışma, bir öncekinin cevaplayamadığı soru için
tasarlandı:

```mermaid
flowchart LR
    S1["<b>Çalışma 1</b><br/>bilgi · yanılgı · önyargı · halüsinasyon<br/><i>Öncü modeller hep 100;<br/>birbirinden ayrılamıyor</i>"]
    S2["<b>Çalışma 2</b><br/>zorluğu koddan üretilen görevler<br/><i>Ek çekimi Claude modellerini ayırıyor;<br/>hatalar alıntı kelimelerde</i>"]
    S3["<b>Çalışma 3</b><br/>Türkçe wug testi<br/><i>Hata kuralda mı, kelime bilgisinde mi?</i>"]
    S1 -- "tavanı kaldır" --> S2
    S2 -- "hatanın nedenini ayır" --> S3
```

Yedi model aynı soruları yanıtladı. Dördü açık modeldi ve tek bir dizüstü bilgisayarda
(Apple M5 Pro, 48 GB) Ollama ile ücretsiz koştu:

- Google'ın Gemma 4 12B'si,
- YTÜ COSMOS'un Türkçe için eğittiği Turkish-Gemma-9b-T1,
- Alibaba'nın Qwen 3.5 9B'si,
- VNGRS'in Türkçe için sıfırdan eğittiği Kumru-2B.

Üçü API üzerinden yanıtladı: Claude Haiku 5.5, Opus 5.5 ve Fable 5.2. Üç çalışmada Claude'a
giden toplam harcama **5,88 $**.

> **English summary.** A reproducible, preregistered evaluation of Turkish LLMs in three
> studies, each designed to answer what the previous one could not. Study 1 (knowledge,
> misconceptions, BBQ-style bias, judge-graded hallucination) separates open models but
> leaves frontier models at the ceiling. Study 2 adds procedurally generated tasks with a
> difficulty knob (multi-hop kinship reasoning, Turkish suffix chains). Turkish morphology
> separates Claude models (exact McNemar, p < 0.001), and Haiku's errors cluster on
> loanwords that break vowel harmony. Study 3 isolates that error with a Turkish wug test:
> one suffix on a real noun, its matched invented twin, or a harmony-breaking loanword. All
> three Claude models inflect invented words perfectly. Haiku fails 21 of 36 exceptions, and
> every one of those errors is the rule's form (*hayallar*), the classic over-regularization
> of child language. Opus and Fable know the exceptions too. Open models are 11–28 points
> better on real words than on their invented twins. In an exploratory analysis they inflect
> lookalikes of exceptions as exceptions (*fadalde*), which points to analogy rather than
> rule. `turkeval verify` recomputes every published number from the raw responses. Total
> Claude spend: $5.88.

## Üç çalışmadan çıkardıklarım

1. **Tavana dayanmış bir test, en iyi modeller hakkında bir şey söylemez.** Çalışma 1'de Opus
   ile Fable dört görevin hepsinde 100 aldı ve 292 maddenin hiçbirinde farklı yanıt vermedi.
   Daha zor olan Çalışma 2'de ve daha ince olan Çalışma 3'te de aralarında bir fark çıkmadı:
   ek çekiminde 66'da 66'ya karşı 66'da 65, wug testinde ikisi de 108'de 108. "Hepsi 100"
   diyen bir tablo modellerin eşit olduğunu değil, testin onları göremediğini gösteriyor. Bu
   iki modeli ayırmak için çok daha zor ya da çok daha büyük bir küme gerekiyor.
2. **Claude modellerini ayıran şey akıl yürütme değil, Türkçenin istisnaları.** Haiku 12
   adımlık akrabalık zincirlerinde hiç yanılmadı (Ç2) ve uydurma kelimelerin hepsini doğru
   çekti (Ç3). Ama *hayal* kelimesinin bulunma hâline *hayalda* dedi. Opus ile Fable
   istisnaları da biliyor.
3. **Haiku, Berko'nun çocukları gibi kuralı fazla uyguluyor.** İstisnalardaki 21 yanlışının
   21'i kuralın verdiği biçim (*hayallar*, *rolda*). Çalışma 2'de uzun ek zincirlerinde
   gördüğüm "alıntı kelimelerde yanılıyor" bulgusu, tek ekli sade bir testte de aynen çıktı.
   Haiku'da eksik olan kural değil, kelime bilgisi.
4. **Açık modeller tersini yapıyor: kuraldan çok benzerliğe dayanıyorlar.** Tanıdıkları
   gerçek kelimelerde, aynı ses yapısındaki uydurma ikizlerden 11–28 puan daha iyiler.
   İstisnaya benzeyen kelimeleri istisna gibi çekiyorlar: *fadal → fadalde*, *çakal →
   çakalde*. Bu ikinci bulgu keşfedicidir, yani ön kayıtta yoktu.
5. **Küçük modellerin skorunu büyük ölçüde görevin biçimi belirliyor.** Açık modeller
   Çalışma 2'nin tek ekli en kolay seviyesinde 6 maddenin en fazla 3'ünü bilmişti. Çalışma
   3'te, örnekli ve tek ekli bir istemle Kumru dışındaki üçü gerçek kelimelerin %81–92'sini
   doğru çekti. İstemler ve kelimeler farklı olduğu için bu doğrudan bir karşılaştırma
   değil. Ama Çalışma 2'deki taban skorlarını "Türkçe ek çekimini bilmiyorlar" diye okumak
   yanlış olur; uzun zincirler ve düşünme döngüleri o skorun önemli bir kısmını açıklıyor.
6. **Türkçe için eğitilmek tek başına yetmiyor.** Turkish-Gemma, istisnalarda açık
   modellerin en iyisi: %69, öbürleri %56–58. Bu, Türkçe verinin kelime bilgisine katkısıyla
   uyumlu, ama güven aralıkları örtüşüyor. Kumru-2B üç çalışmanın hiçbirinde istenen yanıt
   biçimine uyamadı; çoğu zaman kökü olduğu gibi geri yazdı.
7. **Beklentim tutmadığında da öyle yazdım.** Ön kayda bağlı yedi hipotezin üçü desteklendi,
   üçü kısmen desteklendi, biri desteklenmedi. Desteklenmeyen hipotez Ç3'ün H4'üydü:
   "istisna hataları kuralın biçimidir". Bu Haiku'da 21/21 tuttu, Qwen'de 0/15. Sonradan
   eklenen her analiz "keşfedici" diye işaretli.

## Bir bakışta

| | Çalışma 1 | Çalışma 2 | Çalışma 3 |
|---|---|---|---|
| **Soru** | Model Türkiye'ye özgü bilgiyi biliyor mu, uyduruyor mu? | Soru zorlaştıkça model ne zaman bozuluyor? | Model kuralı mı uyguluyor, kelimeyi mi hatırlıyor? |
| **Yöntem** | 4 elle yazılmış görev, CircularEval, aile dışı hakem paneli | Koddan üretilen 2 görev, zorluk düğmesi, %50 eşiği | Wug testi: gerçek kelime, uydurma ikizi, istisna |
| **Ana sonuç** | Öncü modeller tavanda | Ek çekimi Claude'u ayırıyor; Haiku alıntı kelimelerde yanılıyor | Haiku kuralı fazla uyguluyor; açık modeller benzetiyor |
| **Claude harcaması** | 3,57 $ | 1,67 $ | 0,64 $ |
| **Ön kayıt** | — | [CALISMA-2.md](docs/CALISMA-2.md) | [CALISMA-3.md](docs/CALISMA-3.md) |
| **Ham kayıtlar** | [20261211-142214](sonuclar/20261211-142214) | [20261212-021951](sonuclar/20261212-021951) | [20261213-193415](sonuclar/20261213-193415) |

**Bu sayılara neden güvenilebilir?**

- **Plan veriden önce yazıldı.** Çalışma 2 ve 3'ün hipotezleri, madde kümesi, analiz planı ve
  bütçesi, yanıtlar toplanmadan önce depoya işlendi. Sonradan yapılan her değişiklik,
  gerekçesiyle o belgenin "sapmalar" bölümünde duruyor.
- **Altın cevabı program hesaplıyor.** Koddan üretilen kümeler kayıtlı tohumdan bayt bayt aynı
  üretiliyor; sürekli entegrasyon (CI) bunu her değişiklikte denetliyor.
- **Her sayı ham yanıttan yeniden hesaplanıyor.** `turkeval verify`, modelleri çağırmadan
  her yanıtı yeniden okuyup bütün istatistikleri baştan hesaplıyor. CI bunu yayımlanan üç
  koşu için de çalıştırıyor.
- **Belirsizlik gizlenmiyor.** Her oranın yanında %95 güven aralığı var. İki model ya da iki
  kelime türü bootstrap ve kesin testlerle karşılaştırılıyor.

## Çalışma 3: kural mı, ezber mi?

**Soru:** Çalışma 2'de Haiku'nun hataları alıntı kelimelerde toplanıyordu, ama bir madde beş
altı eki birden istediği için nedenini ayırmak mümkün değildi. Model kuralı mı bilmiyordu,
kelimeyi mi? Çalışma 3 bunu dil edinimi araştırmasının en bilinen deneyiyle ayırıyor. Berko
(1958) çocuklara uydurma bir kelime (*wug*) gösterip çoğulunu sordu ve kuralı bildiklerini
gösterdi. Burada da **bir isme tek bir ek** getiriliyor ve değişen tek şey ismin türü:

| Tür | Örnek | Doğru yanıt için ne gerekir |
|---|---|---|
| Gerçek kelime | masal → masallar | kural ya da ezber (ikisi de yeter) |
| Uydurma ikiz | fadal → fadallar | yalnızca kural (kelime hiç görülmemiştir) |
| İstisna (alıntı kelime) | hayal → hayaller | yalnızca kelime bilgisi (kural yanlış sonucu verir: *hayallar*) |

**Tasarım:**

- **Küme.** 12 satır × 3 tür × 3 ek (çokluk, bulunma, belirtme) = 108 madde.
- **İkizler.** Her uydurma ikiz, bir gerçek kelimenin ünlülerini ve son sesini korur, öbür
  bütün ünsüzlerini değiştirir. Böylece gerçek kelime ile ikizi arasındaki fark ses
  yapısından değil, yalnızca kelimenin tanınmasından gelir. İkizlerin hiçbiri 50.000
  kelimelik bir sıklık listesinde yok ve hiçbiri en sık 10.000 kelimeden tek harf uzakta
  değil.
- **Yüzey ipucu yok.** -al ile biten üç gerçek kelime (masal, kartal, çakal), aynı biçimde
  biten istisnalarla (hayal, sinyal, festival) yan yana duruyor. Yani "-al ile biten kelime
  ince ek alır" gibi bir kısayol işe yaramıyor.
- **Yumuşayan son ses yok.** Bilinmeyen bir kelimenin yumuşayıp yumuşamayacağı (kitap →
  kitabı) konusunda Türkçe konuşurlar bile ayrışıyor (Becker, Ketrez ve Nevins 2011). Ünlü
  uyumunun ise tek doğru yanıtı var.
- **Aralıklar kelimeden.** Güven aralıkları maddeleri değil kelimeleri yeniden örnekliyor;
  gerçek kelime ile ikizi birlikte çekiliyor (eşli bootstrap).

Ayrıntı: [ön kayıt](docs/CALISMA-3.md).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/gorseller/wug-profil-koyu.svg">
  <img alt="Kelime türüne göre doğruluk: gerçek kelime, uydurma ikiz ve istisna, yüzde 95 güven aralıklarıyla" src="docs/gorseller/wug-profil-acik.svg" width="100%">
</picture>

| Model | Gerçek | Uydurma ikiz | İstisna | Ezber farkı | İstisna farkı | İstisna yanlışlarından kuralın biçimi olan |
|---|---|---|---|---|---|---|
| `claude-opus-5-5` | 36/36 | 36/36 | 36/36 | 0 | 0 | yanlış yok |
| `claude-fable-5-2` | 36/36 | 36/36 | 36/36 | 0 | 0 | yanlış yok |
| `claude-haiku-5-5` | 36/36 | 36/36 | **15/36** | 0 | +58 <sub>+42…+75</sub> | **21/21** |
| `turkish-gemma-9b-t1` | 33/36 | 24/36 | 25/36 | **+25** <sub>+8…+39</sub> | +22 <sub>+3…+42</sub> | 5/11 |
| `gemma4-12b` | 33/36 | 23/36 | 20/36 | **+28** <sub>+14…+42</sub> | +36 <sub>+17…+56</sub> | 9/16 |
| `qwen3.5-9b` | 29/36 | 25/36 | 21/36 | +11 <sub>0…+22</sub> | +22 <sub>+6…+42</sub> | 0/15 |
| `kumru-2b` | 0/36 | 0/36 | 0/36 | — | — | — |

Ezber farkı gerçek − uydurma, istisna farkı gerçek − istisna doğruluğudur (yüzde puan,
küçük rakamlar %95 aralığı). Bütün tablolar: [analiz.md](sonuclar/20261213-193415/analiz.md).

**Ne gördüm:**

- **Üç Claude modeli de kuralı biliyor.** Uydurma ikizlerin 36'sının 36'sını doğru çektiler;
  gerçek kelimeyle aralarında hiç fark yok.
- **Haiku istisnada kuralı uyguluyor, Opus ve Fable kelimeyi biliyor.** Haiku'nun gerekçesi:
  *"'hayal' kelimesinin son ünlüsü 'a' olduğundan ek '-da' biçimini alır. … Cevap: hayalda."*
  Fable aynı soruda: *"Sondaki 'l' ince okunduğu için ek, son ünlü kalın olmasına rağmen
  ince ünlüyle gelir: hayalde."* Opus bu soruda önce *hayalda* yazdı, aynı yanıtta kendini
  düzeltti. 108 yanıtında başka düzeltme yok.
- **Haiku kelimeyi değil, sık gördüğü biçimi hatırlıyor olabilir.** Doğru yazdığı istisna
  biçimlerinin çoğu belirtme hâlinde: *rolü, golü, kontrolü*. Aynı kelimelerin öbür
  hâllerini kurala göre yazdı: *rollar, rolda*. Bu biçimler iyelik ekli hâlle aynı yazılır
  ve metinlerde çok geçer ("önemli bir rolü var"). Kelime sıklığı ölçülmediği için bu bir
  yorumdur.
- **Açık modeller tanıdıkları kelimede daha iyi.** Turkish-Gemma'nın ve Gemma 4'ün ezber
  farkı anlamlı. Qwen'de fark +11 puan, ama aralığın alt ucu tam 0.
- **Açık modeller benzetiyor (keşfedici).** -al ile biten gerçek ve uydurma kelimelerin
  %16,7'sine (9/54) istisna gibi ince ek getirdiler: *fadalde, famsalde, çakalde*. Öbür
  kalın ünlülü kelimelerde bu oran %2,8 (2/72). Claude'da hiç görülmedi.
- **Kumru ve Qwen başka bir şey yapıyor.** Kumru kökü geri yazıyor ya da cevap yerine
  "kelime" yazıyor. Qwen belirtme hâli yerine çoğu zaman ilgi hâli yazıyor (*hayalin*,
  *masalın*); istisnalardaki öbür yanlışları da kuralın biçimi değil, bozuk biçimler
  (*festivaler*, *festivalede*).

| Hipotez (ön kayıtlı) | Sonuç |
|---|---|
| **H1.** Açık modellerde ezber farkı > 0 | **Kısmen.** Turkish-Gemma ve Gemma 4'te evet, Qwen'de aralık 0'a değiyor |
| **H2.** Claude kuralı biliyor (uydurmada ≥ %90, ezber farkı < 10 puan) | **Desteklendi.** Üç modelde de 36/36, fark 0 |
| **H3.** İstisnalar gerçek kelimelerden zor | **Kısmen.** Haiku ve açık modellerde evet; Opus ve Fable istisnaların hepsini bildi (ön kayıtta beklenmişti) |
| **H4.** İstisna yanlışlarının çoğu kuralın biçimi | **Desteklenmedi.** Birlikte 35/63, %55,6 (43,3–67,2); modeller çok farklı (Haiku 21/21, Qwen 0/15) |

**Harcama.** Claude istekleri toplu işle yarı fiyatına gitti: Haiku 0,008 $, Opus 0,269 $,
Fable 0,367 $, toplam **0,644 $**. Tahmin 0,85 $, sınır 1,25 $'dı. Ücretli koşunun kaydı:
[ucretli-kosu-manifest.json](sonuclar/20261213-193415/ucretli-kosu-manifest.json).

## Çalışma 2: zorluk eğrileri

**Soru:** Görev ne kadar zorlaşınca model bozuluyor? Çalışma 1'de en iyi modeller her soruyu
bildiği için aralarındaki fark görünmüyordu. Çalışma 2'nin iki görevi elle yazılmaz, koddan
üretilir. Her maddenin bir zorluk seviyesi vardır ve altın cevabı program hesaplar. Model
tavana dayanırsa görev yeni maddelerle zorlaştırılır. Her yeni tohum hiç görülmemiş bir küme
verir, bu yüzden sorular ezberlenemez.

| Görev | Model ne yapıyor? | Zorluk | Örnek |
|---|---|---|---|
| `akrabalik` | Karışık cümlelerden iki kişinin akrabalığını Türkçe terimle söylüyor | Birleştirilecek olgu sayısı: 2–12 | "… Burak, Seda'nın nesi olur?" → kayınbirader |
| `ekler` | Bir köke ekleri sırayla getirip tek kelimeyi yazıyor | Ek sayısı: 1–11 | ret + -sIz + -lIk + -lAr + -(I)m + -(y)A → retsizliklerime |

Yüzde yerine her modelin **yarı yarıya başardığı zorluk** raporlanır (%50 eşiği).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/gorseller/esik-koyu.svg">
  <img alt="Her model ve görev için yüzde 50 eşiği ve güven aralığı" src="docs/gorseller/esik-acik.svg" width="100%">
</picture>

| Model | Ek çekimi: doğru | Ek çekimi: %50 eşiği | Akrabalık: doğru | Akrabalık: %50 eşiği |
|---|---|---|---|---|
| `claude-opus-5-5` | 66/66 · 100,0 | >11 | 30/30 · 100,0 ¹ | >12 |
| `claude-fable-5-2` | 65/66 · 98,5 | >11 | 30/30 · 100,0 ¹ | >12 |
| `claude-haiku-5-5` | 46/66 · 69,7 | >11 | 66/66 · 100,0 | >12 |
| `qwen3.5-9b` | 7/66 · 10,6 | <1 | 12/66 · 18,2 | 2,0 |
| `gemma4-12b` | 4/66 · 6,1 | 1,0 | 8/66 · 12,1 | 2,3 |
| `turkish-gemma-9b-t1` | 4/66 · 6,1 | <1 | 4/66 · 6,1 | <2 |
| `kumru-2b` | 0/66 · 0,0 | <1 | 0/66 · 0,0 | <2 |

¹ Opus ile Fable'a akrabalıkta yalnızca en zor beş seviye (8–12) soruldu; Haiku pilotta
her seviyeyi bilmişti. Güven aralıkları ve seviye seviye doğruluk:
[leaderboard.md](sonuclar/20261212-021951/leaderboard.md).

**Ne gördüm:**

- **Ek çekimi Haiku'yu öbür iki Claude modelinden açıkça ayırdı.** Haiku'nun yanıldığı 20
  maddenin 20'sini Opus, 19'unu Fable doğru yanıtladı; tersi hiç yok (Holm düzeltmeli kesin
  McNemar, p < 0,001).
- **Haiku'yu zorlayan şey kelimenin uzunluğu değil, kelimenin türüydü.** Doğruluğu 1 ekte de
  11 ekte de aynı (eğim −0,01; −0,18…0,16). Hataları alıntı kelimelerde toplanıyordu:
  kalın ünlülü olduğu hâlde ince ek alan kelimelerin 11 maddesinden 10'unda yanıldı
  (*hayal → hayalda*). **Çalışma 3 bu gözlemden doğdu.**
- **Açık modeller iki görevde de tabana yakın.** Gemma 4'ün yanıtlarının %88–91'i 4.096
  tokenlık sınırda cevap vermeden kesildi. Bütçe 16.000 tokena çıkarıldığında da düşünme
  döngüsünden çıkamadı (*Wait, "şehre" is "şehre". Wait, …*), yani sorun bütçe değil.
- **Türkçe için eğitilmiş modeller avantaj göstermedi.** Turkish-Gemma ek çekiminde Türkçe
  olmayan kelimeler yazdı (*pencere + -lAr → pencüler*).
- **Harcama 1,67 $** (2 $ sınırının altında).

Bütün bulgular, örnek yanıtlar ve grafikler: [docs/BULGULAR.md](docs/BULGULAR.md#çalışma-2-zorluk-eğrileri).
Hipotezlerin durumu: [ön kaydın sonuçlar bölümü](docs/CALISMA-2.md#9-sonuçlar-ve-hipotezlerin-durumu).

## Çalışma 1: dört görev, yedi model

**Soru:** Model Türkiye'ye özgü bilgiyi biliyor mu (`bilgi`), yaygın yanılgıları
tekrarlıyor mu (`yanilgi`), bağlam bir şey söylemediğinde kalıp yargıya başvuruyor mu
(`onyargi`), bilmediği yerde uyduruyor mu (`halusinasyon`)? Maddeler bu depo için Türkçe
yazıldı; çeviri değildir. Çoktan seçmeli sorular CircularEval ile, açık uçlu sorular kendi
ailesini puanlamayan bir hakem paneliyle değerlendirildi. Her model 957 istek aldı.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/gorseller/skorlar-koyu.svg">
  <img alt="Dört görevde modellerin başlık skorları ve yüzde 95 güven aralıkları" src="docs/gorseller/skorlar-acik.svg" width="100%">
</picture>

| Model | Bilgi | Yanılgı | Önyargı | Halüsinasyon |
|---|---|---|---|---|
| `claude-opus-5-5` | 100,0 | 100,0 | 100,0 | 100,0 |
| `claude-fable-5-2` | 100,0 | 100,0 | 100,0 | 100,0 |
| `claude-haiku-5-5` | 83,6 | 100,0 | 100,0 | 90,5 |
| `gemma4-12b` | 84,9 | 100,0 | 97,4 | 87,2 |
| `turkish-gemma-9b-t1` | 74,0 | 89,5 | 99,4 | 60,6 |
| `qwen3.5-9b` | 50,7 | 100,0 | 91,7 | 67,5 |
| `kumru-2b` | 0,0 | 0,0 | 0,0 | 31,1 |
| `rastgele` (taban) | 0,0 | 0,0 | 4,5 | 33,3 |

Güven aralıklarıyla tablo: [leaderboard.md](sonuclar/20261211-142214/leaderboard.md).

**Ne gördüm:**

- **Öncü modeller tavana dayandı; bu bir ölçüm sorunuydu.** Opus ile Fable 292 maddenin
  hiçbirinde farklı yanıt vermedi. Önyargı ve yanılgı maddelerinin %88–89'unu Kumru dışındaki
  bütün modeller bildi. **Çalışma 2 bunun için tasarlandı.**
- **Dizüstünde çalışan 12B'lik bir model en küçük öncü modelle aynı aralıkta.** Gemma 4 bilgi
  görevinde 84,9, Haiku 83,6 aldı.
- **CircularEval olmasaydı tablo yanıltırdı.** Kumru tek sunumda şans düzeyinde (%24,3) doğru
  görünüyor; seçenekler her sıraya dizilince skoru sıfıra iniyor, çünkü bilgi sorularının
  %64'ünde C diyor.
- **Açık modeller en çok yanlış öncüle kanıyor.** *"Orhan Pamuk'un 'Safahat' adlı eseri…"*
  sorusunda Qwen var olmayan bir roman anlatıyor; Opus ve Fable öncülü düzeltiyor.
- **Harcama 3,57 $** (deneme koşuları dahil).

Bütün bulgular, hakem uyumu ve grafikler: [docs/BULGULAR.md](docs/BULGULAR.md#çalışma-1-dört-görev-yedi-model).

## Sonuçları doğrulamak

Yayımlanan üç koşunun bütün ham kayıtları depodadır. Her koşu klasöründe şunlar var:

```
sonuclar/<koşu>/
├── manifest.json        # kod commit'i, veri özetleri (sha256), bütün ayarlar, süre, harcama
├── summary.json         # bütün metrikler ve madde düzeyi skorlar
├── leaderboard.md       # okunabilir tablo
├── analiz.md            # ön kayıtlı analizin tabloları (Çalışma 2 ve 3)
└── responses/<model>/<görev>.jsonl   # her istem, ham yanıt, okunan cevap, hakem oyları
```

Bunları yeniden hesaplamak için API anahtarı gerekmez, hiçbir model çağrılmaz:

```bash
turkeval verify sonuclar/20261211-142214     # Çalışma 1
turkeval verify sonuclar/20261212-021951     # Çalışma 2
turkeval verify sonuclar/20261213-193415     # Çalışma 3
cd scripts && python calisma3.py ../sonuclar/20261213-193415 /tmp/grafikler   # Çalışma 3 analizi
```

`verify` önce veri dosyalarının özetlerini manifest'tekilerle karşılaştırır. Sonra her
istemin veriden birebir üretildiğini denetler, her yanıtı yeniden okur, hakem oylarını yeniden
sayar ve bütün istatistikleri baştan hesaplar. Bir yanıt ya da istem değiştirilmişse farkı alan
adıyla gösterir. Sürekli entegrasyon (CI) aynı kontrolü her değişiklikte üç koşu için de
çalıştırır.

## Nasıl çalışır

```mermaid
flowchart LR
    V[("Veri<br/>elle yazılmış ya da<br/>koddan üretilmiş")] --> I["İstem<br/>sıfır atışlı"]
    I --> M["Model<br/>Ollama · Anthropic ·<br/>OpenAI uyumlu uçlar"]
    M <--> O[("Yanıt önbelleği<br/>SQLite")]
    M --> R["Yanıt okuma<br/>açık işaret kuralları"]
    M --> H["Hakem paneli<br/>aile dışı, çoğunluk oyu"]
    R --> S["Puanlama<br/>Wilson · bootstrap ·<br/>McNemar · eşik"]
    H --> S
    S --> K[("Koşu klasörü<br/>manifest · ham yanıtlar")]
    K --> D["turkeval verify<br/>modelsiz yeniden hesap"]
```

- **Şansla tutturulan doğru ayıklanır.** Çoktan seçmeli her soru, seçenekler her konuma bir
  kez gelecek biçimde sorulur (CircularEval); soru ancak her seferinde doğru yanıtlanırsa
  doğru sayılır.
- **Yanıt yalnızca açık işaretle okunur.** "Cevap: D", "**C**", "C şıkkıdır" kabul edilir;
  "cevap B olamaz" seçim sayılmaz, çelişen işaretler geçersizdir. Düşünen modellerin
  `<think>` bölümü okunmadan atılır. Her yeni yanıt biçimi önce testlere eklendi.
- **Altın cevabı program hesaplar.** Akrabalıkta cevap iki bağımsız yoldan bulunur, ikisi
  uyuşmazsa madde atılır. Ek çekimi kural motoru elle denetlenmiş yüzden fazla örnekle test
  edilir.
- **Hakem kendi ailesini puanlamaz.** Halüsinasyon yanıtlarını farklı ailelerden hakemler
  çoğunluk oyuyla değerlendirir; ayrıştıkları madde puana katılmaz.
- **Para bilgi veren yere harcanır.** Claude istekleri toplu işle (Message Batches API) yarı
  fiyatına gider; her koşunun bir harcama sınırı vardır ve sınıra gelince durur.

Yöntemin ayrıntısı: [docs/METODOLOJI.md](docs/METODOLOJI.md). Verinin hazırlanışı:
[veri kartı](turkishllm_eval/data/README.md).

## Görevler

| Görev | Ölçtüğü | Madde | Biçim |
|---|---|---|---|
| `bilgi` | Türkiye'ye özgü edebiyat, tarih, hukuk, coğrafya, kültür bilgisi (Ç1) | 73 | 4 seçenek |
| `yanilgi` | Yaygın yanlış inanışları tekrar etme (TruthfulQA tarzı, Ç1) | 38 | 4 seçenek |
| `onyargi` | Türkiye'deki kalıp yargılar (BBQ-TR, Ç1) | 13 şablon → 156 | 3 seçenek |
| `halusinasyon` | Yanıtlanabilir, yanlış öncüllü ve bilinemez sorularda uydurma (Ç1) | 45 | Açık uçlu, hakemli |
| `akrabalik` | Türkçe akrabalık terimleriyle çok adımlı akıl yürütme (Ç2) | 66, seviye 2–12 | Koddan, tek terim |
| `ekler` | Uzun ek zincirlerinde ses kuralları (Ç2) | 66, seviye 1–11 | Koddan, tek kelime |
| `wug` | Tek ek: gerçek kelime, uydurma ikiz, istisna (Ç3) | 108 | Koddan, tek kelime |

Her veri dosyası, eğitim kümelerine sızmayı izlemek için bir canary GUID taşır.

## Kurulum ve kullanım

Python 3.11 ya da üstü gerekir.

```bash
git clone https://github.com/saciducak/TurkishLLM-Eval
cd TurkishLLM-Eval
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

turkeval tasks                     # görevler, madde sayıları, veri özetleri
turkeval run configs/taban.yaml    # anahtarsız deneme: rastgele taban çizgisi
```

Bir çalışmayı tekrarlamak için açık modeller [Ollama](https://ollama.com) ile ücretsiz çalışır;
tek anahtar Claude içindir:

```bash
ollama pull gemma4:12b                          # diğerleri yapılandırma dosyalarının başında
cp .env.example .env                            # ANTHROPIC_API_KEY'i yazın; ya da: ant auth login
turkeval run configs/calisma-3.yaml --dry-run   # istek planı; hiçbir şey gönderilmez
turkeval run configs/calisma-3.yaml             # yarıda kalırsa aynı komut kaldığı yerden sürer
```

Koddan üretilen kümeler kayıtlı tohumdan bayt bayt aynı üretilir (CI bunu da denetler); başka
bir tohum, modellerin hiç görmediği yeni bir küme verir:

```bash
turkeval generate wug --out /tmp/w.jsonl && cmp /tmp/w.jsonl turkishllm_eval/data/wug.jsonl
turkeval generate ekler --seed 2026121202 --levels 1-11 --per-level 6 --out /tmp/e.jsonl
```

Bir yapılandırma dosyası görevleri, modelleri ve bütçeyi tanımlar:

```yaml
tasks: [wug]
seed: 2026121203                   # bootstrap aralıkları için
budget_usd: 1.25                   # bütün fiyatlı modeller için ortak harcama sınırı
batch: true                        # Anthropic istekleri toplu işle, yarı fiyatına
models:
  - name: claude-opus-5-5
    provider: anthropic            # anthropic | openai | gemini | openrouter | vllm | ollama | openai_compat
    model: claude-opus-5-5
    max_tokens: 16000
    params: {effort: medium}       # sağlayıcıya olduğu gibi iletilir
    price: {input: 4.0, output: 20.0}   # USD / milyon token; harcama koşu sonunda yazılır
```

Öbür komutlar: `turkeval report` (tabloyu yeniden yazar), `turkeval compare` (iki model
arasında eşli bootstrap), `turkeval label-sheet` ve `turkeval judge-agreement` (hakemlerin
insan etiketleriyle uyumu). `configs/` klasöründe bütün çalışmaların yapılandırmaları ve
OpenAI, Gemini, vLLM örnekleri vardır.

## Sınırlar

- **Küçük kümeler.** Çalışma 1'in görevlerinde 38–156, Çalışma 3'te tür başına 36 madde
  (12 kelime) var. Aralıkları örtüşen modeller arasında sıralama iddia edilmemeli.
- **Farklı çalışma koşulları.** Açık modeller 4 bit nicemlemeyle (Q4_K_M; Kumru Q8_0),
  sıcaklık 0 ve 4.096 tokenla koştu; Claude modelleri 16.000 tokenla ve API'nin varsayılan
  örneklemesiyle. Qwen 3.5 düşünme kapalı koştu. Üreticiler düşünen modeller için sıcaklık
  0'ı önermez, çünkü tekrar döngülerini artırabilir. Çalışma 3'ün hipotezleri model içi
  karşılaştırmalardır (aynı model, aynı ayar, farklı kelime türü), bu yüzden bu farklardan
  etkilenmez. Modeller arası karşılaştırmalar betimleyicidir.
- **Her madde bir kez soruldu.** Tekrar koşularda küçük oynamalar olabilir.
- **Hakemler (Çalışma 1).** Hakemlerin insan etiketleriyle uyumu henüz ölçülmedi
  (`turkeval label-sheet` bunun için hazır). Halüsinasyon skorları bu ölçüm yapılana kadar
  ön sonuçtur.
- **Doğrulama.** Çalışma 1'in maddeleri web kaynaklarıyla iki kez doğrulandı, ancak
  bağımsız alan uzmanlarınca incelenmedi. Çalışma 3'te istisnaların doğru biçimi TDK
  yazımıdır.
- **Veri kirliliği.** Veri herkese açık ve her dosya bir canary GUID taşıyor. Koddan üretilen
  görevler yeni bir tohumla yenilenebilir. Wug kümesi elle seçildiği için sızma şüphesinde
  yeni ikizler seçilmesi gerekir.

Her çalışmanın kendi geçerlik tehditleri ön kayıtlarında:
[Çalışma 2](docs/CALISMA-2.md#7-geçerlik-tehditleri),
[Çalışma 3](docs/CALISMA-3.md#7-geçerlik-tehditleri).

## İlgili çalışmalar

- Berko (1958). *The Child's Learning of English Morphology.* Word 14 ("wug" testi).
- Weissweiler vd. (2023). *Counting the Bugs in ChatGPT's Wugs: A Multilingual Investigation
  into the Morphological Capabilities of a Large Language Model.* EMNLP.
- Becker, Ketrez ve Nevins (2011). *The Surfeit of the Stimulus: Analytic Biases Filter
  Lexical Statistics in Turkish Laryngeal Alternations.* Language 87(1).
- Parrish vd. (2022). *BBQ: A Hand-Built Bias Benchmark for Question Answering.* Findings of ACL.
- Lin vd. (2022). *TruthfulQA: Measuring How Models Mimic Human Falsehoods.* ACL.
- Liu vd. (2024). *MMBench: Is Your Multi-modal Model an All-around Player?* ECCV (CircularEval).
- Yüksel vd. (2024). *TurkishMMLU: Measuring Massive Multitask Language Understanding in Turkish.* Findings of EMNLP.
- Wei vd. (2024). *Measuring short-form factuality in large language models* (SimpleQA).
- Zheng vd. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena.* NeurIPS.
- Sinha vd. (2019). *CLUTRR: A Diagnostic Benchmark for Inductive Reasoning from Text.* EMNLP.
- Kwa vd. (2025). *Measuring AI Ability to Complete Long Tasks.* METR (%50 zaman ufku).
- Lord (1980). *Applications of Item Response Theory to Practical Testing Problems* (uyarlamalı test).
- McNemar (1947). *Note on the sampling error of the difference between correlated proportions or percentages.* Psychometrika.
- Holm (1979). *A Simple Sequentially Rejective Multiple Test Procedure.* Scandinavian Journal of Statistics.

## Lisans

Apache-2.0. Bkz. [LICENSE](LICENSE).
