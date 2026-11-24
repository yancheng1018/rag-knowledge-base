"""启动 qdrant 原生二进制（不下载、不带更新逻辑）。

用法：uv run python scripts/start_qdrant.py [--binary PATH] [--storage DIR] [--url URL]
- 已在运行 → 打印并 exit 0
- 二进制缺失 → 打印 v1.20.2 下载 URL 并 exit 1
- 否则以分离进程启动并轮询 /collections 最多 60s；成功打印一行 exit 0，失败 exit 1
"""

import argparse
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

QDRANT_VERSION = "v1.20.2"
RELEASE_URL = f"https://github.com/qdrant/qdrant/releases/tag/{QDRANT_VERSION}"
READY_TIMEOUT_SECONDS = 60


def default_binary() -> Path:
    name = "qdrant.exe" if sys.platform == "win32" else "qdrant"
    return Path("tools") / "qdrant" / name


def is_running(url: str) -> bool:
    try:
        with urllib.request.urlopen(
            url.rstrip("/") + "/collections", timeout=2
        ) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def start_detached(binary: Path, storage: Path) -> None:
    env = dict(os.environ)
    env["QDRANT__STORAGE__STORAGE_PATH"] = str(storage)
    kwargs: dict = {
        "cwd": str(binary.parent),
        "env": env,
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = (
            subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        )
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([str(binary)], **kwargs)


def wait_ready(url: str, timeout: int = READY_TIMEOUT_SECONDS) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if is_running(url):
            return True
        time.sleep(1)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="启动本地 qdrant 原生二进制")
    parser.add_argument("--binary", default=str(default_binary()))
    parser.add_argument("--storage", default=str(Path("data") / "qdrant-storage"))
    parser.add_argument("--url", default="http://localhost:6333")
    args = parser.parse_args()

    url = args.url
    if is_running(url):
        print(f"qdrant 已在运行: {url}")
        return 0

    binary = Path(args.binary).resolve()
    if not binary.is_file():
        print(f"qdrant 二进制缺失: {binary}")
        print(f"请下载 {QDRANT_VERSION}（解压到 tools/qdrant/）: {RELEASE_URL}")
        return 1

    storage = Path(args.storage).resolve()
    storage.mkdir(parents=True, exist_ok=True)
    start_detached(binary, storage)

    if not wait_ready(url):
        print(f"qdrant 启动失败: {READY_TIMEOUT_SECONDS}s 内 {url}/collections 未就绪")
        return 1
    print(f"qdrant 已就绪: {url}（storage={storage}，binary={binary}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
