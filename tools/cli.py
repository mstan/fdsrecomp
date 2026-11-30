"""Human-friendly FDSRecomp release CLI (Famicom Disk System images)."""

from __future__ import annotations

import argparse
from collections import deque
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zlib


VERSION = "0.1.0"
# The one RAM Adapter BIOS with a recorded identity (nesrecomp common/nes_fds.h).
FDS_BIOS_SIZE = 8192
FDS_BIOS_CRC32 = 0x5E607DCF
# Generated cycle code includes these; their local include closure is bundled.
GENERATED_INCLUDES = ("cyc_recomp.h", "cpu6502.h")
_LOCAL_INCLUDE = re.compile(r'^\s*#\s*include\s+"([^"]+)"', re.MULTILINE)


def _resource_root() -> Path:
    frozen_root = getattr(sys, "_MEIPASS", None)
    if frozen_root:
        return Path(frozen_root)
    return Path(__file__).resolve().parents[1]


def _core_path() -> Path:
    override = os.environ.get("FDSRECOMP_CORE")
    if override:
        return Path(override).expanduser().resolve()
    root = _resource_root()
    for candidate in (
        root / "FDSRecomp-core.exe",
        root / "build" / "cli-core" / "Release" / "FDSRecomp.exe",
        root / "build" / "cli-core" / "FDSRecomp.exe",
        root / "build" / "cli-core" / "FDSRecomp",
    ):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("The bundled FDSRecomp core executable is missing.")


def header_closure(source: Path, seeds=GENERATED_INCLUDES) -> list[str]:
    """Local headers reachable from the generated code's includes, in `source`."""
    found: list[str] = []
    pending = list(seeds)
    while pending:
        name = pending.pop()
        if name in found:
            continue
        path = source / name
        if not path.is_file():
            raise FileNotFoundError(f"Required framework header is missing: {name}")
        found.append(name)
        pending.extend(_LOCAL_INCLUDE.findall(path.read_text(encoding="utf-8", errors="replace")))
    return sorted(found)


def _framework_include_path() -> Path:
    root = _resource_root()
    bundled = root / "framework" / "cycle" / "include"
    if bundled.is_dir():
        return bundled
    source_tree = root / "external" / "nesrecomp" / "runner" / "cyc"
    if source_tree.is_dir():
        return source_tree
    raise FileNotFoundError("The framework headers are missing.")


def _build_info() -> dict:
    info = _resource_root() / "build-info.json"
    if info.is_file():
        return json.loads(info.read_text(encoding="utf-8"))
    return {}


def _version_text() -> str:
    info = _build_info()
    text = f"fdsrecomp {VERSION}"
    if info:
        text += f" (fdsrecomp {info.get('fdsrecomp_commit', '?')}, nesrecomp {info.get('nesrecomp_commit', '?')})"
    return text


def _project_name(disk: Path, requested: str | None) -> str:
    value = requested or disk.stem
    value = re.sub(r"[^A-Za-z0-9_-]+", "-", value).strip("-_")
    return (value or "fds-game")[:80]


def _check_disk(disk: Path) -> None:
    if not disk.is_file():
        raise ValueError(f"Disk image not found: {disk}")
    head = disk.read_bytes()[:16]
    if not (head[:4] == b"FDS\x1a" or head[:15] == b"\x01*NINTENDO-HVC*" or disk.suffix.lower() == ".qd"):
        raise ValueError("The input is not a Famicom Disk System image (.fds with or without "
                         "an fwNES header, or .qd).")


def _check_bios(bios: Path) -> None:
    if not bios.is_file():
        raise ValueError(f"FDS BIOS not found: {bios}")
    data = bios.read_bytes()
    crc = zlib.crc32(data)
    if len(data) != FDS_BIOS_SIZE or crc != FDS_BIOS_CRC32:
        raise ValueError(f"{bios.name} is not the expected FDS BIOS: {len(data)} bytes, CRC32 "
                         f"{crc:08X} (expected {FDS_BIOS_SIZE} bytes, CRC32 {FDS_BIOS_CRC32:08X}).")


def _hidden() -> dict:
    if os.name != "nt":
        return {}
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    return {"startupinfo": startup, "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}


def _run_core(command: list[str], cwd: Path, verbose: bool) -> int:
    process = subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, errors="replace", **_hidden())
    assert process.stdout is not None
    recent: deque[str] = deque(maxlen=80)
    for raw_line in process.stdout:
        line = raw_line.rstrip()
        recent.append(line)
        useful = line.startswith("[NESRecomp]") or line.startswith("[cyc]") and "views" in line
        if verbose or useful:
            print(line)
    return_code = process.wait()
    if return_code and not verbose:
        print("[fdsrecomp] Native recompiler diagnostics:", file=sys.stderr)
        for line in recent:
            print(line, file=sys.stderr)
    return return_code


def _write_project_files(output: Path, name: str, disk: Path, used_config: bool) -> None:
    cmake = f'''cmake_minimum_required(VERSION 3.20)
project({name}_recompiled C)

file(GLOB FDSRECOMP_GENERATED_SOURCES CONFIGURE_DEPENDS
    "${{CMAKE_CURRENT_SOURCE_DIR}}/generated/{name}_cyc*.c"
)

add_library(fdsrecomp_game STATIC ${{FDSRECOMP_GENERATED_SOURCES}})
target_include_directories(fdsrecomp_game PRIVATE
    "${{CMAKE_CURRENT_SOURCE_DIR}}/framework/include"
    "${{CMAKE_CURRENT_SOURCE_DIR}}/generated"
)
target_compile_definitions(fdsrecomp_game PRIVATE NESRECOMP_HAS_FDS=1)
set_target_properties(fdsrecomp_game PROPERTIES
    C_STANDARD 11
    C_STANDARD_REQUIRED YES
)
if(MSVC)
    target_compile_options(fdsrecomp_game PRIVATE /bigobj /utf-8)
endif()
'''
    build_ps1 = '''$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
cmake -S $root -B "$root/build"
cmake --build "$root/build" --config Release
'''
    build_sh = '''#!/usr/bin/env sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cmake -S "$root" -B "$root/build" -DCMAKE_BUILD_TYPE=Release
cmake --build "$root/build"
'''
    readme = f'''# {name} FDSRecomp output

This folder contains cycle backend C source generated from `{disk.name}` and
the FDS BIOS. It contains code derived from those files: keep it private and
do not commit or redistribute it.

## Build the generated source

Windows PowerShell:

```powershell
.\\build.ps1
```

macOS or Linux:

```sh
./build.sh
```

The build creates the `fdsrecomp_game` static library. This confirms that the
generated source compiles; it is not a complete playable port by itself.

To make a playable port, use a game repository that pins fdsrecomp: its CMake
entry point `fdsrecomp_add_game` (cmake/project.cmake) regenerates this code in
the build tree and links it with the runtime. See
https://github.com/mstan/fdsrecomp#game-repositories.
'''
    metadata = {
        "format": 1,
        "tool": "fdsrecomp",
        "tool_version": VERSION,
        "project_name": name,
        "source_disk_name": disk.name,
        "used_game_config": used_config,
        "backend": "cycle",
        "generated_at_unix": int(time.time()),
    }
    (output / "CMakeLists.txt").write_text(cmake, encoding="utf-8", newline="\n")
    (output / "build.ps1").write_text(build_ps1, encoding="utf-8", newline="\n")
    (output / "build.sh").write_text(build_sh, encoding="utf-8", newline="\n")
    (output / "README.md").write_text(readme, encoding="utf-8", newline="\n")
    (output / "fdsrecomp-project.json").write_text(json.dumps(metadata, indent=2) + "\n",
                                                   encoding="utf-8", newline="\n")


def _copy_framework(output: Path) -> None:
    source = _framework_include_path()
    destination = output / "framework" / "include"
    destination.mkdir(parents=True, exist_ok=True)
    for header in header_closure(source):
        shutil.copy2(source / header, destination / header)


def _build(args: argparse.Namespace) -> int:
    disk = Path(args.disk).expanduser().resolve()
    bios = Path(args.bios).expanduser().resolve()
    output = Path(args.output).expanduser().resolve()
    game = Path(args.game).expanduser().resolve() if args.game else None
    _check_disk(disk)
    _check_bios(bios)
    if game and not game.is_file():
        raise ValueError(f"Game config not found: {game}")
    if output.exists() and any(output.iterdir()) and not args.force:
        raise ValueError(f"Output folder is not empty: {output}\n"
                         "Choose a new folder or add --force to update it.")
    name = _project_name(disk, args.name)
    output.mkdir(parents=True, exist_ok=True)
    config = game
    if config is None:
        # Always pass a configuration so the core never picks up an unrelated ./game.toml.
        config = output / "game.toml"
        if not config.exists():
            config.write_text("[game]\n", encoding="utf-8", newline="\n")
    command = [str(_core_path()), str(disk), "--game", str(config), "--cycle-accurate",
               "--output-prefix", name, "--fds-bios", str(bios)]
    print(f"[fdsrecomp] Recompiling {disk.name}", flush=True)
    print(f"[fdsrecomp] Output: {output}", flush=True)
    return_code = _run_core(command, output, args.verbose)
    if return_code:
        return return_code
    expected = output / "generated" / f"{name}_cyc.c"
    if not expected.is_file():
        raise RuntimeError(f"Recompiler completed without expected output: {expected}")
    _copy_framework(output)
    _write_project_files(output, name, disk, game is not None)
    print("[fdsrecomp] Done. Generated source and build scripts are ready.")
    print(f"[fdsrecomp] Next: powershell -File \"{output / 'build.ps1'}\"")
    return 0


def _info(args: argparse.Namespace) -> int:
    disk = Path(args.disk).expanduser().resolve()
    _check_disk(disk)
    run = subprocess.run([str(_core_path()), "--fds-info", str(disk)], stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, errors="replace", **_hidden())
    print(run.stdout, end="")
    return run.returncode


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fdsrecomp",
        description="Recompile a Famicom Disk System image into a buildable C source project.",
    )
    parser.add_argument("--version", action="version", version=_version_text())
    subparsers = parser.add_subparsers(dest="command", required=True)

    build = subparsers.add_parser("build", help="generate C source from an FDS disk image")
    build.add_argument("--disk", required=True, help="path to your own .fds or .qd disk image")
    build.add_argument("--bios", required=True,
                       help="path to your own FDS BIOS (8192 bytes, CRC32 5E607DCF)")
    build.add_argument("--output", required=True, help="new folder for generated source")
    build.add_argument("--game", help="optional path to an existing game.toml")
    build.add_argument("--name", help="optional output/project name")
    build.add_argument("--force", action="store_true", help="allow updating a non-empty output folder")
    build.add_argument("--verbose", action="store_true", help="show all native recompiler diagnostics")
    build.set_defaults(handler=_build)

    info = subparsers.add_parser("info", help="print a disk image's sides and file table")
    info.add_argument("--disk", required=True, help="path to an .fds or .qd disk image")
    info.set_defaults(handler=_info)
    return parser


def main() -> int:
    args = _parser().parse_args()
    try:
        return int(args.handler(args))
    except (FileNotFoundError, RuntimeError, ValueError) as error:
        print(f"fdsrecomp: error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
