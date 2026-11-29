# FDS hardware

### FDS RAM Adapter (mapper 20)

`hw_fds.c`. The board is built from `disksys.rom` (the host accepts only the
image `bios/disksys.toml`, or the compiled program, identifies) and a `.fds`
(fwNES or raw) or `.qd` image, whose sides `common/nes_fds.h` rebuilds into
the byte streams the drive clocks. The reference is the FDS of nesref's
"Mesen 0.9.9" libretro core, measured to be libretro/Mesen master (0102910):
0.9.9's `Core/FDS.cpp` with a byte every 150 CPU cycles. The default profile
(`--fds-profile mesen`) transcribes it cycle for cycle; `mesen2` follows
Mesen2 b9fa69d, and `hardware` adds what nesdev describes and Mesen leaves
out ($4030.3 and .6, a CRC check in $4030.4, the write-protect tab, the
battery bit). `hw_fds.c` has the table of differences with line references;
the `hardware` column is a judgment call, not oracle-verified.

- Timer: the reload value is copied into the counter when $4022.1 enables it;
  the IRQ fires the cycle after the counter reaches 0, every reload + 1 cycles
  with $4022.0 set, once otherwise. $4030 reads, $4022 writes that disable it
  and $4023.0 = 0 acknowledge; with the disk registers off $4022 cannot enable
  it, while $4020/$4021 still take writes.
- Drive: no disk or the motor off parks the head at the end; the motor turning
  on (with $4025.1 released) rewinds to byte 0, waits 50,000 cycles, then clocks
  one byte every 150 cycles. $4025.6 set, the first nonzero byte ends the gap
  and transfers without an IRQ; each later byte raises the transfer flag and,
  with $4025.7, the disk IRQ, acknowledged by a $4031 read, a $4024 or $4025
  write, or a $4030 read (which also acknowledges the timer). At the end of the
  side the drive stops its own motor.
- $4032: disk absent (bit 0), not ready = not scanning (bit 1), not writable =
  absent or protected (bit 2), bits 3-7 open bus. $4033 returns $4026 as
  written (Mesen: "always return good battery").
- Writes: write mode clocks $4024 (or the CRC) onto the disk under the head,
  in every profile. Mesen 0.9.9 (nesref's core) stores them two bytes behind
  it; Mesen2 moved them under the head in 352adae9f. Nazo no Murasame-jou's
  name save shows why: the BIOS enters write mode on the byte after the
  previous block's second CRC byte, so two-behind overwrites that CRC and a
  CRC-checking drive then reports DISK TROUBLE ERR.27 on the next boot.
  `--fds-write-at mesen` keeps Mesen's position for in-session comparisons.
  The file Mesen saves (its `.ips`) is the same either way. The host keeps
  what the game writes in a disk save file beside the image, which is never
  written (README, [Disk saves and sides](README.md#disk-saves-and-sides)).
- CRC: the side streams carry the real CRC-16 by default; `--fds-crc mesen`
  carries Mesen's constant $4D $62 instead. Mesen never reports a bad CRC; the
  check (`--fds-crc-check`, or the `hardware` profile) raises $4030.4 when the
  CRC register is not 0 as the CRC control bit rises. The BIOS boots and
  RAM/picture agree with nesref either way, since it discards the CRC bytes.
- Timing against the CPU: Mesen clocks the board before a cycle's bus access
  and samples /IRQ after it; `hw_machine.c` clocks it at tick 11, after the
  tick-7 IRQ sample and before the next access, the same order. In the SMB2J
  boot, byte clocks keep the same offset from Mesen's cycle counter as the
  frame points do (`tools/cyc/fds_oracle_gates.py`; see README).
- Sound ($4040-$4092): `hw_fds_audio.c`, libretro/Mesen 0102910's
  `FdsAudio.h` per CPU cycle (Mesen2's in the `mesen2` and `hardware`
  profiles), mixed at Mesen's level (20/5000 per step, 1.69 full pulses at
  full volume); `hardware` uses the nesdev level (2.4 pulses) and ~2 kHz
  low-pass, the RAM Adapter's own filter on the FDS sound. The mix then goes
  through the `famicom` console output stage by default (README, APU
  section). See README, "The sound unit".
- Code: the BIOS compiles as a fixed ROM. Code the BIOS loads into PRG RAM
  compiles as RAM views: every PRG file on every side at its load address,
  plus what the capture file adds, validated by content and a write watch
  (README, "Code in RAM"). The owner routes run 100% native; anything no view
  covers runs on the interpreter and goes to the capture log.

Every register access, IRQ edge and acknowledge, clocked byte, motor, rewind,
ready and end-of-side transition, CRC check and side change goes into the
always-on event ring (`cyc_ring.h`; `--ring-out`, `NESRECOMP_CYC_RING_DUMP`).
`cyc_fds_board_test` (CTest) checks the registers, IRQs and drive directly and
runs a synthetic BIOS (`tools/cyc/fds_board_fixtures.py`) on the machine;
`tools/cyc/test_cyc_fds_runtime.py` compiles that BIOS and checks native,
`--interp-only` and `cyc_interp` parity at all four alignments. Owner-image
checks (local, not CI): `tools/cyc/fds_oracle_gates.py` against nesref and
`tools/cyc/test_fds_owner_parity.py`. The TriCNES oracle has no RAM Adapter.

The opt-in HLE tier (`hw_fds_hle.c`, plan in `common/nes_fds_hle.h`: auto
side swap from the disk ID the program asks the BIOS for, and fast load as
unpaced host frames) sits on top and changes nothing with its axes off; see
README, "The HLE tier".
