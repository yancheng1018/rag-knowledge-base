"""别名表查询改写：检索前把 query 中命中的别名对应本名追加到句尾（query expansion）。

展开示例：query=「卧龙是谁」、表含 卧龙→诸葛亮 →「卧龙是谁 诸葛亮」；
query=「刘备字什么」无别名命中 → 原样返回。

别名表自 corpus-grouping 起支持按语料分组，schema 严格二选一：
- 扁平：顶层值全 str → 归入 `{"default": {...}}`（旧表直接可用）；
- 分组：顶层值全 dict 且组内值全 str → `{corpus: {alias: canonical}}`；
- `{}` 合法（按扁平处理为 `{"default": {}}`）；混型/坏组/坏值 = 整文件坏 → 空表。
"""

import json
import logging

from app.config import settings

logger = logging.getLogger(__name__)

AliasGroups = dict[str, dict[str, str]]
ALIAS_GROUPS: AliasGroups | None = None  # 进程内惰性缓存（先例：storage._ensured）


def _warn_bad(path: str, reason: str) -> AliasGroups:
    logger.warning("别名表%s，空表检索：%s", reason, path)
    return {}


def load_alias_groups(path: str) -> AliasGroups:
    """读 JSON 文件返回 `{corpus: {alias: canonical}}`；整文件坏则 warning + {}。

    坏文件（文件不存在/解析失败/顶层非 dict/顶层混型/组值非 dict/组内非 str）
    一次性 warning 后返回空表，不部分加载（检索不因此 500）。
    成功加载只记组数与条数，不打印组名；缺 `default` 组另记 warning（不打印组名）。
    """
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning(
            "别名表加载失败（不存在或解析失败），空表检索：%s（%s）", path, exc
        )
        return {}
    if not isinstance(data, dict):
        return _warn_bad(path, "顶层非 dict")
    values = list(data.values())
    if all(isinstance(value, str) for value in values):
        # 扁平表（含 {}）→ 全部归 default 组
        groups: AliasGroups = {"default": data}
    elif all(isinstance(value, dict) for value in values):
        for group in values:
            if not all(isinstance(alias, str) for alias in group.values()):
                return _warn_bad(path, "组内存在非 str 值")
        groups = data
    else:
        return _warn_bad(path, "顶层混型（str 与 dict 并存）")
    logger.info(
        "别名表加载完成：%d 组，%d 条别名",
        len(groups),
        sum(len(group) for group in groups.values()),
    )
    if "default" not in groups:
        logger.warning("别名表缺少 default 组（路径：%s）", path)
    return groups


# 子查询解析：末冒号后的枚举项（顿号分隔），全有或全无
_SUBQUERY_SEPARATORS = ("：", ":")
_SUBQUERY_DELIMITER = "、"
_SUBQUERY_SENTENCE_PUNCTUATION = "，。；：？！,.;:?!"
_SUBQUERY_TRAILING_PUNCTUATION = "。！？.!?"
# segment 两端剥离：空白（含全角空格）、句末标点、引号与括号（不动冒号/顿号/逗号）
_SUBQUERY_EDGE_CHARS = (
    " \t\r\n\u3000"
    + _SUBQUERY_TRAILING_PUNCTUATION
    + "「」『』“”‘’\"'（）()《》〈〉【】[]"
)
_SUBQUERY_MIN_ITEMS = 2
_SUBQUERY_MAX_ITEMS = 4
_SUBQUERY_MIN_LEN = 2
_SUBQUERY_MAX_LEN = 20


def build_subqueries(query: str, alias_map: dict[str, str]) -> list[str]:
    """取 query 最后一个「：」或「:」之后的枚举项，逐项展开后精确去重。

    先剥整段两端空白（含全角空格）、句末标点（`。！？.!?`）与引号括号（`「」『』
    “”‘’"'（）()《》〈〉【】[]`）再枚举，项内标点仍判废。枚举项按「、」切分并
    strip（含全角空格）；项数须 2–4，每项 trim 后长度须 2–20 且不含句子标点
    （`，。；：？！,.;:?!`）。无冒号、任一项不合格或项数越界 → []（全有或全无，
    避免部分枚举噪声）。逐项走 expand_query，然后按首次出现序精确去重返回。

    示例：build_subqueries("谁：卧龙、凤雏", {"卧龙": "诸葛亮"})
    == ["卧龙 诸葛亮", "凤雏"]。
    """
    cut = max(query.rfind(sep) for sep in _SUBQUERY_SEPARATORS)
    if cut == -1:
        return []
    segment = query[cut + 1 :].strip(_SUBQUERY_EDGE_CHARS)
    items = [item.strip() for item in segment.split(_SUBQUERY_DELIMITER)]
    if not _SUBQUERY_MIN_ITEMS <= len(items) <= _SUBQUERY_MAX_ITEMS:
        return []
    expanded: list[str] = []
    for item in items:
        if not _SUBQUERY_MIN_LEN <= len(item) <= _SUBQUERY_MAX_LEN:
            return []
        if any(ch in _SUBQUERY_SENTENCE_PUNCTUATION for ch in item):
            return []
        subquery = expand_query(item, alias_map)
        if subquery not in expanded:
            expanded.append(subquery)
    return expanded


def expand_query(query: str, alias_map: dict[str, str]) -> str:
    """纯函数：找出 query 中出现的别名（子串包含），按命中别名字长降序去重叠
    （长别名优先，被更长命中覆盖的短别名不再计），把对应 canonical 名（去重、
    保持首次出现序）追加到 query 末尾：`"{query} {' '.join(canonicals)}"`。
    无命中或 alias_map 为空 → 原样返回 query（同一 str 对象可）。

    展开示例：expand_query("卧龙是谁", {"卧龙": "诸葛亮"}) == "卧龙是谁 诸葛亮"；
    expand_query("刘备字什么", {"卧龙": "诸葛亮"}) == "刘备字什么"（无命中原样）。
    """
    if not alias_map:
        return query
    # 命中的别名按字长降序，长别名优先占据其在 query 中的首现位置区间
    matched = [
        (start, alias, canonical)
        for alias, canonical in alias_map.items()
        if (start := query.find(alias)) != -1
    ]
    matched.sort(key=lambda item: len(item[1]), reverse=True)
    kept: list[tuple[int, int, str]] = []  # (start, end, canonical)
    for start, alias, canonical in matched:
        end = start + len(alias)
        # 与已保留的更长命中区间重叠的短别名不再计
        if any(start < k_end and k_start < end for k_start, k_end, _ in kept):
            continue
        kept.append((start, end, canonical))
    # canonical 去重，按命中别名在 query 中的首现位置序
    kept.sort(key=lambda item: item[0])
    canonicals: list[str] = []
    for _, _, canonical in kept:
        if canonical not in canonicals:
            canonicals.append(canonical)
    if not canonicals:
        return query
    return f"{query} {' '.join(canonicals)}"


def get_alias_groups() -> AliasGroups:
    """惰性加载 settings.alias_table_path，进程内缓存一次（含失败空表结果）。"""
    global ALIAS_GROUPS
    if ALIAS_GROUPS is None:
        ALIAS_GROUPS = load_alias_groups(settings.alias_table_path)
    return ALIAS_GROUPS


def get_alias_table(corpus: str | None = None) -> dict[str, str]:
    """按 corpus 选择别名表：None=全组并集（按语料键排序后组覆盖前组）；
    显式=仅该组，缺组返回空表（不回退 default）。"""
    groups = get_alias_groups()
    if corpus is not None:
        return dict(groups.get(corpus, {}))
    merged: dict[str, str] = {}
    for name in sorted(groups):
        merged.update(groups[name])
    return merged
