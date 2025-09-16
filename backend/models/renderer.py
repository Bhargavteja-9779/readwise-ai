from pathlib import Path
import re, html
from typing import Optional

import pyphen

def _bionic_chunk(word: str) -> str:
    """
    Bold roughly the first half of alphabetic part of a word.
    Keeps punctuation as-is.
    """
    letters = re.findall(r"[A-Za-z]+", word)
    if not letters:
        return html.escape(word)
    w = letters[0]
    cut = max(1, len(w)//2)
    before, after = w[:cut], w[cut:]
    rendered = f"<b>{html.escape(before)}</b>{html.escape(after)}"
    tail = word[len(w):]
    return rendered + html.escape(tail)

def _syllable_render(word: str, dic) -> str:
    """
    Use hyphenation points as syllable boundaries; each syllable is wrapped for styling.
    """
    base = re.match(r"([A-Za-z]+)(.*)$", word)
    if not base:
        return html.escape(word)
    w, tail = base.group(1), base.group(2)
    points = dic.inserted(w)  # e.g., com-put-er
    parts = points.split("-")
    return "".join(f"<span class='syll'>{html.escape(part)}</span>" for part in parts) + html.escape(tail)

def render_html(text: str, title: str, use_syllables: bool = False, use_bionic: bool = False) -> str:
    """
    Convert plain text into a dyslexia-friendly HTML document.
    - Larger base font size
    - Increased line-height and spacing
    - Avoid italics
    - Safe, legible fonts (Verdana/Arial/Helvetica/Courier/monospace)
    Optional:
      - Syllable highlighting (dotted underline)
      - First-chunk bolding ("bionic" style)
    """
    css = """
    <style>
      :root{
        --bg:#fffbe6;         /* soft cream reduces glare */
        --fg:#111;            /* near-black for comfort */
        --font: Verdana, Arial, Helvetica, "Computer Modern Unicode", Courier, monospace, sans-serif;
      }
      body{
        background:var(--bg);
        color:var(--fg);
        font-family:var(--font);
        font-size:18px;         /* ~12–14pt+ recommended */
        line-height:1.6;        /* ample line spacing */
        letter-spacing:0.06em;  /* modest letter spacing */
        word-spacing:0.16em;    /* extra word spacing */
        margin:2rem auto;
        max-width:70ch;         /* keep line length comfortable */
        padding:0 1rem;
      }
      h1{ margin:0 0 1rem 0; }
      p{ margin: 0 0 0.9rem 0; }
      em,i{ font-style: normal; } /* avoid italics */
      .syll { border-bottom: 1px dotted #bbb; padding-bottom: 0.02em; }
      .chips { display:flex; gap:.5rem; flex-wrap: wrap; margin:0.25rem 0 1rem; }
      .chip { background:#eee; padding:.25rem .5rem; border-radius:.5rem; }
    </style>
    """

    def transform_line(line: str) -> str:
        # Tokenize into words / whitespace / punctuation, preserving order
        tokens = re.findall(r"\w+|\s+|[^\w\s]", line, flags=re.UNICODE)
        out = []
        dic = pyphen.Pyphen(lang="en_US") if use_syllables else None
        for t in tokens:
            if t.isalpha():
                rendered = html.escape(t)
                if use_syllables:
                    rendered = _syllable_render(t, dic)
                if use_bionic:
                    rendered = _bionic_chunk(t)
                out.append(rendered)
            elif t.isspace():
                out.append(t)
            else:
                out.append(html.escape(t))
        return "".join(out)

    chips = []
    if use_syllables: chips.append("Syllable highlighting")
    if use_bionic:   chips.append("First-chunk bolding (bionic-style)")
    chips_html = "".join(f"<span class='chip'>{html.escape(c)}</span>" for c in chips) or "<span class='chip'>Default layout</span>"

    paras = []
    for raw in text.splitlines():
        if raw.strip():
            paras.append(f"<p>{transform_line(raw)}</p>")
        else:
            paras.append("<p>&nbsp;</p>")  # preserve blank lines

    return f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>{html.escape(title)}</title>
{css}
<body>
  <h1>{html.escape(title)}</h1>
  <div class="chips">{chips_html}</div>
  {''.join(paras)}
</body>
</html>"""
