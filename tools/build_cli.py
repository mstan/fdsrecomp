"""Build the self-contained Windows FDSRecomp CLI release archive.

Mirrors nesrecomp's tools/build_cli.py: the native FDS compiler (the pinned
nesrecomp compiler with this repository's disk provider) plus a PyInstaller
wrapper (tools/cli.py) and the framework headers generated code includes.
The archive holds no disk image, BIOS or generated code.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from cli import header_closure


ARCHIVE_NAME = "fdsrecomp-cli-windows-x86_64.zip"
FORBIDDEN_SUFFIXES = {".fds", ".qd", ".rom", ".nes", ".bin", ".sav", ".fdssave", ".c", ".pdb"}


def run(command: list[str], cwd: Path) -> None:
    print("+", subprocess.list2cmdline(command))
    startup = None
    if sys.platform == "win32":
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
    subprocess.run(command, cwd=cwd, check=True, startupinfo=startup,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def git_commit(path: Path) -> str:
    commit = subprocess.run(["git", "-C", str(path), "rev-parse", "--short=7", "HEAD"],
                            check=True, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(path), "status", "--porcelain", "--untracked-files=no"],
                           check=True, capture_output=True, text=True).stdout.strip()
    return commit + ("+dirty" if dirty else "")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cmake", help="CMake executable to use")
    parser.add_argument("--python", default=sys.executable, help="Python with PyInstaller")
    parser.add_argument("--output", help="archive output directory")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    engine = root / "external" / "nesrecomp"
    if not (engine / "runner" / "cyc" / "cyc_recomp.h").is_file():
        raise SystemExit("Initialize external/nesrecomp (git submodule update --init --recursive).")
    cmake = args.cmake or shutil.which("cmake")
    if not cmake:
        raise SystemExit("CMake was not found.")

    build_root = root / "build" / "cli-release"
    core_build = build_root / "core"
    pyinstaller_work = build_root / "pyinstaller"
    dist = build_root / "dist"
    output = Path(args.output).resolve() if args.output else build_root
    if not build_root.resolve().is_relative_to(root.resolve()):
        raise SystemExit("CLI build directory is outside the source checkout.")
    if build_root.exists():
        shutil.rmtree(build_root)
    build_root.mkdir(parents=True)
    output.mkdir(parents=True, exist_ok=True)

    run([cmake, "-S", str(root / "recompiler"), "-B", str(core_build), "-A", "x64"], root)
    run([cmake, "--build", str(core_build), "--config", "Release"], root)
    core = next((p for p in (core_build / "Release" / "FDSRecomp.exe", core_build / "FDSRecomp.exe")
                 if p.is_file()), None)
    if core is None:
        raise SystemExit("The native FDSRecomp executable was not produced.")
    # Distinct from the public fdsrecomp.exe: Windows names are case-insensitive.
    packaged_core = build_root / "FDSRecomp-core.exe"
    shutil.copy2(core, packaged_core)

    headers = build_root / "framework" / "cycle" / "include"
    headers.mkdir(parents=True)
    source = engine / "runner" / "cyc"
    for name in header_closure(source):
        shutil.copy2(source / name, headers / name)

    info = build_root / "build-info.json"
    info.write_text(json.dumps({"fdsrecomp_commit": git_commit(root),
                                "nesrecomp_commit": git_commit(engine)}, indent=2) + "\n",
                    encoding="utf-8", newline="\n")

    separator = ";" if sys.platform == "win32" else ":"
    run([args.python, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--console",
         "--name", "fdsrecomp", "--distpath", str(dist), "--workpath", str(pyinstaller_work),
         "--specpath", str(build_root),
         "--add-binary", f"{packaged_core}{separator}.",
         "--add-data", f"{build_root / 'framework'}{separator}framework",
         "--add-data", f"{info}{separator}.",
         str(root / "tools" / "cli.py")], root)

    package = dist / "fdsrecomp"
    if not (package / "fdsrecomp.exe").is_file():
        raise SystemExit("PyInstaller did not produce fdsrecomp.exe.")
    shutil.copy2(root / "LICENSE", package / "LICENSE.txt")
    shutil.copy2(root / "PERMISSIONS.md", package / "PERMISSIONS.md")
    forbidden = [p for p in package.rglob("*") if p.is_file() and p.suffix.lower() in FORBIDDEN_SUFFIXES]
    if forbidden:
        raise SystemExit("Refusing to package: " + ", ".join(str(p) for p in forbidden))

    archive_base = output / ARCHIVE_NAME.removesuffix(".zip")
    archive = Path(shutil.make_archive(str(archive_base), "zip", package))
    print(f"Created {archive} ({archive.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
