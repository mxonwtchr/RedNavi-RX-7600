# RX 7600 XT (Navi 33, 16 GB) on RedNavi33

This is the board guide for the RX 7600 XT. It covers what the fork adds, how to build and
install it, how to run the Navi 33 ladder on a 16 GB board, what is verified, and what has to be
done before any macOS Tahoe (Darwin 25) claim.

**State.** Nothing in this guide has run on an RX 7600 XT. The board row is inferred from the
RX 7600, which has run the ladder, RADV and the Metal suite on macOS 15 with its display on the
integrated GPU. Treat every XT result as new evidence, not as a port of the 7600 result.

**Upstream Metal, video and display work.** The fork merges upstream's `feat/metal3-metal4` line
through `port/video-decode` (2026-12-12): Metal 3 argument buffers, residency sets, shared
textures, Metal I/O, visible function tables, indirect command buffers, Metal 3 reporting, the
macOS 26 (Tahoe) Dock and Liquid Glass fixes, WindowServer performance work, and VCN video decode
with AV1 and VP9. All of that was developed and tested on the RX 7800 XT (Navi 32) on macOS
26.7.3, not on a Navi 33 board. The fork also merges `feat/gop-inherit`: the RX 7600 row can
publish the pipe the GOP lit, read-only. The XT row keeps `inherit_gop` 0, so none of these
merges changes the XT's read-only probe or its `write_ok` 0.

## The board and how it is matched

The RX 7600 and RX 7600 XT are the same die (Navi 33, GC 11.0.2, DCN 3.2.1, MP0/MP1 13.0.7,
SDMA 6.0.2) and share the PCI device ID `1002:7480`. The lookup tells them apart by the memory
size the card reports in `RCC_CONFIG_MEMSIZE`:

| Row | `vram_mb` (nominal) | Reported size the lookup expects | `psp_tmr_mb` | `write_ok` | `inherit_gop` |
| --- | --- | --- | --- | --- | --- |
| RX 7600 | 8192 | 8176 (16 MB under nominal) | 8128 | 0 | 1 |
| RX 7600 XT | 16384 | 16368 (expected by the same rule, **unverified**) | 16320 (captured from Linux dmesg) | 0 | 0 |

`rn_asic_lookup` accepts a report within 64 MB of the row's nominal size, so 16368 selects the
XT row and 8176 selects the 7600 row. `tests/host/asic_test.cpp` checks both rows against the
real RX 7600 IP discovery capture (there is no XT capture yet), and checks that 12272 MB and
4080 MB match no Navi 33 row.

`write_ok` 0 means the probe identifies the card, publishes `model` and `VRAM,totalMB`, and
returns before the generic write stages. The only writes are the opt-in ladder, described below.
`psp_tmr_mb` 0 means the PSP TMR offset is not known for this board; the ladder needs it for the
`SETUP_TMR` step, so read it from the board's own Linux log first (next section). The XT row
already holds the captured 16320 MB, so this applies only when a new board row is added.

## Build

On macOS with Xcode command-line tools:

```
git clone <this fork> RedNavi33
cd RedNavi33
sh scripts/build_navi33.sh
```

The script:

1. fetches MacKernelSDK with `scripts/bootstrap.sh` if it is missing;
2. downloads `psp_13_0_7_sos.bin`, `smu_13_0_7.bin`, `gc_11_0_2_{pfp,me,mec,rlc,imu,mes_2,mes1}.bin`
   and `sdma_6_0_2.bin` into `fw/navi33/` (git-ignored) and generates `psp_fw.h`, `smu_fw.h`
   and `gc_fw.h` with the `tools/gen_*_fw_header.py` scripts;
3. runs `make test`;
4. builds with `RN_FW_DIR=fw/navi33 RN_FW_ASIC="Navi 33" RN_OUT_SUFFIX=-navi33` into
   `build/Release-navi33/`.

`--debug` builds `build/Debug-navi33/`. `--no-fetch` fails instead of downloading; `--fw-dir DIR`
uses headers already in `DIR`.

**Remote build.** `.github/workflows/build-navi33.yml` does the same on a GitHub macOS runner:
Actions > build-navi33 > Run workflow. It uses the macOS 15 Intel image (the kexts are x86_64;
the arm64 pool can leave jobs queued past GitHub's runner-acquisition limit). Set `vbios_size` to
generate `dmub_fw.h`, or leave it
empty for a build without the display stages. The workflow runs the host tests, builds the Metal
plug-in unless `skip_metal` is set, and uploads `RedNavi33-Release.tar.gz` (or `-Debug`). The
artifact is a tar because GitHub does not keep the executable bit on uploaded files: extract it
on the Mac, run `sh scripts/verify_navi33_kexts.sh .`, and install from the kexts. It also runs on
every push to `main` that touches the driver. On a fork, enable Actions once in the Actions tab
first: GitHub disables workflows on forks.

The display firmware (`dmub_fw.h`) is only generated with `--vbios-size BYTES`, because the
header embeds the VBIOS size and the probe refuses the display stage when the card reports
another size. The size is the length of the `vbios` property the probe publishes or of the PCI
ROM image; without it the display stages are compiled out and the ladder still builds and runs.
The DMCUB image is `dcn_3_2_1_dmcub.bin` from linux-firmware.

The firmware step alone runs on Windows or Linux:

```
python3 scripts/fetch_navi33_firmware.py --out fw/navi33
```

The script validates each download (a real amdgpu blob starts with a little-endian size close to
the file length, not with `<`), writes `MANIFEST.txt` with sizes and SHA-256, and refuses HTML
bot-check pages. The default mirrors are GitLab's `kernel-firmware/linux-firmware` raw path and
`endlessm/linux-firmware` on GitHub; `--mirror URL` puts another base first.

## Capture the PSP TMR offset before the ladder

On Linux, boot the XT and read dmesg:

```
sudo dmesg | grep -iE 'amdgpu.*(VRAM|TMR)|reserve .* for PSP TMR'
```

The RX 7600 log has `reserve 0x1300000 from 0x81fc000000 for PSP TMR`. The VRAM MC base is
`0x8000000000`, so the offset in MB is `(0x81fc000000 - 0x8000000000) >> 20 = 8128`. Do the same
subtraction for the XT and pass the result as `rednavi_psp_tmr_off_mb=<MB>`. The XT's own Linux
log confirms `reserve 0x1300000 from 0x83fc000000 for PSP TMR`, so `(0x83fc000000 - 0x8000000000) >> 20 = 16320`.

The value `16320` is now in the XT row's `psp_tmr_mb`, so the boot-arg is no longer needed for
rung 1. `rednavi_psp_tmr_off_mb` only overrides the row value; leave it unset to use the row.

## Install

The probe goes in through OpenCore; the framebuffer and accelerator kexts go into the Auxiliary
Kernel Collection, because they link `IOGraphicsFamily`/`IOAcceleratorFamily2`, which are not in
the boot kernel collection.

1. **Probe (`RedNavi.kext`).** Add `build/Release-navi33/RedNavi.kext` to the OpenCore kext
   list and the kernel add order in `config.plist`, as for the 7800 XT. The probe's
   `IOPCIPrimaryMatch` already contains `0x74801002`. Keep a USB copy of the EFI without the
   kext.
   The kext has two personalities for the same IDs: `RedNaviProbe` in the `IOFramebuffer`
   category (score 30000) and `RedNaviProbeReadOnly` in a category of its own (score 0).
   `RedNaviProbe::probe` reads `RCC_CONFIG_MEMSIZE`, looks the board up, and decides the display
   path. The `IOFramebuffer` personality takes a board the kext programs itself (`write_ok` and a
   replay), or one whose GOP-lit pipe it can inherit read-only (`inherit_gop`; the RX 7600 row has
   it). Both Navi 33 rows keep `write_ok` 0, and the XT row also keeps `inherit_gop` 0, so the XT
   registers as the read-only service and the firmware's boot framebuffer stays; this is what lets
   a machine without an iGPU reach the desktop. The 7800 XT still takes the framebuffer slot the
   normal way, and an RX 7600 on the same build can take it read-only when its boot console lies
   inside its BAR0.
2. **Framebuffer and accelerator (`RedNaviFB.kext`, `RedNaviAccel2.kext`).** SIP off
   (`csr-active-config` `FF0F0000`, not in `NVRAM > Delete`), then either
   `sudo scripts/install_fb_kext.sh build/Release-navi33/RedNaviFB.kext` and
   `sudo scripts/install_accel2_kext.sh build/Release-navi33/RedNaviAccel2.kext`, or stage the
   kexts and use `sudo sh scripts/rn_install.sh -r RedNaviFB RedNaviAccel2`. Approve the changed
   extension in System Settings > Privacy & Security if macOS asks, then reboot. Check that the
   AuxKC is the new one before trusting a run: the collection date and a string of the new build
   (`grep -a`), and the loaded kext size in `kmutil showloaded`.
3. **Display.** Keep the monitor on the integrated GPU for every ladder run. Do not set
   `-wegnoegpu`, and do not set `-wegnoigpu`. The card's display blocks are clock-gated when it
   is not driving a screen; reading them has hung an RX 7600 (`device lost from bus`).
4. **AMFI / Metal plug-in.** Per `docs/M6_ACCELERATOR_STUDY.md`, loading the Metal plug-in
   bundle into WindowServer needs AMFI relaxed
   (`amfi_get_out_of_my_way=0x1 amfi=0x80 ipc_control_port_options=0`). The merged branch ran a
   Metal plug-in on macOS 26 with the RX 7800 XT, but that is not a Navi 33 result; confirm the
   setting on the Tahoe test machine.

## First hardware run

This is the order that produces the evidence the rest of this guide assumes. It is read-only
until the ladder section: the probe runs with no `rednavi_*` write arguments.

1. **Check the build or the CI artifact.**
   ```
   sh scripts/verify_navi33_kexts.sh .                 # in the extracted artifact
   sh scripts/verify_navi33_kexts.sh build/Release-navi33
   ```
   It checks the four kexts are signed, are x86_64, that `RedNavi.kext` matches `1002:7480`, and
   that the RX 7600 XT row is in the binary.
2. **Probe only.** Install `RedNavi.kext` through OpenCore with the monitor on the integrated GPU
   (see Install above), boot with no `rednavi_*` arguments, and capture:
   ```
   ioreg -rn RedNaviProbe -l -x > ioreg-xt.txt
   grep -E '"model"|"VRAM,totalMB"|"write-stages"' ioreg-xt.txt
   python3 tools/check_vbios.py ioreg-xt.txt
   python3 tools/compare_discovery.py ioreg-xt.txt docs/logs/navi33/ip_discovery.txt
   ```
   Expected: `AMD Radeon RX 7600 XT`, `VRAM,totalMB` 16368, `write-stages` no, the Navi 33 IP
   discovery, and the VBIOS length in bytes. Save the length; it is the `vbios_size` input for a
   later build with `dmub_fw.h`. If the reported VRAM is not 16368, stop: the XT row's lookup
   value needs the card's real number first. The service that registers is
   `RedNaviProbeReadOnly` (match category `RedNaviProbe`): `ioreg -rc IOFramebuffer` should not
   list RedNavi on this board, and the boot framebuffer stays. That is expected. An RX 7600 on
   the same build is different: its row has `inherit_gop` 1, so when the boot console is inside
   its BAR0 the probe registers `RedNaviProbe` and publishes the GOP surface. Do not read that
   path as an XT result.
3. **Re-verify the PSP TMR offset (only for a new board row).** The XT's 16320 MB is already in
   the row. On another board, capture it from the board's own Linux log first:
   ```
   sudo dmesg > dmesg-xt.txt
   python3 tools/parse_psp_tmr.py dmesg-xt.txt
   ```
   It prints the `rednavi_psp_tmr_off_mb=<MB>` value from the card's own
   `reserve ... for PSP TMR` line. Do not reuse the XT value for a different board.
4. **Rung 1.** Boot with the rung 1 arguments below, including the captured offset. One rung per
   boot; read `ladder33` from `ioreg` and `nvram rednavi-trace` after the boot.

The current CI artifact has the PSP, SMU, GC and SDMA firmware but no `dmub_fw.h`; that is enough
for the probe and rungs 1 to 4. Rebuild with `vbios_size` only for the display/DMCUB stages.

## The ladder on a 16 GB board

The ladder is opt-in per boot and one rung at a time. Rung 1 needs the stage boot-args on top of
`rednavi_ladder33=1`:

```
rednavi_ladder33=1 rednavi_psp_load=1 rednavi_psp_ring=1 rednavi_psp_cmd=1 rednavi_psp_toc=1 \
rednavi_psp_tmr=2 rednavi_psp_tmr_off_mb=<MB from the XT's Linux log> \
rednavi_smu_load=1 rednavi_smu=1
```

Without `rednavi_psp_tmr_off_mb`, `SETUP_TMR` logs `offset unknown` and is skipped; the rest of
rung 1 still runs, but the sequence no longer matches the RX 7600 and the result is not
comparable. Capture the offset first.

Each rung keeps the boot-args of the one before it and changes the rung number. Rung 2 adds the
GC firmware and the SMU feature enable:

```
rednavi_ladder33=2 rednavi_gc_load=1 rednavi_smu_enable=1
```

Rung 3 adds the GFXHUB and the SDMA0 write test:

```
rednavi_ladder33=3 rednavi_sdma_test=1
```

Rung 4 adds the graphics ring, compute ring, doorbell and MES stages in the 7800 XT order; the
RX 7600 runs used:

```
rednavi_ladder33=4 rednavi_gc_init=1 rednavi_gfx_test=1 rednavi_compute_test=1 \
rednavi_gc_awake=1 rednavi_mes_clean=1 rednavi_mes_step=5 \
rednavi_doorbell_test=1 rednavi_doorbell_s2a=1 rednavi_uc_anyone=1
```

`rednavi_mmhub` must stay unset: its register table is MMHUB 3.0.0, the Navi 33 part is 3.0.2
(`kRNMmhubRegs302`). `ladder33-args` publishes what the kernel parsed of the stage boot-args
(`0xffffffff` means not set), so a typo is visible.

On a 16 GB board without a known TMR offset, the device-local VRAM pool ends 768 MB below the
reported VRAM (the code's fallback), which is conservative. Once the TMR offset is known, the
pool ends 256 MB below it, as on the 8 GB board.

Read the result from a boot that comes up:

```
ioreg -rn RedNaviProbe -l -x > ioreg.txt
nvram rednavi-trace
```

`ladder33` reads `rung1-start`, `rung1-done`, `rung2-done`, `rung3-done`/`rung3-skipped`,
`rung4-done`, or `rung1-stopped: ...`. After a hang, `rednavi-trace` names the last step reached;
if it is empty, the emulated NVRAM did not survive and the last line of the verbose log is the
evidence.

## What is verified, what is not

Verified on the RX 7600 (8 GB, macOS 15, display on the iGPU):

- rungs 1, 2, 3 and 4a-4c, including PSP/SMU, GC firmware and RLC autoload, GFXHUB, SDMA0,
  graphics and compute rings, the MES and a user-client shader dispatch;
- RADV Vulkan compute and graphics (`vk_dispatch`, `vk_draw`) and the `ac_drm_*` bridge;
- all 14 Metal tests, four consecutive boots, with the accelerator attached late (the earlier
  suite; the Metal 3/4 tests merged from upstream have not run on a Navi 33).

Not verified on the RX 7600 XT:

- that the card reports 16368 MB and selects the XT row (host-tested only);
- the PSP TMR offset and therefore the exact rung-1 sequence;
- any ladder rung, RADV, Metal, or WindowServer behaviour;
- that a 16 GB pool layout works with the 8 GB code paths (the pool is sized from the row, but
  no 16 GB run exists).

Not verified on any Navi 33:

- native display output, WindowServer composition on the card, or Metal presentation through the
  card's display pipe;
- the Metal 3/4 features and macOS 26 fixes merged from `feat/metal3-metal4` (they were run on
  the RX 7800 XT, not on a Navi 33);
- the display replay table (none exists; issue #26).

Known cosmetic gap: the Mesa bridge names `0x7480` "AMD Radeon RX 7600"
(`mesa-bridge/src/ac_apple_iokit.c`, `ac_drm_get_marketing_name`), and the copy of the bridge in
`mesa-bridge/patches/0001-radv-darwin-iokit.patch` names it the same way. On an XT,
`vulkaninfo` and the Metal device name will say RX 7600 even though the probe and System
Information report 16 GB. The bridge has `dev->info.vram_bytes` (about 7.7 GB on the 7600 and
15.2 GB on the XT), so the name can be selected from it; the RADV patch then has to be
regenerated from the Mesa tree.

## macOS Tahoe (Darwin 25) checklist

The merged `feat/metal3-metal4` branch has run on macOS 26.7.3 (Tahoe, 25G342) with an RX 7800
XT (Navi 32), including the Dock and Liquid Glass fixes. No Navi 33 board has run on Tahoe. The
Navi 33 kexts, accelerator ABI and Metal plug-in were developed against macOS 15
(`IOAcceleratorFamily2` 485; the ABI document was generated on 15.7.3, kernel 24.6.0, and object
sizes probed on 15.8.2). Before claiming Navi 33 Tahoe support, re-measure each of these on the
Tahoe machine with the card:

1. **Boot collection injection.** Confirm OpenCore injects `RedNavi.kext` on Tahoe and the probe
   matches. A plist or symbol mismatch shows up only as `Prelinked injection ... - Invalid
   Parameter` in the OpenCore log. Run `kmutil libraries build/Release-navi33/RedNavi.kext` and
   check every `OSBundleLibraries` entry resolves against the Tahoe collections.
2. **AuxKC.** `RedNaviFB` and `RedNaviAccel2` must load from
   `/Library/KernelCollections/AuxiliaryKernelExtensions.kc`. Check the collection date, a string
   of the new build, and `kmutil showloaded` after the reboot. `kmutil install --update-all` needs
   a matching KDK; without one, use the `kmutil load -p` path in `docs/DP_BRINGUP.md`.
3. **Accelerator ABI.** Run `python3 tools/accel_vtable.py --summary` and
   `--markdown docs/M6_ACCEL_ABI_TAHOE.md` on Tahoe. Compare with the macOS 15 numbers recorded
   in `docs/M6_ACCEL_ABI.md` (`IOGraphicsAccelerator2`: 84 virtuals, 17 pure, object size
   3544 bytes). The script reads the kernel and `SystemKernelExtensions.kc` symbol tables and
   was written for the 24.6 layout; if Tahoe changed the collection format, the script needs
   updating before its output means anything. Any change in vtable order, pure-virtual set or
   object size means the accelerator must be rebuilt against the new headers, not just re-signed.
4. **Kext ABI.** Re-check the `IOAcceleratorFamily2` and `IOGraphicsFamily` versions the
   accelerator declares in `RedNaviAccel2/Info.plist.in` (`2.0.0`, `1.0.0b1` are minimums) and
   the `IOAccel*` classes it subclasses. A class that gained or lost virtuals is a rebuild, not a
   plist edit.
5. **Metal plug-in.** Confirm `MTLCopyAllDevices` sees the RADV device, `-isHeadless` answers NO,
   and `WSSystemCanCompositeWithMetal` takes the Metal path after the accelerator attaches
   (restart WindowServer by hand until the boot-time race is fixed). Re-run
   `scripts/run_all_metal_tests.sh` and the `tools/ws_*` traces. The merged branch's Metal 3/4
   and macOS 26 tests are the baseline; they were run on the RX 7800 XT, so repeat them with the
   Navi 33 card. Tahoe's Metal shader compiler may emit a newer AIR version: test
   `tools/air_translate_test.c` and `tools/metallib_dump.c` against the translator in
   `M6_AIR_TRANSLATOR_LICENCE.md`.
6. **AMFI and SIP.** Re-check that the boot-args and `csr-active-config` still let WindowServer
   load a third-party bundle on Tahoe, and that the approval flow for AuxKC extensions has not
   changed.
7. **The card as the only display.** Only after 1-6: try `rednavi_fb=1 rednavi_dcn_replay=14`
   with a Navi 33 replay table. None exists yet; do not reuse the 7800 XT table. This is the
   point where a Tahoe display claim becomes possible at all.

## Reporting

Send `ioreg -rn RedNaviProbe -l -x`, `nvram rednavi-trace`, the `ladder33`/`sdma-*`/`mes-*`
properties, the macOS build (`sw_vers`) and, for a new capture, the Linux dmesg lines with the
TMR reservation. Cut the VBIOS image and raw EDIDs out of logs: they carry serial numbers.
