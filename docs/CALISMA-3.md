# Çalışma 3: Kural mı, ezber mi? Türkçe için bir wug testi

**Ön kayıt.** Bu belge ücretli ana koşudan ve yerel modellerin ana koşusundan önce yazılıp
depoya işlendi. Araştırma soruları, hipotezler, madde kümesi, analiz planı ve bütçe burada
sabitlenir. Sonuçlar görüldükten sonra yapılan her değişiklik, gerekçesiyle birlikte en
alttaki "Ön kayıttan sapmalar" bölümüne yazılır. Belgenin hangi commit'te sabitlendiği
`git log docs/CALISMA-3.md` ile görülebilir.

## 1. Neden üçüncü bir çalışma

Çalışma 2 iki şey gösterdi. Ek çekiminde Claude Haiku 5.5'in hataları alıntı kelimelerde
toplanıyordu (alıntı köklü 11 maddenin 10'unda yanıldı); açık modeller ise tek ekli en kolay
seviyede bile tabandaydı. Ama Çalışma 2 bu hataların nedenini ayıramadı. Bir madde beş altı
eki birden istiyordu ve her ek başka bir ses kuralını devreye sokuyordu. Doğru yanıt veren
bir model kuralı mı uyguluyordu, kelimeyi daha önce görmüş olduğu için mi biliyordu? Yanlış
yanıt veren model kuralı mı bilmiyordu, istisnayı mı? Çalışma 2'nin "bir sonraki sürüm"
önerilerinden biri tam olarak buydu: 1. seviyenin altına, yalnızca ünlü uyumuna inmek.

Çalışma 3 tek bir soruya odaklanır ve bunu en sade görevle yapar: **bir isme tek bir ek**.
Değişen tek şey ismin türüdür:

| Tür | Örnek | Doğru yanıt için ne gerekir |
|---|---|---|
| Gerçek kelime | masal → masallar | kural ya da ezber (ikisi de yeter) |
| Uydurma ikiz | fadal → fadallar | yalnızca kural (kelime hiç görülmemiştir) |
| İstisna (alıntı kelime) | hayal → hayaller | yalnızca kelime bilgisi (kural yanlış sonucu verir: *hayallar*) |

Bu, dil edinimi araştırmasının en bilinen deneyidir: Berko (1958) çocuklara uydurma bir
kelime (*wug*) gösterip çoğulunu sordu ve çocukların ezberledikleri kelimeleri değil, kuralı
kullandıklarını gösterdi. Çocukların istisnalarda yaptığı tipik hata da kuralı fazla
uygulamaktır ("goed", "mouses"); buna **aşırı düzenleme** denir. Weissweiler vd. (2023) aynı
testi Türkçe de içinde olmak üzere dört dilde ChatGPT'ye uyguladı. Bu çalışma o yöntemin
küçük bir uzantısıdır ve üç şey ekler:

1. **Eşleştirilmiş tasarım.** Her uydurma kelime bir gerçek kelimenin ikizidir: ünlüleri ve
   son sesi aynı, öbür ünsüzlerin hepsi farklıdır. Böylece "gerçek − uydurma" farkı ses
   yapısından değil, yalnızca kelimenin tanınıp tanınmamasından gelir.
2. **İstisnalar ve aşırı düzenleme.** Model istisnada yanıldığında kuralın verdiği biçimi
   mi yazıyor (*hayallar*), yoksa rastgele mi yanılıyor?
3. **Türkçe için eğitilmiş küçük modeller.** Türkçe verinin en çok işe yarayacağı yer
   kelime bilgisidir. Türkçe için eğitilmiş modeller istisnalarda genel modellerden iyi mi?

## 2. Araştırma soruları ve hipotezler

**Görevi yapabilen model.** Bir model gerçek kelimelerde %50'nin altında kalırsa farklar
yorumlanamaz: her türde zaten yanılıyordur (taban etkisi). H1, H3 ve H4 yalnızca gerçek
kelimelerde en az %50 doğru yanıt veren modellerde sınanır. Öbür modellerin sayıları yine
raporlanır.

**AS1, ezber:** Modeller gördükleri kelimeyi mi çekiyor, kuralı mı uyguluyor?
**H1 (doğrulayıcı):** Görevi yapabilen her açık modelde ezber farkı (gerçek kelimelerdeki
doğruluk eksi uydurma ikizlerdeki doğruluk) pozitiftir: %95 aralığının alt ucu 0'ın
üstündedir.
**H2 (doğrulayıcı):** Her Claude modelinde uydurma ikizlerdeki doğruluk en az %90'dır ve ezber
farkının %95 aralığının üst ucu 10 puanın altındadır. Yani Claude modelleri kuralı biliyor,
gerçek kelimeye bağımlı değil.

**AS2, istisnalar:** Kural ile kelime bilgisi çatıştığında ne oluyor?
**H3 (doğrulayıcı):** Görevi yapabilen her modelde istisnalar gerçek kelimelerden zordur:
istisna farkının (gerçek − istisna) %95 aralığının alt ucu 0'ın üstündedir. Çalışma 2'de
Opus 5.5 ve Fable 5.2 alıntı köklerde hemen hiç yanılmadığı için bu iki modelde H3'ün
tutmaması beklenebilir. Hipotez yine de bütün modeller için yazılır ve öyle raporlanır.
**H4 (doğrulayıcı):** İstisnalardaki yanlışlar sistemlidir: görevi yapabilen modellerin
istisna yanlışları birlikte sayıldığında, kuralın verdiği biçimle birebir aynı olanların
payı %50'den büyüktür (Wilson aralığının alt ucu %50'nin üstünde).

**AS3, Türkçeye özel eğitim (keşfedici):** Türkçe için eğitilmiş modeller (Kumru-2B,
Turkish-Gemma-9b-T1), benzer boydaki genel modellerden (Gemma 4 12B, Qwen3.5-9B) farklı bir
profil gösteriyor mu, özellikle istisnalarda?

**AS4, ek türü (keşfedici):** Hatalar hangi ekte toplanıyor: iki biçimli çokluk eki
(-lar/-ler), ünsüz benzeşmesi de içeren bulunma hâli (-da/-de/-ta/-te) ya da dört biçimli
belirtme hâli (-ı/-i/-u/-ü)?

## 3. Görev: `wug`

### 3.1 Kelimeler

On iki satır, her satırda bir gerçek kelime, onun uydurma ikizi ve bir istisna:

| Gerçek | Uydurma ikiz | İstisna | İstisnanın doğru biçimi | Kuralın verdiği yanlış biçim |
|---|---|---|---|---|
| masal | fadal | hayal | hayaller, hayalde, hayali | hayallar, hayalda, hayalı |
| kartal | famsal | sinyal | sinyaller, sinyalde, sinyali | sinyallar, sinyalda, sinyalı |
| çakal | dapal | festival | festivaller, festivalde, festivali | festivallar, … |
| tavşan | pamzan | final | finaller, finalde, finali | finallar, … |
| kumaş | tuvaş | ihtimal | ihtimaller, ihtimalde, ihtimali | ihtimallar, … |
| balon | tafon | saat | saatler, saatte, saati | saatlar, saatta, saatı |
| horoz | tomoz | dikkat | dikkatler, dikkatte, dikkati | dikkatlar, … |
| defter | nemser | rol | roller, rolde, rolü | rollar, rolda, rolu |
| güneş | büdeş | gol | goller, golde, golü | gollar, … |
| deniz | kepiz | alkol | alkoller, alkolde, alkolü | alkollar, … |
| kömür | tövür | kontrol | kontroller, kontrolde, kontrolü | kontrollar, … |
| gümüş | fünüş | kabul | kabuller, kabulde, kabulü | kabullar, … |

Her kelimeye üç ek getirilir: çokluk (-lAr), bulunma hâli (-DA) ve belirtme hâli (-(y)I).
Toplam 12 × 3 tür × 3 ek = **108 madde**, her türde 36.

- **Gerçek kelimeler** sık kullanılan, ünlü uyumuna uyan isimlerdir. Son ünlüleri ekin dört
  biçimini de kapsar (a → -ı, o → -u, e/i → -i, ü → -ü). Üçü (kumaş, güneş, gümüş) ötümsüz
  ünsüzle biter ve bulunma ekini -ta/-te yapar. Üçü -al ile biter (masal, kartal, çakal);
  aynı biçimde biten istisnalarla (hayal, sinyal, festival, final, ihtimal) yan yana durur.
  Yani "-al ile biten kelime kalın ek alır" diye bir yüzey ipucu yoktur; ayrımı yalnızca
  kelime bilgisi yapar.
- **Uydurma ikizler** gerçek kelimenin ünlülerini ve son ünsüzünü korur, öbür bütün
  ünsüzlerini değiştirir. Önce elle, kulağa Türkçe gelecek biçimde seçildiler. Sonra
  OpenSubtitles 2018 sıklık listesinin (FrequencyWords, Dave 2018) ilk 50.000 kelimesine
  karşı denetlendiler: hiçbiri listede yok ve hiçbiri en sık 10.000 kelimeden tek harf
  değiştirerek, ekleyerek ya da silerek elde edilemiyor. Kodla rastgele üretilen ilk adaylar
  bırakıldı: biri gerçek bir kelimeydi (*nazal*), biri "-siz" ekiyle bitiyormuş gibi
  okunuyordu (*şesiz*). Testler (`tests/test_wug.py`) her ikizin bu kurallara uyduğunu sınar.
- **İstisnalar**, son ünlüsü kalın olduğu hâlde ince ek alan yaygın alıntı kelimelerdir.
  Doğru biçimleri TDK yazımına göredir.
- **Yumuşayan son ses yoktur.** Gerçek kelimelerde ve ikizlerde p, ç, t, k ile biten kelime
  kullanılmaz. Bilinmeyen bir kelimenin yumuşayıp yumuşamayacağı konusunda Türkçe
  konuşurları bile ayrışır (Becker, Ketrez ve Nevins 2011); ünlü uyumunun ise tek doğru
  yanıtı vardır. İstisnalardaki saat ve dikkat t ile biter ama yumuşamaz (saati), bu da
  sözlükte böyledir.

Altın cevaplar Çalışma 2'nin ek çekimi kurallarıyla (`turkishllm_eval/morphology.py`)
hesaplanır. "Kuralın verdiği biçim", aynı kelimenin istisna işareti olmadan, yalnızca son
ünlüye göre çekilmiş hâlidir. Küme `turkeval generate wug` ile üretilir ve
`turkishllm_eval/data/wug.jsonl` dosyasındadır. Rastgelelik yoktur, aynı kod her zaman aynı
kümeyi yazar.

### 3.2 İstem

İstem her madde için aynıdır; yalnızca isim ve ekin adıyla örnekleri değişir. Bulunma hâli
için örnek:

```
Bu soruda bir isme tek bir ek getireceksin. İsim gerçek bir Türkçe kelime olabilir ya da bu
test için uydurulmuş olabilir. Uydurulmuşsa onu Türkçe kökenli, sıradan bir isim gibi çek.

Ek: bulunma hâli eki
Örnekler: ev → evde, kol → kolda, iş → işte, kuş → kuşta

İsim: masal

Eki getirince oluşan tek kelimeyi yaz.
Yanıtının son satırı yalnızca "Cevap: <kelime>" olsun.
```

Örnekler hangi ekin istendiğini kesinleştirir ve ekin bütün biçimlerini gösterir, ama
hiçbir maddenin yanıtını vermez: örnek kelimeler kümede yoktur ve hepsi tek hecelidir. Berko'nun
"Bu bir wug. Şimdi iki tane var. İki ___" kalıbı da aynı işi görür. "Türkçe kökenli, sıradan
bir isim gibi çek" cümlesi uydurma kelimelerin doğru yanıtını tek anlamlı kılar; yeni bir
alıntı kelime gibi davranmaları beklenmez.

### 3.3 Yanıt okuma

Çalışma 2'deki ek çekimi görevinin okuyucusu kullanılır: son "Cevap:" satırındaki tek
kelime; büyük harf, düzeltme işareti (â, î, û) ve süsleme (**, tırnak) yok sayılır. Birden
çok kelime ya da hiç kelime yoksa yanıt geçersizdir ve yanlış sayılır.

## 4. Tasarım

**Modeller.** Çalışma 2'nin yedi modeli, aynı ayarlarla (`configs/calisma-3.yaml`):

| Model | Tür | Ayar |
|---|---|---|
| Kumru-2B | yerel, Türkçe | sıcaklık 0, 512 token |
| Turkish-Gemma-9b-T1 | yerel, Türkçe, düşünen | sıcaklık 0, 4096 token |
| Gemma 4 12B | yerel, düşünen | sıcaklık 0, 4096 token |
| Qwen3.5-9B | yerel | sıcaklık 0, düşünme kapalı, 4096 token |
| Claude Haiku 5.5 | API | effort medium, 16000 token |
| Claude Opus 5.5 | API | effort medium, 16000 token |
| Claude Fable 5.2 | API | effort medium, 16000 token |

Her model 108 maddenin hepsini yanıtlar; maddeler ucuz olduğu için uyarlamalı seçim
yapılmaz. Her madde bir kez sorulur.

**Toplu iş ve bütçe.** Claude istekleri Çalışma 2'deki gibi Message Batches API ile yarı
fiyatına gönderilir. Çalışma 2'nin tek ekli maddelerindeki token kullanımına göre beklenen
maliyet yaklaşık 0,85 $'dır (Opus ~0,42 $, Fable ~0,41 $, Haiku ~0,01 $). Harcama sınırı
`budget_usd: 1.25`'tir; sınıra ulaşılırsa hiçbir ücretli istek gönderilmez ve yanıtsız
maddeler raporda "yanıtsız" diye görünür.

**Tohum.** 2026121203. Rastgelelik yalnızca bootstrap aralıklarındadır; aynı tohum aynı
aralıkları verir ve `turkeval verify` bunları ham yanıtlardan yeniden hesaplar.

## 5. Analiz planı

Bütün analizler `scripts/calisma3.py` ile ve yalnızca koşunun kayıtlarından yapılır.

1. **Tür başına doğruluk**, %95 Wilson aralığıyla. Geçersiz, kesilen ve yanıtsız
   yanıtlar yanlış sayılır.
2. **Ezber farkı** = gerçek − uydurma. Bir kelimenin üç eki birbirinden bağımsız olmadığı
   için aralık maddeleri değil kelimeleri yeniden örnekler: her bootstrap örneğinde 12
   satırdan yerine koyarak 12 satır çekilir ve gerçek kelime ile ikizi birlikte gelir
   (eşleştirilmiş tasarım). 2000 örnek, %2,5 ve %97,5 yüzdelikleri.
3. **İstisna farkı** = gerçek − istisna. Aynı yöntem, ama gerçek kelimeler ve istisnalar
   ayrı ayrı yeniden örneklenir (eşleştirme yok).
4. **Aşırı düzenleme**: istisnalardaki yanlış yanıtlardan kuralın verdiği biçimle birebir
   aynı olanların payı, Wilson aralığıyla. H4 için görevi yapabilen modellerin sayıları
   toplanır.
5. **AS3, AS4**: tür × ek tablosu ve model başına profil; betimleyicidir, test yapılmaz.
6. **Kesilmeyen yanıtlarda doğruluk** (ikincil): Çalışma 2'de açık düşünen modellerin
   yanıtlarının çoğu token sınırında kesilmişti. Her tür için yalnızca bitmiş yanıtlardaki
   doğruluk da raporlanır. Birincil sonuçların yerine geçmez.

Yedi modelin her biri için iki aralık hesaplandığından, tek bir aralığın 0'ı şans eseri
dışarıda bırakması beklenebilir. Bu yüzden hipotezler tek bir modele değil, model
gruplarının hepsine aynı yönü şart koşar. Çoklu karşılaştırma düzeltmesi yapılmaz.

**Altın cevap denetimi.** Üç Claude modelinin de yanlış yanıtladığı her madde elle denetlenir.
Altın cevap hatalıysa bu bir üreteç hatasıdır: hata ve düzeltme "Ön kayıttan sapmalar"
bölümüne yazılır, sonuçlar hem ön kayıtlı hem düzeltilmiş hâliyle verilir.

## 6. Pilot

Pilot, ana kümede olmayan üç kelimeyle yapıldı: *duvar* (gerçek), *lomar* (uydurma),
*petrol* (istisna), her birine üç ek. Yalnızca yerel modeller soruldu, ücret ödenmedi.
Amacı istemin anlaşılıp anlaşılmadığını ve yanıtların okunup okunmadığını görmekti.
Hipotezler pilottan önce belirlendi; pilot verisi sonuçlara katılmaz.

Son istemle (bölüm 3.2) doğru yanıt sayıları, her hücrede üç ek:

| Model | duvar | lomar | petrol | Not |
|---|---|---|---|---|
| Kumru-2B | 0/3 | 0/3 | 0/3 | her maddede kökü geri yazdı |
| Qwen3.5-9B | 3/3 | 2/3 | 1/3 | *lomari*, *petroler*, *petrolün* |
| Turkish-Gemma-9b-T1 | 3/3 | 1/3 | 2/3 | *lomalar*, *lomarde*, *pettoda* |
| Gemma 4 12B | 3/3 | 1/3 | 3/3 | lomar'ın iki yanıtı 4096 tokenda kesildi |

Pilottan sonra yapılan değişiklikler:

- İlk istem eki yalnızca adı ve yazılışlarıyla veriyordu ("belirtme hâli eki (-ı, -i, -u ya
  da -ü)"). Qwen3.5 belirtme hâli yerine ilgi hâli yazdı (*duvarın*, *petrolün*). Bu bir
  ünlü uyumu hatası değil, ekin karıştırılmasıydı ve ölçmek istediğimiz şeyi bulandırıyordu.
  İsteme kümede olmayan tek heceli kelimelerle örnekler eklendi (bölüm 3.2). Sonra Qwen
  doğru eki seçti ve kalan hataları gerçek uyum hatalarıydı (*lomari*, *petroler*).
- Kumru-2B iki istemde de yalnızca kökü geri yazdı (*duvar*, *lomar*, *petrol*). Çalışma
  2'de de yanıt yerine talimatı kopyalamıştı. Bu modelin kendi davranışıdır; istem ona göre
  değiştirilmedi.
- Gemma 4, Çalışma 2'de yanıtlarının çoğunu düşünme döngüsünde 4096 tokenda kesmişti. Bu
  yüzden düşünmeyi kapatmak düşünüldü. Pilotta tek ekli maddelerin 9'undan 7'sini bitirdi;
  kesilen ikisi de uydurma kelimedeydi. Ayar Çalışma 2'deki gibi bırakıldı (düşünme açık),
  böylece üç çalışmada aynı model aynı ayarla ölçülür. Kesilmeler bölüm 5'teki ikincil
  analizde ayrıca raporlanır.

## 7. Geçerlik tehditleri

- **Küçük küme.** Her türde 12 kelime vardır. Aralıklar geniştir ve 10–15 puandan küçük
  farklar güvenilir biçimde görülemez. Görev bilerek sade tutuldu: amacı modelleri
  sıralamak değil, hata türünü ayırmaktır.
- **İkizlerin gerçek kelimeye benzerliği.** Bir model ikizi gerçek bir kelimeye "düzeltip"
  onu çekebilir. İkizler her ünsüzü değiştirdiği ve sık kelimelerden tek harf uzak olmadığı
  için bu zor olmalı; olursa hata örneklerinde görünür.
- **Örnekler.** İstemdeki örnekler bütün türlere aynıdır, türler arasındaki farkı
  etkilemez. Mutlak doğruluğu artırabilirler; bu yüzden sayılar Çalışma 2'nin ek çekimi
  sayılarıyla doğrudan karşılaştırılmaz.
- **Ayar farkları.** Claude düşünerek, yerel modellerin bir kısmı düşünmeden yanıt verir.
  Hipotezler model içindeki karşılaştırmalardır (aynı model, aynı ayar, farklı kelime türü),
  bu yüzden ayar farkından etkilenmez. Modeller arası karşılaştırmalar betimleyicidir.
- **Altın cevap.** Uydurma kelimelerin doğru yanıtı istemdeki "Türkçe kökenli, sıradan bir
  isim gibi" tanımına dayanır. İstisnaların doğru biçimi TDK yazımıdır; günlük yazıda
  *saatı* ya da *rolu* gibi biçimler görülebilir ama bunlar yanlış sayılır.

## 8. Ön kayıttan sapmalar

- **Yerel koşu yeniden başlatıldı.** İlk yerel koşu, oturum kapandığı için yarıda kaldı
  (Gemma 4'ün 108 maddesinden 32'si yanıtlanmıştı). Yarım klasör silindi ve koşu aynı
  yapılandırmayla yeniden başlatıldı; önbellekteki 32 yanıt yeniden kullanıldı. Sıcaklık 0
  olduğu için bu yanıtlar yeniden sorulsa da aynı olurdu. Madde kümesi ve ayarlar değişmedi.
- **Keşfedici bir tablo eklendi** (`ed26ea6`): "istisna gibi çekme". Yerel modellerin
  yanıtlarında -al ile biten gerçek ve uydurma kelimelere ince ek getirildiği görüldü
  (*fadalde*, *çakalde*). Tablo bu yanıtlar görüldükten sonra eklendi, ön kayıtlı
  hipotezlerin hiçbirinin yerine geçmez ve README'de keşfedici diye işaretlidir.
- **Puanlamada bir gösterim hatası düzeltildi** (`4671412`). Hiç yanlışı olmayan bir modelde
  (Opus, Fable) aşırı düzenleme oranının aralığı sayı yerine NaN yazılıyordu. NaN kendisine
  eşit olmadığı için `turkeval verify` bu iki skoru eşleşmedi diye gösterdi. Aralık artık
  boş (`null`) yazılıyor. Hiçbir skor değişmedi; ilk resmî koşu silinip aynı önbellekten
  yeniden üretildi.
- **Altın cevap denetimi.** Üç Claude modelinin de yanıldığı madde yok; Opus ve Fable 108
  maddenin hepsini doğru yanıtladı. Denetlenecek madde çıkmadı.
- **Maliyet.** Claude'a giden harcama 0,644 $ oldu (tahmin 0,85 $, sınır 1,25 $). Pilot
  yalnızca yerel modellerle yapıldığı için başka ücret ödenmedi.

## 9. Sonuçlar

Yayımlanan koşu `sonuclar/20261213-193415`; bütün tablolar `analiz.md` dosyasında, ücretli
toplu iş koşusunun kaydı `ucretli-kosu-manifest.json` dosyasında.

| Model | Gerçek | Uydurma | İstisna | Ezber farkı | İstisna farkı | İstisna yanlışlarında kuralın biçimi |
|---|---|---|---|---|---|---|
| Claude Opus 5.5 | 36/36 | 36/36 | 36/36 | 0 | 0 | yanlış yok |
| Claude Fable 5.2 | 36/36 | 36/36 | 36/36 | 0 | 0 | yanlış yok |
| Claude Haiku 5.5 | 36/36 | 36/36 | 15/36 | 0 | +58 (+42…+75) | 21/21 |
| Turkish-Gemma-9b-T1 | 33/36 | 24/36 | 25/36 | +25 (+8…+39) | +22 (+3…+42) | 5/11 |
| Gemma 4 12B | 33/36 | 23/36 | 20/36 | +28 (+14…+42) | +36 (+17…+56) | 9/16 |
| Qwen3.5-9B | 29/36 | 25/36 | 21/36 | +11 (0…+22) | +22 (+6…+42) | 0/15 |
| Kumru-2B | 0/36 | 0/36 | 0/36 | görevi yapamadı | | |

| Hipotez | Durum | Kanıt |
|---|---|---|
| H1: açık modellerde ezber farkı > 0 | **Kısmen** | Turkish-Gemma ve Gemma 4'te aralığın alt ucu 0'ın üstünde. Qwen'de fark +11 puan, ama aralığın alt ucu tam 0; ölçüt "0'ın üstünde" dediği için Qwen'de desteklenmedi. Kumru görevi yapamadı (gerçek kelimede %0) ve sınanmadı. |
| H2: Claude kuralı biliyor | **Desteklendi** | Üç Claude modeli de uydurma ikizlerin 36'sını da doğru çekti; ezber farkı üçünde de 0 (0…0). |
| H3: istisnalar zordur | **Kısmen** | Haiku ve üç açık modelde destekleniyor. Opus ve Fable istisnaların hepsini bildi; ön kayıtta beklendiği gibi bu ikisinde tutmadı. |
| H4: istisna yanlışları kuralın biçimidir | **Desteklenmedi** | Görevi yapabilen modellerde birlikte 35/63, %55,6 (43,3–67,2); alt uç %50'nin altında. Modeller çok farklı: Haiku'da 21/21, Gemma 4'te 9/16, Turkish-Gemma'da 5/11, Qwen'de 0/15. Qwen istisnalarda başka bir ek yazıyor (*hayalin*, *festivalin*). |
| AS3: Türkçe için eğitilmiş modeller | Betimlendi | Turkish-Gemma istisnalarda açık modellerin en iyisi (%69,4; Gemma 4 %55,6, Qwen %58,3), ama aralıklar örtüşüyor. Kumru üç çalışmada da görevi yapamadı. |
| AS4: ek türü | Betimlendi | Haiku'nun istisna hataları çokluk (3/12 doğru) ve bulunma (4/12) eklerinde; belirtme hâlinde 8/12 doğru. Qwen'in zayıf yeri belirtme hâli (gerçek kelimede 7/12): ilgi hâli yazıyor. |

**Keşfedici bulgu: benzeterek çekme.** Görevi yapabilen açık modeller, istisnalarla aynı
biçimde biten -al'li gerçek ve uydurma kelimelerin %16,7'sine (9/54) istisna gibi ince ek
getirdi (*fadalde*, *famsalde*, *çakalde*). Öbür kalın ünlülü kelimelerde bu oran %2,8
(2/72). Claude modellerinde hiç görülmedi.

**Haiku'nun bildiği biçimler.** Haiku'nun doğru yazdığı istisna biçimlerinin çoğu belirtme
hâlinde: *rolü*, *golü*, *alkolü*, *kontrolü*, *kabulü*. Aynı kelimelerin çokluk ve bulunma
hâllerini kurala göre yazdı (*rollar*, *rolda*). Belirtme hâlinin bu biçimleri iyelik ekli
biçimle aynı yazılır ve metinlerde çok sık geçer ("önemli bir rolü var"). Bu, Haiku'nun
kelimenin istisna olduğunu değil, sık gördüğü biçimi hatırladığını düşündürüyor. Kelime
sıklıkları ölçülmediği için bu bir yorumdur.

**Opus'un tek düzeltmesi.** Opus 108 yanıtın birinde (*hayal* + bulunma) önce "Cevap: hayalda"
yazdı, aynı yanıtta "Düzeltme: … 'Hayal' kelimesindeki 'l' ince okunan bir 'l'dir" diyerek
*hayalde*'ye geçti. Okuma kuralı son "Cevap:" satırını aldığı için doğru sayıldı.

**Bir sonraki sürüm için.** (1) Kelime sıklığını ölçüp Haiku'nun doğru yazdığı biçimlerin
sık biçimler olduğunu sınamak. (2) Benzeterek çekme bulgusunu ön kayıtlı bir hipotez olarak,
istisnalara benzeyen ve benzemeyen uydurma kelimelerle yeniden sınamak.
