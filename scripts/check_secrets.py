"""Pre-commit hook: bloqueia commit de arquivos .env e segredos hardcoded."""

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

ENV_FILENAME_RE = re.compile(r"(^|/)(\.env)(\.\w+)?$")
ENV_EXAMPLE_RE = re.compile(r"\.env\.example(\.\w+)?$")

SECRET_PATTERNS = [
    re.compile(r"\bgsk_[A-Za-z0-9]{10,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{10,}\b"),
    re.compile(r"\bsk-or-v1-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-ant-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bhf_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z\-_]{20,}\b"),
    re.compile(r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)(api[_-]?key|secret|password|passwd|access[_-]?token)\s*[=:]\s*['\"]?[A-Za-z0-9_\-/+=]{16,}['\"]?"),
]

LOW_ENTROPY_KEYS = {"api_key", "apikey", "secret", "password", "token", "authorization"}


def get_staged_files() -> list[str]:
    try:
        out = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return []
    return [f for f in out.stdout.splitlines() if f]


def is_blocked_env(path_str: str) -> bool:
    base = path_str.replace("\\", "/")
    if ENV_EXAMPLE_RE.search(base):
        return False
    return bool(ENV_FILENAME_RE.search(base))


def scan_file(path_str: str) -> list[str]:
    problems: list[str] = []
    if is_blocked_env(path_str):
        problems.append(f"{path_str}: arquivo .env real commitado (use .env.example)")
        return problems

    full = REPO_ROOT / path_str
    if not full.is_file():
        return problems
    try:
        content = full.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return problems

    for pattern in SECRET_PATTERNS:
        match = pattern.search(content)
        if match:
            low_entropy = False
            if pattern is SECRET_PATTERNS[-1]:
                key = match.group(1).lower()
                low_entropy = key in LOW_ENTROPY_KEYS
            if not low_entropy:
                problems.append(f"{path_str}: possivel segredo detectado ({pattern.pattern[:40]}...)")
    return problems


def main() -> int:
    files = sys.argv[1:] or get_staged_files()
    problems: list[str] = []
    for f in files:
        problems.extend(scan_file(f))

    if problems:
        print("Pre-commit bloqueado:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
