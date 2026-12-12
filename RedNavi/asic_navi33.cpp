// SPDX-License-Identifier: BSD-3-Clause
// Copyright (c) 2026 Helemen7 and RedNavi contributors

// Navi 33 profile data (RX 7600 and RX 7600 XT, GC 11.0.2). The boards are known from Linux captures (docs/logs/navi33/) and the staged RX 7600 runs
// (docs/NAVI33_LADDER.md). The generic write path still needs the constants of this die behind the row, so every board here has write_ok 0: the probe stays
// read-only on it, and writes run only through the Navi 33 ladder (rednavi_ladder33), which is opt-in per boot and was verified on the RX 7600.
#include "asic.h"
#include "linux_info_navi33.h"

static const struct rn_asic_board kNavi33Boards[] = {
    // Gigabyte RX 7600: the Linux log says 8176M of VRAM and "reserve 0x1300000 from 0x81fc000000 for PSP TMR", so the TMR is at 0x1fc000000 = 8128 MB.
    // No display replay of its own: inherit_gop 1 has the probe read the pipe the GOP lit (navi33_dcn321.h) and publish its surface as the framebuffer
    // (RedNaviProbe::inheritGopPipe). Nothing in the display engine is programmed.
    {0x7480, "AMD Radeon RX 7600", 8192, nullptr, 0, {0, 0, 0, 0, 0, 0}, 8128, 0, {0, 0, 0, 0, 0, 0}, 1},
    // RX 7600 XT: the same die and PCI ID (1002:7480) as the RX 7600, 16 GB instead of 8 GB, so the lookup tells them apart by RCC_CONFIG_MEMSIZE (16368 MB reported).
    // PSP TMR captured from Linux: "reserve 0x1300000 from 0x83fc000000 for PSP TMR", so the TMR is at 0x3fc000000 = 16320 MB.
    // No display replay and no verified GOP pipe of its own yet: inherit_gop 0 keeps the probe read-only and the firmware framebuffer in place.
    {0x7480, "AMD Radeon RX 7600 XT", 16384, nullptr, 0, {0, 0, 0, 0, 0, 0}, 16320, 0, {0, 0, 0, 0, 0, 0}, 0},
    {0, nullptr, 0, nullptr, 0, {0, 0, 0, 0, 0, 0}, 0, 0, {0, 0, 0, 0, 0, 0}, 0},
};

extern const struct rn_asic kRNAsicNavi33 = {
        "Navi 33",
        {11, 0, 2}, {3, 2, 1}, {13, 0, 7}, {13, 0, 7}, {6, 0, 2},
        kNavi33Boards,
        &kRNLinuxInfo_navi33,
        "none selected yet (Linux uses psp_13_0_7_sos.bin smu_13_0_7.bin dcn_3_2_1_dmcub.bin gc_11_0_2_*.bin sdma_6_0_2.bin)",
        "none yet (gc_11_0_2, mmhub, osssys, nbio and dcn_3_2_1 headers are to be generated)",
        "linux_info_navi33.h",
        "none yet (needs a live DisplayPort capture of the board, issue #26; docs/logs/navi33/dp1-kms-live-2026-12-02.md is the read-only KMS side)",
};
