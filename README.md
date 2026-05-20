# PDF → HTML Converter

AI-powered PDF to HTML converter using Claude. Works on **any** PDF — spec sheets, reports, manuals, forms, mixed layouts.

## 🌐 Live App

Deploy to [streamlit.app](https://streamlit.io/cloud) in one click — see [Deploy](#deploy) below.

---

## Features

- ✅ Any PDF layout (tables, multi-column, forms, nested headers)
- ✅ Claude AI reads PDFs natively — no brittle text parsing
- ✅ 4 color themes (blue, green, gray, dark) with auto-detection
- ✅ Streamlit web UI + CLI script
- ✅ Progress bar with per-chunk status
- ✅ Download result as a single `.html` file

---

## Deploy

### Streamlit Community Cloud (free)

1. Fork this repo on GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Click **New app** → select your fork → set **Main file:** `app.py`
4. Click **Deploy**

No secrets needed at deploy time — users enter their own Anthropic API key in the sidebar.

> **Optional:** Add `ANTHROPIC_API_KEY` as a Streamlit secret to pre-fill the key field.

---

## Local Usage

### Streamlit app

```bash
pip install -r requirements.txt
streamlit run app.py
```

### CLI

```bash
pip install -r requirements.txt

export ANTHROPIC_API_KEY=sk-ant-...

# Basic
python pdf_to_html_ai.py report.pdf

# With options
python pdf_to_html_ai.py spec.pdf output.html --theme blue --model claude-sonnet-4-6
```

---

## Project Structure

```
├── app.py               # Streamlit web app
├── converter.py         # Shared conversion logic (used by app + CLI)
├── pdf_to_html_ai.py    # CLI wrapper
├── requirements.txt
└── README.md
```

---

## Options

| Option | Default | Description |
|--------|---------|-------------|
| `--model` | `claude-haiku-4-5-20251001` | Use `claude-sonnet-4-6` for complex layouts |
| `--theme` | `auto` | `blue` / `green` / `gray` / `dark` |
| `--chunk` | `4` | Pages per API call — lower for dense pages |
| `--pages` | all | Limit pages (useful for testing) |

---

## Requirements

- Python 3.9+
- Anthropic API key ([get one here](https://console.anthropic.com))

```
streamlit>=1.35.0
anthropic>=0.30.0
pypdf>=4.0.0
pdfplumber>=0.11.0
```
