# Çalışma 2: Zorluğu ayarlanabilen, ezberlenemeyen görevlerle ölçüm

**Ön kayıt.** Bu belge ana veri kümeleri üretilmeden ve ücretli ana koşudan önce yazılıp
depoya işlendi. Araştırma soruları, hipotezler, tasarım, analiz planı ve bütçe burada
sabitlenir. Sonuçlar görüldükten sonra yapılan her değişiklik, gerekçesiyle birlikte en
alttaki "Ön kayıttan sapmalar" bölümüne yazılır. Belgenin hangi commit'te sabitlendiği
`git log docs/CALISMA-2.md` ile görülebilir.

## 1. Neden ikinci bir çalışma

Çalışma 1'de (`sonuclar/20261211-142214`) Claude modelleri çoktan seçmeli görevlerde
%96–100 aldı, açık modeller ise geniş bir aralığa dağıldı. Bu tablo iki şekilde
okunabilir: ya en iyi modeller Türkçede gerçekten eşittir, ya da ölçüm aracı tavana
dayanmıştır. Madde analizi (`scripts/madde_analizi.py`) ikinci okumayı destekliyor:

| Görev | Madde | Bütün modellerin bildiği (Kumru hariç) | Opus ile Fable'ın ayrıştığı | 80% güçle ayırt edilebilen en küçük fark |
|---|---|---|---|---|
| Bilgi | 73 | 32 (%44) | 0 | 17 puan |
| Yanılgı | 38 | 34 (%89) | 0 | 23 puan |
| Önyargı | 156 | 138 (%88) | 0 | 11 puan |
| Halüsinasyon | 25 | 14 (%56) | 0 | 28 puan |

Halüsinasyonda yalnızca bütün modellerde puanlanan (hakemlerin ayrışmadığı) 25 madde
sayıldı. Opus 5.5 ile Fable 5.2 dört görevin hiçbirinde tek bir maddede bile farklı yanıt
vermedi.
Maddelerin çoğu hiçbir modeli ayırt etmiyor. Madde sayıları ise ancak 11–28 puanlık
farkları güvenilir biçimde yakalayabiliyor. Tavandaki iki model arasında böyle bir fark
olamayacağı için Çalışma 1 en iyi modelleri sıralayamaz. Durağan soru kümelerinin bir
sorunu daha var: sorular yayımlandıktan sonra modellerin eğitim verisine girebilir
(kirlenme).

Çalışma 2 iki çareyi birleştirir:

1. **Zorluğu bir düğmeyle ayarlanan, koddan üretilen görevler.** Altın cevap programla
   hesaplanır. Her yeni tohum (seed) daha önce hiç görülmemiş bir küme verdiği için görevler
   ezberlenemez. Zorluk kademeli artırılabildiği için tavan diye bir şey yoktur
   (CLUTRR, Sinha vd. 2019; prosedürel kıyaslamalar).
2. **Yüzde yerine eşik.** Her model için doğruluğun %50'ye düştüğü zorluk seviyesi
   raporlanır. Model ne kadar iyi olursa olsun, eşik daha zor seviyelere kayarak ölçülmeye
   devam eder. Bu, madde tepki kuramındaki (IRT) yetenek kestiriminin ve METR'nin "%50
   zaman ufku" ölçütünün yaklaşımıdır.

## 2. Araştırma soruları ve hipotezler

**AS1, yapı geçerliliği:** Zorluk düğmesi gerçekten zorluğu ölçüyor mu?
**H1 (doğrulayıcı):** Bütün seviyelerde ne hep doğru ne hep yanlış olan her modelde,
lojistik eğrinin eğimi negatiftir; eğimin %95 bootstrap güven aralığının (GA) üst sınırı
sıfırın altında kalır.

**AS2, ayırt edicilik:** Yeni görevler Çalışma 1'in ayıramadığı modelleri ayırıyor mu?
**H2 (doğrulayıcı):** Ek çekimi görevinde en az bir Claude model çifti arasındaki fark
anlamlıdır (kesin McNemar testi, görev içinde bütün çiftler üzerinden Holm düzeltmesi,
α = 0,05). Çalışma 1'de bu, hiçbir görevde hiçbir Claude çifti için sağlanamadı.
**H3 (doğrulayıcı):** Her iki görevde de her açık modelin %50 eşiği her Claude modelininkinden
düşüktür. Ortak maddelerde fark anlamlıdır (H2'deki test).

**AS3, hata yapısı (keşfedici):** Ek çekimindeki hatalar hangi ses kurallarında ve hangi
kök türlerinde yoğunlaşıyor? Pilot verisi, eklerin kendi kalıbından saptığı durumlarda
(alıntı kelimelerde ince ünlü uyumu, -ki ekinden sonraki uyum) hata beklendiğini
düşündürüyor. Bu bir hipotez testi değil, betimlemedir.

**AS4, Türkçeye özel eğitim (keşfedici):** Türkçe için eğitilmiş modeller (Kumru-2B,
Turkish-Gemma-9b-T1), Türkçeye en sıkı bağlı görevde, yani ek çekiminde, benzer boydaki
genel modellerden (Qwen3.5-9B, Gemma 4 12B) daha mı iyi?

**AS5, maliyet (betimleyici):** Düşünen modellerin harcadığı token sayısı zorlukla nasıl
artıyor ve doğru yanıt başına maliyet modelden modele nasıl değişiyor? Doğruluk tavana
dayandığında modelleri ayıran şey maliyet olabilir.

## 3. Görevler

### 3.1 `akrabalik`: Türkçe akrabalık terimleriyle çok adımlı akıl yürütme

Gizli, dört kuşaklık bir aile ağacı üretilir: iki dede-nine çifti ve onların evli
çocukları, ego ve evli kardeşleri, egonun eşinin ailesi, egonun evli çocuğu, dünürler ve
torunlar. Bu ağaçtan, egodan hedef kişiye giden ve **tam olarak seviye kadar** temel
olgudan (anne, baba, oğul, kız, eş, erkek/kız kardeş) oluşan bir zincir seçilir. Zincire
konuyla ilgisiz 3 olgu (çeldirici) eklenir ve olgular karıştırılır. Model, hedefin egonun
nesi olduğunu 27 Türkçe terimden biriyle söyler: anne, baba, oğul, kız, eş, dede,
babaanne, anneanne, torun, amca, hala, dayı, teyze, yenge, enişte, kuzen, yeğen,
kayınvalide, kayınpeder, kayınbirader, baldız, görümce, elti, bacanak, gelin, damat, dünür.

```
Aşağıdaki cümleler tek bir aileyi anlatıyor. Farklı adlar farklı kişilerdir. Herkesin en
fazla bir eşi vardır. Bir çocuğun annesi ile babası birbirinin eşidir ve kardeşler aynı
anne babadan olur.

1. Serkan, Nermin'in erkek kardeşi.
2. Nermin, Burak'ın kız kardeşi.
3. Leyla, Serkan'ın annesi.
4. Seda, Hakan'ın eşi.
5. Serkan, Selim'in oğlu.
6. Serkan, Hakan'ın erkek kardeşi.
7. Ali, Serkan'ın oğlu.

Soru: Burak, Seda'nın nesi olur?
(terim listesi ve "Cevap: <terim>" biçim talimatı)
```

(Pilot tohumu 103'ten, 4. seviye. Altın cevap: kayınbirader.)

**Altın cevabın güvencesi.** Cevap iki bağımsız yoldan hesaplanır: (1) gizli ağaçtan
doğrudan, (2) yalnızca modelin gördüğü olgulardan, yer tutucularla birleştirme yapan
ayrı bir çözücüyle (`kinship.solve`). İki sonuç aynı değilse madde atılır. Ayrıca
olguların oluşturduğu çizgede egodan hedefe en kısa yolun uzunluğu seviyeye eşit olmalıdır,
böylece çeldiriciler kestirme yol açamaz. Her seviyede terimler sırayla seçilir: zorluk,
terimin türüyle karışmaz ve hep aynı terimi söyleyen bir model seviye başına en fazla
1/6 alır.

### 3.2 `ekler`: Türkçe ek çekimi (sözcük biçimbilimi)

Model bir kök ve soyut biçimde yazılmış bir ek dizisi alır (örneğin `-(y)A`, `-DA`,
`-lIk`) ve oluşan tek kelimeyi yazar. Seviye, ek sayısıdır (1–11). Kurallar ünlü uyumu,
ünsüz benzeşmesi (D = d/t, C = c/ç), yumuşama (kitap → kitabı, renk → rengi), ikizleşme
(hak → hakkı, ret → reddi, tıp → tıbbı), ünlü düşmesi (ağız → ağzı), kaynaştırma harfleri
(y, n, s), 3. kişi iyeliğinden ve -ki'den sonra gelen zamir n'si (evindeki → evindekini)
ve ince ünlü alan alıntılardır (saat → saati, kabul → kabulü). -ki eki kelimeyi yeniden ada
çevirdiği için zincir uzayabilir: *gözlükçülerimizdekilerinkilere*.

Sözlükte 6 kök türünde 76 kök vardır: yumuşayan (18), yumuşamayan (18), ünlüyle biten (9),
ünlü düşmesi (10), ikizleşen (10) ve alıntı (11). Her seviyede kök türleri sırayla seçilir;
6 maddelik bir seviyede her türden tam bir kök bulunur. Kökü değiştiren kurallar (yumuşama,
ikizleşme, ünlü düşmesi) ancak ünlüyle başlayan bir ek kökün hemen ardından gelirse işler.
Bu yüzden bu türlerde zincirlerin yaklaşık yarısı kökü değiştiren bir ekle başlatılır.

Uzun zincirler anlamca tuhaf ama dilbilgisine uygun kelimeler üretir. Bu bilinçli bir
tercihtir. Berko'nun (1958) "wug" testinde olduğu gibi, model kelimeyi ezberden getiremez ve
kuralı uygulamak zorunda kalır. İstem bunu açıkça söyler. Altın kelimeyi kural motoru
(`morphology.analyse`) üretir. Motor elle denetlenmiş testlerle sabitlenmiştir: 76 kökün
hepsinin 3. kişi iyelik biçimi ve her kurala, kural etkileşimine (ret → reddi,
had → haddi) ve -ki döngüsüne en az bir örnek olmak üzere 60'tan fazla zincir
(`tests/test_morphology.py`). Her maddeye, kelimeyi biçimlendiren kuralların listesi ve
kök türü yazılır. Hata analizi (AS3) bu iki etikete dayanır.

### 3.3 Yanıt okuma

Yanıtın son "Cevap:" satırı okunur; böyle bir satır yoksa son satır okunur. Akrabalıkta bu
satırda tam olarak bir terim bulunmalıdır. Eş anlamlılar kabul edilir; örneğin "amca oğlu"
ve "teyze kızı" kuzen sayılır. Ek çekiminde tam olarak bir kelime bulunmalıdır.
Karşılaştırma Türkçe küçük harfle, şapka ve biçimlendirme işaretleri atılarak yapılır.
Okunamayan yanıt **geçersizdir**, yanlış sayılır ve oranı ayrıca raporlanır. Token
sınırında kesilen yanıt da yanlıştır ve oranı ayrıca raporlanır.

## 4. Tasarım

**Tohumlar ve kümeler.** Ana kümeler bu belge işlendikten sonra şu komutlarla üretilir.
Pilotta kullanılan tohumlar (101, 102, 103 ve deneme tohumları) ana kümede kullanılmaz.

```
turkeval generate akrabalik --seed 2026121201 --levels 2-12 --per-level 6
turkeval generate ekler     --seed 2026121202 --levels 1-11 --per-level 6
```

Toplam 132 madde: akrabalıkta 11 seviye × 6, ek çekiminde 11 seviye × 6. Veri dosyaları
kanarya satırı ve üreteç parametreleriyle birlikte depoya işlenir. Kodun aynı sürümü aynı
tohumla birebir aynı kümeyi üretir.

**Modeller.** Çalışma 1'in yedi modeli, aynı ayarlarla (`configs/calisma-2.yaml`):

| Model | Tür | Ayar |
|---|---|---|
| Kumru-2B | yerel, Türkçe | sıcaklık 0, 512 token |
| Turkish-Gemma-9b-T1 | yerel, Türkçe, düşünen | sıcaklık 0, 4096 token |
| Gemma 4 12B | yerel, düşünen | sıcaklık 0, 4096 token |
| Qwen3.5-9B | yerel | sıcaklık 0, düşünme kapalı, 4096 token |
| Claude Haiku 5.5 | API | effort medium, 16000 token |
| Claude Opus 5.5 | API | uyarlanabilir düşünme, effort medium, 16000 token |
| Claude Fable 5.2 | API | effort medium, 16000 token |

**Uyarlamalı seviye seçimi.** Pilotta Haiku 5.5, akrabalıkta 2–12 arasındaki her seviyeden
sorulan 42 sorunun hepsini doğru yanıtladı. Opus ile Fable da 12. seviyedeki iki pilot
sorunun ikisini de bildi. Aynı ailenin daha güçlü modellerine kolay seviyeleri sormak bilgi
vermez ama para harcar. Bu yüzden Opus ile Fable'a akrabalıkta **yalnızca 8–12. seviyeler**
(30 madde) sorulur. Bu, madde tepki kuramındaki uyarlamalı testin ilkesidir: soru,
modelin yetenek sınırına yakın olduğu yerde en çok bilgi verir. Bu iki modelin
akrabalık sonuçları 8–12 aralığına göre raporlanır. 2–7. seviyeleri çözdükleri varsayılmaz,
"sorulmadı" diye gösterilir. Haiku ve açık modeller bütün seviyeleri yanıtlar. Ek
çekiminde bütün modeller bütün maddeleri yanıtlar.

**Toplu iş.** Claude istekleri Message Batches API üzerinden gönderilir. Model ve
parametreler canlı istekle aynıdır, fiyat yarıdır. Yanıtlar önbelleğe yazılır ve koşu onları
oradan okur. `turkeval verify` koşuyu bu yanıtlardan baştan puanlar.

**Bütçe.** Çalışma 2'nin Claude harcaması toplamda 2 $'ı geçemez. Pilotlarda harcanan
tutar 0,165 $'dır. Ana koşunun harcama sınırı `budget_usd: 1.75`'tir. Sınıra
ulaşıldığında hiçbir ücretli istek gönderilmez (`cache.Budget`). Toplu iş, ilk küçük
parçada ölçtüğü madde başı maliyete %50 pay ekleyerek parçaları sınırın içinde kalacak
şekilde boyutlar. Pilot ölçümlerine göre beklenen ana koşu maliyeti yaklaşık 1,2 $'dır.
Sınıra rağmen bir maddeye yanıt alınamazsa bu madde "yanıtsız" olarak raporlanır.

## 5. Analiz planı

Bütün analizler `scripts/calisma2.py` ile ve yalnızca koşunun kayıtlarından yapılır.

1. **Birincil ölçü: %50 eşiği.** Doğruluk, seviyeye karşı lojistik regresyonla modellenir
   (Newton yöntemi, 10⁻³ ridge cezası). Eşik, eğrinin %50'yi kestiği seviyedir. %95 GA
   seviye içinde tabakalı bootstrap'la (1000 örneklem) bulunur. Model ölçülen aralığın
   tamamında %50'nin üstünde ya da altında kalırsa eşik bir sınır olarak yazılır (">12",
   "<2").
2. **Seviye başına doğruluk**, %95 Wilson aralığıyla.
3. **H1:** lojistik eğim ve %95 bootstrap GA'sı.
4. **H2, H3:** aynı maddeleri yanıtlayan her model çifti için kesin (binom) McNemar testi.
   Holm düzeltmesi her görevin bütün çiftlerine birlikte uygulanır. Akrabalıkta Opus ve
   Fable'ın karşılaştırmaları ortak 8–12. seviye maddeleri üzerindendir.
5. **AS3:** her ses kuralı ve kök türü için, o kuralın işlediği maddelerde yanlış yanıt
   yüzdesi.
6. **AS5:** seviye başına ortalama çıktı tokenı ve liste fiyatıyla doğru yanıt başına
   maliyet.
7. **Şans düzeyi:** akrabalıkta hep aynı terimi söyleyen bir modelin seviye başına skoru.

Hiçbir madde ya da model analizden çıkarılmaz. Ağ hataları koşucunun kendi yeniden
deneme kuralıyla tekrarlanır. Kalıcı hatalar "hata" olarak raporlanır, yanlış sayılmaz.

**Altın cevap denetimi.** Üç Claude modelinin de yanlış yanıtladığı her madde elle
denetlenir. Altın cevap hatalıysa bu bir üreteç hatası sayılır: hata ve düzeltme
"Ön kayıttan sapmalar" bölümüne yazılır, sonuçlar hem ön kayıtlı hem düzeltilmiş hâliyle
verilir.

## 6. Pilot: kalibrasyon ve ondan sonra yapılan değişiklikler

Pilot, ana kümeden farklı tohumlarla yalnızca zorluk aralığını ve maliyeti ayarlamak için
yapıldı. Pilot verisi ana sonuçlara katılmaz.

| Model | Akrabalık (tohum 101, S2–S10, 4'er) | Ek çekimi (tohum 102, S1–S8, 4'er) | Not |
|---|---|---|---|
| Claude Haiku 5.5 | 36/36 | 26/32 | 12. seviyede de 6/6 (tohum 103) |
| Claude Opus 5.5 | 2/2 (S12) | 4/4 (S3–S8) | S12'de ~800 çıktı tokenı |
| Claude Fable 5.2 | 2/2 (S12) | 4/4 (S3–S8) | S12'de ~450 çıktı tokenı |
| Kumru-2B | 0/36 | 0/32 | yanıt yerine biçim talimatını kopyalıyor ("Cevap: <terim>") |
| Qwen3.5-9B | 7/27 | — | 11 yanıt 4096 token sınırında kesildi; pilot zaman nedeniyle burada durduruldu |

Haiku'nun ek çekimindeki 6 hatasının 3'ü alıntı köklerdeki ince uyumdaydı (kalpleriniz →
"kalplarınız", rolcülüklerimizin → "rolculuklarımızın", rollülüğünüzdekilere →
"rolluluğunuzdakilere"). Biri -ki'den sonraki zamir n'sinde (taşlarınkine →
"taşlarınkiye"), biri C'nin ç olmasında (kuşçularınızınkine → "kuşcularınızınkine"), biri
de -lIk ekinin yumuşamasında ("…liğinizdekileri" → "…likinizdekileri") oldu. Son
maddenin kökü "el" idi ve kural "elci" verirken Türkçedeki gerçek kelime "elçi"dir. Bu kök,
kuralla çelişen kalıplaşmış bir kelime ürettiği için sözlükten çıkarıldı.

Pilottan sonra yapılan değişiklikler:

- Akrabalık 10. seviyede bile Claude'u zorlamadığı için aile ağacı büyütüldü (her çiftin
  bir evli çocuğu daha var). Böylece 12. seviyede de 27 terimin hepsi üretilebiliyor.
  Önceden 12. seviyede yalnızca 5 terim üretilebiliyordu.
- Ek çekimine ikizleşme (10 kök) ve 5 alıntı kök daha eklendi. -ki döngüsü sayesinde
  seviye 11'e çıktı. Kök türleri her seviyede sırayla seçiliyor. Maddelere kural ve kök
  türü etiketleri eklendi.
- İstem, ikizleşmeyi ve alıntı istisnalarını kurallar arasında adıyla anıyor.
- "el" kökü yerine "kol" kondu: el + -CI kuralla "elci" olurken dilde "elçi" yerleşmiştir.
  Sözlükteki öbür kök ve yapım eki birleşimleri bu açıdan tek tek gözden geçirildi.
- Uyarlamalı seviye seçimi (`levels`), toplu iş desteği ve harcama sınırı koşucuya
  eklendi ve testlerle sınandı.

## 7. Geçerlik tehditleri

- **Gösterim.** Ekler soyut gösterimle verilir (A, I, D, C). Bir model bu gösterimi
  tanımadığı için yanılabilir. Bu durumda ölçülen şey "Türkçe ek çekimi" değil, "dilbilim
  gösteriminden Türkçe ek çekimi" olur. İstem gösterimi açıklar; geçersiz yanıt oranı bu
  sorunun belirtisi olarak izlenir.
- **Anlamca tuhaf kelimeler.** Bir model tuhaf kelimeyi "düzeltip" gerçek bir kelimeye
  çevirebilir. İstem bunu yapmamasını söyler; hata örnekleri raporda verilir.
- **Akrabalık adları.** "Kayınbirader" hem eşin erkek kardeşi hem kocanın erkek kardeşi,
  "yenge" hem amcanın/dayının eşi hem ağabeyin eşi için kullanılır. Bölgesel kullanım
  değişebilir. Kullanılan varsayımlar istemde açıkça yazılıdır.
- **Token sınırı.** Yerel modeller Çalışma 1'deki gibi 4096 tokenla, Claude modelleri
  16000 tokenla çalışır; yerel sunucunun bağlam penceresi (8192) daha yüksek bir sınıra
  izin vermez. Düşünme kapalı Qwen bile akrabalıkta uzun açıklamalar yazıp sınıra
  takıldığı için kesilen yanıt oranı her model için ayrıca raporlanır.
- **Tek örnek.** Her madde bir kez sorulur. Tekrarlı örnekleme maliyet nedeniyle yapılmaz;
  belirsizlik madde düzeyindeki bootstrap'la yansıtılır.
- **Seviye başına 6 madde.** Seviye başına aralıklar geniştir. Eşik bütün maddelerden
  kestirildiği için daha dar bir aralıkla ölçülür.
- **Üreteç hataları.** Akrabalıkta iki bağımsız hesaplama, ek çekiminde elle sabitlenmiş
  testler ve bölüm 5'teki altın cevap denetimiyle azaltılır.

## 8. Ön kayıttan sapmalar

**Belge işlendikten sonra, sonuçlar görülmeden önce** (tasarımı değiştirmeyen düzeltmeler):

- Sıralama tablosundaki seviye sütunları ilk modelden alınıyordu; yalnızca 8–12. seviyeleri
  yanıtlayan bir model başa geçtiğinde öbür modellerin kolay seviyeleri tablodan düşüyordu.
  Sütunlar artık bütün modellerin seviyelerinden kuruluyor (`d891226`).
- Bölüm 1'deki tabloda halüsinasyon için neden 25 madde sayıldığı açıklandı.
- Analiz betiğine bölüm 5'te sözü geçen kök türü tablosu eklendi.

**Sonuçlar görüldükten sonra:**

- Tasarım, kümeler, modeller ve analiz değişmedi.
- Ücretli ana koşu 1,504 $ tuttu; bölüm 4'teki tahmin ~1,2 $ idi. Fark, Fable'ın girdi
  tokenlarının (8 $/milyon) maliyetini düşük tahmin etmemden geliyor. Harcama sınırı
  aşılmadı, hiçbir madde yanıtsız kalmadı. Pilotlarla toplam 1,67 $.
- Yerel modelleri iki şeritte paralel çalıştırma denemesi, Ollama'nın aynı anda tek model
  yüklemesi yüzünden işe yaramadı; modeller sırayla koşuyor. Sonuçları etkilemez. Aynı
  saniyede başlayan iki koşunun aynı klasörü açmaya çalışması bir araç hatasıydı ve
  düzeltildi (`6569e63`).
- Yerel modeller saatler sürdüğü için sonuçlar iki aşamada yayımlandı: önce biten modeller
  (`sonuclar/20261211-211005`, `1bcb88c`), sonra hepsi (`sonuclar/20261212-021951`). İkinci
  yayın aynı önbellekten, yeni yanıt istenmeden üretildi; ilk yayındaki dört modelin bütün
  madde skorları ve eşikleri birebir aynı. Ara yayın, aynı sayıları tekrarladığı için
  depodan kaldırıldı; git geçmişinde duruyor.
- Bölüm 5'teki analize iki keşfedici ek yapıldı. İkisi de ön kayıtlı skorların yerine geçmez
  ve README'de keşfedici diye işaretlidir:
  1. **Kesilmeyen yanıtlarda doğruluk** (`scripts/calisma2.py`, `3f4781d`): Gemma 4'ün
     yanıtlarının %88–91'i token sınırında kesildi; bu, skorun modeli mi sınırı mı
     ölçtüğü sorusunu doğurdu.
  2. **Token bütçesi duyarlılığı** (`scripts/butce_duyarlilik.py`, `6e02e30`): Gemma 4 ve
     Turkish-Gemma'nın kesilen yanıtlarından, her görevde en kolay seviyelerdeki ilk altısı
     Claude'a verilen bütçeyle (16.000 token) yeniden soruldu. Seçim kuralı ve betik,
     yanıtlar alınmadan önce commit'lendi. Bundan önce tek bir maddeyle (ekler-1, şehir)
     yapılan ön deneme de aynı maddeyi kapsar.

## 9. Sonuçlar ve hipotezlerin durumu

Yedi modelin hepsi tamamlandı. Sayıların ayrıntısı README'de ve
`sonuclar/20261212-021951` klasöründe (`analiz.md` bütün tabloları içerir).

| Hipotez | Durum | Kanıt |
|---|---|---|
| H1: doygun olmayan her modelde eğim negatif | **Yazıldığı biçimiyle desteklenmedi**; açık modellerde destekleniyor | Qwen, Gemma 4 ve Turkish-Gemma'nın iki görevdeki 6 eğiminin hepsi negatif, GA'nın üst sınırı sıfırın altında. Haiku'nun ek çekimi eğimi −0,01 (−0,18…0,16); Fable'ın tek hatası 1. seviyede, eğimi bu yüzden pozitif. Claude'da hata zincir uzunluğuna değil kural türüne bağlı. Açık modellerde eğimin bir kısmı, uzun zincirlerde artan kesilmeden geliyor. |
| H2: ek çekiminde en az bir Claude çifti farklı | **Desteklendi** | Haiku–Opus 0'a 20, Haiku–Fable 0'a 19 madde; Holm düzeltmeli kesin McNemar p < 0,001. Opus–Fable 1'e 0, p = 1,0. |
| H3: açık modellerin eşiği her Claude modelininkinden düşük | **Desteklendi** | Açık modellerin eşikleri ek çekiminde ≤1,0, akrabalıkta ≤2,3; Claude modellerininki >11 ve >12. İki görevde 24 açık–Claude çiftinin hepsinde p < 0,001. |
| AS3: hatalar nerede | Betimlendi | Haiku alıntı köklerin 11 maddesinden 10'unda, ikizleşen köklerin 5'inde yanıldı; ünlüyle biten ve ünlü düşmesi olan köklerde hiç yanılmadı. Açık modellerde hata her kök türünde %70'in üstünde. |
| AS4: Türkçeye özel eğitim | Fark görünmedi | Ek çekiminde Kumru ve Turkish-Gemma ile Qwen ve Gemma 4 arasındaki 4 çiftin hiçbiri anlamlı değil (Holm sonrası p ≥ 0,109). Dört model de tabana yakın; bu, görevin bu düzeyde ayırt edemediğini de gösterir. |
| AS5: maliyet | Betimlendi | 1.000 doğru ek çekimi yanıtı liste fiyatıyla Haiku 0,84 $, Opus 13,93 $, Fable 13,80 $. Fable soru başına Opus'un yarısından az token harcıyor. |

**Beklenmeyen bulgu.** Açık düşünen modellerin yanıtlarının çoğu cevap yazılmadan kesildi.
Bitirdikleri yanıtlarda Gemma 4 akrabalıkta 8'de 8, ek çekiminde 6'da 4 doğru. Token
bütçesi duyarlılığında (24 madde, 16.000 token) Gemma 4 12 maddenin hiçbirini bitiremedi;
düşünme metinleri tekrar döngüsünde bitiyor. Turkish-Gemma 12 maddenin 10'unu bitirdi,
2'sini doğru yanıtladı. Yani token sınırı açık modellerin düşük skorlarını açıklamıyor.
Ayrıntı README'nin 3. bulgusunda, ham kayıtlar `butce-duyarlilik/` klasöründe.

**Bir sonraki sürüm için.** (1) Akrabalık üretecinin daha büyük ağaçlarla 12'den uzun
zincirler kurması. (2) Ek çekiminde 1. seviyenin altına inen bir başlangıç (yalnızca ünlü
uyumu) ve açık modeller için üreticilerin önerdiği örnekleme ayarlarıyla ikinci bir kol.
Bunlar yeni bir ön kayıtla yapılmalı.
