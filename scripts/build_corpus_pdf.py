"""语料 PDF 构建 CLI：语料 txt → 自制排版 PDF。

用法：uv run python scripts/build_corpus_pdf.py --input corpus/sanguo.txt --output corpus/sanguo.pdf
"""

import argparse
import io
import sys
from pathlib import Path

from pypdf import PdfReader

from app.core.corpus_pdf import build_pdf_bytes
from app.core.parsing import decode_txt_bytes


def main() -> None:
    parser = argparse.ArgumentParser(description="语料 PDF 构建")
    parser.add_argument("--input", required=True, help="语料 txt 路径")
    parser.add_argument("--output", required=True, help="输出 PDF 路径")
    args = parser.parse_args()

    try:
        raw = Path(args.input).read_bytes()
    except OSError as exc:
        print(f"读取失败: {exc}")
        sys.exit(1)
    try:
        text = decode_txt_bytes(raw)
    except UnicodeDecodeError as exc:
        print(f"解码失败（非 UTF-8/GBK）: {exc}")
        sys.exit(1)
    try:
        pdf_bytes = build_pdf_bytes(text)
    except ValueError as exc:
        print(f"中止: {exc}")
        sys.exit(1)

    pages = len(PdfReader(io.BytesIO(pdf_bytes)).pages)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(pdf_bytes)

    print(f"RESULT: pages={pages} chars={len(text)}")
    print(output)


if __name__ == "__main__":
    main()
