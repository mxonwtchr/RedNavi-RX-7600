# RedNavi33: a Navi 33 fork of RedNavi

This repository is a fork of [Helemen7/RedNavi](https://github.com/Helemen7/RedNavi) for the
Navi 33 boards, the RX 7600 and the RX 7600 XT (both `1002:7480`), with macOS Tahoe (Darwin 25)
as the target OS. The tree starts from the `RedNavi-dev` line of 2026-11-28, which is ahead of
`RedNavi-main` on the M6 WindowServer/Metal work, ports the newer Navi 33 evidence from `main`,
and merges upstream's `feat/metal3-metal4` branch (2026-12-06), which adds Metal 3/4 and the
macOS 26 fixes on top of that base. It also merges upstream's `feat/navi33-generalize` branch
(2026-12-12), the line where upstream is now generalizing Navi 33 support, and follows upstream
`main` through the DCN 3.2.1 live-pipe snapshot and the framebuffer-publication rules. That work
brings the two-personality probe that keeps the firmware's framebuffer on boards whose display
the kext does not drive. Upstream is kept as the `upstream` remote.

The fork does not claim a new level of support. It makes the Navi 33 profile carry the 16 GB
board, makes the card's firmware and a Navi 33 build reproducible, and writes down what has and
has not run on the hardware.

## What this fork adds

| Change | File |
| --- | --- |
| RX 7600 XT board row (16384 MB, `write_ok` 0, no replay, TMR offset 16320 MB) | `RedNavi/asic_navi33.cpp` |
| Host test for the shared device ID and the two VRAM sizes | `tests/host/asic_test.cpp` |
| Firmware fetch and header generation (linux-firmware, git-ignored) | `scripts/fetch_navi33_firmware.py` |
| One-command Navi 33 build for macOS | `scripts/build_navi33.sh` |
| Remote Navi 33 build with firmware and artifacts (GitHub Actions) | `.github/workflows/build-navi33.yml` |
| Pre-install check of the kexts (signature, arch, `1002:7480`, XT row) | `scripts/verify_navi33_kexts.sh` |
| PSP TMR offset from the XT's Linux dmesg | `tools/parse_psp_tmr.py` |
| Board guide: build, install, ladder, limits, Tahoe checklist | `docs/NAVI33_RX7600XT.md` |
| Read-only probe personality from upstream `feat/navi33-generalize` (the boot framebuffer stays on a board with no replay) | `RedNavi/Info.plist.in`, `RedNavi/asic.cpp`, `RedNavi/asic.h`, `RedNavi/kern_probe.cpp` |

Ported from `RedNavi-main`, which is ahead on Navi 33 evidence:

- `docs/NAVI33_LADDER.md`: the 2026-11-22 status header and the issue #26 display-capture plan.
- `docs/logs/navi33/dp1-kms-live-2026-12-02.md`: the read-only DP-1 KMS capture of an RX 7600.

Merged from upstream's `feat/metal3-metal4` (2026-12-06), which continues the same
`RedNavi-dev` tree:

- Metal 3 argument buffers, residency sets, shared textures, Metal I/O, visible function tables,
  indirect command buffers, and Metal 3 reporting to System Information and `system_profiler`.
- macOS 26 (Tahoe) Liquid Glass and Dock rendering fixes: mipmap-level rendering, the render
  area, pooled image memory, the bounded async flush and the SSE2 surface-row sync.
- The branch's Navi 32 display/HDMI/power work and its accelerator bring-up changes. These are
  part of the merged tree but do not add Navi 33 display support.

The Metal 3/4 and macOS 26 results were recorded on the RX 7800 XT (Navi 32), not on a Navi 33
board. They are in this fork because they are the current upstream Metal path for Tahoe, not
because they have been verified on an RX 7600 or RX 7600 XT.

## Tracking upstream

Upstream's plan for this area is issue #7: a per-ASIC table keyed by the IP discovery versions,
with firmware manifests, register headers, `DEV_INFO` data and display profiles behind each row.
Helemen7 has said Navi 33 (RX 7600) is the first ASIC to move onto it. `feat/navi33-generalize`
was merged into upstream `main` on 2026-12-12 and this fork now follows `main`; the RX 7600 XT row
stays in `RedNavi/asic_navi33.cpp` until upstream's own 16 GB row lands. Before starting a Navi 33
change, fetch and merge `upstream/main` first, so the work sits on the current probe and table
shape.

Upstream `main` also carries the DCN 3.2.1 live-pipe snapshot (`RedNavi/navi33_dcn321.h`) and the
framebuffer-publication rules (`RedNavi/navi33_fb.h`) as header-only code with host tests; no kext
includes them yet. The open PR #34 (`feat/gop-inherit`, 2026-12-12) is the change that uses them:
on a board whose ASIC row says `inherit_gop`, the probe keeps the display pipe the GOP lit at boot
and publishes the surface it scans out without writing to the display engine. The RX 7600 row is
the one it enables. It is not merged upstream and its description says it has not run on hardware
in that form, so this fork does not carry it yet.

## What it does not change

- **`write_ok` stays 0 on both Navi 33 boards.** Flipping it would run the whole Navi 32 start
  sequence, including the display stages, on a die whose display path has no replay table. The
  only write path is the opt-in ladder (`rednavi_ladder33`), one rung per boot. Because both rows
  stay fail-closed, `rn_board_drives_display` returns false and the probe registers its read-only
  personality instead of the `IOFramebuffer` one: the firmware's boot framebuffer stays, and a
  machine with no iGPU still reaches the desktop.
- **No display replay for Navi 33.** The RX 7600 capture lights DIG front end 0 and the DCN is
  3.2.1; the Navi 32 replay table drives DIG4 and is not a substitute. Issue #26 tracks the
  capture a table would be made from.
- **No Navi 33 Tahoe validation.** The merged `feat/metal3-metal4` branch has run on macOS 26.7.3
  (Tahoe, 25G342) with an RX 7800 XT (Navi 32), including the Dock and Liquid Glass fixes. No
  Navi 33 board has run on Darwin 25. The accelerator ABI in `docs/M6_ACCEL_ABI.md` was generated
  on macOS 15.7.3 (kernel 24.6.0) and its object sizes probed on 15.8.2;
  `docs/NAVI33_RX7600XT.md` lists what has to be re-measured before any Navi 33 Tahoe claim.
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

The same build runs on GitHub Actions: `.github/workflows/build-navi33.yml` (Actions >
build-navi33 > Run workflow) fetches the firmware, runs the host tests, builds the Metal plug-in
and uploads `RedNavi33-Release.tar.gz`. Set the `vbios_size` input to add `dmub_fw.h`; the
artifact is tarred so the executable bit survives the download.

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
7600, and its PSP TMR offset is captured at 16320 MB. The Metal 3/4 feature work merged from
`feat/metal3-metal4` was developed on the RX 7800 XT; the RX 7600 Metal result above is the Navi
33 14-test suite, four consecutive boots with the late-attach accelerator.

## Safety

The ladder writes to a real GPU from the kernel. Test on a machine whose display does not depend
on this card, keep SSH enabled, and keep a USB copy of the OpenCore EFI without the kexts. A
boot-arg that hangs the machine hangs it at every boot until it is removed from the EFI.

## Licence

BSD-3-Clause, as upstream. Do not copy code from projects with other or restrictive licences;
see `CLAUDE.md` and `CONTRIBUTING.md`.
