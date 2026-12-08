#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause
# Copyright (c) 2026 RedNavi33 contributors

"""Print the PSP TMR offset from an amdgpu dmesg log.

    sudo dmesg > dmesg-xt.txt
    python3 tools/parse_psp_tmr.py dmesg-xt.txt

    sudo dmesg | python3 tools/parse_psp_tmr.py

The line amdgpu prints on Navi 33 is:

    reserve 0x1300000 from 0x81fc000000 for PSP TMR

The VRAM MC base on these boards is 0x8000000000, so the offset in MB is
(address - base) >> 20. The script prints the value for
rednavi_psp_tmr_off_mb. It does not guess when the line is missing.
"""
import re
import sys

BASE = 0x8000000000
LINE = re.compile(
    r"reserve\s+(0x[0-9a-fA-F]+)\s+from\s+(0x[0-9a-fA-F]+)\s+for\s+PSP\s+TMR",
    re.IGNORECASE,
)


def parse(text):
    """Return [(size, address, offset_mb)] for every PSP TMR reservation in text."""
    rows = []
    for m in LINE.finditer(text):
        size = int(m.group(1), 16)
        address = int(m.group(2), 16)
        if address < BASE:
            raise ValueError(
                "PSP TMR address 0x%x is below the VRAM MC base 0x%x" % (address, BASE)
            )
        rows.append((size, address, (address - BASE) >> 20))
    return rows


def main():
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    if len(sys.argv) == 2:
        path = sys.argv[1]
        try:
            with open(path, "r", errors="replace") as f:
                text = f.read()
        except OSError as e:
            sys.exit("cannot read %s: %s" % (path, e))
        source = path
    else:
        text = sys.stdin.read()
        source = "stdin"

    try:
        rows = parse(text)
    except ValueError as e:
        sys.exit(str(e))
    if not rows:
        sys.exit("no 'reserve ... from ... for PSP TMR' line in %s" % source)

    for size, address, offset_mb in rows:
        print(
            "%s: reserve 0x%x at 0x%x -> rednavi_psp_tmr_off_mb=%d"
            % (source, size, address, offset_mb)
        )


if __name__ == "__main__":
    main()
