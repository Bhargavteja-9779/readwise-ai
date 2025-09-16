def _naive_summary(text: str, max_sentences: int = 5) -> str:
    """
    Fallback: very simple sentence selection without external data.
    Picks the longest unique sentences (a crude proxy for informativeness).
    """
    import re
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    if not sents:
        return "[empty document]"
    # De-duplicate while preserving order
    seen = set()
    uniq = []
    for s in sents:
        key = s.lower()
        if key not in seen:
            seen.add(key)
            uniq.append(s)
    uniq.sort(key=len, reverse=True)
    return " ".join(uniq[:max(1, int(max_sentences))])

def summarize_text(text: str, max_sentences: int = 5) -> str:
    """
    Extractive summarization via TextRank (sumy) with robust fallbacks.
    - Ensures NLTK 'punkt' (and 'punkt_tab' if needed) is available.
    - If anything fails, returns a naive but deterministic summary.
    """
    if not text.strip():
        return "[empty document]"

    # Ensure NLTK data exists
    try:
        from .nltk_setup import ensure_punkt
        ok, _ = ensure_punkt()
    except Exception:
        ok = False

    # Try TextRank if NLTK setup looked okay
    if ok:
        try:
            from sumy.parsers.plaintext import PlaintextParser
            from sumy.nlp.tokenizers import Tokenizer
            from sumy.summarizers.text_rank import TextRankSummarizer
            parser = PlaintextParser.from_string(text, Tokenizer("english"))
            summarizer = TextRankSummarizer()
            sentences = summarizer(parser.document, max(1, int(max_sentences)))
            out = " ".join(str(s) for s in sentences)
            if out.strip():
                return out
        except Exception:
            pass  # fall through to naive summary

    # Fallback path
    return _naive_summary(text, max_sentences=max_sentences)
