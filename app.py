import os
import streamlit as st
import pandas as pd
from datetime import datetime, timezone
from echo_core import (
    get_collection, embed_texts, extract_file, chunk_text,
    add_chunks, search_knowledge, generate_answer, discover_related,
    analyze_conflicts
)

st.set_page_config(
    page_title="Project Echo | Organizational Memory",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #0b1020; color: #edf2ff; }
[data-testid="stSidebar"] { background: #10182b; border-right: 1px solid #26334e; }
.hero { padding: 1.5rem 1.7rem; border: 1px solid #293958; border-radius: 18px;
background: linear-gradient(120deg,#172747,#171a38 60%,#25204b); margin-bottom: 1rem; }
.hero h1 { font-family: 'Space Grotesk',sans-serif; font-size: 2.5rem; margin: 0; color: #f4f7ff; }
.hero p { color: #aebbd4; margin: .45rem 0 0 0; }
.metric { padding: 1rem; border-radius: 14px; border: 1px solid #293958; background: #121c31; }
.metric small { color: #9eacc7; }
.metric h2 { margin: .2rem 0 0; color: #f4f7ff; }
.source { background:#121c31; border:1px solid #293958; padding:.8rem 1rem; border-radius:12px; margin:.45rem 0; }
.muted { color:#9eacc7; }
div.stButton > button { border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

collection = get_collection()
api_key = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", ""))
has_key = bool(api_key)

with st.sidebar:
    st.markdown("## 🧠 PROJECT ECHO")
    st.caption("Organizational Memory Intelligence")
    page = st.radio(
        "WORKSPACE",
        ["Overview", "Knowledge Library", "AI Knowledge Chat",
         "Forgotten Knowledge", "Conflict Detection"],
        label_visibility="visible"
    )
    st.divider()
    st.markdown("**System status**")
    st.write("🟢 Local knowledge index ready")
    st.write("🟢 Embedding engine ready")
    st.write("🟢 Gemini API connected" if has_key else "🟠 Gemini API key not configured")
    st.caption("Add GEMINI_API_KEY in Streamlit Secrets to enable AI answers.")

count = collection.count()
st.markdown("""
<div class="hero">
  <h1>PROJECT ECHO</h1>
  <p>Your organization never forgets. Turn scattered information into connected, searchable intelligence.</p>
</div>
""", unsafe_allow_html=True)

def metric(label, value, note=""):
    st.markdown(
        f'<div class="metric"><small>{label}</small><h2>{value}</h2><small>{note}</small></div>',
        unsafe_allow_html=True
    )

if page == "Overview":
    st.subheader("Knowledge intelligence at a glance")
    a,b,c,d = st.columns(4)
    with a: metric("KNOWLEDGE CHUNKS", f"{count:,}", "Indexed information units")
    with b: metric("AI ENGINE", "Gemini" if has_key else "Setup needed", "Generative answer engine")
    with c: metric("RETRIEVAL", "Semantic", "Meaning-based search")
    with d: metric("WORKSPACE", "Ready", "Upload and explore knowledge")
    st.write("")
    left, right = st.columns([1.25, 1])
    with left:
        st.markdown("### What Echo can do")
        st.markdown("""
        - **Remember:** capture knowledge from reports, meeting notes and documents.
        - **Understand:** retrieve information by meaning, not just exact keywords.
        - **Connect:** surface related knowledge across separate files.
        - **Explain:** generate answers with supporting source references.
        - **Discover:** bring overlooked information back into current work.
        """)
    with right:
        st.markdown("### Quick start")
        st.info("1. Upload files in Knowledge Library.\n\n2. Ask a question in AI Knowledge Chat.\n\n3. Explore related records in Forgotten Knowledge.")
        if not has_key:
            st.warning("For AI-generated answers, configure a Gemini API key in your deployment secrets.")

elif page == "Knowledge Library":
    st.subheader("Knowledge Library")
    st.write("Upload organizational knowledge. Echo extracts, chunks and indexes the content for semantic retrieval.")
    uploaded = st.file_uploader(
        "Add documents",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True
    )
    if uploaded and st.button("Process and index documents", type="primary"):
        progress = st.progress(0)
        status = st.empty()
        total = len(uploaded)
        added_total = 0
        for i, file in enumerate(uploaded):
            try:
                status.write(f"Processing **{file.name}**...")
                pages = extract_file(file)
                chunks, metadata = [], []
                for page_no, page_text in pages:
                    for piece in chunk_text(page_text):
                        chunks.append(piece)
                        metadata.append({
                            "filename": file.name,
                            "page": int(page_no),
                            "uploaded_at": datetime.now(timezone.utc).isoformat(),
                            "file_type": file.name.rsplit(".", 1)[-1].lower()
                        })
                if chunks:
                    add_chunks(collection, chunks, metadata)
                    added_total += len(chunks)
            except Exception as e:
                st.error(f"Could not process {file.name}: {e}")
            progress.progress((i + 1) / total)
        status.success(f"Finished. Added {added_total} knowledge chunks.")
        st.rerun()

    st.markdown("### Indexed knowledge")
    data = collection.get(include=["metadatas"])
    rows = []
    seen = set()
    for meta in data.get("metadatas", []) or []:
        if not meta:
            continue
        key = (meta.get("filename", "Unknown"), meta.get("file_type", ""))
        if key not in seen:
            seen.add(key)
            rows.append({"Document": key[0], "Type": key[1].upper(), "Indexed chunks": sum(
                1 for m in (data.get("metadatas", []) or []) if m and m.get("filename") == key[0]
            )})
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("No documents indexed yet. Upload a PDF, DOCX or TXT file above.")

elif page == "AI Knowledge Chat":
    st.subheader("AI Knowledge Chat")
    st.caption("Ask natural-language questions across all indexed documents.")
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander("View supporting sources"):
                    for src in msg["sources"]:
                        st.markdown(
                            f'<div class="source"><b>{src["filename"]}</b> · Page {src["page"]}<br><span class="muted">{src["text"][:450]}</span></div>',
                            unsafe_allow_html=True
                        )
    question = st.chat_input("Ask Echo about your organization's knowledge...")
    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            if not has_key:
                answer = "Gemini is not configured yet. Add GEMINI_API_KEY to Streamlit Secrets, then refresh the app."
                sources = []
            elif collection.count() == 0:
                answer = "Your knowledge library is empty. Upload documents first, then ask me a question."
                sources = []
            else:
                with st.spinner("Searching organizational memory and preparing an answer..."):
                    hits = search_knowledge(collection, question, top_k=6)
                    answer = generate_answer(api_key, question, hits, st.session_state.messages[-8:-1])
                    sources = hits
            st.markdown(answer)
            if sources:
                with st.expander("View supporting sources"):
                    for src in sources:
                        st.markdown(
                            f'<div class="source"><b>{src["filename"]}</b> · Page {src["page"]}<br><span class="muted">{src["text"][:450]}</span></div>',
                            unsafe_allow_html=True
                        )
        st.session_state.messages.append({"role": "assistant", "content": answer, "sources": sources})

elif page == "Forgotten Knowledge":
    st.subheader("Forgotten Knowledge Discovery")
    st.write("Describe a current challenge. Echo searches for related information that may be buried in other documents.")
    issue = st.text_area("Current issue or project context", placeholder="Example: Our new product is overheating during long-duration testing...")
    if st.button("Discover related knowledge", type="primary", disabled=not issue.strip()):
        if collection.count() == 0:
            st.warning("Upload documents first.")
        else:
            with st.spinner("Searching for overlooked connections..."):
                hits = discover_related(collection, issue, top_k=8)
                if not hits:
                    st.info("No closely related records were found.")
                else:
                    if has_key:
                        summary = generate_answer(
                            api_key,
                            "Find potentially useful historical or overlooked knowledge related to this current issue. Explain the connection and cite each source.",
                            hits,
                            []
                        )
                        st.markdown("### Echo's discovery")
                        st.markdown(summary)
                    else:
                        st.warning("Add a Gemini API key to generate an explanation. Related records are shown below.")
                    st.markdown("### Related knowledge")
                    for h in hits:
                        st.markdown(
                            f'<div class="source"><b>{h["filename"]}</b> · Page {h["page"]}<br>{h["text"][:650]}</div>',
                            unsafe_allow_html=True
                        )

elif page == "Conflict Detection":
    st.subheader("Conflict and outdated information review")
    st.write("Compare retrieved statements about a topic and ask the AI to flag possible contradictions. Human review is required.")
    topic = st.text_input("Topic to inspect", placeholder="Example: Product launch date")
    if st.button("Analyze possible conflicts", type="primary", disabled=not topic.strip()):
        if not has_key:
            st.error("Configure GEMINI_API_KEY first.")
        elif collection.count() == 0:
            st.warning("Upload documents first.")
        else:
            with st.spinner("Comparing statements across documents..."):
                hits = search_knowledge(collection, topic, top_k=10)
                report = analyze_conflicts(api_key, topic, hits)
                st.markdown(report)
                st.caption("AI-generated conflict flags are suggestions, not verified facts. Check the original documents.")
            with st.expander("Evidence reviewed"):
                for h in hits:
                    st.markdown(f"**{h['filename']} — page {h['page']}**\n\n{h['text']}")
