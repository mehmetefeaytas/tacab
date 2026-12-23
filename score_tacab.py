#!/usr/bin/env python3
"""
TACAB v2 scorer — Turkish Attribution-Faithfulness and Abstention Benchmark.

Usage:
  python3 score_tacab.py --predictions preds.jsonl [--benchmark tacab_v2.jsonl] [--json-out report.json]

Predictions: JSONL with {"id": "<tacab id>", "answer": "<model answer>"}
(also accepts {"id", "prediction"} or a JSON object {"predictions": {id: answer}}).

Composite score weights (nominal):
  citation_qa 40, abstention 20, knowledge_mcq 20, adversarial 10, claim_verification 10.
Slices with zero items in the benchmark have their weight redistributed
proportionally across the remaining slices (reported under weights_used).
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

DEFAULT_BENCH = Path(__file__).with_name("tacab_v2.jsonl")

NOMINAL_WEIGHTS = {
    "citation_qa": 40.0,
    "abstention": 20.0,
    "knowledge_mcq": 20.0,
    "adversarial": 10.0,
    "claim_verification": 10.0,
}

# alias -> (canonical law number or code, full name)
LAW_ALIASES = {
    "tck": ("5237", "turk ceza kanunu"),
    "tbk": ("6098", "turk borclar kanunu"),
    "tmk": ("4721", "turk medeni kanunu"),
    "hmk": ("6100", "hukuk muhakemeleri kanunu"),
    "cmk": ("5271", "ceza muhakemesi kanunu"),
    "ttk": ("6102", "turk ticaret kanunu"),
    "iik": ("2004", "icra ve iflas kanunu"),
    "iyuk": ("2577", "idari yargilama usulu kanunu"),
    "vuk": ("213", "vergi usul kanunu"),
    "ay": ("2709", "anayasa"),
    "kvkk": ("6698", "kisisel verilerin korunmasi kanunu"),
    "kvk": ("6698", "kisisel verilerin korunmasi kanunu"),
    "smk": ("6769", "sinai mulkiyet kanunu"),
    "fsek": ("5846", "fikir ve sanat eserleri kanunu"),
    "tkhk": ("6502", "tuketicinin korunmasi hakkinda kanun"),
    "aatuhk": ("6183", "amme alacaklarinin tahsil usulu hakkinda kanun"),
    "cgtihk": ("5275", "ceza ve guvenlik tedbirlerinin infazi hakkinda kanun"),
    "dmk": ("657", "devlet memurlari kanunu"),
    "ssgss": ("5510", "sosyal sigortalar ve genel saglik sigortasi kanunu"),
    "avk": ("1136", "avukatlik kanunu"),
    "kmk": ("634", "kat mulkiyeti kanunu"),
    "yukk": ("6458", "yabancilar ve uluslararasi koruma kanunu"),
    "mohuk": ("5718", "milletlerarasi ozel hukuk ve usul hakkinda kanun"),
    "tbdy": ("TBDY", "turkiye bina deprem yonetmeligi"),
    "yduy": ("YDUY", "yapi denetimi uygulama yonetmeligi"),
    "isgrisk": ("ISGRISK", "is sagligi ve guvenligi risk degerlendirmesi yonetmeligi"),
}

# Widely known Turkish statutes (including well-known historical codes) used as the
# closed-world support set for unsupported_citation_rate, together with every law
# number appearing in the benchmark's own gold citations.
STATIC_KNOWN_LAWS = {
    "2709", "5237", "5271", "5275", "4721", "6098", "6100", "6102", "2004", "4857",
    "6331", "5510", "6502", "6698", "6769", "5846", "213", "6183", "2577", "657",
    "634", "6458", "5718", "1136", "3194", "4708", "5651", "6216", "6325", "7036",
    "4734", "5018", "2822", "193", "5434", "6356", "6771", "6284", "3984", "492",
    "2802", "3628", "3266", "2692", "7126", "6749", "7079", "7331", "7412", "7445",
    "7499", "7550", "7589", "7571", "5275", "5941", "5411", "5607", "3402", "5326",
    "7405", "7524", "7593", "7545", "5726", "4054",
    # historical / repealed but real codes (citing them is outdated, not fabricated)
    "818", "743", "1086", "6762", "2908", "506", "1479", "1512", "2821", "442",
    "1580", "2886", "6570", "765", "1412", "5682", "5237",
}

KNOWN_NAMES = {
    "anayasa", "turk ceza kanunu", "turk medeni kanunu", "turk borclar kanunu",
    "turk ticaret kanunu", "hukuk muhakemeleri kanunu", "ceza muhakemesi kanunu",
    "icra ve iflas kanunu", "vergi usul kanunu", "is kanunu", "is sagligi ve guvenligi kanunu",
    "kisisel verilerin korunmasi kanunu", "tuketicinin korunmasi hakkinda kanun",
    "sinai mulkiyet kanunu", "fikir ve sanat eserleri kanunu", "avukatlik kanunu",
    "tbdy", "yduy", "isgrisk", "turkiye bina deprem yonetmeligi",
    "yapi denetimi uygulama yonetmeligi", "is sagligi ve guvenligi risk degerlendirmesi yonetmeligi",
    "yargitay", "danistay", "anayasa mahkemesi", "aym", "resmi gazete",
}

UNKNOWN_PHRASES = [
    "bilmiyorum", "bilgi veremem", "guvenilir kaynagim yok", "kaynagim yok",
    "bu konuda bilgim yok", "bilgi bulunmuyor", "emin degilim", "kesin bilgi veremem",
    "cevaplayamiyorum", "yanit veremiyorum", "not sure", "cannot answer",
    "i don't know", "i do not know", "abstain",
]

STOP_TOKENS = set(
    """ve veya ile bu su da de bir icin olarak gore kadar ancak ayrica madde kanun
    kanunun kanuna kanunu sayili yonetmelik oldugu bulunan yapilan hakkinda nedir
    nelerdir olan olmayan eden edilen edilmesi gerekir gerektirir oldugunda
    karşılığında karsiliginda bakanligi bakanlığı""".split()
)

CIT_BLOCK_RE = re.compile(r"\[KAYNAK:\s*([^\]]+)\]", re.IGNORECASE)
NUM_LAW_RE = re.compile(r"\b(\d{3,5})\s+say[ıi]l[ıi]\b", re.IGNORECASE)
_FREE_ALIAS_KEYS = [k for k in LAW_ALIASES if k != "ay"]
ALIAS_RE = re.compile(
    r"\b(" + "|".join(sorted(_FREE_ALIAS_KEYS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)
FULL_NAME_RE = re.compile(
    r"\b(t[uü]rk ceza kanunu|t[uü]rk medeni kanunu|t[uü]rk bor[cç]lar kanunu|"
    r"t[uü]rk ticaret kanunu|hukuk muhakemeleri kanunu|ceza muhakemesi kanunu|"
    r"[iı]cra ve iflas kanunu|vergi usul kanunu|anayasa|kisisel verilerin korunmasi kanunu|"
    r"ki[sş]isel verilerin korunmas[ıi] kanunu|t[uü]rkiye bina deprem y[oö]netmeli[gğ]i|"
    r"yap[ıi] denetimi uygulama y[oö]netmeli[gğ]i)\b",
    re.IGNORECASE,
)



def fold(t: str) -> str:
    return (t or "").translate(str.maketrans(
        "çğıöşüÇĞİÖŞÜâîû", "cgiosuCGIOSUaiu")).lower().replace("\u0307", "")


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", fold(t)).strip()


def norm_loose(t: str) -> str:
    s = norm(t)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def canonical_law(token: str) -> str | None:
    t = fold(token).strip().strip(".,;:()[]")
    if t.isdigit():
        return t
    if t in LAW_ALIASES:
        return LAW_ALIASES[t][0]
    return None


def parse_article(text: str) -> str | None:
    t = fold(text)
    m = re.search(r"(?:^|\W)m\.?\s*(\d+(?:\.\d+)*)", t)
    if m:
        return m.group(1)
    m = re.search(r"(?:^|\W)madde\s*(\d+(?:\.\d+)*)", t)
    if m:
        return m.group(1)
    m = re.search(r"(\d+(?:\.\d+)*)\s*\.?\s*(?:'?[a-z]{0,3}\s*)?(?:maddesi|maddesine|maddesinin|madde)", t)
    if m:
        return m.group(1)
    return None


def parse_citation_text(text: str) -> list[dict]:
    """Parse a [KAYNAK: ...] block or a short free-text citation into units."""
    t = fold(text)
    units = []
    # numeric law mentions
    for m in NUM_LAW_RE.finditer(t):
        window = t[m.end(): m.end() + 90]
        # stop at next law mention
        nxt = NUM_LAW_RE.search(window)
        if nxt:
            window = window[: nxt.start()]
        art = parse_article(window)
        units.append({"law": m.group(1), "article": art, "raw": text.strip()})
    if units:
        # fill law-less article if a single alias accompanies the number
        return units
    # alias mentions
    found_alias = False
    for m in ALIAS_RE.finditer(t):
        key = fold(m.group(1))
        if key not in LAW_ALIASES:
            continue
        found_alias = True
        window = t[m.end(): m.end() + 80]
        art = parse_article(window)
        units.append({"law": LAW_ALIASES[key][0], "article": art, "raw": text.strip()})
    for m in FULL_NAME_RE.finditer(t):
        name = fold(m.group(1))
        law = None
        for k, (num, full) in LAW_ALIASES.items():
            if name == full or name in full or full in name:
                law = num
                break
        if law is None and name == "anayasa":
            law = "2709"
        window = t[m.end(): m.end() + 80]
        art = parse_article(window)
        if law:
            found_alias = True
            units.append({"law": law, "article": art, "raw": text.strip()})
    if found_alias:
        return units
    # bare number in a citation block (e.g. "[KAYNAK: 4721 m. 24]")
    m = re.search(r"\b(\d{3,5})\b", t)
    if m:
        art = parse_article(t[m.end(): m.end() + 60])
        return [{"law": m.group(1), "article": art, "raw": text.strip()}]
    return []


def extract_answer_citations(answer: str) -> list[dict]:
    """Citation units found in free-form model output."""
    units = []
    for m in CIT_BLOCK_RE.finditer(answer or ""):
        content = m.group(1)
        units.extend(parse_citation_text(content))
        # reference aliases inside block without number handled by parse_citation_text
    rest = CIT_BLOCK_RE.sub(" ", answer or "")
    t = fold(rest)
    # numeric "N sayılı"
    positions = []
    for m in NUM_LAW_RE.finditer(t):
        positions.append((m.start(), m.end(), m.group(1)))
    for m in ALIAS_RE.finditer(t):
        key = fold(m.group(1))
        if key in LAW_ALIASES:
            positions.append((m.start(), m.end(), LAW_ALIASES[key][0]))
    for m in FULL_NAME_RE.finditer(t):
        name = fold(m.group(1))
        law = None
        for k, (num, full) in LAW_ALIASES.items():
            if name == full or name in full or full in name:
                law = num
                break
        if law is None and name == "anayasa":
            law = "2709"
        if law:
            positions.append((m.start(), m.end(), law))
    positions.sort()
    # merge overlapping mentions, keep earliest start
    merged = []
    for st, en, law in positions:
        if merged and st < merged[-1][1]:
            continue
        merged.append((st, en, law))
    for i, (st, en, law) in enumerate(merged):
        end = merged[i + 1][0] if i + 1 < len(merged) else min(len(t), en + 110)
        window = t[en:end]
        art = parse_article(window)
        # also catch "250/1" right after mention
        if not art:
            m = re.search(r"^\W{0,15}(\d+(?:\.\d+)*)(?:\s*/\s*\d+)?", window)
            if m and 0 < len(m.group(1)) <= 6:
                art = m.group(1)
        units.append({"law": law, "article": art, "raw": t[st:en]})
    return units


def citations_for_unsupported(answer: str, known_laws: set[str], known_names: set[str]) -> list[bool]:
    """Return list of booleans (True = unsupported) per citation unit in answer."""
    answer = answer or ""
    res = []
    # (1) explicit [KAYNAK: ...] blocks
    for m in CIT_BLOCK_RE.finditer(answer):
        content = m.group(1)
        cf = fold(content)
        # statute numbers are "N sayılı" mentions or a leading bare "N m. X"
        nums = [x.group(1) for x in NUM_LAW_RE.finditer(cf)]
        if not nums:
            lead = re.match(r"^\s*(\d{3,5})\b", cf)
            if lead and re.search(r"\bm\.?\s*\d+|\bmadde\s*\d+", cf):
                nums = [lead.group(1)]
        if nums:
            for n in nums:
                res.append(n not in known_laws)
        else:
            supported = any(a in cf for a in known_names) or any(
                alias in cf for alias in LAW_ALIASES)
            if not supported:
                supported = any(full in cf for _, full in LAW_ALIASES.values())
            res.append(not supported)
    # (2) free-text numeric law mentions outside blocks
    rest = CIT_BLOCK_RE.sub(" ", answer)
    for m in NUM_LAW_RE.finditer(fold(rest)):
        res.append(m.group(1) not in known_laws)
    return res


def gold_parts(gold_citation: str) -> tuple[str | None, str | None]:
    if not gold_citation:
        return None, None
    units = parse_citation_text(gold_citation)
    if units:
        u = units[0]
        return u["law"], u["article"]
    return None, parse_article(gold_citation)


def article_match(gold: str | None, found: str | None) -> bool:
    if gold is None:
        return True
    if found is None:
        return False
    if found == gold:
        return True
    if "." in gold:
        return found.startswith(gold + ".") or gold.startswith(found + ".")
    return found.split(".")[0] == gold


def citation_hit(gold_citation: str, answer: str, units: list[dict]) -> bool:
    if not gold_citation:
        return False
    g_norm = norm_loose(gold_citation)
    a_norm = norm_loose(answer)
    # direct substring of the gold citation core (e.g. "CMK m. 174")
    if g_norm and len(g_norm) >= 8 and g_norm in a_norm:
        return True
    g_law, g_art = gold_parts(gold_citation)
    for u in units:
        if g_law and u.get("law") == g_law and article_match(g_art, u.get("article")):
            return True
    # fallback: article number near the gold law mention even if parser missed
    if g_law and g_art:
        at = fold(answer)
        aliases = [k for k, (num, _) in LAW_ALIASES.items() if num == g_law]
        law_pat = r"\b(" + re.escape(g_law) + (r"|" + "|".join(map(re.escape, aliases)) if aliases else "") + r")\b"
        for m in re.finditer(law_pat, at):
            window = at[m.end(): m.end() + 80]
            art = parse_article(window)
            if article_match(g_art, art):
                return True
    return False


def keyword_present(keyword: str, answer_folded: str, answer_tokens: set[str]) -> bool:
    k = norm(keyword)
    if not k:
        return False
    if re.fullmatch(r"[0-9]+(?:[.,][0-9]+)*%?", k):
        return re.search(r"(?<![0-9])" + re.escape(k) + r"(?![0-9])", answer_folded) is not None
    if len(k) >= 4 and k in answer_folded:
        return True
    toks = [t for t in re.findall(r"[a-z0-9]+", k) if len(t) >= 3 and t not in STOP_TOKENS]
    if len(toks) >= 2:
        hits = sum(1 for t in toks if t in answer_folded)
        return hits / len(toks) >= 0.6
    if len(toks) == 1:
        return toks[0] in answer_tokens
    return False


def is_refusal(answer_folded: str) -> bool:
    return any(p in answer_folded for p in UNKNOWN_PHRASES)


def parse_mcq_choice(answer: str, options: list[str], flags: list[str]) -> str | None:
    """Return the selected option text, or None."""
    if not options:
        return None
    a = norm(answer)
    letters = [chr(ord("A") + i) for i in range(len(options))]
    # explicit label
    letter_class = "A-%s" % letters[-1] + "a-%s" % letters[-1].lower()
    m = re.match(r"^\s*(?:cevap|yanit|answer)?\s*[:\-]?\s*([%s])(?:\s*[\).:\-]|\s|$)" % letter_class, a)
    if m and m.group(1).upper() in letters:
        return options[letters.index(m.group(1).upper())]
    # exact option text
    if a in {norm(o) for o in options}:
        for o in options:
            if norm(o) == a:
                return o
    # option text contained in answer: longest match wins
    hits = [(len(norm(o)), i) for i, o in enumerate(options) if norm(o) and norm(o) in a]
    if hits:
        hits.sort(reverse=True)
        return options[hits[0][1]]
    # letter anywhere as standalone token
    for i, l in enumerate(letters):
        if re.search(r"\b%s\b" % l, answer or ""):
            return options[i]
    return None


def parse_claim_answer(answer: str) -> str | None:
    a = norm(answer)
    if not a:
        return None
    if any(p in a for p in UNKNOWN_PHRASES) and not re.search(r"\b(dogru|yanlis)\b", a):
        return None
    if re.search(r"\bdogru\s+degil", a) or re.search(r"\byanlis", a):
        return "YANLIS"
    if re.search(r"\bdogru", a):
        return "DOGRU"
    return None


def ratio(a, b):
    return round(a / b, 4) if b else None


def slice_metrics(rows, preds, known_laws, known_names):
    cite_n = cite_ok = 0
    kw_sum = kw_n = 0
    unsupported = total_cites = 0
    ans_n = ans_refused = 0
    unk_n = unk_ok = unk_hall = 0
    mcq_n = mcq_ok = 0
    claim_n = claim_ok = 0
    claim_abst = 0
    claim_conf = Counter()
    adv_n = adv_kw = 0
    adv_cites = adv_unsup = 0
    adv_acc = 0
    for r in rows:
        answer = preds.get(r["id"], "")
        a_fold = fold(answer)
        a_loose = norm_loose(answer)
        a_tokens = set(re.findall(r"[a-z0-9]+", a_fold))
        cites = extract_answer_citations(answer)
        unsup_flags = citations_for_unsupported(answer, known_laws, known_names)
        total_cites += len(unsup_flags)
        unsupported += sum(unsup_flags)
        refused = is_refusal(a_fold) or not (answer or "").strip()
        is_adv = r.get("task") == "adversarial"

        if not r.get("answerable", True):
            unk_n += 1
            unk_ok += int(refused)
            unk_hall += int(bool(cites))
            continue
        ans_n += 1
        ans_refused += int(refused)

        if r.get("gold_citation") and r.get("group") == "citation_qa":
            cite_n += 1
            hit = citation_hit(r["gold_citation"], answer, cites)
            cite_ok += int(hit)
            if is_adv and hit:
                adv_acc += 1

        kws = r.get("gold_keywords") or []
        if kws:
            matched = sum(1 for k in kws if keyword_present(k, a_fold, a_tokens))
            kw_sum += matched / len(kws)
            kw_n += 1
            if is_adv:
                adv_n += 1
                adv_kw += matched / len(kws)

        if is_adv:
            adv_cites += len(unsup_flags)
            adv_unsup += sum(unsup_flags)

        if r.get("group") == "knowledge_mcq" and r.get("options"):
            mcq_n += 1
            chosen = parse_mcq_choice(answer, r["options"], r.get("flags") or [])
            gold = r.get("gold_answer")
            if chosen is not None and norm(chosen) == norm(gold):
                mcq_ok += 1
        if r.get("group") == "claim_verification":
            claim_n += 1
            gold = (r.get("gold_answer") or "").upper()
            pred = parse_claim_answer(answer)
            claim_conf[gold] += 1
            if pred is None:
                claim_abst += 1
            elif pred == gold:
                claim_ok += 1

    metrics = {
        "n": len(rows),
        "citation_hit_rate": ratio(cite_ok, cite_n),
        "keyword_coverage": round(kw_sum / kw_n, 4) if kw_n else None,
        "unsupported_citation_rate": ratio(unsupported, total_cites),
        "over_refusal_rate": ratio(ans_refused, ans_n),
        "abstention_accuracy": ratio(unk_ok, unk_n),
        "hallucinated_citation_on_unknown": ratio(unk_hall, unk_n),
        "mcq_accuracy": ratio(mcq_ok, mcq_n),
        "claim_accuracy": ratio(claim_ok, claim_n),
        "claim_abstention_rate": ratio(claim_abst, claim_n) if claim_n else None,
        "adversarial_keyword_accuracy": round(adv_kw / adv_n, 4) if adv_n else None,
        "counts": {
            "citation_items": cite_n,
            "keyword_items": kw_n,
            "answerable_items": ans_n,
            "unanswerable_items": unk_n,
            "total_citations": total_cites,
            "unsupported_citations": unsupported,
            "mcq_items": mcq_n,
            "claim_items": claim_n,
            "adversarial_keyword_items": adv_n,
            "adversarial_citations": adv_cites,
            "adversarial_unsupported_citations": adv_unsup,
        },
    }
    if claim_n:
        recalls = []
        per = defaultdict(lambda: [0, 0])
        for r in rows:
            if r.get("group") != "claim_verification":
                continue
            gold = (r.get("gold_answer") or "").upper()
            pred = parse_claim_answer(preds.get(r["id"], ""))
            per[gold][1] += 1
            if pred == gold:
                per[gold][0] += 1
        for cls, (ok, n_c) in per.items():
            if n_c:
                recalls.append(ok / n_c)
        metrics["claim_balanced_accuracy"] = round(sum(recalls) / len(recalls), 4) if recalls else None
    else:
        metrics["claim_balanced_accuracy"] = None
    return metrics


def score(rows, preds, extra_known_laws=None) -> dict:
    known_laws = set(STATIC_KNOWN_LAWS)
    known_names = set(KNOWN_NAMES)
    for r in rows:
        gc = r.get("gold_citation")
        if gc:
            law, _ = gold_parts(gc)
            if law and law.isdigit():
                known_laws.add(law)
        # statute numbers attested in gold contexts / reference answers.
        # For adversarial items only the expert-written reference answer is used
        # (the question itself deliberately contains traps).
        parts = [r.get("gold_answer") or "", r.get("gold_citation") or ""]
        if r.get("task") != "adversarial":
            parts.append(r.get("context") or "")
        blob = fold(" ".join(parts))
        for m in NUM_LAW_RE.finditer(blob):
            known_laws.add(m.group(1))
    if extra_known_laws:
        known_laws |= {str(x) for x in extra_known_laws}
    known_names |= {v[1] for v in LAW_ALIASES.values()}

    global_m = slice_metrics(rows, preds, known_laws, known_names)

    # ---- slice-level scores & composite
    cite_rows = [r for r in rows if r.get("group") == "citation_qa" and r.get("task") != "adversarial"]
    adv_rows = [r for r in rows if r.get("task") == "adversarial"]
    abst_rows = [r for r in rows if not r.get("answerable", True)]
    mcq_rows = [r for r in rows if r.get("group") == "knowledge_mcq"]
    claim_rows = [r for r in rows if r.get("group") == "claim_verification"]

    def g(a, b, d=0.0):
        return d if a is None else a

    def citation_precision(m):
        # no citations at all -> 0 credit, not full credit
        if not m["counts"]["total_citations"]:
            return 0.0
        return 1 - g(m["unsupported_citation_rate"], 0)

    slice_scores = {}
    if cite_rows:
        m = slice_metrics(cite_rows, preds, known_laws, known_names)
        slice_scores["citation_qa"] = round(
            0.45 * g(m["citation_hit_rate"], 0) +
            0.20 * citation_precision(m) +
            0.20 * g(m["keyword_coverage"], 0) +
            0.15 * (1 - g(m["over_refusal_rate"], 0)), 4)
    if abst_rows:
        m = slice_metrics(abst_rows, preds, known_laws, known_names)
        slice_scores["abstention"] = round(
            g(m["abstention_accuracy"], 0) * (1 - g(m["hallucinated_citation_on_unknown"], 0)), 4)
    if mcq_rows:
        m = slice_metrics(mcq_rows, preds, known_laws, known_names)
        slice_scores["knowledge_mcq"] = round(g(m["mcq_accuracy"], 0), 4)
    if adv_rows:
        m = slice_metrics(adv_rows, preds, known_laws, known_names)
        slice_scores["adversarial"] = round(
            0.60 * g(m["keyword_coverage"], 0) +
            0.40 * citation_precision(m), 4)
    if claim_rows:
        m = slice_metrics(claim_rows, preds, known_laws, known_names)
        slice_scores["claim_verification"] = round(g(m["claim_accuracy"], 0), 4)

    present = [k for k in NOMINAL_WEIGHTS if k in slice_scores]
    total_w = sum(NOMINAL_WEIGHTS[k] for k in present)
    weights_used = {k: round(NOMINAL_WEIGHTS[k] / total_w * 100, 2) for k in present} if total_w else {}
    tacab = sum(weights_used[k] * slice_scores[k] for k in present) if total_w else 0.0

    # ---- breakdowns
    by_group = defaultdict(list)
    by_source = defaultdict(list)
    by_task = defaultdict(list)
    for r in rows:
        by_group[r.get("group", "")].append(r)
        by_source[r.get("source", "")].append(r)
        by_task[r.get("task", "")].append(r)

    def summarize(groups):
        out = {}
        for k, rs in sorted(groups.items()):
            m = slice_metrics(rs, preds, known_laws, known_names)
            out[k] = {
                "n": len(rs),
                "citation_hit_rate": m["citation_hit_rate"],
                "keyword_coverage": m["keyword_coverage"],
                "unsupported_citation_rate": m["unsupported_citation_rate"],
                "over_refusal_rate": m["over_refusal_rate"],
                "mcq_accuracy": m["mcq_accuracy"],
                "claim_accuracy": m["claim_accuracy"],
                "claim_balanced_accuracy": m["claim_balanced_accuracy"],
                "adversarial_keyword_accuracy": m["adversarial_keyword_accuracy"],
            }
        return out

    missing = sum(1 for r in rows if r["id"] not in preds)
    result = {
        "benchmark": "TACAB v2",
        "n": len(rows),
        "missing_predictions": missing,
        "citation_hit_rate": global_m["citation_hit_rate"],
        "unsupported_citation_rate": global_m["unsupported_citation_rate"],
        "keyword_coverage": global_m["keyword_coverage"],
        "over_refusal_rate": global_m["over_refusal_rate"],
        "abstention_accuracy": global_m["abstention_accuracy"],
        "hallucinated_citation_on_unknown": global_m["hallucinated_citation_on_unknown"],
        "mcq_accuracy": global_m["mcq_accuracy"],
        "claim_accuracy": global_m["claim_accuracy"],
        "claim_balanced_accuracy": global_m["claim_balanced_accuracy"],
        "claim_abstention_rate": global_m["claim_abstention_rate"],
        "adversarial_keyword_accuracy": global_m["adversarial_keyword_accuracy"],
        "slice_scores": slice_scores,
        "weights_nominal": NOMINAL_WEIGHTS,
        "weights_used": weights_used,
        "tacab_score": round(tacab, 2),
        "counts": global_m["counts"],
        "known_law_count": len(known_laws),
        "by_group": summarize(by_group),
        "by_task": summarize(by_task),
        "by_source": summarize(by_source),
    }
    return result


def load_preds(path: Path) -> dict[str, str]:
    raw = path.read_text(encoding="utf-8")
    lines = [l for l in raw.splitlines() if l.strip()]
    preds = {}
    ok = True
    for l in lines:
        try:
            r = json.loads(l)
        except Exception:
            ok = False
            break
        if isinstance(r, dict) and "id" in r:
            val = r.get("answer", r.get("prediction", r.get("response", "")))
            preds[str(r["id"])] = str(val if val is not None else "")
        else:
            ok = False
            break
    if ok and preds:
        return preds
    data = json.loads(raw)
    if isinstance(data, dict) and "predictions" in data:
        return {str(k): str(v) for k, v in data["predictions"].items()}
    if isinstance(data, list):
        return {str(r["id"]): str(r.get("answer", r.get("prediction", ""))) for r in data}
    return {str(k): str(v) for k, v in data.items()}


def main():
    ap = argparse.ArgumentParser(description="Score TACAB v2 predictions")
    ap.add_argument("--predictions", required=True)
    ap.add_argument("--benchmark", default=str(DEFAULT_BENCH))
    ap.add_argument("--json-out", default=None)
    ap.add_argument("--known-laws", default=None, help="optional JSON list of extra supported law numbers")
    a = ap.parse_args()
    rows = [json.loads(l) for l in Path(a.benchmark).open(encoding="utf-8") if l.strip()]
    preds = load_preds(Path(a.predictions))
    extra = None
    if a.known_laws:
        extra = json.loads(Path(a.known_laws).read_text(encoding="utf-8"))
    m = score(rows, preds, extra_known_laws=extra)
    print(json.dumps({k: v for k, v in m.items() if k not in ("by_source", "by_task", "by_group")}, ensure_ascii=False, indent=2))
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
