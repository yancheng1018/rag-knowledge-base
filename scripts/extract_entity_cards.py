"""实体卡提炼 pass：语料 txt → LLM 逐节抽取 → 实体卡 md + 抽取报告。

用法（全量）：
uv run python scripts/extract_entity_cards.py --input <语料.txt> [--outdir data] \
    [--alias-table corpus/sanguo-aliases.json]

用法（仅替换目标主人物卡）：
uv run python scripts/extract_entity_cards.py --input corpus/sanguo.txt --outdir corpus \
    --alias-table corpus/sanguo-aliases.json \
    --base-cards corpus/sanguo-entity-cards.md \
    --targets 關羽,張飛,許褚,典韋,曹丕,曹叡,諸葛亮,姜維,劉備

alias 表唯一源是 --alias-table 指向的 JSON；脚本不再输出 {stem}-aliases.json。
"""

import argparse
import json
import sys
import time
from pathlib import Path

from app.core.extraction import (
    TYPE_ORDER,
    EntityCard,
    ExtractionParseError,
    extract_entity_cards,
    match_target_card,
    parse_entity_cards_md,
    render_entity_cards_md,
    splice_entity_cards,
)
from app.core.generation import GenerationError, build_generation_client
from app.core.parsing import decode_txt_bytes


def _load_alias_table(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("alias 表顶层必须是对象")
    table: dict[str, str] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise TypeError("alias 表键/值必须都是字符串")
        table[key] = value
    return table


def _parse_targets(raw: str) -> list[str]:
    targets = [item.strip() for item in raw.split(",") if item.strip()]
    if not targets:
        raise ValueError("--targets 不能为空")
    return targets


def main() -> None:
    parser = argparse.ArgumentParser(description="实体卡提炼 pass")
    parser.add_argument("--input", required=True, help="语料 txt 路径")
    parser.add_argument("--outdir", default="data", help="产物输出目录（默认 data）")
    parser.add_argument(
        "--alias-table", default=None, help="alias→canonical 表 JSON（唯一源）"
    )
    parser.add_argument(
        "--base-cards", default=None, help="既有实体卡 md（替换模式的基准）"
    )
    parser.add_argument(
        "--targets", default=None, help="逗号分隔的 canonical 主人物名（替换模式）"
    )
    args = parser.parse_args()

    if (args.base_cards is None) != (args.targets is None):
        parser.error("--base-cards 与 --targets 必须同时提供")

    alias_table: dict[str, str] | None = None
    if args.alias_table is not None:
        try:
            alias_table = _load_alias_table(Path(args.alias_table))
        except (
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
            TypeError,
            ValueError,
        ) as exc:
            print(f"读取 alias 表失败: {exc}")
            sys.exit(2)

    base_cards: list[EntityCard] | None = None
    targets: list[str] = []
    if args.base_cards is not None:
        try:
            base_cards = parse_entity_cards_md(
                Path(args.base_cards).read_text(encoding="utf-8")
            )
            targets = _parse_targets(args.targets or "")
        except (OSError, UnicodeDecodeError, TypeError, ValueError) as exc:
            print(f"读取 base 卡/参数失败: {exc}")
            sys.exit(2)

    raw = Path(args.input).read_bytes()
    try:
        text = decode_txt_bytes(raw)
    except UnicodeDecodeError as exc:
        print(f"解码失败（非 UTF-8/GBK）: {exc}")
        sys.exit(1)

    started = time.monotonic()
    try:
        result = extract_entity_cards(text, build_generation_client(), alias_table)
    except (GenerationError, ExtractionParseError) as exc:  # M5：对齐解码失败口径
        print(f"中止: {exc}")
        sys.exit(1)
    elapsed_seconds = round(time.monotonic() - started, 3)

    cards = result.cards
    replaced_cards: list[str] = []
    retained_cards = 0
    if base_cards is not None:
        replaced_cards = [
            card.name
            for card in base_cards
            if match_target_card(card, targets, alias_table)
        ]
        retained_cards = len(base_cards) - len(replaced_cards)
        try:
            cards = splice_entity_cards(base_cards, result.cards, targets, alias_table)
        except ValueError as exc:
            print(f"替换失败: {exc}")
            sys.exit(1)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stem = Path(args.input).stem

    md_path = outdir / f"{stem}-entity-cards.md"
    report_path = outdir / f"{stem}-extraction-report.json"

    md_path.write_text(
        render_entity_cards_md(cards, source_name=stem), encoding="utf-8"
    )
    cards_by_type = {t: sum(1 for c in cards if c.type == t) for t in TYPE_ORDER}
    report = {
        "sections_total": result.sections_total,
        "sections_failed": result.sections_failed,
        "failed_sections": result.failed_sections,
        "cards_by_type": cards_by_type,
        "cards_total": len(cards),
        "alias_count": len(result.alias_table),
        "alias_conflicts": result.alias_conflicts,
        "targets": targets,
        "replaced_cards": replaced_cards,
        "retained_cards": retained_cards,
        "elapsed_seconds": elapsed_seconds,
    }
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(
        f"RESULT: sections ok={result.sections_total - result.sections_failed}"
        f"/{result.sections_total} "
        f"cards(person,place,event)={cards_by_type['person']},"
        f"{cards_by_type['place']},{cards_by_type['event']} "
        f"aliases={len(result.alias_table)} conflicts={len(result.alias_conflicts)} "
        f"replaced={len(replaced_cards)} retained={retained_cards} "
        f"elapsed={elapsed_seconds}s"
    )
    print(md_path)
    print(report_path)

    if result.sections_total > 0 and result.sections_failed == result.sections_total:
        sys.exit(1)  # M6：全败非零退出，防静默空手而归


if __name__ == "__main__":
    main()
