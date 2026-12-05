# Project Echo — Advanced Organizational Memory

An AI-powered organizational memory prototype for TRIVORA 2026. It ingests PDF, DOCX and TXT files, indexes content with semantic embeddings, answers questions with source references, discovers related/overlooked knowledge, and flags possible contradictions for human review.

## Features

- Multi-document ingestion: PDF, DOCX, TXT
- Page-aware text extraction for PDFs
- Semantic retrieval with Sentence Transformers + ChromaDB
- Gemini-powered answers with `[filename, page]` citations
- Follow-up chat context
- Forgotten Knowledge discovery workflow
- Possible conflict detection with evidence and human-review warning
- Overview dashboard and document library

## 1. Run locally

Install Python 3.11 or 3.12.

```bash
python -m venv .venv
```

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:
```bash
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml`:
```toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
```

Start:
```bash
streamlit run app.py
```

Open `http://localhost:8501`.

You can browse the app without a Gemini key, but AI answers and conflict analysis require one.

## 2. Get a Gemini API key

Create a key in Google AI Studio: https://aistudio.google.com/apikey

Never commit your API key to GitHub or paste it into public source code.

## 3. Deploy and get a public website URL

1. Create a GitHub repository named `project-echo`.
2. Upload `app.py`, `echo_core.py`, `requirements.txt`, `README.md`, and `.gitignore`.
3. Open https://share.streamlit.io/ and sign in with GitHub.
4. Choose **Create app**, select your repository, branch, and `app.py`.
5. Open **Advanced settings / Secrets** and add:
   ```toml
   GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
   ```
6. Deploy. Streamlit Community Cloud will provide a public URL similar to:
   `https://project-echo-yourname.streamlit.app`

The exact URL is created by Streamlit after deployment; it cannot be known in advance.

## Important cloud storage note

This prototype stores its ChromaDB index in the app's local `echo_data/` folder. On hosted platforms, local files may be ephemeral and can be reset when the app restarts or is redeployed. For a production/hackathon cloud demonstration with durable organizational memory, connect ChromaDB to a persistent hosted vector database or move document and vector storage to a managed service. Do not upload confidential organizational records to a public demo.

## Architecture

```text
PDF / DOCX / TXT
       |
       v
Text extraction (PyPDF / python-docx)
       |
       v
Chunking with source metadata
       |
       v
Sentence Transformers embeddings
       |
       v
ChromaDB semantic vector index
       |
       v
User question -> semantic retrieval
       |
       v
Gemini 2.5 Flash answer generation
       |
       v
Answer + source citations
```

## Responsible AI

- The assistant is instructed to answer only from retrieved context.
- Source citations are included to support verification.
- Conflict flags are suggestions and require human review.
- The system should not be treated as an authoritative record without checking original documents.
- Add authentication, access control, encryption, audit logging and persistent managed storage before using real sensitive company data.

## Current prototype limitations

- Scanned/image-only PDFs need OCR, which is not included.
- Knowledge graph visualization and role-based permissions are planned extensions, not implemented in this prototype.
- Conflict detection is AI-assisted and may produce false positives or miss contradictions.
- Local ChromaDB persistence is not durable on ephemeral cloud instances.
