# ChatPDF evaluation

A repeatable benchmark that measures whether ChatPDF **finds the right page**, **answers correctly**, **cites correctly** and **refuses honestly** when the answer isn't in the documents.

It runs the app's real pipeline (`extract_pdf` → `chunk_blocks` → `build_indexes` → `search`), so every number reflects the actual code.

## The test set

`make_corpus.py` generates 7 fictional PDFs, so every answer and its page are known exactly. They cover each case ChatPDF claims to handle:

| PDF | What it tests |
|---|---|
| `employee_handbook.pdf` (5 pages) | Multi-page text with section headings |
| `price_list_2025.pdf` | Tables (prices, stock, shipping) |
| `solar_farm_report_2024.pdf` | Numeric facts across pages |
| `coastal_ecology_journal.pdf` | Scientific prose |
| `scanned_invoice_4471.pdf` | Image-only page → OCR (English) |
| `water_resources_report_ar.pdf` | Arabic text layer |
| `warranty_certificate_scan_ar.pdf` | Image-only page → OCR (Arabic) |

`questions.json` has **53 questions**: 45 answerable, each with its gold document, page and expected answer, plus 8 that **cannot** be answered from the documents. Questions are tagged by type (`text`, `table`, `ocr`, `ar`, `cross` for an English question about an Arabic document, and `paraphrase`).

## Metrics

- **Hit@1 / Hit@3 / Hit@6:** the gold page is the 1st, in the top 3, or in the top 6 results (6 is the app's default).
- **MRR:** mean reciprocal rank of the gold page.
- **Correct refusals / false refusals:** with the app's evidence floor (0.35, or 0.15 with the reranker), how often the app returns nothing for unanswerable questions, and how often it wrongly returns nothing for answerable ones.
- **Answer correctness:** the generated answer contains the expected value.
- **Citation accuracy:** an `[n]` citation in the answer points to the gold page.

Four retrieval setups are compared: **BM25 only**, **dense only**, **hybrid (RRF)** and **hybrid + cross-encoder rerank**.

## Run it

```bash
pip install -r requirements.txt fpdf2 arabic-reshaper python-bidi uharfbuzz
python eval/make_corpus.py                      # build the test PDFs
python eval/run_eval.py                         # retrieval, abstention, extractive answers
GROQ_API_KEY=... python eval/run_eval.py --llm groq   # also score LLM answers and citations
python eval/run_eval.py --bm25-only             # offline smoke test, no embedding model
```

Set `EMBEDDING_MODEL` to compare embedding models. Results go to `eval/results.md`, `eval/results.json` and `eval/per_question.csv`.

## Results

See [`results.md`](results.md).
