from pathlib import Path
import os, re

def _chunk_text(text: str, limit: int = 1500):
    # Split on sentences, then pack into ~limit char chunks
    sents = re.split(r"(?<=[.!?])\s+", text.strip())
    chunk, total = [], 0
    for s in sents:
        if not s:
            continue
        if total + len(s) + 1 > limit and chunk:
            yield " ".join(chunk)
            chunk, total = [], 0
        chunk.append(s)
        total += len(s) + 1
    if chunk:
        yield " ".join(chunk)

def synthesize_tts(text: str, out_path: Path, rate: int | None = None, voice_name: str | None = None):
    """
    Offline TTS using pyttsx3 with chunking for long docs.
    Returns (ok: bool, message: str).
    """
    try:
        import pyttsx3
    except Exception as e:
        return False, f"pyttsx3 import error: {e}"

    try:
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if out_path.exists():
            try:
                out_path.unlink()
            except Exception:
                pass

        engine = pyttsx3.init()

        if rate is not None:
            try: engine.setProperty('rate', int(rate))
            except Exception: pass

        if voice_name:
            try:
                for v in engine.getProperty('voices') or []:
                    if voice_name.lower() in (v.name or '').lower():
                        engine.setProperty('voice', v.id)
                        break
            except Exception:
                pass

        # Queue all chunks to the SAME file; pyttsx3 will append in order.
        chunks = list(_chunk_text(text, limit=1500)) or [text[:1500]]
        for ch in chunks:
            engine.save_to_file(ch, str(out_path))

        engine.runAndWait()

        if not out_path.exists() or out_path.stat().st_size == 0:
            return False, "TTS produced empty file. On Linux, install 'espeak' or 'espeak-ng'. On macOS/Windows, ensure system voices are available."

        return True, "ok"
    except Exception as e:
        return False, f"TTS error: {e}"
