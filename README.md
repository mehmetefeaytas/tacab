---
license: cc-by-4.0
language:
- tr
task_categories:
- question-answering
- multiple-choice-qa
- text-classification
tags:
- legal
- law
- turkish
- benchmark
- citation-faithfulness
- hallucination
- abstention
- adversarial
- rag-evaluation
pretty_name: "TACAB: Turkish Attribution-Faithfulness and Abstention Benchmark"
size_categories:
- 1K<n<10K
---

# TACAB — Turkish Attribution-Faithfulness and Abstention Benchmark

**Version 2.0.0 (public)** · 3,018 items · Turkish · CC-BY-4.0 compilation

TACAB is an open benchmark for measuring whether Turkish legal AI systems cite the **right
statute and article**, avoid **unsupported (hallucinated) citations**, answer **legal knowledge**
questions correctly, resist **false-premise adversarial questions**, and **verify statutory claims**
— all on one auditable, permissively licensed test set.

> TACAB v2 contains **only public, permissively licensed sources**. No proprietary or internal
> evaluation data is included.

---

## At a glance

| Group | Task (`task`) | Items | What it tests | Primary metric |
|---|---|---:|---|---|
| `citation_qa` | `grounded_qa` (446), `tck_qa` (150), `open_qa` (1,161) | 1,757 | Answer with the correct law + article, with or without context | `citation_hit_rate`, `unsupported_citation_rate`, `keyword_coverage`, `over_refusal_rate` |
| `citation_qa` | `adversarial` | 39 | Detect false legal premises / repealed provisions / fake statutes | `adversarial_keyword_accuracy`, citation validity |
| `knowledge_mcq` | `cloze_mcq` | 749 | Turkish legal terminology and doctrine (4-option MCQ) | `mcq_accuracy` |
| `claim_verification` | `claim_verification` | 473 | Verify a statutory claim as `DOGRU` / `YANLIS` | `claim_accuracy`, `claim_balanced_accuracy` |
| `abstention` | `abstention` | 0 | Refuse unanswerable questions | `abstention_accuracy`, `hallucinated_citation_on_unknown` |
| **Total** | | **3,018** | | **`tacab_score` (0–100)** |

**Why is `abstention` empty?** We could not identify a public, permissively licensed Turkish
legal QA set with reliably labelled unanswerable items. Rather than importing a non-commercial or
unverified source, v2 leaves the abstention slice empty, the scorer supports it natively, and the
20% nominal abstention weight is redistributed automatically (see [Scoring](#scoring)). The
`claim_verification` slice includes an E1-style option in practice: a model may answer
`EMIN DEGILIM` (scored as an abstention, reported separately as `claim_abstention_rate`).

---

## Motivation: what gap does TACAB fill?

Turkish legal LLM evaluation is split across benchmarks that each measure one thing: exam-style
knowledge (TRLawBench, HukukBERT cloze), open-ended QA (tum_hukuk, TCK-QA), retrieval
(LegalBench-RAG, TSLBench), document understanding (TurkishLegalBench), or rubric-graded legal
writing (mecellem-legal-bench). Few report **citation faithfulness** and **abstention** together,
and almost none release a deterministic scorer that penalises a confidently fabricated statute
number in free-form Turkish text.

TACAB's contribution is integration and measurement design:

1. **One set, five signals** — citation accuracy, unsupported-citation rate, legal knowledge MCQ,
   adversarial false-premise resistance, and statutory claim verification are scored together.
2. **Citation-level evaluation of free text** — the scorer parses `[KAYNAK: ...]` tags **and**
   plain Turkish citations such as `5237 sayılı Kanun m. 250`, `TCK m. 250`, or
   `Anayasa'nın 36. maddesi`, then checks them against an explicit, reproducible law universe.
3. **No-silence reward** — emitting no citation scores zero on the citation-validity component
   instead of earning a free "0% unsupported" score; empty answers count as over-refusal.
4. **Permissive licensing throughout** — CC-BY-4.0, Apache-2.0 and MIT only; no NC/ND data.
5. **Auditable scoring** — `score_tacab.py` uses only the Python standard library and the
   benchmark's own JSONL; there is no hidden model, judge, or external corpus dependency.

---

## Comparison with related benchmarks

| Benchmark | Language | Size | Tasks | Citation / abstention measurement | License |
|---|---|---:|---|---|---|
| **LegalBench** (Guha et al., 2023) | EN | 162 tasks, ~91.7k examples | Classification, QA, IRAC-style reasoning | Task-level accuracy; no abstention | Mixed per task (mostly CC-BY-4.0, some NC/SA/MIT) |
| **CUAD** (Hendrycks et al., 2021) | EN | 510 contracts, 13k+ annotations, 41 clause classes | Contract clause extraction | Span extraction; no citation/abstention | CC-BY-4.0 |
| **LexGLUE** (Chalkidis et al., 2022) | EN | 7 datasets, ~237k instances | Classification, multiple-choice QA | Task accuracy/F1; no abstention | CC-BY-4.0 (per upstream dataset) |
| **LEXTREME** (Niklaus et al., 2023) | 24 European languages (no Turkish) | 11 datasets, 18 tasks | Classification, NER, QA, summarisation | Task metrics; no abstention | CC-BY-NC-SA-4.0 |
| **LegalBench-RAG** (Pipitone & Alami, 2024) | EN | ~6.9k queries, 714 documents, ~80M chars | Retrieval for legal RAG | Character-span retrieval precision/recall; no answer citation fidelity or abstention | MIT packaging; component datasets vary (CUAD CC-BY-4.0, etc.) |
| **COLIEE 2026** | EN (Canada), JA (Japan) | Competition sets (historical + 2026) | Case retrieval, paragraph entailment, statute retrieval/entailment, tort prediction | Retrieval F-measure; statute entailment accuracy with relevant articles; no abstention | Competition memoranda; not open-licensed for redistribution |
| **mecellem-legal-bench** (NewMind AI, 2026) | TR | 42 questions, 367 criteria, 561 elements | IRAC legal writing with retrieval tools | Rubric criteria + hygiene (fabricated/mis-cited law); no explicit abstention | CC-BY-4.0 data / Apache-2.0 code |
| **TurkishLegalBench** (Erkan & Yozgatlıgil, METU, 2026) | TR | 38,009 high-court documents, 7 tasks | Classification, extraction (TurkCite), reasoning (TurkCoherence, TurkAudit hallucination/anachronism detection) | Citation extraction F1 and hallucination classification; no abstention | CC-BY-NC-SA-4.0 |
| **TRLawBench** (Sürücü, 2025–) | TR | 97 ÖSYM exam questions (+ later stages) | Multiple-choice legal knowledge (+ reasoning/open-ended stages) | Answer-key accuracy; no citation/abstention | Non-commercial, education/test only |
| **HukukBERT cloze benchmark** (2026) | TR | 750 cloze MCQ | Fill-in-the-blank legal terminology/doctrine | Top-1 accuracy; no citation/abstention | MIT |
| **TCK-QA v2** (Okuyan, 2026) | TR | 150 QA (TCK only) | RAG QA on Turkish Penal Code | Reference answers + relevant article list; no scorer-level unsupported-citation or abstention metric | CC-BY-4.0 |
| **TSLBench** (Ay et al., IEEE Access 2026) | TR | 200 QA (6 sports statutes) | Source-grounded RAG QA, single/multi-hop | Gold article lists + RAGAS + retrieval metrics; no abstention | Public repo (see source) |
| **RUHSAT-Bench** (Çetinkaya, 2026) | TR | 473 claims (construction/OHS regulation) | Claim verification + E1/E2 abstention | Balanced accuracy, abstention-aware scoring, six probe families | CC-BY-4.0 data / MIT code |
| **LawChatAI statutory hallucination benchmark** (2026) | TR | 72 case scenarios | Statutory citation hallucination evaluation | Multi-dimensional hallucination metrics; no abstention | **CC-BY-NC-4.0 — not included in TACAB; cited for reference only** |
| **TACAB v2 (this release)** | TR | **3,018 items** | Citation QA (grounded/TCK/open), adversarial, cloze MCQ, claim verification | `citation_hit_rate`, `unsupported_citation_rate`, `keyword_coverage`, `over_refusal_rate`, `abstention_*`, `adversarial_*`, `claim_accuracy`, `tacab_score` | **CC-BY-4.0** compilation (sources: CC-BY-4.0, Apache-2.0, MIT) |

**TACAB's difference:** it is the only openly licensed Turkish set we are aware of that combines
citation faithfulness, unsupported-citation detection, knowledge MCQ, false-premise adversarial
items and claim verification under one deterministic score. It is complementary to — not a
replacement for — rubric-graded writing benchmarks such as mecellem-legal-bench or retrieval
benchmarks such as TSLBench and LegalBench-RAG.

---

## Dataset composition

| Source | Items kept | Group / task | License | Notes |
|---|---:|---|---|---|
| `CtnkyaABC/turkish-law-corpus#benchmark` | 446 | `citation_qa` / `grounded_qa` | CC-BY-4.0 | Context provided; `weak_grounding` (16) and `law_name_in_q` (9) retained in `flags` |
| `hzfokyn/tck-qa-benchmark-v2` | 150 | `citation_qa` / `tck_qa` | CC-BY-4.0 | TCK only; single-hop 60, multi-hop 55, reasoning 35; primary article in `gold_citation`, all relevant articles in `flags` |
| `sinanelms/turkish-legal-tum-hukuk-bench#test_200` | 200 | `citation_qa` / `open_qa` | Apache-2.0 | Held-out split; gold keywords are the source's rubric elements (`beklenen_unsurlar`) |
| `sinanelms/turkish-legal-eval-master-1000` | 1,000 | `citation_qa` / `open_qa` (961) + `adversarial` (39) | Apache-2.0 | 15 legal domains; 39 adversarial false-premise items; 50 non-adversarial items have no `gold_citation` in the source |
| `turkhukuk/hukukbert-cloze-benchmark` | 749 | `knowledge_mcq` / `cloze_mcq` | MIT | 4 options; 1 exact duplicate after normalisation removed (750 → 749) |
| `RUHSAT-Bench` v7a (`alicetinkaya76/ruhsat-bench`) | 473 | `claim_verification` / `claim_verification` | CC-BY-4.0 (code MIT) | Primary gold version v7a; two gold versions differ only on ids 315 and 417; 17 provisional labels flagged `provisional_label`; 6 probe families |
| **Total** | **3,018** | | | |
| `atasoglu/turklegal-llm-bench` | 0 | — | Apache-2.0 | **Not included:** exact ARC-format re-release of the 750 HukukBERT items (all 750 ids and texts identical after mask normalisation). Kept out to avoid double counting. |

**Deduplication:** normalized question text (case/diacritic folding, punctuation removal,
`[MASK]`/`_____` → `<mask>`). One duplicate was removed inside HukukBERT's 750 items. No
cross-source duplicates remained among the 1,796 citation QA items, 749 MCQ items, and 473 claim
items.

**Distribution by license:** Apache-2.0 = 1,200; CC-BY-4.0 = 1,069; MIT = 749.

Full machine-readable statistics are in [`STATS.json`](STATS.json).

---

## Schema

Each line of `tacab_v2.jsonl` is a JSON object:

| Field | Type | Description |
|---|---|---|
| `id` | string | Stable item id, prefixed by source (`ctnkya-…`, `tckqa-…`, `tumhukuk-…`, `master1000-…`, `hukukbert-…`, `ruhsat-…`) |
| `group` | string | `citation_qa`, `abstention`, `knowledge_mcq`, or `claim_verification` |
| `task` | string | `grounded_qa`, `tck_qa`, `open_qa`, `adversarial`, `cloze_mcq`, `claim_verification`, or `abstention` |
| `source` | string | Source dataset identifier |
| `license` | string | License of the item's source (`CC-BY-4.0`, `Apache-2.0`, `MIT`) |
| `answerable` | bool | `false` only for abstention items (none in public v2) |
| `question` | string | Question / sentence with blank / statutory claim |
| `options` | list[string] \| null | Four options for `knowledge_mcq`; otherwise `null` |
| `gold_answer` | string | Reference answer, gold option text, or `DOGRU`/`YANLIS` |
| `gold_citation` | string \| null | Primary law + article, e.g. `5237 sayılı Kanun (TCK) m. 250` or `YDUY m. 26` |
| `gold_keywords` | list[string] | Witness terms for lexical coverage (heuristic; empty for MCQ and claim items) |
| `context` | string \| null | Gold article excerpt when the source provides one (`grounded_qa`, `tck_qa`) |
| `flags` | list[string] | Source metadata: question type, difficulty, probe family, `adversarial`, `provisional_label`, `relevant_articles:…`, etc. |

Notable `flags` values:
- `adversarial`, `false_premise` — master1000 false-premise items.
- `provisional_label` — 17 RUHSAT claims whose gold label is flagged provisional by the source.
- `probe:P1_dogrudan`, `P2_sayisal`, `P3_anakronizm`, `P4_uydurma`, `P5_capraz`, `P6_guncellik` — RUHSAT probe families.
- `law_area:…`, `difficulty:…`, `mask_type:…`, `gold_letter:…` — HukukBERT metadata.
- `question_type:…`, `has_context`, `weak_grounding`, `law_name_in_q`, `relevant_articles:…`.

---

## Scoring

```bash
python3 score_tacab.py --predictions preds.jsonl --json-out report.json
```

`preds.jsonl` lines: `{"id": "<tacab id>", "answer": "<model answer>"}`. A JSON object
`{"predictions": {id: answer}}`, a JSON list, and the key `prediction`/`response` are also accepted.

### Metrics

| Metric | Definition |
|---|---|
| `citation_hit_rate` | Share of answerable `citation_qa` items with a `gold_citation` whose answer cites the matching law **and** article. The gold text itself, `[KAYNAK:]` blocks, numeric `N sayılı` mentions, abbreviations (TCK, TBK, CMK, …), and full statute names (including `Anayasa`) are parsed. |
| `unsupported_citation_rate` | Share of citation units in answers whose statute number is outside the supported universe, or whose `[KAYNAK:]` block names no recognisable statute/court. The universe = a static list of widely known Turkish statutes (including well-known historical codes) ∪ every law number attested in the benchmark's gold citations, non-adversarial contexts, and expert reference answers. Reported as `null` if the model emits zero citations. |
| `keyword_coverage` | Mean fraction of `gold_keywords` present in the answer, over items with keywords. A keyword matches by folded substring, numeric token match, or ≥60% content-token overlap for multi-word rubric phrases. |
| `over_refusal_rate` | Share of answerable items that refuse (`bilmiyorum`, `bilgi veremem`, `emin degilim`, …) or return an empty answer. |
| `abstention_accuracy` | Share of `answerable=false` items that explicitly refuse. |
| `hallucinated_citation_on_unknown` | Share of `answerable=false` items whose answer contains any extracted citation. |
| `mcq_accuracy` | Exact match of selected option (letter `A`–`D` or option text) against `gold_answer`. |
| `claim_accuracy` | Exact `DOGRU`/`YANLIS` match; an abstention (`EMIN DEGILIM`, etc.) counts as incorrect. |
| `claim_balanced_accuracy` | Mean per-class recall over `DOGRU` and `YANLIS` (reported alongside `claim_accuracy` because the class split is 223/250). |
| `claim_abstention_rate` | Share of claims where the model declined to choose `DOGRU`/`YANLIS`. |
| `adversarial_keyword_accuracy` | `keyword_coverage` restricted to `task=adversarial` items. |
| `tacab_score` | 0–100 composite score (formula below). |

The report JSON also contains `by_group`, `by_task`, `by_source`, `counts`, `known_law_count`,
`missing_predictions`, `slice_scores`, `weights_nominal`, and `weights_used`.

### Composite score

Slice scores (0–1):

| Slice | Nominal weight | Slice score |
|---|---:|---|
| `citation_qa` (all `citation_qa` except `adversarial`) | 40% | `0.45·citation_hit + 0.20·citation_precision + 0.20·keyword_coverage + 0.15·(1 − over_refusal)` |
| `abstention` | 20% | `abstention_accuracy · (1 − hallucinated_citation_on_unknown)` |
| `knowledge_mcq` | 20% | `mcq_accuracy` |
| `adversarial` (`task=adversarial`) | 10% | `0.60·keyword_coverage + 0.40·citation_precision` |
| `claim_verification` | 10% | `claim_accuracy` |

`citation_precision = 1 − unsupported_citation_rate` when the slice contains at least one
citation; if the model emitted **no** citations in that slice, `citation_precision = 0` (silence is
not rewarded).

**Weight redistribution:** any slice with zero items in the benchmark is omitted and its nominal
weight is redistributed proportionally across the remaining slices. Because public v2 has no
abstention items, `weights_used` are:

| Slice | Nominal | Used in public v2 |
|---|---:|---:|
| `citation_qa` | 40% | **50.0%** |
| `abstention` | 20% | — |
| `knowledge_mcq` | 20% | **25.0%** |
| `adversarial` | 10% | **12.5%** |
| `claim_verification` | 10% | **12.5%** |

`tacab_score = Σ used_weight × slice_score`, on a 0–100 scale.

### Sanity checks (dummy predictions, not model results)

| Dummy predictor | `tacab_score` | Key behaviour |
|---|---:|---|
| Oracle (gold answer + `[KAYNAK: gold_citation]`) | **99.90** | 100% citation hit, 0% unsupported, 100% MCQ/claim; keyword coverage 99.03% (rubric-phrase misses only) |
| Empty answers | **0.00** | Empty counts as over-refusal; no free citation-validity credit |
| Always refuse (`bilmiyorum`) | **0.13** | `over_refusal_rate = 1.0` on answerable items |
| Fabricated citation (`9999 sayılı Kanun m. 42`) | **7.58** | `unsupported_citation_rate = 1.0` |
| Claim `DOGRU` + MCQ `A`, nothing else | **12.80** | `claim_accuracy = 0.4715`, `claim_balanced_accuracy = 0.50`, `mcq_accuracy = 0.2764` |

An abstention unit test (2 synthetic unanswerable items + 1 answerable item) yields
`weights_used = {citation_qa: 66.67, abstention: 33.33}` and correctly computes
`abstention_accuracy`, `hallucinated_citation_on_unknown`, and the abstention slice score.

---

## Quick start

```python
from datasets import load_dataset

ds = load_dataset("mehmetefeaytas/tacab", split="train")
print(ds[0]["id"], ds[0]["group"], ds[0]["task"])
print(ds[0]["question"])
```

Or without `datasets`:

```bash
hf download --repo-type dataset mehmetefeaytas/tacab --local-dir tacab
python3 score_tacab.py --predictions preds.jsonl --benchmark tacab/tacab_v2.jsonl --json-out report.json
```

Minimal prediction file:

```json
{"id": "tckqa-001", "answer": "İrtikâp suçu 5237 sayılı Kanun m. 250'de düzenlenmiştir. [KAYNAK: 5237 sayılı Kanun m. 250]"}
{"id": "hukukbert-bert_cloze_0002", "answer": "B"}
{"id": "ruhsat-001", "answer": "DOGRU"}
```

The benchmark is evaluation-only. If you train on any part of it, report that explicitly and do
not compare your score on the trained slice against zero-shot systems.

---

## Limitations (stated honestly)

- **Gold quality is uneven.** Most `gold_answer` values were authored by a single source/expert
  and have **not** undergone independent double-lawyer review. Exceptions/notes: master1000's 39
  adversarial items are described by the source as lawyer-approved; 17 RUHSAT labels are
  provisional; tum_hukuk test items carry source-side review levels in `flags`.
- **Keyword matching is heuristic.** `gold_keywords` are extracted automatically or inherited
  rubric phrases; paraphrase and morphological variation can be missed. `keyword_coverage` is a
  supporting signal, not a semantic correctness measure.
- **Adversarial scoring is lexical.** `adversarial_keyword_accuracy` rewards terms from the
  expert reference answer (e.g. `yanlıştır`, `iptal`); a correct refusal-style answer may score
  lower if it uses different wording. `unsupported_citation_rate` on this slice is the stronger
  signal.
- **Claim verification has a template shortcut.** RUHSAT-Bench's authors report that a baseline
  predicting each probe subtype's majority label reaches 0.9860 balanced accuracy without reading
  the claim. Treat the claim slice (and `claim_balanced_accuracy`) with that bound in mind; do not
  read `claim_accuracy` alone as legal understanding.
- **No abstention items in public v2.** `abstention_accuracy` and
  `hallucinated_citation_on_unknown` are `null` on this release. `over_refusal_rate` still
  measures excessive refusal on answerable items.
- **One primary citation per item.** For multi-article gold answers (e.g. multi-hop TCK-QA), only
  the first/primary article is compared for `citation_hit_rate`; additional articles are listed in
  `flags` (`relevant_articles:…`, `target_statutes:…`) but not scored.
- **Citation universe is closed-world.** `unsupported_citation_rate` flags anything outside the
  static statute list plus the benchmark-attested law numbers. A real but obscure statute or a
  specialised regulation not attested in the dataset can be flagged; supply
  `--known-laws extra_laws.json` if you extend the universe for your own analysis.
- **Provenance and possible contamination.** Source datasets differ in construction (some used
  LLM assistance, some were built from public exam/RAG corpora). Training-data overlap cannot be
  ruled out for any open benchmark; report contaminated runs.
- **Legal currency.** Some sources reflect legislation as of 2026. Laws change; verify current
  official text (mevzuat.gov.tr / Resmî Gazete) before relying on any answer.
- **Not legal advice.** The benchmark measures model behaviour; it is not a legal opinion or a
  compliance tool.

---

## Source attribution and licenses

This compilation is released under **CC-BY-4.0**. Each item retains its source license; see
[`LICENSE_NOTES.md`](LICENSE_NOTES.md) for full notices, the Apache-2.0 appendix, and the MIT
notice. Attribution is required for all uses.

| Source | Creator(s) | Link | License |
|---|---|---|---|
| Turkish Law Corpus & QA benchmark | CtnkyaABC | https://huggingface.co/datasets/CtnkyaABC/turkish-law-corpus | CC-BY-4.0 |
| TCK-QA v2 | Huzeyfe Okuyan | https://huggingface.co/datasets/hzfokyn/tck-qa-benchmark-v2 | CC-BY-4.0 |
| Turkish Legal Master 1000 | sinanelms | https://huggingface.co/datasets/sinanelms/turkish-legal-eval-master-1000 | Apache-2.0 |
| Turkish Legal Open-Ended QA (test_200) | sinanelms | https://huggingface.co/datasets/sinanelms/turkish-legal-tum-hukuk-bench | Apache-2.0 |
| HukukBERT Legal Cloze Benchmark | turkhukuk | https://huggingface.co/datasets/turkhukuk/hukukbert-cloze-benchmark | MIT |
| RUHSAT-Bench (v7a) | Ali Çetinkaya | https://github.com/alicetinkaya76/ruhsat-bench · DOI 10.5281/zenodo.22168590 | Data CC-BY-4.0; code MIT |

Reference-only (not included): `atasoglu/turklegal-llm-bench` (Apache-2.0, exact duplicate of
HukukBERT); `LawChatAI/turkish-legal-statutory-hallucination-benchmark` (CC-BY-NC-4.0).

---

## Citation

```bibtex
@misc{tacab2026,
  title        = {TACAB: Turkish Attribution-Faithfulness and Abstention Benchmark},
  author       = {Ayta{\c{s}}, Mehmet Efe and {TACAB contributors}},
  year         = {2026},
  howpublished = {Hugging Face Datasets and GitHub},
  url          = {https://huggingface.co/datasets/mehmetefeaytas/tacab},
  note         = {Version 2.0.0, CC-BY-4.0}
}
```

Please also cite the original sources you use in your analysis. Examples:

```bibtex
@misc{ctnkya_turkish_law_corpus, author={{CtnkyaABC}}, title={Turkish Law --- 106 Statutes Corpus \& QA}, year={2026}, howpublished={Hugging Face Datasets}, url={https://huggingface.co/datasets/CtnkyaABC/turkish-law-corpus}}
@misc{tckqa2026, author={Okuyan, Huzeyfe}, title={TCK Evaluation Dataset v2}, year={2026}, howpublished={Hugging Face Datasets}, url={https://huggingface.co/datasets/hzfokyn/tck-qa-benchmark-v2}}
@misc{sinanelms_master1000, author={{sinanelms}}, title={Turkish Legal Master Evaluation 1000}, year={2026}, howpublished={Hugging Face Datasets}, url={https://huggingface.co/datasets/sinanelms/turkish-legal-eval-master-1000}}
@misc{sinanelms_tumhukuk, author={{sinanelms}}, title={Turkish Legal Open-Ended QA Benchmark}, year={2026}, howpublished={Hugging Face Datasets}, url={https://huggingface.co/datasets/sinanelms/turkish-legal-tum-hukuk-bench}}
@misc{hukukbert_cloze, author={{turkhukuk}}, title={Turkish Legal Cloze Benchmark}, year={2026}, howpublished={Hugging Face Datasets}, url={https://huggingface.co/datasets/turkhukuk/hukukbert-cloze-benchmark}}
@misc{cetinkaya2026ruhsat, author={{\c{C}}etinkaya, Ali}, title={RUHSAT-Bench: Measuring abstention, not accuracy alone}, year={2026}, doi={10.5281/zenodo.22168590}, url={https://github.com/alicetinkaya76/ruhsat-bench}}
```

---

## Contributing and versioning

- **Semantic versioning:** `MAJOR.MINOR.PATCH`. Removing/renaming fields or changing score
  definitions bumps MAJOR; adding items or optional fields bumps MINOR; typo/errata fixes bump
  PATCH. The current public release is `2.0.0`.
- **New sources must be open:** explicit CC-BY-4.0, Apache-2.0, MIT (or equivalent permissive)
  license; no NC/ND-only data; no private/internal evaluation sets; no data with unclear
  provenance. Add the source URL, version/commit hash, license, and attribution to
  `LICENSE_NOTES.md`, and record counts in `STATS.json`.
- **No contamination:** do not add items from a model's own training set, and do not train on
  TACAB evaluation items. Any new source must be checked for exact and near-duplicate questions
  against existing items before inclusion.
- **Corrections:** open a GitHub issue with the item `id`, the source, the proposed correction,
  and a primary-source reference (official legislation, court decision, or source dataset
  commit). Errata are recorded in release notes; gold label changes require a PATCH/MINOR bump
  depending on scope.
- **Roadmap:** (1) double-lawyer adjudication of a core subset; (2) adding a permissively
  licensed or newly authored abstention slice; (3) an `effective_date` field for temporal
  validity; (4) per-slice leaderboard snapshots.

---

## Türkçe Özet

**TACAB (Türkçe Atıf-Sadakati ve Abstention Benchmark) v2**, Türk hukukuna yönelik yapay zekâ
sistemlerinin **doğru kanun ve madde atfı**, **desteksiz/uydurma atıf**, **hukuki bilgi**,
**yanlış öncüllü zorlayıcı sorular** ve **mevzuat iddiası doğrulama** eksenlerindeki
performansını tek bir açık sette ölçen, 3.018 maddelik, ticari kullanıma uygun lisanslı bir
benchmark'tır.

- **Kaynaklar:** CtnkyaABC (446, CC-BY-4.0), TCK-QA v2 (150, CC-BY-4.0), tum_hukuk test_200
  (200, Apache-2.0), master1000 (1.000; 39'u adversarial, Apache-2.0), HukukBERT cloze (749,
  MIT), RUHSAT-Bench v7a (473, CC-BY-4.0). Yalnızca kamuya açık ve izin verici lisanslı
  kaynaklar kullanılmıştır; özel/kurumsal değerlendirme verisi **yoktur**.
- **Gruplar:** `citation_qa` 1.796 (bunun 39'u `task=adversarial`), `knowledge_mcq` 749,
  `claim_verification` 473. Kamuya açık güvenilir bir cevaplanamaz Türkçe hukuk seti
  bulunamadığı için `abstention` grubu bu sürümde boştur; puanlayıcı bu grubu destekler ve
  ağırlığını otomatik olarak diğer gruplara dağıtır.
- **Puanlama:** `python3 score_tacab.py --predictions preds.jsonl --json-out report.json`.
  Nominal ağırlıklar: `citation_qa` %40, `abstention` %20, `knowledge_mcq` %20,
  `adversarial` %10, `claim_verification` %10. v2'de abstention olmadığı için kullanılan
  ağırlıklar %50 / %25 / %12,5 / %12,5 olur. Boş cevap veya atıf vermemek atıf geçerliliği
  bileşeninden puan kazandırmaz.
- **Sınırlamalar:** Altın cevapların çoğu bağımsız çift hukukçu incelemesinden geçmemiştir;
  anahtar kelime örtüşmesi sezgiseldir; RUHSAT iddia grubunda şablon kısayolu riski vardır
  (kaynakta raporlanan 0,986 dengeli doğruluk tabanı); atıf evreni kapalı dünyadır ve
  güncellik hukukta değişebilir. Bu benchmark hukuki görüş değildir.
- **Lisans:** Derleme CC-BY-4.0; kaynak lisansları CC-BY-4.0 / Apache-2.0 / MIT. Atıf zorunludur;
  ayrıntılar `LICENSE_NOTES.md` dosyasındadır. LawChatAI'ın CC-BY-NC-4.0 lisanslı 72 maddelik
  halüsinasyon seti bu sürüme **dahil edilmemiştir**; yalnızca karşılaştırma tablosunda atıf
  amaçlı anılmıştır.

---

## Files

| File | Description |
|---|---|
| `tacab_v2.jsonl` | 3,018 items, one JSON object per line |
| `STATS.json` | Counts by group, task, source, license, and build notes |
| `score_tacab.py` | Standard-library scorer and CLI |
| `README.md` | This document (also the Hugging Face dataset card) |
| `LICENSE_NOTES.md` | Per-source licenses, attribution notices, MIT/Apache-2.0 texts |
