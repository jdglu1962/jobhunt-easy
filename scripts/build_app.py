"""Build a double-clickable jobHunt for the computer this script runs on.

Windows and macOS builds have to be made on those systems. GitHub Actions does
that on a version tag. This script is what the workflow runs.
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sep = ";" if sys.platform == "win32" else ":"
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        "jobHunt",
        f"--add-data=src/jobhunt/web{sep}jobhunt/web",
        f"--add-data=src/jobhunt/sql{sep}jobhunt/sql",
        "--collect-submodules",
        "jobhunt",
        "--collect-submodules",
        "uvicorn",
        "--collect-data",
        "uvicorn",
        "--hidden-import",
        "tkinter",
        "src/jobhunt/desktop.py",
    ]
    subprocess.run(cmd, cwd=ROOT, check=True)  # noqa: S603 - fixed command, local interpreter
    dist = ROOT / "dist"
    system = platform.system().lower()
    print(f"Built for {system} under {dist}")
    if system == "darwin" and (dist / "jobHunt.app").exists():
        print("macOS app:", dist / "jobHunt.app")
    elif system == "windows" and (dist / "jobHunt" / "jobHunt.exe").exists():
        print("Windows folder:", dist / "jobHunt")
    else:
        binary = shutil.which("jobHunt") or dist / "jobHunt" / "jobHunt"
        print("App folder:", binary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
