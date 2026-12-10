"""ChatPDF evaluation: retrieval quality, answer quality and honest abstention.

Runs the app's real pipeline (extract_pdf → chunk_blocks → build_indexes → search) on the
synthetic corpus in eval/corpus and the question set in eval/questions.json.

    python eval/make_corpus.py                  # once: build the test PDFs
    python eval/run_eval.py                     # retrieval + abstention + extractive answers
    GROQ_API_KEY=... python eval/run_eval.py --llm groq   # also score LLM answers and citations
    python eval/run_eval.py --bm25-only         # no embedding model needed (offline smoke test)

Writes eval/results.md, eval/results.json and eval/per_question.csv.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import rag  # noqa: E402
from rag import RAGStore, build_indexes, chunk_blocks, extract_pdf, file_hash, search, tokenize  # noqa: E402

K = 6                     # app default "Number of Results"
FLOOR_DENSE = 0.35        # app default "Minimum Relevance"
FLOOR_RERANK = 0.10       # app default with the reranker on


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = re.sub(r"[\u2010-\u2015\u2212]", "-", s)  # typographic dashes ('6‑9 days') count as '-'
    s = re.sub(r"[\u064B-\u0652\u0640]", "", s)  # ignore Arabic diacritics and tatweel
    return re.sub(r"\s+", " ", s)


_NUM_WORDS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve "
                                                "thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}


def answer_ok(text: str, expected: list[str]) -> bool:
    t = norm(text).replace(",", "")
    t = re.sub(r"\b(" + "|".join(_NUM_WORDS) + r")\b", lambda m: m.group(0) + " " + _NUM_WORDS[m.group(0)], t)
    return all(norm(e).replace(",", "") in t for e in expected)


def hit_rank(results: list[dict], doc: str, page: int) -> int | None:
    for i, r in enumerate(results):
        if r["doc"] == doc and r["page"] == page:
            return i
    return None


def build_store(corpus: Path) -> RAGStore:
    store = RAGStore()
    for pdf in sorted(corpus.glob("*.pdf")):
        data = pdf.read_bytes()
        blocks, info = extract_pdf(data)
        chunks, cmeta = chunk_blocks(blocks)
        store.add_document(pdf.name, chunks, {"sha1": file_hash(data), **info}, cmeta)
    return store


def bm25_search(store: RAGStore, query: str, k: int) -> list[dict]:
    toks = tokenize(query)
    if not toks:
        return []
    scores = np.asarray(store.bm25.get_scores(toks))
    order = [int(i) for i in np.argsort(-scores) if scores[i] > 0][:k]
    return [{"doc": store.doc_names[i], "page": store.chunk_meta[i].get("page"), "text": store.chunks[i],
             "score": float(scores[i])} for i in order]


class CachedReranker:
    """Memoise cross-encoder scores: the sweeps ask the same (query, passage) pairs many times."""

    def __init__(self, model):
        self.model, self.cache = model, {}

    def predict(self, pairs, **kw):
        todo = [p for p in dict.fromkeys(map(tuple, pairs)) if p not in self.cache]
        if todo:
            for p, sc in zip(todo, self.model.predict(todo, **kw)):
                self.cache[p] = float(sc)
        return np.array([self.cache[tuple(p)] for p in pairs])


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=str(HERE / "corpus"))
    ap.add_argument("--questions", default=str(HERE / "questions.json"))
    ap.add_argument("--bm25-only", action="store_true", help="skip the embedding model (offline smoke test)")
    ap.add_argument("--no-rerank", action="store_true", help="skip the cross-encoder configuration")
    ap.add_argument("--extra-reranker", default="", help="also evaluate this cross-encoder, e.g. BAAI/bge-reranker-v2-m3")
    ap.add_argument("--llm", choices=["none", "groq"], default="none", help="also generate answers with an LLM")
    args = ap.parse_args()

    questions = json.loads(Path(args.questions).read_text(encoding="utf-8"))
    answerable = [q for q in questions if q["doc"]]
    unanswerable = [q for q in questions if not q["doc"]]

    reranker2 = None
    t0 = time.time()
    store = build_store(Path(args.corpus))
    model = reranker = None
    if args.bm25_only:
        from rank_bm25 import BM25Okapi
        store.bm25 = BM25Okapi([tokenize(store.index_text(i)) or [""] for i in range(len(store.chunks))])
    else:
        model = rag.load_embedding_model()
        build_indexes(store, model)
        if not args.no_rerank:
            reranker = CachedReranker(rag.load_reranker())
    print(f"Indexed {len(store.documents)} PDFs → {len(store.chunks)} chunks in {time.time() - t0:.1f}s")

    configs = {"BM25 only": lambda q: bm25_search(store, q, K)}
    if model is not None:
        configs["Dense only"] = lambda q: search(store, model, q, K, hybrid=False)
        configs["Hybrid (RRF)"] = lambda q: search(store, model, q, K, hybrid=True)
        if reranker is not None:
            configs["Hybrid + rerank"] = lambda q: search(store, model, q, K, hybrid=True, reranker=reranker)
        if args.extra_reranker:
            from sentence_transformers import CrossEncoder
            reranker2 = CachedReranker(CrossEncoder(args.extra_reranker, max_length=512))
            short = args.extra_reranker.split("/")[-1]
            configs[f"Hybrid + {short}"] = lambda q: search(store, model, q, K, hybrid=True, reranker=reranker2)

    rows, per_q = [], []
    for name, fn in configs.items():
        ranks, tag_hits, latency = [], defaultdict(list), []
        for q in answerable:
            t = time.time()
            res = fn(q["q"])
            latency.append(time.time() - t)
            r = hit_rank(res, q["doc"], q["page"])
            ranks.append(r)
            for tag in q["tags"]:
                tag_hits[tag].append(r == 0)
            if r != 0:
                print(f"  miss [{name}] {q['id']} rank={'-' if r is None else r + 1} top={res[0]['doc'] + ' p' + str(res[0]['page']) if res else 'none'} :: {q['q']}")
            per_q.append({"config": name, "id": q["id"], "question": q["q"], "rank": "" if r is None else r + 1,
                          "top_doc": res[0]["doc"] if res else "", "top_page": res[0]["page"] if res else ""})
        n = len(ranks)
        row = {
            "config": name,
            "hit@1": sum(r == 0 for r in ranks) / n,
            "hit@3": sum(r is not None and r < 3 for r in ranks) / n,
            "hit@6": sum(r is not None for r in ranks) / n,
            "mrr": sum(1 / (r + 1) for r in ranks if r is not None) / n,
            "latency_ms": 1000 * float(np.mean(latency)),
            "by_tag": {t: sum(v) / len(v) for t, v in tag_hits.items()},
        }
        rows.append(row)

    # Honest abstention: with the app's evidence floor, does it refuse what isn't there and answer what is?
    abst = None
    if model is not None:
        use_rr = reranker is not None
        floor = FLOOR_RERANK if use_rr else FLOOR_DENSE

        def floored(q):
            return search(store, model, q, K, hybrid=True, min_score=floor, reranker=reranker)

        refused_unans = sum(not floored(q["q"]) for q in unanswerable)
        refused_ans = sum(not floored(q["q"]) for q in answerable)
        abst = {"setup": f"Hybrid{' + rerank' if use_rr else ''}, floor {floor}",
                "correct_refusals": refused_unans / len(unanswerable),
                "false_refusals": refused_ans / len(answerable)}

    # Tuning data: how the defaults were chosen (written to results.json and a sweep section)
    sweep = None
    if model is not None:
        sweep = {"bm25_weight": [], "floors": {}, "top_scores": {}}
        for w in (1.0, 0.5, 0.3, 0.0):
            for rr_name, rr in (("hybrid", None),):
                ranks, cross, exact = [], [], []
                for q in answerable:
                    r = hit_rank(search(store, model, q["q"], K, hybrid=True, reranker=rr, bm25_weight=w), q["doc"], q["page"])
                    ranks.append(r)
                    if "cross" in q["tags"]:
                        cross.append(r == 0)
                    if "exact" in q["tags"]:
                        exact.append(r == 0)
                sweep["bm25_weight"].append({"setup": rr_name, "w": w, "hit@1": sum(r == 0 for r in ranks) / len(ranks),
                                             "hit@6": sum(r is not None for r in ranks) / len(ranks),
                                             "cross@1": sum(cross) / len(cross),
                                             "exact@1": sum(exact) / len(exact) if exact else None})
        for name, rr in (("dense cosine", None), ("rerank probability", reranker),
                         (f"{args.extra_reranker.split('/')[-1]} probability", reranker2)):
            if rr is None and name != "dense cosine":
                continue
            top = {}
            for q in questions:
                res = search(store, model, q["q"], K, hybrid=True, reranker=rr)
                top[q["id"]] = max((r["score"] for r in res), default=0.0)  # app refuses when nothing clears the floor
            sweep["top_scores"][name] = top
            grid = [round(0.30 + 0.05 * i, 2) for i in range(9)] if rr is None else [0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]
            sweep["floors"][name] = [{"floor": f,
                                      "correct_refusals": sum(top[q["id"]] < f for q in unanswerable) / len(unanswerable),
                                      "false_refusals": sum(top[q["id"]] < f for q in answerable) / len(answerable)}
                                     for f in grid]

    # Answers end to end, through the app's default pipeline (dense, no reranker, default floor):
    # does the answer contain the fact, cite the right page, and refuse when the PDFs don't say?
    answers = {}
    from providers import NOT_FOUND, build_context, simple_local_answer  # noqa: E402
    if model is not None:
        def pipeline(q):
            return search(store, model, q, K, hybrid=False, min_score=FLOOR_DENSE)
    else:
        pipeline = configs["BM25 only"]
    gens = {"Extractive (no LLM)": lambda q, ctx: simple_local_answer(q, ctx)}
    if args.llm == "groq":
        from providers import stream_groq
        key = os.environ.get("GROQ_API_KEY", "")
        if not key:
            sys.exit("Set GROQ_API_KEY to use --llm groq")

        def groq(q, ctx):
            for attempt in range(4):
                try:
                    return "".join(stream_groq(q, ctx, key))
                except Exception as e:  # rate limits / transient errors: back off and retry
                    code = getattr(getattr(e, "response", None), "status_code", None)
                    if code is not None and 400 <= code < 500 and code != 429:
                        sys.exit(f"Groq request failed ({e}). Check GROQ_API_KEY and GROQ_MODEL.")
                    print(f"  groq retry {attempt + 1}: {e}")
                    time.sleep(10 * (attempt + 1))
            return ""
        gens["Groq LLM"] = groq

    def refused(ans: str) -> bool:
        a = norm(ans)
        return norm(NOT_FOUND) in a or "couldn't find" in a or "could not find" in a or "not mentioned" in a

    for gname, gen in gens.items():
        correct = cited_right = n_cited = false_ref = 0
        for q in answerable:
            res = pipeline(q["q"])
            ctx, used = build_context(res)
            ans = gen(q["q"], ctx) if ctx else NOT_FOUND
            ok = answer_ok(ans, q["answer"])
            correct += ok
            false_ref += refused(ans) and not ok
            nums = {int(m) for m in re.findall(r"\[(\d+)\]", ans)}
            if nums:
                n_cited += 1
                cited_right += any(1 <= m <= len(res) and res[m - 1]["doc"] == q["doc"] and res[m - 1]["page"] == q["page"]
                                   for m in nums)
            if not ok:
                print(f"  wrong [{gname}] {q['id']} :: {ans[:140]!r}")
            if gname != "Extractive (no LLM)":
                time.sleep(2.5)
        right_ref = 0
        for q in unanswerable:
            res = pipeline(q["q"])
            ctx, used = build_context(res)
            ans = gen(q["q"], ctx) if ctx else NOT_FOUND
            right_ref += refused(ans)
            if not refused(ans):
                print(f"  answered-unanswerable [{gname}] {q['id']} :: {ans[:140]!r}")
            if gname != "Extractive (no LLM)":
                time.sleep(2.5)
        answers[gname] = {"correct": correct / len(answerable),
                          "citation_accuracy": (cited_right / n_cited) if n_cited else None,
                          "correct_refusals": right_ref / len(unanswerable),
                          "false_refusals": false_ref / len(answerable)}

    # ---- report ----
    model_name = getattr(rag, "EMBEDDING_MODEL_NAME", "?") if model is not None else "none (BM25 only)"
    md = [f"# ChatPDF evaluation results\n",
          f"- Corpus: {len(store.documents)} PDFs, {len(store.chunks)} chunks (English, tables, scanned/OCR, Arabic)",
          f"- Questions: {len(answerable)} answerable + {len(unanswerable)} unanswerable",
          f"- Embedding model: `{model_name}` · k = {K}\n",
          "## Retrieval (does the right page come back?)\n",
          "| Setup | Hit@1 | Hit@3 | Hit@6 | MRR | Avg latency |", "|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['config']} | {pct(r['hit@1'])} | {pct(r['hit@3'])} | {pct(r['hit@6'])} | {r['mrr']:.3f} | {r['latency_ms']:.0f} ms |")
    tags = ["text", "table", "ocr", "en", "ar", "cross", "paraphrase", "exact"]
    md += ["\n### Hit@1 by question type\n", "| Setup | " + " | ".join(tags) + " |", "|---" * (len(tags) + 1) + "|"]
    for r in rows:
        md.append(f"| {r['config']} | " + " | ".join(pct(r["by_tag"][t]) if t in r["by_tag"] else "–" for t in tags) + " |")
    if abst:
        md += ["\n## Honest abstention (evidence floor)\n", "| Setup | Correct refusals (unanswerable) | False refusals (answerable) |",
               "|---|---|---|", f"| {abst['setup']} | {pct(abst['correct_refusals'])} | {pct(abst['false_refusals'])} |"]
    md += ["\n## Answers end to end (app defaults: dense, no reranker, floor " + str(FLOOR_DENSE) + ")\n",
           "| Generator | Contains the right answer | Citation points to the right page | Refuses unanswerable | Wrongly refuses answerable |",
           "|---|---|---|---|---|"]
    for g, a in answers.items():
        md.append(f"| {g} | {pct(a['correct'])} | {pct(a['citation_accuracy']) if a['citation_accuracy'] is not None else '–'} "
                  f"| {pct(a['correct_refusals'])} | {pct(a['false_refusals'])} |")
    if sweep:
        md += ["\n## Tuning sweeps\n", "Keyword (BM25) weight in the fusion; dense always counts 1.0.\n",
               "| Setup | BM25 weight | Hit@1 | Hit@6 | Cross-language Hit@1 | Exact-code Hit@1 |", "|---|---|---|---|---|---|"]
        for r in sweep["bm25_weight"]:
            md.append(f"| {r['setup']} | {r['w']} | {pct(r['hit@1'])} | {pct(r['hit@6'])} | {pct(r['cross@1'])} | {pct(r['exact@1']) if r['exact@1'] is not None else '–'} |")
        for name, rows_f in sweep["floors"].items():
            md += [f"\nEvidence floor on the top result's {name}:\n", "| Floor | Correct refusals | False refusals |", "|---|---|---|"]
            md += [f"| {r['floor']} | {pct(r['correct_refusals'])} | {pct(r['false_refusals'])} |" for r in rows_f]
    out = "\n".join(md) + "\n"
    (HERE / "results.md").write_text(out, encoding="utf-8")
    (HERE / "results.json").write_text(json.dumps({"retrieval": rows, "abstention": abst, "answers": answers,
                                                   "sweep": sweep, "model": model_name}, indent=2), encoding="utf-8")
    with open(HERE / "per_question.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(per_q[0].keys()))
        w.writeheader()
        w.writerows(per_q)
    print(out)


if __name__ == "__main__":
    main()
