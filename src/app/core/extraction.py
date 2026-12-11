"""实体卡提炼：LLM 逐节抽取人物/地点/事件 + 别名，聚合渲染实体卡 md 与别名表。"""

import json
import re
from typing import Literal

from pydantic import BaseModel

from app.core.chunking import SECTION_HEADING_RE
from app.core.generation import GenerationClient, GenerationError

MAX_SECTION_CHARS = (
    15_000  # D11：单节字符上限，超长跳过计 failed（不调 LLM、不进连续计数）
)
MAX_SECTION_ATTEMPTS = 4  # 单节最多 4 次尝试（首次 + 3 次重试），吸收偶发 LLM 失败

EntityType = Literal["person", "place", "event"]

TYPE_ORDER: dict[str, int] = {"person": 0, "place": 1, "event": 2}
TYPE_LABEL: dict[str, str] = {"person": "人物", "place": "地点", "event": "事件"}


class EntityMention(BaseModel):
    type: EntityType
    name: str  # strip 后标准名
    aliases: list[str]  # strip 去空后的别名
    section_title: str  # 抽取时节标题
    note: str  # 节内一句话事实，可为空串


class EntityCard(BaseModel):
    type: EntityType
    name: str
    aliases: list[str]  # 并集去重，保持首次出现序
    mentions: list[EntityMention]  # 按原文节序


class ExtractionResult(BaseModel):
    cards: list[EntityCard]
    alias_table: dict[str, str]
    alias_conflicts: list[tuple[str, str, str]]  # (alias, 旧 canonical, 新 canonical)
    sections_total: int
    sections_failed: int
    failed_sections: list[str]


class ExtractionParseError(ValueError):
    """LLM 输出解析失败（非 JSON / 顶层非对象）。"""


EXTRACTION_SYSTEM_PROMPT = (
    "你是小说语料的实体抽取器。仅依据给定章节文本抽取实体，"
    "只输出一个 JSON 对象，不输出任何其他文字。"
    "文本中没有的实体不编造；不确定的宁可不抽。"
)


def split_sections(text: str) -> list[tuple[str, str]]:
    """按 SECTION_HEADING_RE 切节；返回 (section_title, section_text) 列表。

    - matches 为空 → 单节 [("(无标题段)", text)]。
    - bounds = [0, *m.start(), len(text)]（同 chunk_text_structure_aware 切法，
      标题行归节首）。
    - 节标题 = 节首行 strip 后文本，且首行须匹配 SECTION_HEADING_RE.match
      （match 单行，无 MULTILINE）；不匹配（文首无标题段）→ "(无标题段)"。
    - 节文本为空/全空白 → 跳过该节不产出。
    """
    matches = list(SECTION_HEADING_RE.finditer(text))
    if not matches:
        return [("(无标题段)", text)]
    bounds = [0, *(m.start() for m in matches), len(text)]
    sections: list[tuple[str, str]] = []
    for i in range(len(bounds) - 1):
        sec_start, sec_end = bounds[i], bounds[i + 1]
        sec_text = text[sec_start:sec_end]
        if not sec_text.strip():
            continue
        first_line = sec_text.split("\n", 1)[0].strip()
        if SECTION_HEADING_RE.match(first_line):
            title = first_line
        else:
            title = "(无标题段)"
        sections.append((title, sec_text))
    return sections


def build_extraction_messages(section_title: str, section_text: str) -> list[dict]:
    """纯函数：章节标题 + 节文本 → chat messages（system + user 模板）。"""
    user_content = "\n".join(
        [
            f"【章节】{section_title}",
            "【正文】",
            section_text,
            "【任务】抽取本章出现的人物、地点、事件，只输出一个 JSON 对象：",
            (
                '{"persons": [{"name": "最常用标准名", "aliases": ["字/称号/绰号"], '
                '"note": "本章内该实体的一句话事实"}], '
                '"places": [{"name": "...", "aliases": [...], "note": "..."}], '
                '"events": [{"name": "事件名", "aliases": [], '
                '"note": "本章内事件一句话概述"}]}'
            ),
            (
                "要求：name 为最常用标准名；aliases 只收本章文本中出现或有明确依据的"
                "字/称号/绰号；note 不超过 40 字；某类实体没有时该键为空数组。"
            ),
        ]
    )
    return [
        {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


def _clean_str(value: object) -> str:
    """M3：字符串值内部 \\r/\\n 归一为空格后 strip；非 str 返回空串。"""
    if not isinstance(value, str):
        return ""
    return value.replace("\r", " ").replace("\n", " ").strip()


def _clean_entry(
    entry: object, etype: EntityType, section_title: str
) -> EntityMention | None:
    """条目清洗（宽容，不整节判败）；坏条目返回 None 丢弃。"""
    if not isinstance(entry, dict):
        return None
    name = _clean_str(entry.get("name"))
    if not name:
        return None
    raw_aliases = entry.get("aliases")
    aliases: list[str] = []
    if isinstance(raw_aliases, list):
        for item in raw_aliases:
            cleaned = _clean_str(item)
            if cleaned:
                aliases.append(cleaned)
    note = _clean_str(entry.get("note"))
    return EntityMention(
        type=etype, name=name, aliases=aliases, section_title=section_title, note=note
    )


def parse_section_output(raw: str, section_title: str) -> list[EntityMention]:
    """容错解析 LLM 输出；失败抛 ExtractionParseError。

    候选串依序尝试 json.loads：裸串 → ```围栏内文（re.DOTALL，group(1)） →
    首个 "{" 到最后一个 "}" 子串。loads 成功且顶层为 dict → 采用；
    全部失败 → raise ExtractionParseError(f"解析失败: {raw[:100]!r}")。
    """
    candidates = [raw.strip()]
    fence = re.search(r"```(?:json)?\s*(.*?)```", raw, re.DOTALL)
    if fence is not None:
        candidates.append(fence.group(1))
    first = raw.find("{")
    last = raw.rfind("}")
    if first != -1 and last > first:
        candidates.append(raw[first : last + 1])

    data: dict | None = None
    for candidate in candidates:
        try:
            loaded = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(loaded, dict):
            data = loaded
            break
    if data is None:
        raise ExtractionParseError(f"解析失败: {raw[:100]!r}")

    mentions: list[EntityMention] = []
    for key, etype in (
        ("persons", "person"),
        ("places", "place"),
        ("events", "event"),
    ):
        entries = data.get(key)
        if not isinstance(entries, list):
            continue
        for entry in entries:
            mention = _clean_entry(entry, etype, section_title)
            if mention is not None:
                mentions.append(mention)
    return mentions


def merge_entity_mentions(mentions: list[EntityMention]) -> list[EntityCard]:
    """按 (type, name) 分组合并；分组 dict 保插入序；输出按 TYPE_ORDER 重排。"""
    groups: dict[tuple[str, str], EntityCard] = {}
    for mention in mentions:
        key = (mention.type, mention.name)
        card = groups.get(key)
        if card is None:
            aliases: list[str] = []
            for alias in mention.aliases:
                if alias != mention.name and alias not in aliases:
                    aliases.append(alias)
            groups[key] = EntityCard(
                type=mention.type,
                name=mention.name,
                aliases=aliases,
                mentions=[mention],
            )
        else:
            card.mentions.append(mention)
            for alias in mention.aliases:
                if alias != card.name and alias not in card.aliases:
                    card.aliases.append(alias)
    return sorted(groups.values(), key=lambda c: TYPE_ORDER[c.type])


def merge_cards_by_alias(cards: list[EntityCard]) -> list[EntityCard]:
    """确定性并卡（D9）：同 type 内消除「标准名分裂」重复卡。纯函数。

    - 判定（对称）：按首现序扫描每张卡 B，若存在首现序更早的同 type 卡 A，
      满足 B.name ∈ A.aliases 或 A.name ∈ B.aliases → B 并入 A；多宿主命中
      取首现最早者。
    - 并入：A.aliases 并 {B.name} ∪ B.aliases（去重保出现序，剔除 == A.name）；
      A.mentions 拼接 B.mentions。
    - 迭代至不动点（轮数上限 = len(cards)）；输出按 TYPE_ORDER 重排。
    """
    working = [card.model_copy(deep=True) for card in cards]
    rounds = 0
    while rounds < max(len(cards), 1):
        changed = False
        for b_idx in range(len(working)):
            b = working[b_idx]
            if b is None:
                continue
            for a_idx in range(b_idx):  # 首现序更早的同 type 卡
                a = working[a_idx]
                if a is None or a.type != b.type:
                    continue
                if b.name in a.aliases or a.name in b.aliases:
                    for name in (b.name, *b.aliases):
                        if name != a.name and name not in a.aliases:
                            a.aliases.append(name)
                    a.mentions.extend(b.mentions)
                    working[b_idx] = None
                    changed = True
                    break  # 多宿主命中取首现最早者（升序扫描首个即最早）
        working = [card for card in working if card is not None]
        rounds += 1
        if not changed:
            break
    return sorted(working, key=lambda c: TYPE_ORDER[c.type])


def render_entity_cards_md(cards: list[EntityCard], *, source_name: str) -> str:
    """渲染单文件 md（D2 布局）；末尾单尾换行。"""
    lines: list[str] = [
        f"# {source_name} 实体卡",
        "",
        "> 实体卡提炼 pass 自动生成：逐节局部事实聚合，非全书综述。",
        "",
    ]
    for card in cards:
        lines.append(f"## {TYPE_LABEL[card.type]} · {card.name}")
        if card.aliases:
            lines.append(f"- **别名**：{'、'.join(card.aliases)}")
        lines.append(f"- **出场**（共 {len(card.mentions)} 节）：")
        for mention in card.mentions:
            if mention.note:
                lines.append(f"  - {mention.section_title}：{mention.note}")
            else:
                lines.append(f"  - {mention.section_title}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


CARD_HEADING_RE = re.compile(r"^## (人物|地点|事件) · (.+)$")
CARD_TYPE_BY_LABEL: dict[str, EntityType] = {v: k for k, v in TYPE_LABEL.items()}
_ALIAS_LINE_PREFIX = "- **别名**："


def parse_entity_cards_md(md: str) -> list[EntityCard]:
    """渲染格式反解析：与 render_entity_cards_md 互逆（纯函数）。

    mention 的 name/aliases 未在 md 中承载，解析时取所属卡 type/name、aliases=[]；
    render 只读取 mention.section_title/note，故 roundtrip 成立。
    """
    cards: list[EntityCard] = []
    current_type: EntityType | None = None
    current_name = ""
    current_aliases: list[str] = []
    current_mentions: list[EntityMention] = []

    def flush() -> None:
        if current_type is not None:
            cards.append(
                EntityCard(
                    type=current_type,
                    name=current_name,
                    aliases=list(current_aliases),
                    mentions=list(current_mentions),
                )
            )

    for line in md.splitlines():
        heading = CARD_HEADING_RE.match(line)
        if heading is not None:
            flush()
            current_type = CARD_TYPE_BY_LABEL[heading.group(1)]
            current_name = heading.group(2).strip()
            current_aliases = []
            current_mentions = []
            continue
        if current_type is None:
            continue
        if line.startswith(_ALIAS_LINE_PREFIX):
            payload = line[len(_ALIAS_LINE_PREFIX) :]
            current_aliases = [a.strip() for a in payload.split("、") if a.strip()]
        elif line.startswith("- **出场**"):
            continue
        elif line.startswith("  - "):
            body = line[4:].rstrip()
            if "：" in body:
                title, note = body.split("：", 1)
            else:
                title, note = body, ""
            current_mentions.append(
                EntityMention(
                    type=current_type,
                    name=current_name,
                    aliases=[],
                    section_title=title.strip(),
                    note=note.strip(),
                )
            )
    flush()
    return cards


def resolve_canonical(name: str, alias_table: dict[str, str] | None) -> str:
    """按 alias 表归一（单跳/链式，防环）；无表时原样返回。"""
    if not alias_table:
        return name
    seen: set[str] = set()
    while name in alias_table and name not in seen:
        seen.add(name)
        name = alias_table[name]
    return name


def aliases_for_canonical(
    canonical: str, alias_table: dict[str, str] | None
) -> list[str]:
    """表中指向该 canonical 的别名（表内出现序，去重，排除 canonical 自身）。"""
    if not alias_table:
        return []
    return [
        alias
        for alias, target in alias_table.items()
        if target == canonical and alias != canonical
    ]


def _normalize_mentions(
    mentions: list[EntityMention], alias_table: dict[str, str]
) -> list[EntityMention]:
    """逐 mention 按 alias 表归一 name/aliases（去重、剔除归一后等于 name 者）。"""
    normalized: list[EntityMention] = []
    for mention in mentions:
        name = resolve_canonical(mention.name, alias_table)
        aliases: list[str] = []
        for alias in mention.aliases:
            resolved = resolve_canonical(alias, alias_table)
            if resolved != name and resolved not in aliases:
                aliases.append(resolved)
        normalized.append(mention.model_copy(update={"name": name, "aliases": aliases}))
    return normalized


def normalize_cards_by_alias(
    cards: list[EntityCard], alias_table: dict[str, str] | None
) -> list[EntityCard]:
    """卡名/别名按 alias 表归一：同 (type, canonical) 合卡，aliases 按表重渲染。

    组顺序 = 首次出现序；mentions 依原卡序拼接（深拷贝，不改入参）。
    """
    groups: dict[tuple[str, str], EntityCard] = {}
    for card in cards:
        canonical = resolve_canonical(card.name, alias_table)
        key = (card.type, canonical)
        target = groups.get(key)
        if target is None:
            target = EntityCard(
                type=card.type,
                name=canonical,
                aliases=aliases_for_canonical(canonical, alias_table),
                mentions=[],
            )
            groups[key] = target
        target.mentions.extend(
            mention.model_copy(deep=True) for mention in card.mentions
        )
    return list(groups.values())


def match_target_card(
    card: EntityCard, targets: list[str], alias_table: dict[str, str] | None
) -> set[str]:
    """旧 target 卡识别：返回该卡归入的 target canonical 集合（空=非 target）。

    判定（依序）：卡名归一后在 targets 内 → 命中；否则卡名按「、」分段，
    每段经 alias 表归一命中 target，或作为唯一 target 的前缀命中
    （覆盖旧合并卡「關、張」：真实 alias 表已剔除单字 關/張，只能按前缀
    对齐 關羽/張飛）。任一段无法确定归属 → 不算 target 卡。
    """
    target_set = set(targets)
    canonical = resolve_canonical(card.name, alias_table)
    if canonical in target_set:
        return {canonical}
    segments = [seg for seg in re.split("、", card.name) if seg]
    if len(segments) < 2:
        return set()
    matched: set[str] = set()
    for segment in segments:
        resolved = resolve_canonical(segment, alias_table)
        if resolved in target_set:
            matched.add(resolved)
            continue
        candidates = [target for target in targets if target.startswith(segment)]
        if len(candidates) != 1:
            return set()
        matched.add(candidates[0])
    return matched


def splice_entity_cards(
    base_cards: list[EntityCard],
    new_cards: list[EntityCard],
    targets: list[str],
    alias_table: dict[str, str] | None,
) -> list[EntityCard]:
    """以 base 卡为基础，只替换 targets 主人物卡（纯函数）。

    - base/new 卡先按 alias 表归一（同 (type, canonical) 合卡、名称转 canonical、
      aliases 按表重渲染）；归一不改 mention 内容与序。
    - 旧 target 卡（match_target_card 命中）整卡移除；新 target 卡在首个被移除
      卡的位置一次性插入（targets 内按 new_cards 出现序）；若 base 无旧卡，
      插入到人物卡区末尾。
    - 非 target 卡 mentions 原样保留，别名行按 alias 表重渲染。
    - 任一 target 缺新卡 → raise ValueError（不静默跳过）。
    """
    if not targets:
        raise ValueError("targets 不能为空")
    target_set = set(targets)
    base_cards = normalize_cards_by_alias(base_cards, alias_table)
    new_cards = normalize_cards_by_alias(new_cards, alias_table)
    new_by_target: dict[str, EntityCard] = {}
    ordered_new: list[EntityCard] = []
    for card in new_cards:
        canonical = resolve_canonical(card.name, alias_table)
        if canonical not in target_set or canonical in new_by_target:
            continue
        replaced = card.model_copy(
            deep=True,
            update={
                "name": canonical,
                "aliases": aliases_for_canonical(canonical, alias_table),
            },
        )
        new_by_target[canonical] = replaced
        ordered_new.append(replaced)
    missing = [target for target in targets if target not in new_by_target]
    if missing:
        raise ValueError(f"缺少新 target 卡: {'、'.join(missing)}")

    result: list[EntityCard] = []
    inserted = False
    for card in base_cards:
        if match_target_card(card, targets, alias_table):
            if not inserted:
                result.extend(ordered_new)
                inserted = True
            continue
        canonical = resolve_canonical(card.name, alias_table)
        result.append(
            card.model_copy(
                deep=True,
                update={"aliases": aliases_for_canonical(canonical, alias_table)},
            )
        )
    if not inserted:
        insert_at = max(
            (idx + 1 for idx, card in enumerate(result) if card.type == "person"),
            default=0,
        )
        result[insert_at:insert_at] = ordered_new
    return result


def build_alias_table(
    cards: list[EntityCard],
) -> tuple[dict[str, str], list[tuple[str, str, str]]]:
    """扁平 alias→canonical；返回 (table, conflicts)。冲突后写覆盖并留痕。"""
    table: dict[str, str] = {}
    conflicts: list[tuple[str, str, str]] = []
    for card in cards:
        for alias in card.aliases:
            if not alias or alias == card.name:
                continue
            old = table.get(alias)
            if old is not None and old != card.name:
                conflicts.append((alias, old, card.name))
            table[alias] = card.name
    return table, conflicts


def extract_entity_cards(
    text: str,
    client: GenerationClient,
    alias_table: dict[str, str] | None = None,
) -> ExtractionResult:
    """编排：逐节抽取 → 解析 → 聚合（单节重试 / D9 并卡 / D10 连续失败 / D11 超长跳过）。

    alias_table 为 None 时保持旧行为（LLM 别名聚合并自建 alias 表）；
    传入时逐 mention 按表归一后再并卡，卡别名行按表重渲染，结果 alias_table
    即传入表（唯一源），不再由 LLM 别名生成/覆盖。
    """
    sections = split_sections(text)
    mentions_all: list[EntityMention] = []
    failed: list[str] = []
    consecutive_failures = 0
    for title, sec_text in sections:
        if len(sec_text) > MAX_SECTION_CHARS:  # D11：超长跳过，不调 LLM、不进连续计数
            failed.append(title)
            continue
        mentions: list[EntityMention] | None = None
        last_error: GenerationError | ExtractionParseError | None = None
        for _ in range(MAX_SECTION_ATTEMPTS):  # 单节有界重试：吸收偶发生成/解析失败
            try:
                raw = client.generate(
                    build_extraction_messages(title, sec_text),
                    response_format={"type": "json_object"},
                )
            except GenerationError as exc:
                last_error = exc
                continue
            try:
                mentions = parse_section_output(raw, title)
                break
            except ExtractionParseError as exc:
                last_error = exc
                continue
        if mentions is None:
            consecutive_failures += 1
            failed.append(title)
            if consecutive_failures >= 3:
                assert last_error is not None
                raise last_error  # D10：连续 3 节耗尽重试仍失败则中止
            continue
        mentions_all.extend(mentions)
        consecutive_failures = 0  # D10：任一节完整成功即清零
    if alias_table is None:
        cards = merge_cards_by_alias(merge_entity_mentions(mentions_all))  # D9
        table, alias_conflicts = build_alias_table(cards)
    else:
        mentions_all = _normalize_mentions(mentions_all, alias_table)
        cards = merge_entity_mentions(mentions_all)
        for card in cards:
            card.aliases = aliases_for_canonical(card.name, alias_table)
        table, alias_conflicts = dict(alias_table), []
    return ExtractionResult(
        cards=cards,
        alias_table=table,
        alias_conflicts=alias_conflicts,
        sections_total=len(sections),
        sections_failed=len(failed),
        failed_sections=failed,
    )
