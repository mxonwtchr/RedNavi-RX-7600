#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause
"""Host tests for tools/parse_psp_tmr.py. Run from the repository root (`make test` does):
    python3 -I tests/host/parse_psp_tmr_test.py
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import parse_psp_tmr as psp  # noqa: E402


class ParsePspTmr(unittest.TestCase):
    def test_rx7600_line(self):
        rows = psp.parse(
            "[    0.123] amdgpu 0000:03:00.0: reserve 0x1300000 from 0x81fc000000 for PSP TMR\n"
        )
        self.assertEqual(rows, [(0x1300000, 0x81FC000000, 8128)])

    def test_synthetic_16gb_line(self):
        # The 16 GB analogue of the RX 7600 line, not a captured XT value: the real one
        # comes from the card's own dmesg.
        rows = psp.parse("reserve 0x1300000 from 0x83fc000000 for PSP TMR\n")
        self.assertEqual(rows, [(0x1300000, 0x83FC000000, 16320)])

    def test_case_and_spacing(self):
        rows = psp.parse("reserve   0X100000   from   0X8001000000   for   psp   tmr\n")
        self.assertEqual(rows, [(0x100000, 0x8001000000, 16)])

    def test_multiple_lines(self):
        text = (
            "reserve 0x100000 from 0x8001000000 for PSP TMR\n"
            "reserve 0x200000 from 0x8002000000 for PSP TMR\n"
        )
        self.assertEqual(
            psp.parse(text),
            [(0x100000, 0x8001000000, 16), (0x200000, 0x8002000000, 32)],
        )

    def test_missing_line(self):
        self.assertEqual(psp.parse("amdgpu: no reservation here\n"), [])

    def test_below_base(self):
        with self.assertRaises(ValueError):
            psp.parse("reserve 0x100000 from 0x7fff000000 for PSP TMR\n")


if __name__ == "__main__":
    unittest.main()
