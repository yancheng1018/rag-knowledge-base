"""文本分块：定长字符窗口 + 重叠；结构感知分块（章节标题切节）。"""

import itertools
import re

from pydantic import BaseModel


class Chunk(BaseModel):
    index: int  # 0 起连续编号（跳块后重排，不留洞）
    text: str
    char_start: int  # 在原文中的字符偏移（含）
    char_end: int  # 不含端点


def chunk_text(text: str, *, chunk_size: int, chunk_overlap: int) -> list[Chunk]:
    """定长字符窗口分块；空白块跳过、index 连续重排。"""
    if chunk_size < 1 or not (0 <= chunk_overlap < chunk_size):
        raise ValueError(
            f"invalid chunk params: chunk_size={chunk_size}, "
            f"chunk_overlap={chunk_overlap}"
        )
    if not text.strip():
        return []

    step = chunk_size - chunk_overlap
    collected: list[tuple[int, str]] = []
    start = 0
    while True:
        piece = text[start : min(start + chunk_size, len(text))]
        if piece.strip() != "":
            collected.append((start, piece))
        if start + chunk_size >= len(text):
            break
        start += step

    return [
        Chunk(index=i, text=piece, char_start=start, char_end=start + len(piece))
        for i, (start, piece) in enumerate(collected)
    ]


SECTION_HEADING_RE = re.compile(
    r"^(?:#{1,3}[ \t]*)?第[0-9０-９一二三四五六七八九十百千万零〇两]+[回章卷][ \t　:：]",
    re.MULTILINE,
)


def chunk_text_structure_aware(
    text: str, *, chunk_size: int, chunk_overlap: int
) -> list[Chunk]:
    """结构感知分块：按章节标题行切节、节内复用滑窗；无标题时退化为 chunk_text。"""
    matches = list(SECTION_HEADING_RE.finditer(text))
    if not matches:
        return chunk_text(text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    bounds = [0, *(m.start() for m in matches), len(text)]
    chunks: list[Chunk] = []
    for sec_start, sec_end in itertools.pairwise(bounds):
        for piece in chunk_text(
            text[sec_start:sec_end], chunk_size=chunk_size, chunk_overlap=chunk_overlap
        ):
            chunks.append(
                Chunk(
                    index=len(chunks),
                    text=piece.text,
                    char_start=sec_start + piece.char_start,
                    char_end=sec_start + piece.char_end,
                )
            )
    return chunks
