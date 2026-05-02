# Local PDF Q&A

A local document Q&A system for uploaded PDFs. It has a separate browser frontend and local Python backend. The backend extracts text from the PDF, splits it into page-aware chunks, retrieves relevant chunks with a lightweight TF-IDF implementation, and returns an extractive answer using only retrieved document text.

No external APIs are used.

## Features

- Upload a PDF document
- Ask questions about the uploaded PDF
- Answers are extracted only from the document content
- Page citations and retrieved context are shown for transparency
- Separate static frontend and JSON backend API
- Runs locally with open-source Python libraries

## Approach

1. `pypdf` extracts text from each page.
2. `backend.docqa.chunking` creates overlapping chunks while preserving page numbers.
3. A small pure-Python TF-IDF retriever indexes the chunks.
4. The question is matched against chunks using cosine similarity.
5. The final answer is built from the most relevant sentences in the retrieved chunks.

This is intentionally extractive: if the answer is not present in the PDF text, the app says it cannot find enough information instead of inventing an answer.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Open `http://127.0.0.1:8000`, upload a PDF, and ask a question.

`app.py` is a small launcher. The backend lives in `backend/` and serves the separate frontend from `frontend/`.

## API

- `POST /api/upload` accepts multipart form data with a `pdf` file and returns a `document_id`.
- `POST /api/ask` accepts JSON with `document_id` and `question`, then returns the answer, source pages, and retrieved context.
- `GET /api/health` returns a simple health check.

## Test

```bash
python -m unittest discover -s tests
```

## Project Structure

```text
.
+-- app.py
+-- backend/
|   +-- server.py
|   +-- docqa/
|       +-- answering.py
|       +-- chunking.py
|       +-- pdf_loader.py
|       +-- retrieval.py
+-- docs/
|   +-- demo.md
+-- frontend/
|   +-- app.js
|   +-- index.html
|   +-- styles.css
+-- requirements.txt
+-- tests/
    +-- test_answering.py
```

## Limitations

- Scanned PDFs without selectable text need OCR before indexing.
- TF-IDF retrieval is lightweight and fully local, but it is less semantic than embedding models.
- Answers are extractive, so wording comes from the PDF rather than a generative model.

## Demo

See `docs/demo.md` for the suggested screenshot or video flow.
