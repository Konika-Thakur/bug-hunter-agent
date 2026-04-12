import datetime
import os

from config import TRACE_LOG


def _ts() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _write(entry: str) -> None:
    os.makedirs(os.path.dirname(TRACE_LOG), exist_ok=True)
    print(entry)
    with open(TRACE_LOG, "a") as f:
        f.write(entry + "\n")


def log(agent: str, message: str) -> None:
    _write(f"[{_ts()}] [{agent}] {message}")


def log_tool(agent: str, tool: str, args: str, result: str) -> None:
    _write(f"[{_ts()}] [{agent}] TOOL={tool} ARGS={args} RESULT={result}")
