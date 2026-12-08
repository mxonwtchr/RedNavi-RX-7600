# RedNavi33: a Navi 33 fork of RedNavi

This repository is a fork of [Helemen7/RedNavi](https://github.com/Helemen7/RedNavi) for the
Navi 33 boards, the RX 7600 and the RX 7600 XT (both `1002:7480`), with macOS Tahoe (Darwin 25)
as the target OS. The tree starts from the `RedNavi-dev` line of 2026-11-28, which is ahead of
`RedNavi-main` on the M6 WindowServer/Metal work, and ports the newer Navi 33 evidence from
`main`. Upstream is kept as the `upstream` remote.

The fork does not claim a new level of support. It makes the Navi 33 profile carry the 16 GB
board, makes the card's firmware and a Navi 33 build reproducible, and writes down what has and
has not run on the hardware.

## What this fork adds

| Change | File |
| --- | --- |
| RX 7600 XT board row (16384 MB, `write_ok` 0, no replay, TMR offset unknown) | `RedNavi/asic_navi33.cpp` |
| Host test for the shared device ID and the two VRAM sizes | `tests/host/asic_test.cpp` |
| Firmware fetch and header generation (linux-firmware, git-ignored) | `scripts/fetch_navi33_firmware.py` |
| One-command Navi 33 build for macOS | `scripts/build_navi33.sh` |
| Board guide: build, install, ladder, limits, Tahoe checklist | `docs/NAVI33_RX7600XT.md` |

Ported from `RedNavi-main`, which is ahead on Navi 33 evidence:

- `docs/NAVI33_LADDER.md`: the 2026-11-22 status header and the issue #26 display-capture plan.
- `docs/logs/navi33/dp1-kms-live-2026-12-02.md`: the read-only DP-1 KMS capture of an RX 7600.

## What it does not change

- **`write_ok` stays 0 on both Navi 33 boards.** Flipping it would run the whole Navi 32 start
  sequence, including the display stages, on a die whose display path has no replay table. The
  only write path is the opt-in ladder (`rednavi_ladder33`), one rung per boot.
- **No display replay for Navi 33.** The RX 7600 capture lights DIG front end 0 and the DCN is
  3.2.1; the Navi 32 replay table drives DIG4 and is not a substitute. Issue #26 tracks the
  capture a table would be made from.
- **No Tahoe validation.** No code or test in this tree has run on Darwin 25. The accelerator
  ABI in `docs/M6_ACCEL_ABI.md` was generated on macOS 15.7.3 (kernel 24.6.0) and its object
  sizes probed on 15.8.2; `docs/NAVI33_RX7600XT.md` lists what has to be re-measured before any
  Tahoe claim.
- **No firmware or generated headers in git.** `LICENSE.amdgpu` allows binary redistribution
  only and forbids reverse engineering; the repository redistributes neither the blobs nor the
  headers generated from them. `fw/` is ignored.

## Build

On macOS with Xcode command-line tools:

```
sh scripts/build_navi33.sh
```

The script fetches MacKernelSDK if needed, downloads the Navi 33 blobs from linux-firmware
(GitLab raw mirror, GitHub fallback), generates `psp_fw.h`, `smu_fw.h` and `gc_fw.h` under
`fw/navi33/`, runs `make test`, and builds `build/Release-navi33/` with
`RN_FW_DIR=fw/navi33 RN_FW_ASIC="Navi 33" RN_OUT_SUFFIX=-navi33`. Pass `--vbios-size BYTES` to
also generate `dmub_fw.h` (display firmware), and `--debug` for a Debug build. The firmware step
alone runs on any OS: `python3 scripts/fetch_navi33_firmware.py`.

The manual equivalent and the boot-args are in `docs/NAVI33_LADDER.md`; the board-specific
guide is `docs/NAVI33_RX7600XT.md`.

## Status

| Board | Probe / IP discovery | Ladder rungs 1-4c | RADV Vulkan | Metal suite | Native display |
| --- | --- | --- | --- | --- | --- |
| RX 7600 (8 GB) | verified on macOS 15 | verified 2026-11-17/19 | verified 2026-11-20 | 14/14, 2026-11-22 | not working |
| RX 7600 XT (16 GB) | row added, not run | not run | not run | not run | not working |

"Verified" means recorded on the tester's hardware in `docs/NAVI33_LADDER.md` or the linked
logs. The display stayed on the integrated GPU in every one of those runs; the card has never
driven a monitor on macOS. The XT has not run RedNavi at all: its row is inferred from the RX
7600, and its PSP TMR offset is not captured.

## Safety

The ladder writes to a real GPU from the kernel. Test on a machine whose display does not depend
on this card, keep SSH enabled, and keep a USB copy of the OpenCore EFI without the kexts. A
boot-arg that hangs the machine hangs it at every boot until it is removed from the EFI.

## Licence

BSD-3-Clause, as upstream. Do not copy code from projects with other or restrictive licences;
see `CLAUDE.md` and `CONTRIBUTING.md`.
