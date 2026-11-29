# Engine ownership

The dependency direction is game → fdsrecomp → nesrecomp. The NES engine never
fetches or depends on FDS. Cartridge executables build without the FDS media
parser, drive, expansion audio or BIOS implementation.

`cmake/provider.cmake` selects the FDS source list and include directories.
`NESRECOMP_HAS_FDS` selects the disk provider at compile time. NES retains the
existing interface types and cartridge-only unavailable adapters so shared host,
state, input and launcher code can compile without a disk system. Requests to
load disk media through a cartridge-only runtime fail.

The FDS provider owns media decoding and HLE decisions under `common`, hardware
and persistence under `runner/cyc`, and the disk frontend and RAM-file discovery
under `recompiler`. The shared compiler's FDS build produces `FDSRecomp`; the
cartridge frontend remains `NESRecomp`.

The RAM Adapter's machine-loading and mapper-reset fragments are included at
the shared engine's explicit extension points. This preserves existing private
mapping/allocation contracts without copying the CPU, mapper dispatcher or
scheduler. Shared RAM-view invalidation, guarded mod operations, snapshots and
rollback remain NES responsibilities; disk media and HLE state are supplied by
the FDS provider.

FDS tests own media, hardware, disk actions, persistence, BIOS compilation and
expansion audio checks. They also exercise the pinned engine's shared host and
state tests with the provider selected. Shared fixture runners and toolchain
helpers are reused from the NES dependency. Synthetic media are generated into
build directories; retail images and generated catalogs are excluded from Git.

The extraction originates from nesrecomp revision
`f649ff55f26f30eadd9cd3f61cd5bd56048e7a9c`. Source comments and licensing are
preserved. It changes repository ownership without adding a BIOS shortcut,
changing disk timing, or claiming new game progression coverage.
