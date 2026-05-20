"""
app.py — Streamlit web app: PDF → HTML converter powered by Claude AI
Deploy to streamlit.app by connecting this GitHub repo.
"""

import streamlit as st
from pathlib import Path

from converter import (
    MODELS, THEME_LABELS, THEMES, auto_theme, convert, get_page_count,
)

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="PDF → HTML Converter",
    page_icon="📄",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────

st.markdown("""
<style>
/* Main background */
[data-testid="stAppViewContainer"] {
    background: linear-gradient(135deg, #0f2b4a 0%, #1a3a5c 100%);
}
[data-testid="stMain"] {
    background: transparent;
}

/* Card container */
.main-card {
    background: white;
    border-radius: 12px;
    padding: 32px 36px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.25);
    margin-bottom: 20px;
}

/* Title */
.app-title {
    font-family: 'IBM Plex Sans', sans-serif;
    font-size: 28px;
    font-weight: 700;
    color: white;
    margin-bottom: 4px;
    text-align: center;
}
.app-subtitle {
    font-size: 14px;
    color: #a8c0d8;
    text-align: center;
    margin-bottom: 24px;
}

/* Download button */
[data-testid="stDownloadButton"] button {
    background: #1a6eb5 !important;
    color: white !important;
    border: none !important;
    border-radius: 6px !important;
    font-weight: 600 !important;
    width: 100%;
    padding: 12px !important;
    font-size: 15px !important;
}
[data-testid="stDownloadButton"] button:hover {
    background: #155a9a !important;
}

/* Convert button */
[data-testid="baseButton-primary"] {
    background: #e8712a !important;
    border: none !important;
    border-radius: 6px !important;
    font-weight: 600 !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #0a1f35;
}
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] p {
    color: #c8daea !important;
}
[data-testid="stSidebar"] h3 {
    color: white !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    border: 2px dashed #c8d6e5;
    border-radius: 8px;
    padding: 8px;
}

/* Success/info boxes */
.stAlert {
    border-radius: 8px;
}

/* Expander (preview) */
.streamlit-expanderHeader {
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

# ── Sidebar: Settings ─────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("### ⚙️ Settings")
    st.divider()

    api_key = st.text_input(
        "Anthropic API Key",
        type="password",
        placeholder="sk-ant-...",
        help="Get your key at console.anthropic.com",
    )

    st.divider()
    st.markdown("**Model**")
    model = st.selectbox(
        "model",
        options=list(MODELS.keys()),
        format_func=lambda k: MODELS[k],
        index=1,
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown("**Color Theme**")
    theme_choice = st.selectbox(
        "theme",
        options=["auto"] + list(THEME_LABELS.keys()),
        format_func=lambda k: "🔄 Auto-detect" if k == "auto" else THEME_LABELS[k],
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown("**Advanced**")
    chunk_size = st.slider(
        "Pages per API call",
        min_value=1, max_value=10, value=4,
        help="Lower = more API calls but handles complex pages better.",
    )

    st.divider()
    st.markdown("""
    <div style='font-size:11px;color:#7090b0;line-height:1.6'>
    📖 <a href='https://console.anthropic.com' target='_blank' style='color:#5090c0'>Get API key</a><br>
    🐙 <a href='https://github.com' target='_blank' style='color:#5090c0'>View on GitHub</a><br><br>
    Your API key is never stored.
    </div>
    """, unsafe_allow_html=True)


# ── Main UI ───────────────────────────────────────────────────────────────────

st.markdown('<div class="app-title">📄 PDF → HTML Converter</div>', unsafe_allow_html=True)
st.markdown('<div class="app-subtitle">AI-powered · Any PDF layout · Powered by Claude</div>', unsafe_allow_html=True)

uploaded = st.file_uploader(
    "Upload a PDF",
    type=["pdf"],
    help="Any PDF — spec sheets, reports, manuals, forms, etc.",
)

if uploaded:
    pdf_bytes = uploaded.read()
    filename  = uploaded.name
    pages     = get_page_count(pdf_bytes)
    theme_str = auto_theme(filename) if theme_choice == "auto" else theme_choice

    # Info row
    col1, col2, col3 = st.columns(3)
    col1.metric("File", Path(filename).stem[:20])
    col2.metric("Pages", pages)
    col3.metric("Theme", THEME_LABELS.get(theme_str, theme_str).split()[-1])

    st.divider()

    # ── Convert button ────────────────────────────────────────────────────
    if not api_key:
        st.warning("⚠️  Enter your Anthropic API key in the sidebar to convert.")
    else:
        if st.button("🚀  Convert to HTML", type="primary", use_container_width=True):

            progress_bar = st.progress(0, text="Starting …")
            status_text  = st.empty()
            n_chunks     = max(1, -(-pages // chunk_size))  # ceiling div

            def on_progress(step: int, total: int, msg: str):
                pct = int(step / total * 100) if total else 0
                progress_bar.progress(pct, text=msg)
                status_text.markdown(
                    f"`[{step}/{total}]` {msg}", unsafe_allow_html=False
                )

            try:
                html_out = convert(
                    pdf_bytes   = pdf_bytes,
                    filename    = filename,
                    api_key     = api_key,
                    model       = model,
                    theme       = theme_str,
                    chunk_size  = chunk_size,
                    progress_cb = on_progress,
                )

                progress_bar.progress(100, text="✅  Done!")
                status_text.empty()

                st.success(
                    f"✅  Converted **{filename}** → HTML  "
                    f"({len(html_out):,} bytes, {pages} pages)"
                )

                # Store in session so preview persists across reruns
                st.session_state["html_out"]  = html_out
                st.session_state["html_name"] = Path(filename).stem + ".html"

            except Exception as e:
                progress_bar.empty()
                status_text.empty()
                st.error(f"❌  Conversion failed: {e}")

    # ── Download + Preview (persist after button rerun) ───────────────────
    if "html_out" in st.session_state:
        st.divider()

        dl_col, _ = st.columns([1, 2])
        with dl_col:
            st.download_button(
                label    = "⬇️  Download HTML",
                data     = st.session_state["html_out"].encode("utf-8"),
                file_name= st.session_state["html_name"],
                mime     = "text/html",
                use_container_width=True,
            )

        with st.expander("👁  Preview (first 8 000 chars of HTML)", expanded=False):
            st.code(
                st.session_state["html_out"][:8000] + "\n… (truncated)",
                language="html",
            )

# ── Empty state ───────────────────────────────────────────────────────────────
else:
    st.info(
        "👆 Upload any PDF above to get started. "
        "Works with spec sheets, reports, manuals, forms, and more."
    )

    with st.expander("ℹ️  How it works"):
        st.markdown("""
1. **Upload** any PDF (no format restrictions)
2. **Claude AI** reads each page natively — understands tables, columns, forms
3. **Styled HTML** is generated with clean structure and colour coding
4. **Download** the result as a single `.html` file

**Tips:**
- Use **Haiku** for fast/cheap conversion of simple documents
- Use **Sonnet** for complex layouts, dense tables, or mixed content
- Lower the *Pages per API call* slider if tables are getting cut off
- The **Auto** theme picks colours based on the filename
        """)
