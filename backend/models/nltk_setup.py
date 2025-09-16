from pathlib import Path
import os

def ensure_punkt():
    """
    Make sure NLTK tokenizers 'punkt' and (for newer NLTK) 'punkt_tab' are present.
    Downloads into backend/data/nltk_data the first time.
    Returns (ok, info_message).
    """
    try:
        import nltk

        data_dir = Path(__file__).resolve().parent.parent / "data" / "nltk_data"
        data_dir.mkdir(parents=True, exist_ok=True)

        # Ensure NLTK looks here
        os.environ.setdefault("NLTK_DATA", str(data_dir))
        if str(data_dir) not in nltk.data.path:
            nltk.data.path.append(str(data_dir))

        # punkt
        try:
            nltk.data.find("tokenizers/punkt")
        except LookupError:
            nltk.download("punkt", download_dir=str(data_dir), quiet=True)

        # punkt_tab (needed by newer NLTK)
        try:
            nltk.data.find("tokenizers/punkt_tab")
        except LookupError:
            try:
                nltk.download("punkt_tab", download_dir=str(data_dir), quiet=True)
            except Exception:
                # Older NLTK may not have punkt_tab; that's OK.
                pass

        return True, f"NLTK data dir: {data_dir}"
    except Exception as e:
        return False, f"NLTK setup failed: {e}"
