# fdsrecomp

Shared Famicom Disk System engine for native game recompilation. FDS games pin
this repository; it pins [nesrecomp](https://github.com/mstan/nesrecomp) at
`external/nesrecomp` for the shared compiler, CPU, PPU, base audio and host.

This engine owns disk-image decoding, the RAM Adapter and drive, expansion
audio, BIOS services, disk switching, disk saves and FDS-specific compilation.
Original disk and BIOS images are supplied locally and are never modified or
included in the repository. Generated game code stays in build directories.

## Build

Use CMake 3.20+, Python 3.11+, and C11/C++17 compilers:

```sh
git clone --recurse-submodules https://github.com/mstan/fdsrecomp.git
cd fdsrecomp
cmake -S . -B build
cmake --build build --config Release --parallel 2
ctest --test-dir build -C Release --output-on-failure --timeout 0
```

The compiler is `FDSRecomp` (`build/Release/FDSRecomp.exe` with Visual Studio).
It supports the existing game configuration, `.fds` and `.qd` images, BIOS
identity checks, guarded RAM-code views, `--fds-info` and `--fds-stream`.
Build just the compiler with `-S recompiler`; `-DBUILD_TESTING=OFF` omits tests
from the top-level build. HLE is the default; an explicit
`-DNESRECOMP_PPU_IMPL=LLE` selects the reference PPU implementation.

## Windows CLI

The Releases page carries `fdsrecomp-cli-windows-x86_64.zip`: the compiler plus
a `fdsrecomp` command that turns your own disk image and FDS BIOS into a
buildable C source folder (a static library, not a playable port):

```powershell
fdsrecomp --version
fdsrecomp info --disk game.fds
fdsrecomp build --disk game.fds --bios disksys.rom --output out
powershell -File out\build.ps1
```

The generated folder contains code derived from your disk image and BIOS; keep
it private. To build the same zip, install Python 3.12 and PyInstaller, then
run `py -3.12 tools/build_cli.py` (output in `build/cli-release/`).

## Game repositories

Games carry `fdsrecomp` and `recomp-ui` submodules. Their CMake entry point is:

```cmake
set(FDSRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/fdsrecomp")
include("${FDSRECOMP_ROOT}/cmake/project.cmake")
fdsrecomp_add_game(MyGame
    ROM "${CMAKE_CURRENT_SOURCE_DIR}/original.fds"
    BIOS "${CMAKE_CURRENT_SOURCE_DIR}/bios/disksys.rom"
    GAME_CONFIG "${CMAKE_CURRENT_SOURCE_DIR}/game.toml")
```

The helper preserves the NES game helper's image, configuration, BIOS,
capture, seed, host additions, mod and presentation arguments. It builds the
FDS compiler once per game build directory. `FDSRECOMP_HOST_COMPILER` can select
an existing host compiler; cross compilation requires a runnable host compiler
through `RECOMPILER`. `NESRECOMP_ROOT` can select a development engine checkout;
normal builds use the pinned submodule.

Game-specific code, input validation, mods, launcher artwork and packaging stay
with the consumer. Native save paths, game IDs and settings keys remain stable.
Save states are specific to the current build.

See [architecture](docs/ARCHITECTURE.md). Project code retains its
[license](LICENSE) and [additional permissions](PERMISSIONS.md); third-party
notices remain with their respective sources.
