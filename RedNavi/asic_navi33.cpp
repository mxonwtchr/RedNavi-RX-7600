// SPDX-License-Identifier: BSD-3-Clause
// Copyright (c) 2026 Helemen7 and RedNavi contributors

// Navi 33 profile data (RX 7600 and RX 7600 XT, GC 11.0.2). The boards are known from Linux captures (docs/logs/navi33/) and the staged RX 7600 runs
// (docs/NAVI33_LADDER.md). The generic write path still needs the constants of this die behind the row, so every board here has write_ok 0: the probe stays
// read-only on it, and writes run only through the Navi 33 ladder (rednavi_ladder33), which is opt-in per boot and was verified on the RX 7600.
#include "asic.h"
#include "linux_info_navi33.h"

static const struct rn_asic_board kNavi33Boards[] = {
    // Gigabyte RX 7600: the Linux log says 8176M of VRAM and "reserve 0x1300000 from 0x81fc000000 for PSP TMR", so the TMR is at 0x1fc000000 = 8128 MB.
    // No display replay yet: the capture lights DIG front end 0 (SYMCLKA), the Navi 32 table drives DIG4, and the DCN version is 3.2.1, not the 3.2.0 of that table.
    {0x7480, "AMD Radeon RX 7600", 8192, nullptr, 0, {0, 0, 0, 0, 0, 0}, 8128, 0, {0, 0, 0, 0, 0, 0}},
    // RX 7600 XT: the same die and PCI ID (1002:7480) as the RX 7600, 16 GB instead of 8 GB, so the lookup tells them apart by RCC_CONFIG_MEMSIZE (16368 MB reported).
    // Its PSP TMR offset is not captured yet; the 16 GB analogue of the 8 GB board's 8128 MB would be 16320 MB (nominal - 64 MB), but that is unverified.
    // rednavi_psp_tmr=2 therefore needs rednavi_psp_tmr_off_mb=<MB> from the card's own Linux log until a row value is confirmed. No display replay, as above.
    {0x7480, "AMD Radeon RX 7600 XT", 16384, nullptr, 0, {0, 0, 0, 0, 0, 0}, 0, 0, {0, 0, 0, 0, 0, 0}},
    {0, nullptr, 0, nullptr, 0, {0, 0, 0, 0, 0, 0}, 0, 0, {0, 0, 0, 0, 0, 0}},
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
