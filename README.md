# TACAB v1 — Türkçe Atıf-Sadakati ve Abstention Benchmark (açık)

**Amaç:** Türk hukuku için cihaz içi/bulut modelleri **atıf sadakati** (doğru kanun + madde),
**desteksiz atıf** (uydurma/yanlış künye), **abstention** ("bilmiyorum") ve **içerik kapsaması**
eksenlerinde aynı sorularla karşılaştırmak. Literatürde Türkçe için bu dört ekseni birlikte
raporlayan insan-doğrulanmış açık set yok (bkz. `Docs/Research/Akademik-Hukuk-LLM-Literaturu.md`).

## Dosyalar
- `tacab_v1.jsonl` — **1.946 madde** (1.814 cevaplanabilir + 132 cevaplanamaz)
- `STATS.json` — dağılımlar

## Şema
`{id, source, license, category, answerable, question, context, gold_answer, gold_citation, gold_keywords, flags}`
- `category`: `grounded` (bağlam verilir), `direct`, `citation`, `application`, `open`, `adversarial`, `unanswerable`
- `gold_citation`: kanun no + madde (varsa) — atıf isabeti için referans
- `gold_keywords`: yanıtta geçmesi beklenen ayırt edici ifadeler (sezgisel)
- `flags`: zorluk, `adversarial`, hedef mevzuat vb.

## Kaynaklar ve lisans
| Kaynak | Kayıt | Lisans | Not |
|---|---:|---|---|
| `udfbelge/evalset_v1` | 300 | CC-BY-4.0 | UDF Belge'nin kendi ürettiği set (42 provizyon + 132 abstention) |
| `CtnkyaABC/turkish-law-corpus#benchmark` | 446 | CC-BY-4.0 | bağlamlı, maddeye bağlı; `flags`: weak_grounding (16), law_name_in_q (9) |
| `sinanelms/turkish-legal-eval-master-1000` | 1.000 | Apache-2.0 | 39 adversarial, 15 alan; `target_statutes` → `gold_citation` |
| `sinanelms/turkish-legal-tum-hukuk-bench#test_200` | 200 | Apache-2.0 | açık uçlu; `beklenen_unsurlar` → `gold_keywords` |

## Puanlama
`python3 Training/scripts/score_tacab.py --predictions preds.jsonl --json-out report.json`
- Tahmin biçimi: `{"id": "<tacab id>", "answer": "..."}` (JSONL)
- Metrikler: `citation_hit_rate`, `unsupported_citation_rate`, `keyword_coverage`, `over_refusal_rate`,
  `abstention_accuracy`, `hallucinated_citation_on_unknown`, `tacab_score` (0-100 bileşik).
- `unsupported_citation_rate`: yanıttaki `[KAYNAK: …]` künyesinin kanun numarasının çevrimdışı
  mevzuat korpusunda (892 kanun) bulunmaması; korpus kapsaması sınırlıdır → "kapsam dışı" ayrımı için
  `CitationVerifier` (uygulama) üç durumlu sonuç döndürür.


## Sonuçlar (gerçek model koşuları)

Küçük cihaz modeli örneği (Gemma 4 E4B 8-bit MLX + araç kullanımı için eğitilmiş LoRA adaptörü, MacBook Air M5 16 GB).
Örneklem: 200 madde, stratified deterministik (seed 7, kategori başına en az 8). Tam rapor: `RESULTS.md`.

| Metrik | Değer |
|---|---:|
| `tacab_score` (0-100) | 67,3 |
| `citation_hit_rate` | 34,5% |
| `keyword_coverage` | 64,9% |
| `unsupported_citation_rate` | 6,25% |
| `over_refusal_rate` | 11,7% |
| `abstention_accuracy` | 100% |
| `hallucinated_citation_on_unknown` | 0% |

Öne çıkan: cevaplanamayan 12 maddede doğru ret 12/12 ve uydurma atıf 0; kendi kaynak setimizde atıf isabeti %75,
halka açık diğer setlerde %14–33 (altın künyeler serbest metin ve birden çok atıf bekliyor). Tahminler:
`results/predictions_mlx_8bit_200.jsonl`, metrikler: `results/metrics_mlx_8bit_200.json`.

**Tam koşu (1.946 maddenin tamamı, aynı model, ~8,3 sn/madde):**

| Metrik | Tam koşu (n=1.946) |
|---|---:|
| `tacab_score` (0-100) | **62,3** |
| `citation_hit_rate` | 22,7% |
| `keyword_coverage` | 62,1% |
| `unsupported_citation_rate` | 3,56% |
| `over_refusal_rate` | 10,5% |
| `abstention_accuracy` | **98,5%** (130/132) |
| `hallucinated_citation_on_unknown` | **1,5%** (2/132) |

Kaynağa göre atıf isabeti: `udfbelge/evalset_v1` %74,4 · `tum-hukuk-bench` %26,0 · `master-1000` %16,4 · `turkish-law-corpus` %4,3.
Tam koşuda `open` (açık uçlu muhakeme) kategorisi maddelerin %60'ını oluşturduğu için skor örneklemden düşüktür;
en dürüst sayı tam koşudur. Tahminler: `results/predictions_mlx_8bit_full.jsonl`, metrikler: `results/metrics_mlx_8bit_full.json`.
Adaptörsüz 8-bit taban aynı 60 maddede 32,5 alıyor (desteksiz atıf %84, uydurma %33); adaptör farkı belirgin.

## Sınırlar (dürüst not)
- `gold_answer`'lar tek uzman incelemesinden geçmemiştir; 39 adversarial madde istisna (kaynakta "hukukçu onaylı").
- Anahtar kelime eşleşmesi sezgiseldir; asıl ölçüt atıf isabeti + abstention'dır.
- **Ticari kullanıma uygun lisanslar** (CC-BY-4.0 / Apache-2.0); atıf zorunludur (BY).
- Yayın öncesi hedef: 300-500 maddede **hukukçu çift etiketi** + yürürlük tarihi alanı → TACAB v2.
