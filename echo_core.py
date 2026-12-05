import os
import uuid
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer
from pypdf import PdfReader
from docx import Document
from google import genai

_DB_DIR = Path(os.getenv("ECHO_DB_DIR", "./echo_data"))
_DB_DIR.mkdir(parents=True, exist_ok=True)
_MODEL = None

def get_embedding_model():
    global _MODEL
    if _MODEL is None:
        _MODEL = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _MODEL

def embed_texts(texts):
    model = get_embedding_model()
    return model.encode(texts, normalize_embeddings=True).tolist()

def get_collection():
    client = chromadb.PersistentClient(path=str(_DB_DIR))
    return client.get_or_create_collection(
        name="project_echo_knowledge",
        metadata={"hnsw:space": "cosine"}
    )

def extract_file(file):
    name = file.name.lower()
    raw = file.getvalue()
    if name.endswith(".pdf"):
        reader = PdfReader(file)
        pages = []
        for i, page in enumerate(reader.pages, start=1):
            pages.append((i, page.extract_text() or ""))
        return pages
    if name.endswith(".docx"):
        doc = Document(file)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return [(1, "\n".join(paragraphs))]
    if name.endswith(".txt"):
        text = raw.decode("utf-8", errors="replace")
        return [(1, text)]
    raise ValueError("Unsupported file type. Use PDF, DOCX or TXT.")

def chunk_text(text, chunk_size=900, overlap=140):
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap
    return chunks

def add_chunks(collection, chunks, metadatas):
    embeddings = embed_texts(chunks)
    ids = [str(uuid.uuid4()) for _ in chunks]
    collection.add(
        ids=ids,
        documents=chunks,
        metadatas=metadatas,
        embeddings=embeddings
    )

def search_knowledge(collection, query, top_k=6):
    total = collection.count()
    if total == 0:
        return []
    embedding = embed_texts([query])[0]
    result = collection.query(
        query_embeddings=[embedding],
        n_results=min(top_k, total),
        include=["documents", "metadatas", "distances"]
    )
    hits = []
    docs = (result.get("documents") or [[]])[0]
    metas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]
    for doc, meta, distance in zip(docs, metas, distances):
        meta = meta or {}
        hits.append({
            "text": doc,
            "filename": meta.get("filename", "Unknown document"),
            "page": meta.get("page", 1),
            "distance": float(distance) if distance is not None else None,
            "uploaded_at": meta.get("uploaded_at", "")
        })
    return hits

def discover_related(collection, issue, top_k=8):
    return search_knowledge(collection, issue, top_k=top_k)

def _gemini_client(api_key):
    return genai.Client(api_key=api_key)

def generate_answer(api_key, question, hits, history):
    if not hits:
        return "I couldn't find relevant information in the indexed documents."
    context = "\n\n".join(
        f"[SOURCE: {h['filename']}, page {h['page']}]\n{h['text']}"
        for h in hits
    )
    prior = "\n".join(
        f"{m['role']}: {m['content']}" for m in history[-6:]
    )
    prompt = f"""
You are Echo, an organizational memory assistant.
Answer using ONLY the source context below. Do not invent facts.
If the sources do not contain the answer, clearly say that the information was not found.
Cite factual claims using [filename, page number].
Distinguish facts from reasonable inferences. Be concise but useful.
Use the conversation history only to understand follow-up references, never as evidence.

CONVERSATION:
{prior}

QUESTION:
{question}

SOURCE CONTEXT:
{context}
"""
    response = _gemini_client(api_key).models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text or "The AI model returned an empty response."

def analyze_conflicts(api_key, topic, hits):
    if not hits:
        return "No matching evidence was retrieved."
    context = "\n\n".join(
        f"[{h['filename']}, page {h['page']}]\n{h['text']}"
        for h in hits
    )
    prompt = f"""
You are reviewing organizational records for possible contradictions.
Topic: {topic}
Compare only the supplied evidence. Do not assume two statements conflict unless they refer to the same subject, scope and time.
Return:
1. Possible conflicting statements (quote briefly and cite [filename, page]).
2. Why they may conflict.
3. Whether dates or context could explain the difference.
4. Questions a human reviewer should resolve.
If no conflict is evident, say so. Mark uncertain findings as POSSIBLE, not confirmed.

EVIDENCE:
{context}
"""
    client = _gemini_client(api_key)

response = client.models.generate_content(
    model="gemini-2.5-flash",
    contents=prompt
)
    return response.text or "No analysis was returned."
