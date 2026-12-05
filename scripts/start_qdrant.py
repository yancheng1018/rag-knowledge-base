"""启动 qdrant 原生二进制（不下载、不带更新逻辑）。

用法：uv run python scripts/start_qdrant.py [--binary PATH] [--storage DIR] [--url URL]
      [--host HOST] [--http-port PORT] [--grpc-port PORT]
      [--api-key KEY] [--read-only-api-key KEY]
- 已在运行 → 打印并 exit 0
- 二进制缺失 → 打印 v1.20.2 下载 URL 并 exit 1
- 否则以分离进程启动并轮询 /collections 最多 60s；成功打印一行 exit 0，失败 exit 1
- 公开实例：--host/--http-port/--grpc-port/--api-key/--read-only-api-key 仅在传参时
  映射到 QDRANT__SERVICE__* 环境变量；探测优先用 api-key，否则用 read-only-api-key；
  密钥不打印、不入仓。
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


def _request_headers(api_key: str | None) -> dict[str, str]:
    return {"api-key": api_key} if api_key else {}


def is_running(url: str, api_key: str | None = None) -> bool:
    request = urllib.request.Request(
        url.rstrip("/") + "/collections",
        headers=_request_headers(api_key),
    )
    try:
        with urllib.request.urlopen(request, timeout=2) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError, ValueError):
        return False


def service_env(
    *,
    host: str | None = None,
    http_port: int | None = None,
    grpc_port: int | None = None,
    api_key: str | None = None,
    read_only_api_key: str | None = None,
) -> dict[str, str]:
    """仅把显式传入的参数映射为 Qdrant 服务环境变量（未传不管）。"""
    env: dict[str, str] = {}
    if host is not None:
        env["QDRANT__SERVICE__HOST"] = host
    if http_port is not None:
        env["QDRANT__SERVICE__HTTP_PORT"] = str(http_port)
    if grpc_port is not None:
        env["QDRANT__SERVICE__GRPC_PORT"] = str(grpc_port)
    if api_key is not None:
        env["QDRANT__SERVICE__API_KEY"] = api_key
    if read_only_api_key is not None:
        env["QDRANT__SERVICE__READ_ONLY_API_KEY"] = read_only_api_key
    return env


def start_detached(binary: Path, storage: Path, extra_env: dict[str, str]) -> None:
    env = dict(os.environ)
    env["QDRANT__STORAGE__STORAGE_PATH"] = str(storage)
    env.update(extra_env)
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


def wait_ready(
    url: str,
    api_key: str | None = None,
    timeout: int = READY_TIMEOUT_SECONDS,
) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if is_running(url, api_key):
            return True
        time.sleep(1)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="启动本地 qdrant 原生二进制")
    parser.add_argument("--binary", default=str(default_binary()))
    parser.add_argument("--storage", default=str(Path("data") / "qdrant-storage"))
    parser.add_argument(
        "--url", default=None, help="探测地址；缺省按 host/http-port 拼（默认 6333）"
    )
    parser.add_argument("--host", default=None, help="QDRANT__SERVICE__HOST")
    parser.add_argument("--http-port", type=int, default=None)
    parser.add_argument("--grpc-port", type=int, default=None)
    parser.add_argument("--api-key", default=None, help="RW key（不打印）")
    parser.add_argument("--read-only-api-key", default=None, help="RO key（不打印）")
    args = parser.parse_args()

    url = args.url
    if url is None:
        host = args.host or "localhost"
        port = args.http_port if args.http_port is not None else 6333
        url = f"http://{host}:{port}"

    # RW 优先、否则 RO；仅用于探测，不打印
    probe_key = args.api_key or args.read_only_api_key
    if is_running(url, probe_key):
        print(f"qdrant 已在运行: {url}")
        return 0

    binary = Path(args.binary).resolve()
    if not binary.is_file():
        print(f"qdrant 二进制缺失: {binary}")
        print(f"请下载 {QDRANT_VERSION}（解压到 tools/qdrant/）: {RELEASE_URL}")
        return 1

    storage = Path(args.storage).resolve()
    storage.mkdir(parents=True, exist_ok=True)
    extra_env = service_env(
        host=args.host,
        http_port=args.http_port,
        grpc_port=args.grpc_port,
        api_key=args.api_key,
        read_only_api_key=args.read_only_api_key,
    )
    start_detached(binary, storage, extra_env)

    if not wait_ready(url, probe_key):
        print(f"qdrant 启动失败: {READY_TIMEOUT_SECONDS}s 内 {url}/collections 未就绪")
        return 1
    print(f"qdrant 已就绪: {url}（storage={storage}，binary={binary}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
