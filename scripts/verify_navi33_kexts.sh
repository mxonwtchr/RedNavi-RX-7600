#!/bin/sh
# SPDX-License-Identifier: BSD-3-Clause
# Copyright (c) 2026 RedNavi33 contributors
#
# Check a Navi 33 build, or the extracted CI artifact, before installing it.
#
#   sh scripts/verify_navi33_kexts.sh build/Release-navi33
#   sh scripts/verify_navi33_kexts.sh .
#
# Checks that the four kexts exist, are signed, are x86_64, that the probe matches
# 1002:7480, and that the RX 7600 XT row is in the binary. Read-only.
set -eu

dir=${1:-build/Release-navi33}
[ -d "$dir" ] || { echo "no directory: $dir" >&2; exit 2; }

for k in RedNavi RedNaviFB RedNaviAccel RedNaviAccel2; do
    kext=$dir/$k.kext
    bin=$kext/Contents/MacOS/$k
    [ -d "$kext" ] || { echo "missing $kext" >&2; exit 1; }
    [ -f "$bin" ] || { echo "missing $bin" >&2; exit 1; }
    codesign --verify --deep --strict "$kext" || {
        echo "signature check failed: $kext" >&2
        exit 1
    }
    lipo -info "$bin" | grep -q 'x86_64' || {
        echo "$bin is not x86_64" >&2
        exit 1
    }
done

plutil -p "$dir/RedNavi.kext/Contents/Info.plist" | grep -q '0x74801002' || {
    echo "RedNavi.kext does not match 1002:7480" >&2
    exit 1
}
plutil -p "$dir/RedNavi.kext/Contents/Info.plist" | grep -q 'RedNaviProbeReadOnly' || {
    echo "RedNavi.kext has no read-only probe personality (keep the boot framebuffer on Navi 33)" >&2
    exit 1
}
strings "$dir/RedNavi.kext/Contents/MacOS/RedNavi" | grep -q 'AMD Radeon RX 7600 XT' || {
    echo "the RX 7600 XT row is not in RedNavi.kext" >&2
    exit 1
}

# The Metal plug-in is optional (build-navi33's skip_metal input).
if [ -d "$dir/RedNaviMTLDriver.bundle" ]; then
    mtl=$dir/RedNaviMTLDriver.bundle/Contents/MacOS/RedNaviMTLDriver
    codesign --verify --deep --strict "$dir/RedNaviMTLDriver.bundle" || {
        echo "signature check failed: $dir/RedNaviMTLDriver.bundle" >&2
        exit 1
    }
    lipo -info "$mtl" | grep -q 'x86_64' || {
        echo "$mtl is not x86_64" >&2
        exit 1
    }
fi
if [ -f "$dir/mtl_probe" ]; then
    lipo -info "$dir/mtl_probe" | grep -q 'x86_64' || {
        echo "$dir/mtl_probe is not x86_64" >&2
        exit 1
    }
fi

echo "ok: $dir (four signed x86_64 kexts, 1002:7480, read-only probe, RX 7600 XT row)"
