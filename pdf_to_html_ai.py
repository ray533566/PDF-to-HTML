"""
pdf_to_html_ai.py — CLI interface for the PDF → HTML converter
Reuses the same converter.py used by the Streamlit app.

Usage:
    python pdf_to_html_ai.py input.pdf [output.html] [options]

Options:
    --api-key KEY      Anthropic API key (or set ANTHROPIC_API_KEY env var)
    --model MODEL      claude-haiku-4-5-20251001 | claude-sonnet-4-6
    --theme THEME      auto | blue | green | gray | dark
    --chunk N          Pages per API call (default: 4)
    --pages N          Max pages to process (0 = all)
    --verbose          Show progress details

Examples:
    export ANTHROPIC_API_KEY=sk-ant-...
    python pdf_to_html_ai.py report.pdf
    python pdf_to_html_ai.py spec.pdf out.html --theme blue --model claude-sonnet-4-6
"""

import argparse
import os
import sys
from pathlib import Path

from converter import MODELS, THEME_LABELS, convert, get_page_count


def main():
    parser = argparse.ArgumentParser(
        description="AI-powered PDF → HTML converter (CLI)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("input",  help="Input PDF file")
    parser.add_argument("output", nargs="?", help="Output HTML (default: <input>.html)")
    parser.add_argument("--api-key", default="")
    parser.add_argument("--model",   default="claude-haiku-4-5-20251001",
                        choices=list(MODELS.keys()))
    parser.add_argument("--theme",   default="auto",
                        choices=["auto", "blue", "green", "gray", "dark"])
    parser.add_argument("--chunk",   type=int, default=4)
    parser.add_argument("--pages",   type=int, default=0)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    pdf_path = Path(args.input)
    if not pdf_path.exists():
        sys.exit(f"Error: file not found — {pdf_path}")

    out_path = Path(args.output) if args.output else pdf_path.with_suffix(".html")
    api_key  = args.api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        sys.exit(
            "Error: no API key.\n"
            "  Set ANTHROPIC_API_KEY env var or pass --api-key KEY"
        )

    pdf_bytes = pdf_path.read_bytes()
    total_pgs = get_page_count(pdf_bytes)

    print(f"PDF    : {pdf_path.name}  ({total_pgs} pages)")
    print(f"Model  : {MODELS.get(args.model, args.model)}")
    print(f"Theme  : {args.theme}")
    print(f"Output : {out_path}")
    print()

    # Trim to --pages limit
    if args.pages and args.pages < total_pgs:
        from pypdf import PdfReader, PdfWriter
        import io
        reader = PdfReader(io.BytesIO(pdf_bytes))
        writer = PdfWriter()
        for i in range(args.pages):
            writer.add_page(reader.pages[i])
        buf = io.BytesIO()
        writer.write(buf)
        pdf_bytes = buf.getvalue()
        print(f"Trimmed to first {args.pages} pages.\n")

    def progress(step, total, msg):
        if args.verbose or step == total:
            print(f"[{step}/{total}] {msg}")
        else:
            print(f"  {msg}")

    html = convert(
        pdf_bytes   = pdf_bytes,
        filename    = pdf_path.name,
        api_key     = api_key,
        model       = args.model,
        theme       = args.theme,
        chunk_size  = args.chunk,
        progress_cb = progress,
    )

    out_path.write_text(html, encoding="utf-8")
    print(f"\n✓ Done → {out_path}  ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
