"""实体卡提炼 pass：语料 txt → LLM 逐节抽取 → 实体卡 md + 别名表 JSON。

用法：uv run python scripts/extract_entity_cards.py --input <语料.txt> [--outdir data]
"""

import argparse
import json
import sys
from pathlib import Path

from app.core.extraction import (
    TYPE_ORDER,
    ExtractionParseError,
    extract_entity_cards,
    render_entity_cards_md,
)
from app.core.generation import GenerationError, build_generation_client
from app.core.parsing import decode_txt_bytes


def main() -> None:
    parser = argparse.ArgumentParser(description="实体卡提炼 pass")
    parser.add_argument("--input", required=True, help="语料 txt 路径")
    parser.add_argument("--outdir", default="data", help="产物输出目录（默认 data）")
    args = parser.parse_args()

    raw = Path(args.input).read_bytes()
    try:
        text = decode_txt_bytes(raw)
    except UnicodeDecodeError as exc:
        print(f"解码失败（非 UTF-8/GBK）: {exc}")
        sys.exit(1)

    try:
        result = extract_entity_cards(text, build_generation_client())
    except (GenerationError, ExtractionParseError) as exc:  # M5：对齐解码失败口径
        print(f"中止: {exc}")
        sys.exit(1)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stem = Path(args.input).stem

    md_path = outdir / f"{stem}-entity-cards.md"
    aliases_path = outdir / f"{stem}-aliases.json"
    report_path = outdir / f"{stem}-extraction-report.json"

    md_path.write_text(
        render_entity_cards_md(result.cards, source_name=stem), encoding="utf-8"
    )
    aliases_path.write_text(
        json.dumps(result.alias_table, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    cards_by_type = {t: sum(1 for c in result.cards if c.type == t) for t in TYPE_ORDER}
    report = {
        "sections_total": result.sections_total,
        "sections_failed": result.sections_failed,
        "failed_sections": result.failed_sections,
        "cards_by_type": cards_by_type,
        "alias_count": len(result.alias_table),
        "alias_conflicts": result.alias_conflicts,
    }
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(
        f"RESULT: sections ok={result.sections_total - result.sections_failed}"
        f"/{result.sections_total} "
        f"cards(person,place,event)={cards_by_type['person']},"
        f"{cards_by_type['place']},{cards_by_type['event']} "
        f"aliases={len(result.alias_table)} conflicts={len(result.alias_conflicts)}"
    )
    print(md_path)
    print(aliases_path)
    print(report_path)

    if result.sections_total > 0 and result.sections_failed == result.sections_total:
        sys.exit(1)  # M6：全败非零退出，防静默空手而归


if __name__ == "__main__":
    main()
