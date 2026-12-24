"""Build and start the same portable file that users download."""

import hashlib
import os
import platform
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = runpy.run_path(str(ROOT / "subtitle_mask/__init__.py"))["__version__"]


def run(*args):
    subprocess.run(args, check=True, timeout=300, cwd=ROOT)


if __name__ == "__main__":
    if sys.platform != "win32" or platform.machine().lower() not in ("amd64", "x86_64"):
        sys.exit("Build on Windows x64 with 64-bit Python 3.12.")
    run(sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v")
    run(sys.executable, "-m", "subtitle_mask", "--self-test")
    icon = ROOT / "subtitle_mask/assets/subtitlemask.ico"
    run(sys.executable, "-m", "PyInstaller", "--onefile", "--windowed", "--noupx",
        "--clean", "--noconfirm", "--name", "SubtitleMask", "--icon", str(icon),
        "--add-data", str(icon) + os.pathsep + "subtitle_mask/assets",
        "--add-data", "LICENSE" + os.pathsep + "licenses",
        "--add-data", str(Path(sys.base_prefix) / "LICENSE.txt") + os.pathsep + "licenses",
        "launcher.py")
    exe = ROOT / "dist/SubtitleMask.exe"
    run(str(exe), "--self-test")
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    (exe.parent / "SHA256SUMS.txt").write_text(f"{digest}  {exe.name}\n", encoding="ascii")
    print("Built", VERSION, exe, digest)
