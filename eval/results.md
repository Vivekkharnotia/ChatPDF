# ChatPDF evaluation results

- Corpus: 7 PDFs, 19 chunks (English, tables, scanned/OCR, Arabic)
- Questions: 49 answerable + 20 unanswerable
- Embedding model: `BAAI/bge-m3` · k = 6

## Retrieval (does the right page come back?)

| Setup | Hit@1 | Hit@3 | Hit@6 | MRR | Avg latency |
|---|---|---|---|---|---|
| BM25 only | 85.7% | 91.8% | 93.9% | 0.893 | 0 ms |
| Dense only | 95.9% | 100.0% | 100.0% | 0.976 | 183 ms |
| Hybrid (RRF) | 91.8% | 95.9% | 100.0% | 0.949 | 183 ms |
| Hybrid + rerank | 95.9% | 100.0% | 100.0% | 0.976 | 6670 ms |
| Hybrid + mmarco-mMiniLMv2-L12-H384-v1 | 91.8% | 95.9% | 95.9% | 0.939 | 688 ms |

### Hit@1 by question type

| Setup | text | table | ocr | en | ar | cross | paraphrase | exact |
|---|---|---|---|---|---|---|---|---|
| BM25 only | 85.3% | 100.0% | 71.4% | 92.7% | 100.0% | 0.0% | 75.0% | 100.0% |
| Dense only | 97.1% | 100.0% | 85.7% | 97.6% | 100.0% | 75.0% | 100.0% | 100.0% |
| Hybrid (RRF) | 91.2% | 100.0% | 85.7% | 95.1% | 100.0% | 50.0% | 100.0% | 100.0% |
| Hybrid + rerank | 100.0% | 100.0% | 71.4% | 100.0% | 75.0% | 75.0% | 100.0% | 100.0% |
| Hybrid + mmarco-mMiniLMv2-L12-H384-v1 | 97.1% | 87.5% | 71.4% | 97.6% | 50.0% | 75.0% | 100.0% | 100.0% |

## Honest abstention (evidence floor)

| Setup | Correct refusals (unanswerable) | False refusals (answerable) |
|---|---|---|
| Hybrid + rerank, floor 0.1 | 60.0% | 8.2% |

## Answers end to end (app defaults: dense, no reranker, floor 0.35)

| Generator | Contains the right answer | Citation points to the right page | Refuses unanswerable | Wrongly refuses answerable |
|---|---|---|---|---|
| Extractive (no LLM) | 89.8% | 93.9% | 5.0% | 0.0% |
| Groq LLM | 83.7% | 100.0% | 100.0% | 10.2% |

## Tuning sweeps

Keyword (BM25) weight in the fusion; dense always counts 1.0.

| Setup | BM25 weight | Hit@1 | Hit@6 | Cross-language Hit@1 | Exact-code Hit@1 |
|---|---|---|---|---|---|
| hybrid | 1.0 | 89.8% | 100.0% | 25.0% | 100.0% |
| hybrid | 0.5 | 91.8% | 100.0% | 50.0% | 100.0% |
| hybrid | 0.3 | 91.8% | 100.0% | 50.0% | 100.0% |
| hybrid | 0.0 | 95.9% | 100.0% | 75.0% | 100.0% |

Evidence floor on the top result's dense cosine:

| Floor | Correct refusals | False refusals |
|---|---|---|
| 0.3 | 5.0% | 0.0% |
| 0.35 | 5.0% | 0.0% |
| 0.4 | 5.0% | 2.0% |
| 0.45 | 10.0% | 2.0% |
| 0.5 | 20.0% | 16.3% |
| 0.55 | 35.0% | 24.5% |
| 0.6 | 60.0% | 42.9% |
| 0.65 | 95.0% | 61.2% |
| 0.7 | 100.0% | 85.7% |

Evidence floor on the top result's rerank probability:

| Floor | Correct refusals | False refusals |
|---|---|---|
| 0.05 | 40.0% | 6.1% |
| 0.1 | 60.0% | 8.2% |
| 0.15 | 60.0% | 8.2% |
| 0.2 | 60.0% | 8.2% |
| 0.3 | 60.0% | 14.3% |
| 0.4 | 60.0% | 18.4% |
| 0.5 | 75.0% | 20.4% |
| 0.6 | 85.0% | 22.4% |
| 0.7 | 90.0% | 30.6% |

Evidence floor on the top result's mmarco-mMiniLMv2-L12-H384-v1 probability:

| Floor | Correct refusals | False refusals |
|---|---|---|
| 0.05 | 20.0% | 0.0% |
| 0.1 | 30.0% | 4.1% |
| 0.15 | 40.0% | 8.2% |
| 0.2 | 50.0% | 10.2% |
| 0.3 | 55.0% | 12.2% |
| 0.4 | 55.0% | 12.2% |
| 0.5 | 60.0% | 14.3% |
| 0.6 | 60.0% | 22.4% |
| 0.7 | 65.0% | 28.6% |
