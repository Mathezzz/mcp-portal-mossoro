"""Pre-commit hook: executa pytest usando o Python do .venv."""

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

VENV_PYTHON = REPO_ROOT / ".venv" / (
    "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
)


def main() -> int:
    if not VENV_PYTHON.is_file():
        print(
            f"Pre-commit bloqueado: python do venv nao encontrado em {VENV_PYTHON}",
            file=sys.stderr,
        )
        return 1

    tests_dir = REPO_ROOT / "tests"
    if not tests_dir.is_dir() or not any(tests_dir.glob("test_*.py")):
        print("Nenhum teste test_*.py encontrado ainda; seguindo commit.", file=sys.stderr)
        return 0

    result = subprocess.run(
        [str(VENV_PYTHON), "-m", "pytest", "tests", "-q"],
        cwd=REPO_ROOT,
    )
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
