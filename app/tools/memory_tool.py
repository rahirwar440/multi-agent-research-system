"""
VECTOR MEMORY TOOL — this is what turns the pipeline into "Agentic RAG".

Instead of always hitting the web, the Researcher Agent first checks this
local memory store for relevant prior research. Only if nothing useful is
found does it fall back to a live web search — and whatever it finds gets
saved back here for next time.

Implementation note: this uses scikit-learn's TF-IDF + cosine similarity
instead of a dedicated vector database (like Chroma). This was a deliberate
choice to avoid heavy compiled dependencies (Chroma's hnswlib requires a
C++ build toolchain and is notoriously unreliable to install on Windows).
scikit-learn ships precompiled wheels for all major platforms, so this
works out of the box everywhere.

The retrieval logic (embed -> compare -> rank -> threshold) is the same
pattern a "real" vector DB uses; `_load_store`/`_save_store` could be
swapped for Chroma/Pinecone/Qdrant later without touching the agent code
that calls query_memory()/save_memory().
"""
import os
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_STORE_PATH = "memory_store.pkl"


def _load_store() -> dict:
    if os.path.exists(_STORE_PATH):
        with open(_STORE_PATH, "rb") as f:
            return pickle.load(f)
    return {"topics": [], "documents": []}


def _save_store(store: dict) -> None:
    with open(_STORE_PATH, "wb") as f:
        pickle.dump(store, f)


def query_memory(topic: str, n_results: int = 2, min_similarity: float = 0.2) -> list[str]:
    """
    Searches memory for documents relevant to `topic`. Returns a list of
    matching document texts (empty list if nothing relevant enough is found).
    """
    store = _load_store()
    docs = store["documents"]
    if not docs:
        return []

    corpus = docs + [topic]
    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf_matrix = vectorizer.fit_transform(corpus)

    similarities = cosine_similarity(tfidf_matrix[-1], tfidf_matrix[:-1])[0]
    ranked = sorted(zip(docs, similarities), key=lambda pair: pair[1], reverse=True)

    return [doc for doc, sim in ranked[:n_results] if sim >= min_similarity]


def save_memory(topic: str, content: str) -> None:
    """Stores a new research summary in memory for future reuse."""
    store = _load_store()
    store["topics"].append(topic)
    store["documents"].append(content)
    _save_store(store)
