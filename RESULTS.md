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
