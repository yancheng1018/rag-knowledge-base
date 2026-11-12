"""别名表查询改写：检索前把 query 中命中的别名对应本名追加到句尾（query expansion）。

展开示例：query=「卧龙是谁」、表含 卧龙→诸葛亮 →「卧龙是谁 诸葛亮」；
query=「刘备字什么」无别名命中 → 原样返回。
"""

import json
import logging

from app.config import settings

logger = logging.getLogger(__name__)

ALIAS_TABLE: dict[str, str] | None = None  # 进程内惰性缓存（先例：storage._ensured）


def load_alias_table(path: str) -> dict[str, str]:
    """读 JSON 文件返回 alias->canonical 映射；文件不存在/解析失败/顶层非 dict/
    值非 str → 记一句 warning 日志并返回 {}（检索不因此 500）。"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning(
            "别名表加载失败（不存在或解析失败），空表检索：%s（%s）", path, exc
        )
        return {}
    if not isinstance(data, dict):
        logger.warning("别名表顶层非 dict，空表检索：%s", path)
        return {}
    for value in data.values():
        if not isinstance(value, str):
            logger.warning("别名表存在非 str 值，空表检索：%s", path)
            return {}
    return data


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


def get_alias_table() -> dict[str, str]:
    """惰性加载 settings.alias_table_path，进程内缓存一次（含失败空表结果）。"""
    global ALIAS_TABLE
    if ALIAS_TABLE is None:
        ALIAS_TABLE = load_alias_table(settings.alias_table_path)
    return ALIAS_TABLE
