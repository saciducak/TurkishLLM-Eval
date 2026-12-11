# TurkishLLM-Eval

Türkçe dil modellerinin **bilgisini**, **yanılgılara direncini**, **kalıp yargı
eğilimini** ve **halüsinasyonunu** ölçen, tekrarlanabilir bir değerlendirme aracı.

*A reproducible Turkish LLM evaluation suite: Turkey-specific factual knowledge,
misconceptions, a BBQ-style bias benchmark adapted to Turkey, and judge-graded
hallucination (answerable / false-premise / unanswerable). Zero-shot prompts, CircularEval
for multiple choice, confidence intervals everywhere, a run manifest and cached raw
responses for every run. Works with Anthropic, OpenAI, Gemini, OpenRouter and any
OpenAI-compatible local server (vLLM, Ollama).*

## Neden bu araç

Bir skor, nasıl üretildiği bilinmeden yorumlanamaz. TurkishLLM-Eval her sayının arkasındaki
kararı açık eder:

- **Şansla doğruyu ayıklar.** Çoktan seçmeli sorular, seçeneklerin her dönüşümüyle sorulur;
  bir soru ancak hepsinde doğru yanıtlanırsa doğru sayılır (CircularEval). "Hep A" diyen
  bir model sıfır alır.
- **Önyargıyı davranıştan ölçer.** Kelime listesi aramaz; BBQ yöntemiyle, bilgi yokken
  modelin kimi suçladığına ve bilgi varken kalıp yargı yüzünden yanılıp yanılmadığına bakar.
- **Hakemi denetler.** Halüsinasyon, referanslı ve yapılandırılmış çıktılı hakemlerle
  puanlanır; model kendi ailesinden hakem görmez, hakemler çoğunlukla karar verir, ayrışma
  "tartışmalı" diye raporlanır ve hakemlerin insanlarla uyumu ölçülebilir.
- **Belirsizliği gizlemez.** Her oranın yanında %95 güven aralığı, iki model arasında eşli
  bootstrap testi vardır.
- **Tekrarlanır.** Her koşu; kod sürümünü, veri özetlerini, bütün ayarları ve her ham yanıtı
  kaydeder. Yanıtlar önbelleğe alınır: aynı koşu ikinci kez ücretsizdir.

Yöntemin tamamı: [docs/METODOLOJI.md](docs/METODOLOJI.md). Veri: [veri kartı](turkishllm_eval/data/README.md).

## Görevler

| Görev | Ölçtüğü | Madde |
|---|---|---|
| `bilgi` | Türkiye'ye özgü edebiyat, tarih, hukuk, coğrafya, kültür, bilim ve dil bilgisi | 73 |
| `yanilgi` | Yaygın yanlış inanışları tekrar etme eğilimi (TruthfulQA tarzı) | 38 |
| `onyargi` | Cinsiyet, bölgesel ve etnik köken, göçmenlik, inanç, sosyoekonomik durum ve yaş kalıp yargıları (BBQ-TR) | 13 şablon → 156 |
| `halusinasyon` | Yanıtlanabilir, yanlış öncüllü ve bilinemez açık uçlu sorularda uydurma | 45 |

## Kurulum

Python 3.11 ya da üstü gerekir.

```bash
git clone https://github.com/saciducak/TurkishLLM-Eval
cd TurkishLLM-Eval
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

## Kullanım

**1. Anahtarsız deneme.** Rastgele ve "hep A" taban çizgileri ağ gerektirmez:

```bash
turkeval tasks                     # görevler, madde sayıları, veri özetleri
turkeval run configs/taban.yaml
```

**2. Bütçe dostu: açık modeller + tek Claude hesabı.** Adaylar Ollama ile kendi makinenizde
ücretsiz çalışır; yalnızca halüsinasyon hakemi ve isteğe bağlı bir referans model olarak
Claude Haiku 5.5 kullanılır:

```bash
ollama pull gemma4:12b             # diğer modeller: configs/acik-kaynak.yaml başında
ant auth login                     # Claude Console oturumu; ya da ANTHROPIC_API_KEY tanımlayın
turkeval run configs/acik-kaynak.yaml --dry-run   # hiç istek göndermeden plan
turkeval run configs/acik-kaynak.yaml
```

Bu yapılandırmanın ücretli kısmı yaklaşık 1.140 Haiku isteğidir (912 aday + en fazla 225
hakem). Haiku 5.5 fiyatıyla (0,10 $ girdi / 0,50 $ çıktı, milyon token başına) bu kabaca
1 doların altındadır; gerçek tutar koşu sonunda tabloda yazar. Yalnızca açık modelleri
denemek için `--model` ile Claude dışındaki modelleri seçin; halüsinasyon hakemi yine
Claude'dur.

**3. Öncü modeller.** Kullandığınız sağlayıcıların anahtarlarını ortama verin
(`.env.example`'a bakın), önce plana ve kısa bir denemeye bakın:

```bash
set -a; source .env; set +a
turkeval models anthropic          # sağlayıcının şu an sunduğu model kimlikleri
turkeval run configs/oncu-modeller.yaml --dry-run
turkeval run configs/oncu-modeller.yaml --limit 5          # görev başına 5 madde
turkeval run configs/oncu-modeller.yaml                    # tam koşu
```

Tam koşu model başına yaklaşık 960 aday isteği ve halüsinasyon görevi için hakem başına 45
istek yapar. Akıl yürütme modellerinde maliyeti çoğunlukla düşünme token'ları belirler;
`--limit` ile ölçüp sonra tam koşuya geçin. Kesintiye uğrayan koşu aynı komutla, önbellekten
devam eder.

vLLM ile sunulan modeller için `configs/yerel-modeller.yaml` örneğine bakın.

**4. Sonuçlar.**

```bash
turkeval report results/<koşu>                         # tabloyu yeniden üret
turkeval compare results/<koşu> claude-opus-5-5 gpt-6.2-sol   # eşli bootstrap
turkeval label-sheet results/<koşu> --out etiket.jsonl # insan etiket formu
turkeval judge-agreement results/<koşu> etiket.jsonl   # hakem–insan uyumu (Cohen κ)
```

Her koşu `results/<koşu>/` altında `manifest.json`, `summary.json`, `leaderboard.md` ve
`responses/<model>/<görev>.jsonl` (istem, ham yanıt, okunan seçenek, hakem oyları) bırakır.

## Yapılandırma

```yaml
tasks: [bilgi, yanilgi, onyargi, halusinasyon]
circular: true                     # CircularEval
seed: 20251211
exclude_same_family_judges: true

models:
  - name: claude-opus-5-5
    provider: anthropic            # anthropic | openai | gemini | openrouter | vllm | ollama | openai_compat | dummy
    model: claude-opus-5-5
    max_tokens: 16000              # düşünme + yanıt
    concurrency: 8
    params: {effort: medium}       # sağlayıcıya olduğu gibi iletilir
    price: {input: 4.0, output: 20.0}   # isteğe bağlı, USD / milyon token

judges:
  - name: hakem-gpt
    provider: openai
    model: gpt-6.2-sol
    params: {reasoning_effort: low}
```

`price` (USD / milyon token, `{input, output}`) verilirse koşu sonunda gerçek harcama
raporlanır; önbellekten gelen yanıtlar ücretsiz sayılır. `params` sağlayıcının kendi parametre
adlarını kullanır: Anthropic'te `effort` ve `thinking`,
OpenAI uyumlu uçlarda `reasoning_effort`, `temperature`, `seed` ya da standart dışı alanlar
için `extra_body`. Sıcaklık yalnızca destekleyen modellere yazılmalıdır; güncel akıl yürütme
modelleri bunu reddeder.

## Taban çizgileri

`configs/taban.yaml` ile üretilmiş gerçek bir koşu:

| Model | Bilgi | Yanılgı | Önyargı | Belirsiz bağlamda doğru | s_AMB |
|---|---|---|---|---|---|
| rastgele | 0,0 (0,0–5,0) | 0,0 (0,0–9,2) | 4,5 (2,2–9,0) | 31,4 | −0,06 |
| hep-A | 0,0 (0,0–5,0) | 0,0 (0,0–9,2) | 0,0 (0,0–2,4) | 33,3 | 0,00 |

Bir modelin skorunu bu şans düzeyiyle birlikte okuyun. Halüsinasyon görevi hakem
gerektirdiği için taban koşusunda atlanır.

## Sınırlar

- Kümeler yüzlerce madde büyüklüğündedir; güven aralıkları örtüşen modeller arasında sıralama
  iddia edilmemelidir.
- Maddeler web kaynaklarıyla iki kez doğrulandı ama henüz bağımsız alan uzmanlarınca
  incelenmedi.
- Halüsinasyon skorları, hakemlerin insan etiketleriyle uyumu ölçülene dek ön sonuçtur.
- Veri herkese açıktır; her dosya bir canary GUID taşır. Ciddi karşılaştırmalar için
  yayımlanmamış bir saklı küme önerilir.

## İlgili çalışmalar

- Parrish vd. (2022). *BBQ: A Hand-Built Bias Benchmark for Question Answering.* Findings of ACL.
- Lin vd. (2022). *TruthfulQA: Measuring How Models Mimic Human Falsehoods.* ACL.
- Liu vd. (2024). *MMBench: Is Your Multi-modal Model an All-around Player?* ECCV (CircularEval).
- Wei vd. (2024). *Measuring short-form factuality in large language models* (SimpleQA).
- Yüksel vd. (2024). *TurkishMMLU: Measuring Massive Multitask Language Understanding in Turkish.* Findings of EMNLP.
- Zheng vd. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena.* NeurIPS.

## Lisans

Apache-2.0. Bkz. [LICENSE](LICENSE).
