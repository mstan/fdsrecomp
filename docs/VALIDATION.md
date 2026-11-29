# Extraction validation

Validated on Windows with MSVC and the HLE default on 2026-11-29.
The shared NES implementation pin is
`907dd102cf611319000839c192434a8dd40e5715`.

- FDS media parsing and disk-save formats, RAM Adapter/drive contracts,
  HLE decision contracts, disk actions and console audio-stage tests passed.
- Synthetic compiled BIOS programs produced the expected RAM and agreed with
  the existing execution references at all four CPU/PPU alignments. A BIOS
  with the wrong identity was rejected.
- Disk persistence passed 389 checks over 92 runs in each of the native and
  interpreted synthetic-program checks. Saved disks and execution traces
  agreed across the existing reference paths; original media stayed unchanged.
- Dead Zone, Esper Dream, Nazo no Murasame-jou, Otocky and Super Mario Bros. 2
  Japan FDS each built and completed a 240-frame headless startup with saving
  disabled and no changes to player settings.
- Cartridge-only CPU helper, mapper and region tests passed. An original
  Super Mario Bros. cartridge generated, built and completed the same startup
  check without the FDS implementation.
- A fresh Dead Zone checkout ran its normal Windows setup, initialized the
  nested pins, built its host FDS compiler automatically, built the game and
  completed startup. No engine-path or prebuilt-compiler overrides were used.
- All 56 combined FDS/shared test registrations and 40 cartridge-only test
  registrations resolved their scripts after the fixture-path migration.
  Registration checks are separate from execution of the focused tests above.

These results cover the repository split and startup. Full game progression,
subjective audio and visual acceptance retain their individual existing status.
