# ChatPDF evaluation results

- Corpus: 7 PDFs, 19 chunks (English, tables, scanned/OCR, Arabic)
- Questions: 45 answerable + 20 unanswerable
- Embedding model: `BAAI/bge-m3` · k = 6

## Retrieval (does the right page come back?)

| Setup | Hit@1 | Hit@3 | Hit@6 | MRR | Avg latency |
|---|---|---|---|---|---|
| BM25 only | 84.4% | 91.1% | 93.3% | 0.883 | 0 ms |
| Dense only | 95.6% | 100.0% | 100.0% | 0.974 | 169 ms |
| Hybrid (RRF) | 91.1% | 95.6% | 100.0% | 0.944 | 168 ms |
| Hybrid + rerank | 91.1% | 95.6% | 95.6% | 0.933 | 1020 ms |
| Hybrid + bge-reranker-v2-m3 | 95.6% | 100.0% | 100.0% | 0.974 | 10772 ms |

### Hit@1 by question type

| Setup | text | table | ocr | en | ar | cross | paraphrase |
|---|---|---|---|---|---|---|---|
| BM25 only | 84.8% | 100.0% | 66.7% | 91.9% | 100.0% | 0.0% | 75.0% |
| Dense only | 97.0% | 100.0% | 83.3% | 97.3% | 100.0% | 75.0% | 100.0% |
| Hybrid (RRF) | 90.9% | 100.0% | 83.3% | 94.6% | 100.0% | 50.0% | 100.0% |
| Hybrid + rerank | 97.0% | 83.3% | 66.7% | 97.3% | 50.0% | 75.0% | 100.0% |
| Hybrid + bge-reranker-v2-m3 | 100.0% | 100.0% | 66.7% | 100.0% | 75.0% | 75.0% | 100.0% |

## Honest abstention (evidence floor)

| Setup | Correct refusals (unanswerable) | False refusals (answerable) |
|---|---|---|
| Hybrid + rerank, floor 0.15 | 40.0% | 8.9% |

## Answers end to end (app defaults: hybrid, no reranker, floor 0.35)

| Generator | Contains the right answer | Citation points to the right page | Refuses unanswerable | Wrongly refuses answerable |
|---|---|---|---|---|
| Extractive (no LLM) | 88.9% | 93.3% | 5.0% | 0.0% |

## Tuning sweeps

Keyword (BM25) weight in the fusion; dense always counts 1.0.

| Setup | BM25 weight | Hit@1 | Hit@6 | Cross-language Hit@1 |
|---|---|---|---|---|
| hybrid | 1.0 | 88.9% | 100.0% | 25.0% |
| hybrid+rerank | 1.0 | 91.1% | 95.6% | 75.0% |
| hybrid | 0.5 | 91.1% | 100.0% | 50.0% |
| hybrid+rerank | 0.5 | 91.1% | 95.6% | 75.0% |
| hybrid | 0.3 | 91.1% | 100.0% | 50.0% |
| hybrid+rerank | 0.3 | 91.1% | 95.6% | 75.0% |
| hybrid | 0.0 | 95.6% | 100.0% | 75.0% |
| hybrid+rerank | 0.0 | 91.1% | 95.6% | 75.0% |

Evidence floor on the top result's dense cosine:

| Floor | Correct refusals | False refusals |
|---|---|---|
| 0.3 | 5.0% | 0.0% |
| 0.35 | 5.0% | 0.0% |
| 0.4 | 5.0% | 2.2% |
| 0.45 | 10.0% | 2.2% |
| 0.5 | 20.0% | 17.8% |
| 0.55 | 35.0% | 24.4% |
| 0.6 | 60.0% | 40.0% |
| 0.65 | 95.0% | 57.8% |
| 0.7 | 100.0% | 84.4% |

Evidence floor on the top result's rerank probability:

| Floor | Correct refusals | False refusals |
|---|---|---|
| 0.05 | 20.0% | 0.0% |
| 0.1 | 30.0% | 4.4% |
| 0.15 | 40.0% | 8.9% |
| 0.2 | 50.0% | 11.1% |
| 0.3 | 55.0% | 13.3% |
| 0.4 | 55.0% | 13.3% |
| 0.5 | 60.0% | 15.6% |
| 0.6 | 60.0% | 22.2% |
| 0.7 | 65.0% | 28.9% |

Evidence floor on the top result's bge-reranker-v2-m3 probability:

| Floor | Correct refusals | False refusals |
|---|---|---|
| 0.05 | 40.0% | 6.7% |
| 0.1 | 60.0% | 8.9% |
| 0.15 | 60.0% | 8.9% |
| 0.2 | 60.0% | 8.9% |
| 0.3 | 60.0% | 15.6% |
| 0.4 | 60.0% | 20.0% |
| 0.5 | 75.0% | 22.2% |
| 0.6 | 85.0% | 24.4% |
| 0.7 | 90.0% | 31.1% |
