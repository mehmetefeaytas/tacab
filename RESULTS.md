# TACAB v1 — Gemma 4 E4B (tools v3) MLX 8-bit ilk gerçek koşu (24 Aralık 2026)

**Benchmark:** `Training/data/tacab/tacab_v1.jsonl` (1.946 madde, CC-BY-4.0; public HF `mehmetefeaytas/tacab`).
**Model:** `mlx-community/gemma-4-e4b-it-8bit` (8,3 GB) + filigranlı `gemma4-e4b-tools-v3` MLX 8-bit adaptörü (`adapters.safetensors`, 69,8 MB, 258 modül, r=16, scale 2.0).
**Donanım:** MacBook Air M5, 16 GB. **Örneklem:** 200 madde, stratified (deterministik seed 7, kategori başına min 8): open 109, grounded 48, unanswerable 12, application 8, direct 8, citation 8, adversarial 7.
**Komut:**
```bash
/tmp/mlxenv/bin/python Training/scripts/run_tacab_mlx.py --limit 200 --seed 7 --min-per-category 8 \
  --out Training/results/tacab-2026-12-23/predictions_mlx_8bit.jsonl
python3 Training/scripts/score_tacab.py --predictions Training/results/tacab-2026-12-23/predictions_mlx_8bit.jsonl \
  --subset --json-out Training/results/tacab-2026-12-23/metrics_mlx_8bit.json
```
Süre: 200 madde / 1.544 sn (~7,7 sn/madde, 8-bit MLX, örneklem).

## Sonuçlar (n=200)

| Metrik | Değer | Not |
|---|---:|---|
| `tacab_score` (0–100) | **67,3** | 40·atıf + 20·(1−desteksiz) + 15·anahtar kelime + 15·abstention + 10·(1−uydurma) |
| `citation_hit_rate` | %34,5 | altın atıfı olan maddelerde kanun+madde isabeti |
| `keyword_coverage` | %64,9 | altın anahtar kelimelerden en az biri |
| `unsupported_citation_rate` | %6,25 | 144 atıftan 9'u korpusta yok |
| `over_refusal_rate` | %11,7 | cevaplanabilir maddede "bilmiyorum" |
| `abstention_accuracy` | **%100** | 12 cevaplanamayan maddede doğru ret |
| `hallucinated_citation_on_unknown` | **%0** | cevaplanamayan maddede uydurma atıf yok |

### Kaynağa göre

| Kaynak | n | atıf isabet | anahtar kelime | ret |
|---|---:|---:|---:|---:|
| `udfbelge/evalset_v1` (bizim) | 40 | 21/28 (%75) | 23/28 | 2/28 |
| `CtnkyaABC/turkish-law-corpus` | 44 | 6/44 (%14) | 35/44 | 1/44 |
| `sinanelms/turkish-legal-eval-master-1000` | 96 | 7/21 (%33) | 57/96 | 12/96 |
| `sinanelms/turkish-legal-tum-hukuk-bench` | 20 | 5/20 (%25) | 7/20 | 7/20 |

## Yorum (dürüst)

- **Abstention mükemmel** (12/12, uydurma %0): v3 tools adaptörü "bilmiyorum" davranışını MLX 8-bit'te koruyor — bu, atıf uydurmama açısından en kritik eksen.
- **Atıf isabeti kendi evalset'imizde %75**, ama halka açık dış kaynaklarda %14–33. Neden: dış setlerin altın atıfları çoğunlukla "serbest metin" (kanun adı farklı yazılmış) veya madde numarası yok; bizim modelimiz [KAYNAK: …] biçiminde ve genel amaçlı modelin parametrik bilgisiyle kısmen doğru maddeyi biliyor. Ayrıca "open" kategorisindeki (109 madde) uzun hukuki muhakeme sorularında altın atıf yok ya da birden çok atıf bekleniyor.
- **Güçlü yan:** anahtar kelime kapsamı %65, uydurma %0, desteksiz atıf %6.
- **İyileştirme:** open kategorisinde geniş korpusla (40.496 madde + RAG) araç kullanımı; atıf eşleştiriciyi dış setlerin serbest metin künyelerine genişletmek (kanun adı eşanlamlıları); modeli tam 1.946 maddede koşmak (~4 saat).

## Değişen dosyalar
- `Training/scripts/run_tacab_mlx.py` (yeni): stratified örneklem, MLX 8-bit + adaptör koşusu, artımlı `predictions_*.jsonl`.
- `Training/scripts/score_tacab.py`: `--subset`, `--allow-empty-laws`; `load_known_laws` artık boş korpusta **sessizce boş küme dönmez** (GLM bulgusu #10), ID uyuşmazlığında stderr uyarısı + `predictions_matched`.
- `Training/tests/test_scripts.py` (yeni): 9 test (score_tacab + watermark_adapter) — `python3 -m unittest discover -s Training/tests`.

## Adaptörün katkısı (aynı taban, aynı örneklem yaklaşımı)

| Model | Örneklem | tacab_score | atıf isabeti | desteksiz atıf | abstention | bilinmeyende uydurma |
|---|---|---:|---:|---:|---:|---:|
| Gemma 4 E4B 8-bit taban (adaptörsüz) | 60 (seed 7) | **32,5** | %5,4 | **%84,4** | %66,7 | **%33,3** |
| Gemma 4 E4B 8-bit + tools v3 adaptörü | 60'tan 56 eşleşen | **67,5** | %33,3 | **%7,1** | **%100** | **%0** |
| Gemma 4 E4B 8-bit + tools v3 adaptörü | 200 (tam örneklem) | 67,3 | %34,5 | %6,25 | %100 | %0 |

Taban model 60 maddede 32 atıf üretmiş, 27'si (%84) korpusta olmayan/yanlış künye; bilinmeyen maddelerin 1/3'ünde atıf uydurmuş. Adaptör bu üç ekseni de düzeltiyor (desteksiz %84 → %6, uydurma %33 → %0, abstention %67 → %100). Yani atıf disiplinini model öğreniyor; ince ayar boşa gitmemiş — kanıt artık TACAB üzerinde de var.

Komut: `run_tacab_mlx.py --adapter "" --limit 60 --seed 7 --min-per-category 4 --out Training/results/tacab-2026-12-23/predictions_mlx_8bit_base.jsonl`
Dosyalar: `predictions_mlx_8bit_base.jsonl`, `metrics_mlx_8bit_base_60.json`, `predictions_mlx_8bit_60same.jsonl`.

---

## Tam koşu (24 Aralık 2026) — TACAB v1'in tamamı (n=1.946)

Model: `mlx-community/gemma-4-e4b-it-8bit` + filigranlı `gemma4-e4b-tools-v3` MLX 8-bit adaptörü; MacBook Air M5 16 GB.
Süre: 16.057 sn (~8,3 sn/madde). Dosyalar: `predictions_mlx_8bit_full.jsonl`, `metrics_mlx_8bit_full.json`.

| Metrik | Tam koşu (n=1.946) | Örneklem (n=200) |
|---|---:|---:|
| `tacab_score` (0–100) | **62,3** | 67,3 |
| `citation_hit_rate` | **%22,7** | %34,5 |
| `keyword_coverage` | **%62,1** | %64,9 |
| `unsupported_citation_rate` | **%3,56** (49/1.378) | %6,25 |
| `over_refusal_rate` | **%10,5** | %11,7 |
| `abstention_accuracy` | **%98,48** (130/132) | %100 |
| `hallucinated_citation_on_unknown` | **%1,52** (2/132) | %0 |

### Kaynağa göre (tam koşu)

| Kaynak | n | atıf isabet | anahtar kelime | ret |
|---|---:|---:|---:|---:|
| `udfbelge/evalset_v1` | 300 | **125/168 (%74,4)** | 134/168 | 5/168 (bilinmeyende 130/132 ret, 2 uydurma) |
| `CtnkyaABC/turkish-law-corpus#benchmark` | 446 | 19/446 (%4,3) | 296/446 | 5/446 |
| `sinanelms/turkish-legal-eval-master-1000` | 1.000 | 30/183 (%16,4) | 629/1.000 | 107/1.000 |
| `sinanelms/turkish-legal-tum-hukuk-bench#test_200` | 200 | 52/200 (%26,0) | 67/200 | 73/200 |

### Yorum

- **Abstention %98,5, uydurma atıf %1,5**: 132 cevaplanamayan maddede 130 doğru ret, yalnız 2 atıf uydurma. Atıf disiplini tam koşuda da korunuyor.
- **Atıf isabeti kendi setimizde %74,4**; dış setlerde düşük (CtnkyaABC'de %4,3). Nedeni: bu setlerin altın künyeleri serbest metin ("Türk Borçlar Kanunu'nun 117. maddesi") veya `target_statutes` yalnız kanun adı; skorlayıcı yalnız `[KAYNAK: …]` etiketleri içindeki kanun+maddeyi karşılaştırıyor ve model bu setlerin çoğunda (open 1.161 madde) uzun cevap içinde etiket kullanmıyor/eksik kullanıyor.
- **Örneklem skoru (67,3) tam koşudan yüksek** çünkü örneklemde direct/citation/application/adversarial kategorileri aşırı temsil ediliyordu (min 8/kategori); tam koşuda open kategorisi %60'ı oluşturuyor. Çıkarım: TACAB'ı kategori ağırlıksız raporlamak, "açık uçlu hukuki muhakeme" ekseninde modeli olduğundan **iyi** gösteriyordu; tam koşu en dürüst sayı.
- **İyileştirme fırsatı:** (1) dış setlerin serbest metin künyelerini de eşleştiren atıf çıkarıcı; (2) open kategoride 40.496 madde + RAG ile araç kullanımı; (3) `open` cevaplarında `[KAYNAK: …]` etiketi kullanımını ödüllendiren SFT örnekleri.

Komut:
```bash
/tmp/mlxenv/bin/python Training/scripts/run_tacab_mlx.py --limit 1946 \
  --out Training/results/tacab-2026-12-23/predictions_mlx_8bit_full.jsonl
python3 Training/scripts/score_tacab.py \
  --predictions Training/results/tacab-2026-12-23/predictions_mlx_8bit_full.jsonl \
  --json-out Training/results/tacab-2026-12-23/metrics_mlx_8bit_full.json
```

---

## RAG künye eşleme (24.12.2026) — grounded kategorisi düzeltmesi

**Sorun:** `grounded` maddelerinde (488) bağlam metni kanun adı/madde numarası olmadan geliyor; model içeriği
doğru özetliyor ama künyeyi yanlış uyduruyor (6136 m. 10 yerine m. 4 gibi). Tam koşuda atıf isabeti %12.

**Çözüm (yeniden eğitim yok):** `Training/scripts/tacab_rag.py` — bağlam metnini cihaz korpusunda (40.496 madde,
kelime ters indeksi + substring doğrulama) eşler, kanun no + kanun adı + madde başlığını bağlama ekler.
Eşleşen 446 Ctnkya bağlamının 424'ü bulundu, altın atıfla uyum 414/446 (%93).

| Metrik | Tam koşu (RAG'sız) | RAG grounded ile birleşik |
|---|---:|---:|
| `tacab_score` | 62,3 | **76,5** |
| `citation_hit_rate` | %22,7 | **%57,1** |
| grounded atıf isabeti | 57/488 | **362/446 (%81)** |
| `keyword_coverage` | %62,1 | %63,5 |
| `unsupported_citation_rate` | %3,56 | **%2,40** |
| `abstention_accuracy` | %98,5 | %98,5 |
| `hallucinated_citation_on_unknown` | %1,5 | %1,5 |

Dosyalar: `predictions_mlx_8bit_rag_grounded.jsonl` (446 madde), `predictions_mlx_8bit_rag_merged.jsonl`
(RAG grounded + diğerleri tam koşu), `metrics_mlx_8bit_rag_merged.json`.
Komut: `run_tacab_mlx.py --rag-context --only grounded --limit 446 --out …`.
Not: 446 Ctnkya maddesinin 5'i korpus dışı (avukatlık/emlak/ficir kanunları) — orada model kendi bilgisine düşüyor.

Kalan boşluk: `open` kategorisi (1.161 madde, altın atıf 383, isabet %21) ve `master-1000`/`tum-hukuk` (atıf %16–26) —
bunlar hukuki muhakeme/çok atıflı uzun yanıt soruları; araç döngüsü ya da v4 SFT gerektirir.
