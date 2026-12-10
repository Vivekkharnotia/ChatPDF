# ChatPDF evaluation results

- Corpus: 7 PDFs, 19 chunks (English, tables, scanned/OCR, Arabic)
- Questions: 45 answerable + 8 unanswerable
- Embedding model: `BAAI/bge-m3` · k = 6

## Retrieval (does the right page come back?)

| Setup | Hit@1 | Hit@3 | Hit@6 | MRR | Avg latency |
|---|---|---|---|---|---|
| BM25 only | 82.2% | 88.9% | 91.1% | 0.860 | 0 ms |
| Dense only | 93.3% | 95.6% | 95.6% | 0.944 | 177 ms |
| Hybrid (RRF) | 86.7% | 93.3% | 95.6% | 0.906 | 177 ms |
| Hybrid + rerank | 93.3% | 95.6% | 95.6% | 0.941 | 1045 ms |

### Hit@1 by question type

| Setup | text | table | ocr | en | ar | cross | paraphrase |
|---|---|---|---|---|---|---|---|
| BM25 only | 84.8% | 100.0% | 50.0% | 91.9% | 75.0% | 0.0% | 75.0% |
| Dense only | 97.0% | 100.0% | 66.7% | 97.3% | 75.0% | 75.0% | 100.0% |
| Hybrid (RRF) | 87.9% | 100.0% | 66.7% | 94.6% | 75.0% | 25.0% | 100.0% |
| Hybrid + rerank | 100.0% | 83.3% | 66.7% | 97.3% | 75.0% | 75.0% | 100.0% |

## Honest abstention (evidence floor)

| Setup | Correct refusals (unanswerable) | False refusals (answerable) |
|---|---|---|
| Hybrid + rerank, floor 0.15 | 37.5% | 6.7% |

## Answers (best retrieval setup)

| Generator | Contains the right answer | Citation points to the right page |
|---|---|---|
| Extractive (no LLM) | 88.9% | 97.6% |
