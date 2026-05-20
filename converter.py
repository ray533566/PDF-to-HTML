"""
converter.py — shared PDF → HTML conversion logic
Used by both app.py (Streamlit) and pdf_to_html_ai.py (CLI)
"""

import base64
import html as html_lib
import io
import re
import textwrap

import anthropic

# ── Colour themes ─────────────────────────────────────────────────────────────

THEMES = {
    "blue": {
        "primary": "#0f2b4a", "accent": "#e8712a", "accent2": "#1a6eb5",
        "border": "#c8d6e5", "bg": "#f4f7fb", "text": "#1a2533",
        "text_light": "#4a607a", "row_alt": "#eef4fb",
        "header_meta": "#a8c0d8", "station_bg": "#dce9f5",
        "subheader": "#1a4878", "hover": "#d6e8fa",
        "label_bg": "#f0f5fb", "group_hd": "#2563a8",
        "th_border": "#1e4070",
    },
    "green": {
        "primary": "#1a3a2a", "accent": "#2ecc71", "accent2": "#27ae60",
        "border": "#c2d9c8", "bg": "#f2f8f4", "text": "#1a2e22",
        "text_light": "#4a7060", "row_alt": "#eaf5ee",
        "header_meta": "#90c8a0", "station_bg": "#d5ead9",
        "subheader": "#2a5e3a", "hover": "#c8e8d0",
        "label_bg": "#edf7f0", "group_hd": "#2a7a42",
        "th_border": "#2e5e3e",
    },
    "gray": {
        "primary": "#2c3e50", "accent": "#e74c3c", "accent2": "#3498db",
        "border": "#d5d8dc", "bg": "#f5f6fa", "text": "#2c3e50",
        "text_light": "#7f8c8d", "row_alt": "#eaecee",
        "header_meta": "#aeb6bf", "station_bg": "#d6eaf8",
        "subheader": "#34495e", "hover": "#d5d8dc",
        "label_bg": "#eaecee", "group_hd": "#2980b9",
        "th_border": "#2c3e50",
    },
    "dark": {
        "primary": "#1a1a2e", "accent": "#e94560", "accent2": "#0f3460",
        "border": "#2d2d44", "bg": "#16213e", "text": "#e0e0e0",
        "text_light": "#a0a0c0", "row_alt": "#1e2a45",
        "header_meta": "#7080a0", "station_bg": "#0f3460",
        "subheader": "#0a2540", "hover": "#253555",
        "label_bg": "#1e2a45", "group_hd": "#0f3460",
        "th_border": "#2d2d44",
    },
}

THEME_LABELS = {
    "blue":  "🔵 Blue",
    "green": "🟢 Green",
    "gray":  "⚫ Gray",
    "dark":  "🌙 Dark",
}

MODELS = {
    "claude-haiku-4-5-20251001":  "Haiku 4.5  — Fast & economical",
    "claude-sonnet-4-6":          "Sonnet 4.6 — Balanced (recommended)",
}


def auto_theme(filename: str) -> str:
    n = filename.lower()
    if "dr8" in n:
        return "green"
    if "2fr4" in n or "2xfr4" in n:
        return "blue"
    return "gray"


# ── CSS builder ───────────────────────────────────────────────────────────────

def build_css(t: dict) -> str:
    return f"""<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');
:root {{
  --primary:{t['primary']};--accent:{t['accent']};--accent2:{t['accent2']};
  --border:{t['border']};--bg:{t['bg']};--bg-card:#ffffff;
  --text:{t['text']};--text-light:{t['text_light']};--row-alt:{t['row_alt']};
}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{color-scheme:light;font-family:'IBM Plex Sans',sans-serif;background:{t['bg']};background-color:{t['bg']};color:{t['text']};font-size:13px;line-height:1.6}}
.page-header{{background:var(--primary);color:white;padding:28px 48px 22px;border-bottom:4px solid {t['accent']}}}
.badge{{display:inline-block;background:{t['accent2']};color:white;font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;padding:3px 10px;border-radius:2px;margin-bottom:10px}}
.page-header h1{{font-size:21px;font-weight:700}}
.page-header .meta{{margin-top:8px;font-size:12px;color:{t['header_meta']};font-family:'IBM Plex Mono',monospace}}
.container{{max-width:1200px;margin:0 auto;padding:32px 48px 60px}}
h2{{font-size:14px;font-weight:600;color:var(--primary);background:{t['station_bg']};border-left:4px solid {t['accent2']};padding:8px 16px;margin:28px 0 12px;border-radius:0 3px 3px 0}}
h3{{font-size:13px;font-weight:600;color:var(--primary);margin:20px 0 8px;padding-bottom:4px;border-bottom:1px solid var(--border)}}
p{{margin:10px 0;line-height:1.7}}
ul,ol{{margin:8px 0 8px 24px}}
li{{margin:4px 0}}
table{{width:100%;border-collapse:collapse;font-size:12px;background:var(--bg-card);box-shadow:0 1px 4px rgba(0,0,0,.07);border-radius:4px;overflow:hidden;margin-bottom:16px}}
thead tr{{background:var(--primary);color:white}}
thead th{{padding:9px 12px;text-align:center;font-weight:600;font-size:11.5px;border-right:1px solid {t['th_border']}}}
thead th:last-child{{border-right:none}}
thead tr.subheader{{background:{t['subheader']}}}
thead tr.subheader th{{font-size:11px;font-weight:500;padding:6px 10px}}
.col-group{{background:{t['group_hd']} !important;text-align:center}}
tbody tr{{border-bottom:1px solid var(--border)}}
tbody tr:nth-child(even){{background:var(--row-alt)}}
tbody tr:hover{{background:{t['hover']}}}
td{{padding:7px 12px;text-align:center;border-right:1px solid var(--border);font-family:'IBM Plex Mono',monospace;font-size:11.5px}}
td.label{{text-align:left;font-family:'IBM Plex Sans',sans-serif;font-weight:500;background:{t['label_bg']};border-right:2px solid var(--border);min-width:180px}}
td:last-child{{border-right:none}}
.info-box{{background:var(--bg-card);border:1px solid var(--border);border-left:4px solid {t['accent2']};border-radius:4px;padding:14px 20px;margin-bottom:24px;font-size:12.5px;color:var(--text-light)}}
.info-box strong{{color:var(--text)}}
.doc-meta{{margin-top:24px;display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}}
.doc-meta-item{{background:var(--bg-card);border:1px solid var(--border);border-radius:4px;padding:12px 16px}}
.doc-meta-item .label{{font-size:10px;text-transform:uppercase;letter-spacing:1px;color:var(--text-light);margin-bottom:4px}}
.doc-meta-item .value{{font-size:13px;font-weight:600}}
pre,code{{font-family:'IBM Plex Mono',monospace;background:var(--row-alt);border-radius:3px;padding:2px 6px;font-size:11.5px}}
pre{{padding:12px 16px;overflow-x:auto;margin:10px 0}}
@media print{{body{{background:white}}.container{{padding:16px}}}}
</style>"""


# ── Claude prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = textwrap.dedent("""
You are an expert document converter. Convert PDF content to clean semantic HTML.

RULES — follow exactly:
- Return ONLY the HTML body content. No <!DOCTYPE>, <html>, <head>, <style>, <body> tags.
- Do NOT wrap in markdown code fences.
- Start directly with the first element (e.g. <h2>, <p>, <table>).

STRUCTURE:
- <h2> for major sections/station titles.
- <h3> for sub-sections.
- <p> for paragraphs.
- ALL tables → <table><thead><tbody> with proper <th> and <td>.
- Temperature-group tables: top row uses colspan="2" cells with class="col-group";
  sub-row uses class="subheader" for AOI Spec / AWS Spec pairs.
- First <td> of each data row → class="label".
- Multi-line cell content → use <br>.

CONTENT:
- Preserve ALL values exactly — no paraphrasing, no omissions.
- Blank/missing cells → em-dash: —
- Keep special chars: ℃ ≥ ≤ ± × ⁻ and wavelength/BER values verbatim.

METADATA FOOTER:
- Render doc-info blocks as:
  <div class="doc-meta">
    <div class="doc-meta-item">
      <div class="label">KEY</div><div class="value">VALUE</div>
    </div>
  </div>
""").strip()


# ── PDF chunking ──────────────────────────────────────────────────────────────

def split_pdf_to_b64_chunks(pdf_bytes: bytes, chunk_size: int) -> list[str]:
    """Split PDF bytes into chunks of `chunk_size` pages, return list of b64 strings."""
    try:
        from pypdf import PdfReader, PdfWriter

        reader = PdfReader(io.BytesIO(pdf_bytes))
        total  = len(reader.pages)
        chunks = []
        for start in range(0, total, chunk_size):
            writer = PdfWriter()
            for i in range(start, min(start + chunk_size, total)):
                writer.add_page(reader.pages[i])
            buf = io.BytesIO()
            writer.write(buf)
            chunks.append(base64.standard_b64encode(buf.getvalue()).decode())
        return chunks
    except Exception:
        return [base64.standard_b64encode(pdf_bytes).decode()]


def get_page_count(pdf_bytes: bytes) -> int:
    try:
        from pypdf import PdfReader
        return len(PdfReader(io.BytesIO(pdf_bytes)).pages)
    except Exception:
        return 0


# ── Single Claude call ────────────────────────────────────────────────────────

def call_claude(client: anthropic.Anthropic, model: str,
                b64_pdf: str, page_hint: str) -> str:
    """Call Claude with one PDF chunk, return raw HTML fragment."""
    resp = client.messages.create(
        model=model,
        max_tokens=8000,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "document",
                    "source": {
                        "type": "base64",
                        "media_type": "application/pdf",
                        "data": b64_pdf,
                    },
                },
                {
                    "type": "text",
                    "text": (
                        f"Convert this PDF ({page_hint}) to HTML per instructions. "
                        "Return ONLY the body fragment — no fences, no outer tags."
                    ),
                },
            ],
        }],
    )
    text = resp.content[0].text.strip()
    # Strip accidental markdown fences
    text = re.sub(r"^```[a-z]*\n?", "", text)
    text = re.sub(r"\n?```$",       "", text)
    return text.strip()


# ── Full conversion ───────────────────────────────────────────────────────────

def convert(
    pdf_bytes: bytes,
    filename:  str,
    api_key:   str,
    model:     str   = "claude-haiku-4-5-20251001",
    theme:     str   = "auto",
    chunk_size: int  = 4,
    progress_cb=None,   # callable(current, total, message) or None
) -> str:
    """
    Convert PDF bytes → complete HTML string.
    progress_cb(step, total, msg) is called before each API call.
    """
    if theme == "auto":
        theme = auto_theme(filename)
    t = THEMES.get(theme, THEMES["gray"])

    client = anthropic.Anthropic(api_key=api_key)

    # Split into chunks
    chunks     = split_pdf_to_b64_chunks(pdf_bytes, chunk_size)
    total_pgs  = get_page_count(pdf_bytes)
    n_chunks   = len(chunks)

    fragments: list[str] = []
    for i, b64 in enumerate(chunks):
        start_pg = i * chunk_size + 1
        end_pg   = min((i + 1) * chunk_size, total_pgs or (i + 1) * chunk_size)
        hint     = f"pages {start_pg}–{end_pg}"

        if progress_cb:
            progress_cb(i, n_chunks, f"Converting {hint} …")

        try:
            frag = call_claude(client, model, b64, hint)
            # If Claude returns empty/whitespace, show a fallback
            if not frag.strip():
                frag = f'<p style="color:#888;font-style:italic;">No content extracted from {hint}.</p>'
            fragments.append(frag)
        except Exception as e:
            err_msg = html_lib.escape(str(e))
            fragments.append(
                f'<div style="background:#fff0f0;border-left:4px solid #e74c3c;'
                f'padding:14px 18px;border-radius:4px;margin:16px 0;">'
                f'<strong style="color:#c0392b;">⚠ Conversion error ({hint})</strong><br>'
                f'<code style="font-size:12px;color:#555;">{err_msg}</code>'
                f'</div>'
            )

    if progress_cb:
        progress_cb(n_chunks, n_chunks, "Assembling HTML …")

    body = "\n\n".join(fragments)
    esc_name = html_lib.escape(filename)
    css = build_css(t)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="light">
<title>{esc_name}</title>
{css}
</head>
<body style="background-color:{t['bg']};color:{t['text']};margin:0;padding:0;font-family:sans-serif;">
<div class="page-header" style="background:{t['primary']};color:white;padding:28px 48px 22px;border-bottom:4px solid {t['accent']};">
  <div class="badge" style="display:inline-block;background:{t['accent2']};color:white;font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;padding:3px 10px;border-radius:2px;margin-bottom:10px;">PDF → HTML</div>
  <h1 style="font-size:21px;font-weight:700;color:white;margin:0;">{esc_name}</h1>
  <div class="meta" style="margin-top:8px;font-size:12px;color:{t['header_meta']};">Converted by PDF→HTML AI · Powered by Claude</div>
</div>
<div class="container" style="max-width:1200px;margin:0 auto;padding:32px 48px 60px;">
{body}
</div>
</body>
</html>
"""
