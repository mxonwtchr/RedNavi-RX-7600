# RedNavi33: a Navi 33 fork of RedNavi

This repository is a fork of [Helemen7/RedNavi](https://github.com/Helemen7/RedNavi) for the
Navi 33 boards, the RX 7600 and the RX 7600 XT (both `1002:7480`), with macOS Tahoe (Darwin 25)
as the target OS. The tree starts from the `RedNavi-dev` line of 2026-11-28, which is ahead of
`RedNavi-main` on the M6 WindowServer/Metal work, ports the newer Navi 33 evidence from `main`,
and merges upstream's `feat/metal3-metal4` branch, which adds Metal 3/4 and the macOS 26 fixes on
top of that base. On 2026-12-12 it merged that branch's newer video and WindowServer performance
line (through `port/video-decode`: VCN VideoToolbox decode, AV1 and VP9, batched clears and parked
zero-copy images) and upstream's `feat/gop-inherit` display takeover, which lets the RX 7600
publish the pipe the GOP lit without writing to it. It also merges upstream's
`feat/navi33-generalize` branch, the line where upstream is now generalizing Navi 33 support, and
follows upstream `main` through the DCN 3.2.1 live-pipe snapshot and the framebuffer-publication
rules. That work brings the two-personality probe that keeps the firmware's framebuffer on boards
whose display the kext does not drive. On 2026-12-14 it merged upstream's open `port/*` branches:
`smu-governor` (SMU metrics decoders and governor logic), `hang-recovery` (the opt-in
`rednavi_reset=1` ASIC reset), `metal-advanced` (render indirect command buffers behind a switch
file) and `video-encode` (VCN encode behind `RN_VT_ENCODE_ENABLE`). It also took the later
`feat/gop-inherit` commits, which mask the flag bit off the boot console address, follows
upstream `main` through its support section and the move of the full status to `docs/STATUS.md`,
and takes the Metal performance switches from `perf/geekbench-gpu`. Upstream is kept as the
`upstream` remote.

The fork does not claim a new level of support. It makes the Navi 33 profile carry the 16 GB
board, makes the card's firmware and a Navi 33 build reproducible, and writes down what has and
has not run on the hardware.

## What this fork adds

| Change | File |
| --- | --- |
| RX 7600 XT board row (16384 MB, `write_ok` 0, `inherit_gop` 0, no replay, TMR offset 16320 MB) | `RedNavi/asic_navi33.cpp` |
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

Merged from upstream's `feat/metal3-metal4` line (first on 2026-12-06, updated on 2026-12-12
through `feat/vt-av1` and `port/video-decode`), which continues the same `RedNavi-dev` tree:

- Metal 3 argument buffers, residency sets, shared textures, Metal I/O, visible function tables,
  indirect command buffers, and Metal 3 reporting to System Information and `system_profiler`.
- macOS 26 (Tahoe) Liquid Glass and Dock rendering fixes: mipmap-level rendering, the render
  area, pooled image memory, the bounded async flush and the SSE2 surface-row sync.
- WindowServer performance work: clear-only passes recorded in the open batch, zero-copy
  IOSurface images parked for the next texture, asynchronous flush, card-side copies of planar
  surfaces, and per-pass GPU profiling.
- Video decode: VCN submission for VideoToolbox clients, the VideoToolbox bridge and the FFmpeg
  Vulkan decoder (`RedNaviVideo/`), the AV1 decoder (`feat/vt-av1`) and VP9 registration
  (`port/video-decode`).
- The branch's Navi 32 display/HDMI/power work and its accelerator bring-up changes. These are
  part of the merged tree but do not add a native Navi 33 display path.

The Metal 3/4, macOS 26, video and performance results were recorded on the RX 7800 XT (Navi 32),
not on a Navi 33 board. They are in this fork because they are the current upstream path for
Tahoe, not because they have been verified on an RX 7600 or RX 7600 XT.

Merged from upstream's `feat/gop-inherit` (first 2026-12-12, updated 2026-12-15 with upstream
`main` at `7723900`; still an open upstream PR):

- `rn_board_display()` and the `inherit_gop` row capability. On an inherit board the probe takes
  the `IOFramebuffer` slot only when the boot console lies inside the card's BAR0, then keeps the
  pipe the GOP lit and publishes the surface it scans out (`RedNavi/navi33_dcn321.h`,
  `RedNavi/navi33_fb.h`). Nothing in the display engine is written.
- The RX 7600 row enables it. The fork's RX 7600 XT row keeps `inherit_gop` 0, so the XT stays on
  the read-only probe personality and the firmware framebuffer until its own pipe is verified.
- The update ignores bit 0 of `PE_Video.v_baseAddr` (0x830000001 on an RX 7600 with BAR0 at
  0x830000000) in the boot-console check and in the inherit surface check; the exact comparison
  made the inherit fail closed on that card.
- `RedNaviAccel2` registers after the display bring-up and no longer holds the provider busy (the
  hold stopped `createDisplayPipe` on an RX 7600), and writes the last bring-up stage to the NVRAM
  variable `rednavi-trace-accel` for hang diagnosis.

Merged from upstream's `feat/gop-inherit` update on 2026-12-19 (upstream PR #44 by darrenintr and
its follow-up `614ab9c`; upstream PR #34 is at `614ab9c`):

- `rn_gfx_ring_test()` and `rn_gfx_queue_map()` take `init33`, set when a Navi 33 boot asks for
  both `rednavi_gc_init=1` and `rednavi_gfx_test=1`. The ring test then owns the constants and CP
  resume stages: it checks SDMA and RLC boot, halts PFP, ME and MEC, programs the RS64 entries,
  verifies every entry pair and the HQD readback, resumes MEC and the graphics queue, and rejects
  a busy, faulted or scratch-mismatched pipe before submission. The MES graphics queue is used
  only when MES reached step 5 and the queue map step 7 with fence `0x77` and no fault. Other
  profiles keep the legacy sequence.
- `614ab9c` clears `GCVM_L2_PROTECTION_FAULT_STATUS` before the Navi 33 direct graphics ring
  starts, since the register keeps the first fault latched; a fault left by an earlier opt-in
  stage is not read as this queue's.
- `tests/host/navi33_gfx_test.cpp` runs the real ring setup against mocked registers and VRAM
  (invalid entries, stuck processors, late faults and the GC 11.0.3 path), and
  `docs/NAVI33_LADDER.md` documents the `gfx-init-rs64` and `gfx-init-error` properties. The
  author reports an RX 7600 local build reaching entry mask `0xff`, pre-submit status 0, scratch
  `0xdeadbeef`, MES step 5 and the graphics queue step 7 with fence `0x77`; that build also had
  separate display changes. The earlier rung 4c/Vulkan run and the other ladder results in this
  fork predate this change, and the new sequence has not been run on this fork's hardware yet.

Merged from upstream's `fix/boot-hang-hardening` (2026-12-12, open upstream PR #29):

- Breadcrumbs for the DMCUB load and the last mode set, a second DMCUB load, longer inbox waits
  with timeout counting, retried EDID reads and a second mode set on replug. It is boot-safety
  work for the display path and has not run on hardware in this form.

Merged from upstream's `feat/multimonitor` (2026-12-12):

- The hot-plug trace tooling (`tools/linux_hotplug_trace.sh`) that records what Linux writes
  and sends while a cable moves. Tooling only; it does not change the driver.

Merged from upstream's `port/smu-governor` (2026-12-12, open upstream PR #40):

- The SMU metrics decoders and the GFXCLK governor logic (`RedNavi/smu13_metrics.h`,
  `RedNavi/smu13_governor.h`), the `rednavi_smu_metrics=1` decoder and their host tests. The
  governor is not reachable from a boot-arg as a control loop; see `docs/COMPAT.md`.

Merged from upstream's `port/hang-recovery` (2026-12-14, open upstream PR #38):

- The opt-in ASIC reset after a hang (`rednavi_reset=1`, policy in `RedNavi/hang_recovery.h`),
  the Mode1 reset through the SMU debug mailbox and `gpu.no_hw_access`. Off by default. The fork
  keeps its 1024-entry VM client table and both reset diagnostics; `resetBefore` and a second
  `resetBeforeOther` snapshot the fences of the two queues, and a dropped job clears its GPU-time
  slot so it is not counted later.

Merged from upstream's `port/metal-advanced` (2026-12-14, open upstream PR #39):

- Render indirect command buffers filled by the CPU, behind the switch file
  `/Users/Shared/rednavi-render-icb`; the procedure and its host test are in
  `docs/M6_METAL_ON_RADV.md` and `tools/icb_render_test.m`. Not run on hardware.

Merged from upstream's `port/video-encode` (2026-12-14, open upstream PR #37):

- The VCN encode library (H.264, HEVC, AV1; GPU colour conversion, B-frames, the asynchronous
  submit ring), the VideoToolbox compression bridge and `docs/VCN_ENCODE.md`. The encoder path is
  off unless `RN_VT_ENCODE_ENABLE` is set, and the decode paths from `port/video-decode` are
  unchanged. Not run on hardware.

Merged from upstream's `perf/geekbench-gpu` (2026-12-14, open upstream PR #41):

- The Metal plug-in's host-memory and fence performance switches (`RN_BIG_CACHE_MB`, `RN_SHBUF`,
  `RN_MANAGED_SMALL_DEV`, `RN_FENCE_SPIN_US`, `RN_MSD_MIN`, `RN_SYNC_ALWAYS` and the diagnostics).
  They are userspace-only and change no kext path. Outside WindowServer they are on by default and
  can be turned off per process with `RN_*=0`; WindowServer keeps the old behaviour. The kept
  big-buffer cache is trimmed after 5 s without big-buffer activity. Upstream measured Geekbench 7
  GPU at about 63k before and 105k after on an RX 7800 XT; not run on Navi 33, and upstream notes
  that Feature Matching can still fail validation with or without these switches.

Merged from upstream PR #42 (2026-12-18, tests only):

- `tests/host/compare_discovery_test.py` reads each discovery capture in a `with` block with an
  explicit UTF-8 encoding, so the test closes the files it opens. No driver change.

Merged from upstream PR #43 (2026-12-18, stacked on `feat/gop-inherit`):

- The inherited-GOP checks move into `RedNavi/navi33_gop.h`: the boot console must match the
  exact linear DCN surface (geometry, stride, offset and length), lie inside BAR0 and stay clear
  of the kext's VRAM. The pipe must be unlocked with no flip pending, and it is re-sampled after
  the refresh measurement to confirm the same surface is still scanned out. `rnBootConsoleOn()`
  gets the same geometry and bounds checks, so a malformed GOP descriptor keeps the firmware
  framebuffer. Host tests only; not run on hardware yet. The XT row still sets `inherit_gop` 0.

## Tracking upstream

Upstream's plan for this area is issue #7: a per-ASIC table keyed by the IP discovery versions,
with firmware manifests, register headers, `DEV_INFO` data and display profiles behind each row.
Helemen7 has said Navi 33 (RX 7600) is the first ASIC to move onto it. `feat/navi33-generalize`
was merged into upstream `main` on 2026-12-12 and this fork now follows `main`; the RX 7600 XT row
stays in `RedNavi/asic_navi33.cpp` until upstream's own 16 GB row lands. Before starting a Navi 33
change, fetch and merge `upstream/main` and the open `upstream/feat/gop-inherit` (#34) first, so
the work sits on the current probe, table, video and boot-safety lines. Several upstream PRs this
fork carries were closed unmerged (#29 boot-hang hardening, #36 video decode, #37–#40 encode,
reset, render ICBs and the SMU governor); their content is in this fork, so it will not reappear
on `main`. `feat/metal3-metal4` and `feat/vt-av1` are ancestors of `port/video-decode`.
PRs #42 (test-only) and #43 (stacked on `feat/gop-inherit`) were merged from their heads on
2026-12-18.
Upstream `main` at `7723900` (2026-12-14) adds the support section to the README and moves the
full status into `docs/STATUS.md`; this fork follows that layout and keeps only its own status
notes in `FORK.md`, `docs/NAVI33_RX7600XT.md` and the hardware section of the README.

Upstream `main` carries the DCN 3.2.1 live-pipe snapshot (`RedNavi/navi33_dcn321.h`) and the
framebuffer-publication rules (`RedNavi/navi33_fb.h`). This fork also carries PR #34
(`feat/gop-inherit`): on a board whose ASIC row says `inherit_gop`, the probe keeps the display
pipe the GOP lit at boot and publishes the surface it scans out without writing to the display
engine. The RX 7600 row enables it; the XT row does not. The upstream PR is still open and its
description says it has not run on hardware in that form; the design comes from darrenintr's fork,
where it drives a GPU-composed desktop on an RX 7600. On 2026-12-19 it took in PR #44 (Navi 33
RS64 startup) and `614ab9c` (clear a latched GCVM fault before the Navi 33 graphics ring starts);
this fork merged that refresh.

Merged from upstream PR #60 (insideee:fix/navi33-hw-and-teardown -> main):

- Read real `GB_ADDR_CONFIG` (GC base 0 + 0x13de) instead of hardcoding the Navi 32 value, with a
  verified per-board fallback (0x343 for Navi 33 RX 7600, 0x444 for Navi 32 RX 7800 XT) and
  `kIOReturnNotReady` for unknown boards — never guess tiling geometry. Published as `gb-addr-config`
  in ioreg.
- Skip `rednavi_mmhub=1` on Navi 33 (MMHUB 3.0.2) since `mmhub_regs.h` uses 3.0.0 offsets; the XT
  row keeps `rednavi_mmhub` unset. Fail-closed: no MMHUB writes on Navi 33.
- Fix `CP_RB_DOORBELL_RANGE_UPPER` off-by-one in `rn_gfx_queue_map` (`(0xffu * 2) << 2`, not
  `(0x100 * 2) << 2`).
- Mask DCN high-address readbacks to 16 bits in `flipLatched()`, `present()` and `scannedSurface()`
  for 48-bit MC addresses.
- Reorder `stop()`: cancel/remove timers and `msiSrc` before freeing `modeLock`, `smuLock` and the
  compute lock.

Merged from upstream PR #68 (insideee:fix/radv-copy-buffer-oob -> main):

- New `mesa-bridge/patches/0002-ac-nir-meta-cs-copy-buffer-bounds.patch`: clamps RADV's raw global
  (`addr_user_data`) loads in `ac_nir_meta_cs_clear_copy_buffer.c` so no edge thread can over-read
  past the source buffer into an unmapped GPU page. Stacks on the fork's `0001-radv-darwin-iokit.patch`.
  Verified on RX 7600 (Navi 33): 187/187 exact-end copy tests and live Discord profile-image open with
  0 data mismatches and 0 GPU VM faults. Patch file only; no firmware, headers or EDIDs committed.

## What it does not change

- **`write_ok` stays 0 on both Navi 33 boards.** Flipping it would run the whole Navi 32 start
  sequence, including the display stages, on a die whose display path has no replay table. The
  only write path is the opt-in ladder (`rednavi_ladder33`), one rung per boot. `rn_board_display`
  keeps the display decision separate: the RX 7600 row is `RN_DISPLAY_INHERIT` (read-only GOP
  pipe), the XT row is `RN_DISPLAY_NONE`, so the XT registers the read-only personality and keeps
  the firmware's boot framebuffer. A machine with no iGPU still reaches the desktop.
- **No native display replay for Navi 33.** The RX 7600 capture lights DIG front end 0 and the
  DCN is 3.2.1; the Navi 32 replay table drives DIG4 and is not a substitute. The RX 7600's
  `inherit_gop` path publishes the firmware-lit pipe without programming it; that is not a replay
  table and does not enable mode changes, flips or the XT. Issue #26 tracks the capture a table
  would be made from.
- **No Navi 33 Tahoe validation.** The merged `feat/metal3-metal4` line has run on macOS 26.7.3
  (Tahoe, 25G342) with an RX 7800 XT (Navi 32), including the Dock, Liquid Glass, video and
  WindowServer performance fixes. No Navi 33 board has run on Darwin 25. The accelerator ABI in
  `docs/M6_ACCEL_ABI.md` was generated on macOS 15.7.3 (kernel 24.6.0) and its object sizes probed
  on 15.8.2;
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
alone runs on any OS: `python3 scripts/fetch_navi33_firmware.py`. `make test` includes the Vulkan
Video encode test, so it needs the Vulkan headers (`brew install vulkan-headers` on macOS,
`libvulkan-dev` on Linux); the workflows install them before the tests.

The same build runs on GitHub Actions: `.github/workflows/build-navi33.yml` (Actions >
build-navi33 > Run workflow) fetches the firmware, runs the host tests, builds the Metal plug-in
and uploads `RedNavi33-Release.tar.gz`. Both workflows use the macOS 15 Intel image: the kexts
are x86_64, and the arm64 macOS pool can leave jobs queued past GitHub's runner-acquisition
limit. Set the `vbios_size` input to add `dmub_fw.h`; the
artifact is tarred so the executable bit survives the download. `make mtl` compiles the video
bridge into the Metal plug-in; without FFmpeg headers the plug-in still runs and video decode
stays off. `scripts/build_video_ffmpeg.sh` prepares the headers and dylibs under
`build/ffmpeg-video/`. None of that video path has run on Navi 33.

The manual equivalent and the boot-args are in `docs/NAVI33_LADDER.md`; the board-specific
guide is `docs/NAVI33_RX7600XT.md`.

## Status

| Board | Probe / IP discovery | Ladder rungs 1-4c | RADV Vulkan | Metal suite | Native display |
| --- | --- | --- | --- | --- | --- |
| RX 7600 (8 GB) | verified on macOS 15 | verified 2026-11-17/19 | verified 2026-11-20 | 14/14, 2026-11-22 | GOP pipe, read-only (not yet run in this form) |
| RX 7600 XT (16 GB) | row added, not run | not run | not run | not run | read-only probe; boot framebuffer stays |

"Verified" means recorded on the tester's hardware in `docs/NAVI33_LADDER.md` or the linked
logs. The display stayed on the integrated GPU in every recorded run; the RX 7600's inherited GOP
path was merged on 2026-12-12 but has not run on hardware in this fork. The XT has not run RedNavi
at all: its row is inferred from the RX 7600, its PSP TMR offset is captured at 16320 MB, and its
row keeps `inherit_gop` 0. The Metal 3/4, video and WindowServer performance work merged from
`feat/metal3-metal4` was developed on the RX 7800 XT; the RX 7600 Metal result above is the Navi
33 14-test suite, four consecutive boots with the late-attach accelerator.

## Safety

The ladder writes to a real GPU from the kernel. Test on a machine whose display does not depend
on this card, keep SSH enabled, and keep a USB copy of the OpenCore EFI without the kexts. A
boot-arg that hangs the machine hangs it at every boot until it is removed from the EFI.

## Licence

BSD-3-Clause, as upstream. Do not copy code from projects with other or restrictive licences;
see `CLAUDE.md` and `CONTRIBUTING.md`.
