"""文本分块：定长字符窗口 + 重叠。"""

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
