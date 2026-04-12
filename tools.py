import re
import subprocess
import sys


def read_file(path: str) -> str:
    with open(path, "r") as f:
        return f.read()


def write_file(path: str, content: str) -> None:
    with open(path, "w") as f:
        f.write(content)


def extract_stack_traces(log_text: str) -> list[str]:
    pattern = re.compile(
        r"(Traceback \(most recent call last\):.*?(?=\n\d{4}|\Z))",
        re.DOTALL,
    )
    return [m.group(1).strip() for m in pattern.finditer(log_text)]


def extract_error_lines(log_text: str) -> list[str]:
    return [l for l in log_text.splitlines() if "ERROR" in l or "CRITICAL" in l]


def extract_warning_lines(log_text: str) -> list[str]:
    return [l for l in log_text.splitlines() if "WARNING" in l]


def grep_pattern(text: str, pattern: str) -> list[str]:
    return [l for l in text.splitlines() if re.search(pattern, l)]


def run_script(script_path: str) -> dict:
    result = subprocess.run(
        [sys.executable, script_path],
        capture_output=True,
        text=True,
        timeout=30,
    )
    return {
        "returncode": result.returncode,
        "stdout": result.stdout,
        "stderr": result.stderr,
    }
