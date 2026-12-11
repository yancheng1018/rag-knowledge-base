"""实体卡离线校验器：章节引用 / 跨卡冲突 / 占位别名 / 主人物分卡 / 表-卡一致 / audit 完整。

用法：
uv run python scripts/validate_entity_cards.py \
    --cards corpus/sanguo-entity-cards.md \
    --aliases corpus/sanguo-aliases.json \
    --audit corpus/sanguo-alias-dropped.json \
    --corpus corpus/sanguo.txt

退出码：0=无 issue；1=有 issue；2=读文件/参数错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from pathlib import Path

from app.core.extraction import (
    EntityCard,
    parse_entity_cards_md,
    resolve_canonical,
    split_sections,
)

# audit.target 必须完整的 target 键（RUN0 冻结的 9 名主人物）
REQUIRED_TARGETS: tuple[str, ...] = (
    "關羽",
    "張飛",
    "許褚",
    "典韋",
    "曹丕",
    "曹叡",
    "諸葛亮",
    "姜維",
    "劉備",
)

# 主人物必须各自独立成卡（判前按 alias 表归一）
REQUIRED_SEPARATE_CARDS: tuple[str, ...] = (
    "典韋",
    "許褚",
    "曹叡",
    "曹丕",
    "姜維",
    "諸葛亮",
    "高覽",
    "張郃",
    "張飛",
    "關羽",
)

# LLM 提示词模板占位串（不得出现在最终卡别名中）
PLACEHOLDER_ALIASES: frozenset[str] = frozenset(
    {"字/称号/绰号", "最常用标准名", "字/称号", "称号/绰号"}
)

SECTION_PREFIX = "章节引用"
CONFLICT_PREFIX = "跨卡冲突"
PLACEHOLDER_PREFIX = "占位别名"
SEPARATE_PREFIX = "主人物分卡"
TABLE_PREFIX = "表卡一致"
AUDIT_PREFIX = "audit 完整"
TARGET_PREFIX = "target 替换"


def load_alias_table(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("alias 表顶层必须是对象")
    table: dict[str, str] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise TypeError("alias 表键/值必须都是字符串")
        table[key] = value
    return table


def load_audit(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("audit 顶层必须是对象")
    return data


def load_corpus_titles(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    return {title for title, _ in split_sections(text)}


def _audit_entries(audit: dict, key: str) -> list:
    value = audit.get(key, [])
    return value if isinstance(value, list) else []


def parse_required_names(value: str) -> tuple[str, ...]:
    """逗号分隔的主人物名 → 去空白/空项后的元组（保持输入顺序）。"""
    return tuple(item.strip() for item in value.split(",") if item.strip())


def validate_cards(
    cards: list[EntityCard],
    alias_table: dict[str, str],
    audit: dict,
    section_titles: set[str],
    required_targets: Iterable[str] | None = None,
    required_separate: Iterable[str] | None = None,
) -> list[str]:
    """返回 issue 清单（空=通过）。纯函数，供 CLI 与单测共用。

    required_targets/required_separate 为 None 时沿用模块内置三国清单，
    行为与参数化前完全一致；显式传入则完全替换对应清单。
    """
    issues: list[str] = []
    targets = (
        REQUIRED_TARGETS
        if required_targets is None
        else tuple(dict.fromkeys(required_targets))
    )
    separate = (
        REQUIRED_SEPARATE_CARDS
        if required_separate is None
        else tuple(dict.fromkeys(required_separate))
    )

    # 1) 章节引用：mention.section_title 必须是语料切节标题
    for card in cards:
        for mention in card.mentions:
            if mention.section_title not in section_titles:
                issues.append(
                    f"[{SECTION_PREFIX}] 「{card.name}」出场节不在语料："
                    f"{mention.section_title}"
                )

    # 2) 跨卡冲突：同 type 同 canonical 卡；同一别名挂多张卡
    seen_cards: dict[tuple[str, str], str] = {}
    alias_owners: dict[str, list[str]] = {}
    for card in cards:
        canonical = resolve_canonical(card.name, alias_table)
        key = (card.type, canonical)
        if key in seen_cards:
            issues.append(
                f"[{CONFLICT_PREFIX}] 同 type 同名卡：{card.type}·{canonical}"
                f"（「{seen_cards[key]}」与「{card.name}」）"
            )
        else:
            seen_cards[key] = card.name
        for alias in dict.fromkeys(card.aliases):
            alias_owners.setdefault(alias, []).append(f"{card.type}·{card.name}")
    for alias, owners in alias_owners.items():
        if len(owners) > 1:
            issues.append(
                f"[{CONFLICT_PREFIX}] 别名「{alias}」挂在多张卡：{'、'.join(owners)}"
            )

    # 3) 占位别名
    for card in cards:
        for alias in dict.fromkeys(card.aliases):
            if alias in PLACEHOLDER_ALIASES:
                issues.append(
                    f"[{PLACEHOLDER_PREFIX}] 「{card.name}」含模板占位别名「{alias}」"
                )

    # 4) 主人物分卡：按表归一后每个 canonical 都须有独立卡
    present = {resolve_canonical(card.name, alias_table) for card in cards}
    for target in separate:
        if target not in present:
            issues.append(f"[{SEPARATE_PREFIX}] 缺少独立卡：{target}")

    # 5) 表-卡一致：卡别名若在表中须指向本卡 canonical；表中 canonical 均须出现
    for card in cards:
        canonical = resolve_canonical(card.name, alias_table)
        for alias in dict.fromkeys(card.aliases):
            if alias in alias_table and alias_table[alias] != canonical:
                issues.append(
                    f"[{TABLE_PREFIX}] 「{card.name}」的别名「{alias}」"
                    f"在表中指向「{alias_table[alias]}」"
                )
    for canonical in dict.fromkeys(alias_table.values()):
        if canonical not in present:
            issues.append(
                f"[{TABLE_PREFIX}] 表中 canonical「{canonical}」未出现在最终卡"
            )

    # 6) audit 完整
    for key in ("dropped", "uncertain"):
        if key not in audit:
            issues.append(f"[{AUDIT_PREFIX}] 缺 {key} 数组")
            continue
        entries = _audit_entries(audit, key)
        if not isinstance(audit.get(key), list):
            issues.append(f"[{AUDIT_PREFIX}] {key} 必须是数组")
        for index, entry in enumerate(entries, start=1):
            if not isinstance(entry, dict):
                issues.append(f"[{AUDIT_PREFIX}] {key} 第 {index} 条不是对象")
                continue
            alias = entry.get("alias")
            reason = entry.get("reason")
            if not isinstance(alias, str) or not alias.strip():
                issues.append(f"[{AUDIT_PREFIX}] {key} 第 {index} 条缺 alias")
            if not isinstance(reason, str) or not reason.strip():
                issues.append(f"[{AUDIT_PREFIX}] {key} 第 {index} 条缺 reason")
    target = audit.get("target")
    if not isinstance(target, dict):
        issues.append(f"[{AUDIT_PREFIX}] target 缺失或不是对象")
    else:
        for name in targets:
            if name not in target:
                issues.append(f"[{AUDIT_PREFIX}] target 缺键：{name}")
        # target 旧卡（audit.target 清单）不得残留；跳过与 target 同名的正式卡
        card_names = {card.name for card in cards}
        for target_name, old_names in target.items():
            if not isinstance(old_names, list):
                issues.append(
                    f"[{AUDIT_PREFIX}] target「{target_name}」旧卡清单必须是数组"
                )
                continue
            for old_name in old_names:
                if not isinstance(old_name, str) or not old_name.strip():
                    issues.append(f"[{AUDIT_PREFIX}] target「{target_name}」旧卡名非法")
                    continue
                if old_name != target_name and old_name in card_names:
                    issues.append(
                        f"[{TARGET_PREFIX}] target「{target_name}」旧卡"
                        f"「{old_name}」仍在最终卡"
                    )
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="实体卡离线校验")
    parser.add_argument("--cards", required=True, help="实体卡 md 路径")
    parser.add_argument("--aliases", required=True, help="alias 表 JSON 路径")
    parser.add_argument("--audit", required=True, help="alias audit JSON 路径")
    parser.add_argument("--corpus", required=True, help="语料 txt 路径")
    parser.add_argument(
        "--required-targets",
        default=None,
        help="逗号分隔的 audit.target 必含主人物（缺省用内置三国清单）",
    )
    parser.add_argument(
        "--required-separate",
        default=None,
        help="逗号分隔的须独立成卡主人物（缺省用内置三国清单）",
    )
    args = parser.parse_args(argv)

    required_targets = (
        None
        if args.required_targets is None
        else parse_required_names(args.required_targets)
    )
    required_separate = (
        None
        if args.required_separate is None
        else parse_required_names(args.required_separate)
    )

    try:
        cards_path = Path(args.cards)
        cards = parse_entity_cards_md(cards_path.read_text(encoding="utf-8"))
        alias_table = load_alias_table(Path(args.aliases))
        audit = load_audit(Path(args.audit))
        section_titles = load_corpus_titles(Path(args.corpus))
    except (
        OSError,
        UnicodeDecodeError,
        TypeError,
        ValueError,
        json.JSONDecodeError,
    ) as exc:
        print(f"ERROR: 读取/解析失败：{exc}")
        return 2

    issues = validate_cards(
        cards,
        alias_table,
        audit,
        section_titles,
        required_targets=required_targets,
        required_separate=required_separate,
    )
    print(f"RESULT: cards={len(cards)} aliases={len(alias_table)} issues={len(issues)}")
    for issue in issues:
        print(issue)
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
