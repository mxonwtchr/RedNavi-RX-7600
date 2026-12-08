#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause
# Copyright (c) 2026 RedNavi33 contributors

"""Fetch the linux-firmware blobs of Navi 33 and generate the kext's firmware headers.

    python3 scripts/fetch_navi33_firmware.py [--out DIR] [--vbios-size BYTES] [--mirror URL]

The headers are git-ignored (fw/ is in .gitignore): AMD's LICENSE.amdgpu allows binary
redistribution only, and this repository does not redistribute firmware at all.

Files fetched (linux-firmware/amdgpu):
    psp_13_0_7_sos.bin            PSP bootloader + secure OS (Navi 33, PSP 13.0.7)
    smu_13_0_7.bin                SMU firmware (ucode 0x526100)
    gc_11_0_2_{pfp,me,mec,rlc,imu,mes_2,mes1}.bin   GC 11.0.2 (RX 7600 / 7600 XT)
    sdma_6_0_2.bin                SDMA 6.0.2
    dcn_3_2_1_dmcub.bin           DMCUB display firmware (only with --vbios-size)

Generated headers (the names the Makefile looks for under RN_FW_DIR):
    psp_fw.h, smu_fw.h, gc_fw.h, dmub_fw.h (the last one only with --vbios-size)

The DMCUB header embeds the VBIOS size, and the probe refuses the display stage when the
card reports another size. Pass the size of the card's VBIOS in bytes, e.g. the length of
the `vbios` property the probe publishes, or the size of the PCI ROM image. Without it the
display firmware is left out and the kext still builds and runs the ladder.
"""
import argparse
import hashlib
import os
import subprocess
import sys
import time
import urllib.request

# Raw mirrors, tried in order. git.kernel.org's /plain/ endpoint sits behind a bot check that
# returns an HTML page instead of the file, so it is not used here.
MIRRORS = [
    "https://gitlab.com/kernel-firmware/linux-firmware/-/raw/main/amdgpu/",
    "https://raw.githubusercontent.com/endlessm/linux-firmware/master/amdgpu/",
]

PSP = ["psp_13_0_7_sos.bin"]
SMU = ["smu_13_0_7.bin"]
GC = ["gc_11_0_2_pfp.bin", "gc_11_0_2_me.bin", "gc_11_0_2_mec.bin", "gc_11_0_2_rlc.bin",
      "gc_11_0_2_imu.bin", "gc_11_0_2_mes_2.bin", "gc_11_0_2_mes1.bin", "sdma_6_0_2.bin"]
DMUB = ["dcn_3_2_1_dmcub.bin"]


def valid_firmware(path):
    """A real amdgpu firmware file starts with a little-endian size close to the file length,
    never with '<' (an HTML bot-check page)."""
    if not os.path.exists(path) or os.path.getsize(path) < 64:
        return False
    with open(path, "rb") as f:
        head = f.read(4)
    if head.startswith(b"<"):
        return False
    size = int.from_bytes(head, "little")
    return abs(size - os.path.getsize(path)) <= 16


def fetch(name, dest, mirrors, retries=3):
    """Download name from the first mirror that returns a firmware blob (unless cached)."""
    if valid_firmware(dest):
        print("  %s (cached, %d bytes)" % (name, os.path.getsize(dest)))
        return
    if os.path.exists(dest):
        os.remove(dest)                            # an HTML page or a truncated file from an earlier run
    last = None
    for base in mirrors:
        url = base + name
        for attempt in range(retries):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (RedNavi33 firmware fetch)"})
                with urllib.request.urlopen(req, timeout=120) as r, open(dest + ".part", "wb") as f:
                    total = 0
                    while True:
                        chunk = r.read(1 << 16)
                        if not chunk:
                            break
                        f.write(chunk)
                        total += len(chunk)
                os.replace(dest + ".part", dest)
                if not valid_firmware(dest):
                    os.remove(dest)
                    raise RuntimeError("not a firmware blob (HTML page?)")
                print("  %s (%d bytes)" % (name, total))
                return
            except Exception as e:                  # noqa: BLE001 - report and try the next mirror
                last = e
                if os.path.exists(dest + ".part"):
                    os.remove(dest + ".part")
                time.sleep(1 + attempt)
        print("  %s: %s failed (%s), trying the next mirror" % (name, base, last))
    raise SystemExit("cannot fetch %s: %s" % (name, last))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, env=None):
    print("$ " + " ".join(cmd))
    e = dict(os.environ)
    if env:
        e.update(env)
    r = subprocess.run(cmd, env=e)
    if r.returncode:
        raise SystemExit("command failed with %d" % r.returncode)


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=os.path.join(root, "fw", "navi33"),
                    help="directory for the .bin files and generated headers (default: fw/navi33)")
    ap.add_argument("--mirror", default=None,
                    help="base URL of an amdgpu firmware directory to try first (default: %s)" % MIRRORS[0])
    ap.add_argument("--vbios-size", type=int, default=0,
                    help="VBIOS size in bytes; required to generate dmub_fw.h (display firmware)")
    ap.add_argument("--skip-download", action="store_true", help="only regenerate headers from files already present")
    args = ap.parse_args()

    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    mirrors = list(MIRRORS)
    if args.mirror:
        mirrors.insert(0, args.mirror if args.mirror.endswith("/") else args.mirror + "/")
    want = PSP + SMU + GC + (DMUB if args.vbios_size else [])

    print("Navi 33 firmware -> %s" % out)
    print("source: %s" % ", ".join(mirrors))
    if not args.skip_download:
        for name in want:
            fetch(name, os.path.join(out, name), mirrors)

    missing = [n for n in want if not os.path.exists(os.path.join(out, n))]
    if missing:
        raise SystemExit("missing firmware files: %s" % ", ".join(missing))

    manifest = os.path.join(out, "MANIFEST.txt")
    with open(manifest, "w") as f:
        f.write("# Navi 33 firmware fetched by scripts/fetch_navi33_firmware.py\n")
        f.write("# source: %s\n" % ", ".join(mirrors))
        f.write("# name  size  sha256\n")
        for name in want:
            p = os.path.join(out, name)
            f.write("%s  %d  %s\n" % (name, os.path.getsize(p), sha256(p)))
    print("wrote %s" % manifest)

    tools = os.path.join(root, "tools")
    run([sys.executable, os.path.join(tools, "gen_psp_fw_header.py"),
         os.path.join(out, "psp_13_0_7_sos.bin"), os.path.join(out, "psp_fw.h")])
    run([sys.executable, os.path.join(tools, "gen_smu_fw_header.py"),
         os.path.join(out, "smu_13_0_7.bin"), os.path.join(out, "smu_fw.h")])
    run([sys.executable, os.path.join(tools, "gen_gc_fw_header.py"), out, os.path.join(out, "gc_fw.h")],
        env={"GC_FW": "11_0_2", "SDMA_FW": "6_0_2"})
    if args.vbios_size:
        run([sys.executable, os.path.join(tools, "gen_dmub_fw_header.py"),
             os.path.join(out, "dcn_3_2_1_dmcub.bin"), str(args.vbios_size), os.path.join(out, "dmub_fw.h")])
    else:
        print("note: dmub_fw.h not generated (no --vbios-size); the display stages stay compiled out.")

    print("")
    print("headers in %s:" % out)
    for name in ("psp_fw.h", "smu_fw.h", "gc_fw.h", "dmub_fw.h"):
        p = os.path.join(out, name)
        print("  %-10s %s" % (name, ("%d bytes" % os.path.getsize(p)) if os.path.exists(p) else "not generated"))


if __name__ == "__main__":
    main()
