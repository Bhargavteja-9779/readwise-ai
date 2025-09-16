from pathlib import Path
import pickle, re
from typing import List, Dict, Any
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

BASE = Path(__file__).resolve().parent.parent
DOC_DIR = BASE / "data" / "docs"
INDEX_DIR = BASE / "data" / "index"
INDEX_DIR.mkdir(parents=True, exist_ok=True)

def _chunk_paragraphs(text: str, min_len: int = 200) -> List[str]:
    # split on blank lines; merge tiny paras
    raw = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks, buf = [], []
    size = 0
    for p in raw:
        if size + len(p) < min_len:
            buf.append(p); size += len(p)
        else:
            if buf: chunks.append(" ".join(buf)); buf, size = [], 0
            chunks.append(p)
    if buf: chunks.append(" ".join(buf))
    return chunks or [text]

def build_index(doc_id: str, text: str) -> Dict[str, Any]:
    chunks = _chunk_paragraphs(text)
    vec = TfidfVectorizer(ngram_range=(1,2), max_features=20000, stop_words="english")
    X = vec.fit_transform(chunks)
    payload = {"chunks": chunks, "vectorizer": vec, "matrix": X}
    out = INDEX_DIR / f"{doc_id}.pkl"
    with open(out, "wb") as f:
        pickle.dump(payload, f)
    return {"doc_id": doc_id, "chunks": len(chunks), "path": str(out)}

def has_index(doc_id: str) -> bool:
    return (INDEX_DIR / f"{doc_id}.pkl").exists()

def search(doc_id: str, query: str, top_k: int = 5):
    p = INDEX_DIR / f"{doc_id}.pkl"
    if not p.exists():
        return []
    with open(p, "rb") as f:
        payload = pickle.load(f)
    vec, X, chunks = payload["vectorizer"], payload["matrix"], payload["chunks"]
    qv = vec.transform([query])
    sims = linear_kernel(qv, X).ravel()
    idxs = sims.argsort()[::-1][:max(1, int(top_k))]
    return [{"rank": i+1, "score": float(sims[j]), "text": chunks[j]} for i, j in enumerate(idxs)]
