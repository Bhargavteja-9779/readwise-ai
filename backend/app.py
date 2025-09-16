import uuid
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Form, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from models.text_utils import extract_text
from models.renderer import render_html
from models.tts import synthesize_tts
from models.summarizer import summarize_text
from models.analytics import readability_report
from models.indexer import build_index, has_index, search as idx_search
from models.qa import answer as qa_answer
from models.db import init_db, SessionLocal, User, Document
from models.security import hash_password, verify_password, create_access_token, decode_access_token

BASE_DIR = Path(__file__).parent
DOC_DIR = BASE_DIR / "data" / "docs"
STATIC_DIR = BASE_DIR / "static"
DOC_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)
init_db()

app = FastAPI(title="ReadWise AI (Full stack: Search + QA + Auth)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# --------- helpers ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_current_username(authorization: Optional[str] = Header(default=None)) -> Optional[str]:
    """
    Reads 'Authorization: Bearer <token>' and returns username or None.
    Does not enforce auth; endpoints can choose to require it.
    """
    if not authorization or " " not in authorization:
        return None
    scheme, token = authorization.split(" ", 1)
    if scheme.lower() != "bearer":
        return None
    return decode_access_token(token)

def _find_doc_path(doc_id: str) -> Optional[Path]:
    for p in DOC_DIR.glob(f"{doc_id}.*"):
        return p
    return None

# --------- system ----------
@app.get("/")
def root():
    return {"message": "ReadWise AI backend full stack ready."}

@app.get("/health")
def health():
    return {"ok": True, "step": "full"}

# --------- auth ----------
@app.post("/api/auth/register")
def register(username: str = Form(...), password: str = Form(...), db=Depends(get_db)):
    username = username.strip().lower()
    if not username or not password:
        raise HTTPException(400, "username/password required")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(400, "username taken")
    u = User(username=username, password_hash=hash_password(password))
    db.add(u); db.commit()
    return {"ok": True, "msg": "registered"}

@app.post("/api/auth/login")
def login(username: str = Form(...), password: str = Form(...), db=Depends(get_db)):
    username = username.strip().lower()
    u = db.query(User).filter(User.username == username).first()
    if not u or not verify_password(password, u.password_hash):
        raise HTTPException(401, "invalid credentials")
    token = create_access_token(username)
    return {"ok": True, "access_token": token, "token_type": "bearer"}

@app.get("/api/me")
def me(current: Optional[str] = Depends(get_current_username)):
    if not current:
        raise HTTPException(401, "not authenticated")
    return {"username": current}

# --------- docs ----------
@app.get("/api/list_docs")
def list_docs(db=Depends(get_db), current: Optional[str] = Depends(get_current_username)):
    # list files plus index status; owner filtering if logged in
    items = []
    for p in DOC_DIR.iterdir():
        if not p.is_file(): 
            continue
        doc_id = p.stem
        owner = None
        if current:
            drow = db.query(Document).filter(Document.doc_id == doc_id).first()
            owner = (drow.owner.username if drow and drow.owner else None)
        items.append({"doc_id": doc_id, "file": p.name, "bytes": p.stat().st_size, "indexed": has_index(doc_id), "owner": owner})
    return {"docs": sorted(items, key=lambda x: x["file"])}

@app.post("/api/upload")
async def upload(file: UploadFile = File(...), db=Depends(get_db), current: Optional[str] = Depends(get_current_username)):
    ext = "".join(Path(file.filename).suffixes).lower()
    if ext not in [".txt", ".pdf"]:
        raise HTTPException(400, "Only .txt and .pdf are supported")
    doc_id = str(uuid.uuid4())[:8]
    save_path = DOC_DIR / f"{doc_id}{ext}"
    contents = await file.read()
    save_path.write_bytes(contents)
    # save record (owner is optional)
    owner = db.query(User).filter(User.username == current).first() if current else None
    db.add(Document(doc_id=doc_id, filename=file.filename, owner=owner))
    db.commit()
    text = extract_text(save_path)
    return {"doc_id": doc_id, "filename": file.filename, "stored_as": save_path.name, "chars": len(text), "preview": text[:1000]}

@app.get("/api/text/{doc_id}")
def get_text(doc_id: str):
    target = _find_doc_path(doc_id)
    if not target or not target.exists():
        raise HTTPException(404, "Document not found")
    return {"doc_id": doc_id, "text": extract_text(target)}

# --------- renderer / tts / nlp ----------
@app.post("/api/transform")
def transform(doc_id: str = Form(...), syllables: bool = Form(False), bionic: bool = Form(False)):
    target = _find_doc_path(doc_id)
    if not target:
        raise HTTPException(404, "Document not found")
    html_content = render_html(extract_text(target), title=target.name, use_syllables=syllables, use_bionic=bionic)
    out = STATIC_DIR / f"{doc_id}.html"
    out.write_text(html_content, encoding="utf-8")
    return {"url": f"/static/{out.name}", "syllables": syllables, "bionic": bionic}

@app.post("/api/tts")
def api_tts(doc_id: str = Form(...), rate: int | None = Form(default=None), voice_name: str | None = Form(default=None), sample: bool = Form(default=False)):
    target = _find_doc_path(doc_id)
    if not target:
        raise HTTPException(404, "Document not found")
    text = extract_text(target)
    if sample:
        text = text[:1500]
    out_wav = STATIC_DIR / f"{doc_id}.wav"
    ok, msg = synthesize_tts(text, out_wav, rate=rate, voice_name=voice_name)
    if not ok:
        raise HTTPException(500, msg)
    return {"url": f"/static/{out_wav.name}"}

@app.post("/api/summarize")
def api_summarize(doc_id: str = Form(...), sentences: int = Form(5)):
    target = _find_doc_path(doc_id)
    if not target:
        raise HTTPException(404, "Document not found")
    summary = summarize_text(extract_text(target), max_sentences=max(1, int(sentences)))
    return {"summary": summary}

@app.post("/api/readability")
def api_readability(doc_id: str = Form(...)):
    target = _find_doc_path(doc_id)
    if not target:
        raise HTTPException(404, "Document not found")
    report = readability_report(extract_text(target))
    if "error" in report:
        raise HTTPException(500, report["error"])
    return report

# --------- indexing / search / qa ----------
@app.post("/api/index")
def api_index(doc_id: str = Form(...)):
    target = _find_doc_path(doc_id)
    if not target:
        raise HTTPException(404, "Document not found")
    info = build_index(doc_id, extract_text(target))
    return {"doc_id": doc_id, "chunks": info["chunks"]}

@app.get("/api/index/status/{doc_id}")
def api_index_status(doc_id: str):
    return {"doc_id": doc_id, "indexed": has_index(doc_id)}

@app.post("/api/search")
def api_search(doc_id: str = Form(...), query: str = Form(...), top_k: int = Form(5)):
    results = idx_search(doc_id, query, top_k=top_k) or []
    return {"results": results}

@app.post("/api/qa")
def api_qa(doc_id: str = Form(...), question: str = Form(...), top_k: int = Form(5)):
    hits = idx_search(doc_id, question, top_k=top_k) or []
    contexts = [h["text"] for h in hits]
    if not contexts:
        raise HTTPException(400, "Document not indexed yet. Call /api/index first.")
    ans, meta = qa_answer(question, contexts)
    return {"answer": ans, "meta": meta, "contexts": hits}
