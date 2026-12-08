#!/bin/sh
# SPDX-License-Identifier: BSD-3-Clause
# Copyright (c) 2026 RedNavi33 contributors
#
# Build RedNavi for Navi 33 (RX 7600 and RX 7600 XT, 1002:7480) with the card's own
# firmware. Needs macOS + Xcode command-line tools (the kext links against the kernel).
#
#   sh scripts/build_navi33.sh                 # Release, firmware fetched if missing, host tests run
#   sh scripts/build_navi33.sh --debug         # Debug
#   sh scripts/build_navi33.sh --vbios-size 57856   # also generate dmub_fw.h (display firmware)
#   RN_FW_DIR=/path/to/fw sh scripts/build_navi33.sh --no-fetch
#
# The output is build/<Config>-navi33/, never the Navi 32 build in build/<Config>/.
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
fw=${RN_FW_DIR:-$root/fw/navi33}
debug=0
tests=1
fetch=1
vbios=

usage() {
    cat <<'EOF'
Build RedNavi for Navi 33 (RX 7600 / RX 7600 XT, 1002:7480).

  sh scripts/build_navi33.sh                      Release, fetch firmware if missing, run host tests
  sh scripts/build_navi33.sh --debug              Debug build
  sh scripts/build_navi33.sh --vbios-size BYTES   also generate dmub_fw.h (display firmware)
  sh scripts/build_navi33.sh --skip-tests         skip make test
  sh scripts/build_navi33.sh --no-fetch           fail instead of fetching firmware
  sh scripts/build_navi33.sh --fw-dir DIR         use headers already in DIR

Output: build/Release-navi33/ (or build/Debug-navi33/).
EOF
    exit "${1:-0}"
}

while [ $# -gt 0 ]; do
    case $1 in
        --debug) debug=1 ;;
        --skip-tests) tests=0 ;;
        --no-fetch) fetch=0 ;;
        --vbios-size) shift; vbios=${1:?--vbios-size needs a byte count} ;;
        --fw-dir) shift; fw=${1:?--fw-dir needs a directory} ;;
        -h|--help) usage 0 ;;
        *) echo "unknown argument: $1" >&2; usage 2 ;;
    esac
    shift
done

# Make relative firmware paths independent of the caller's working directory: the fetch below
# runs where the script was invoked, the make runs at the repository root.
case $fw in
    /*) ;;
    *) fw=$root/$fw ;;
esac

[ "$(uname -s)" = Darwin ] || {
    echo "The kext builds only on macOS (it links against MacKernelSDK and the kernel)." >&2
    echo "The firmware step alone works anywhere: python3 scripts/fetch_navi33_firmware.py" >&2
    exit 1
}

command -v xcrun >/dev/null 2>&1 || { echo "xcrun not found: install the Xcode command-line tools" >&2; exit 1; }
command -v make >/dev/null 2>&1 || { echo "make not found" >&2; exit 1; }

if [ ! -d "$root/MacKernelSDK" ]; then
    echo "MacKernelSDK is missing, fetching it..."
    (cd "$root" && sh scripts/bootstrap.sh)
fi

need=0
for h in psp_fw.h smu_fw.h gc_fw.h; do
    [ -f "$fw/$h" ] || need=1
done
if [ -n "$vbios" ] && [ ! -f "$fw/dmub_fw.h" ]; then
    need=1                                  # the display firmware was asked for but is not generated yet
fi

if [ "$need" = 1 ]; then
    if [ "$fetch" = 0 ]; then
        echo "firmware headers missing in $fw and --no-fetch was given" >&2
        exit 1
    fi
    command -v python3 >/dev/null 2>&1 || { echo "python3 not found (needed for the firmware headers)" >&2; exit 1; }
    set -- --out "$fw"
    if [ -n "$vbios" ]; then
        set -- "$@" --vbios-size "$vbios"
    fi
    python3 "$root/scripts/fetch_navi33_firmware.py" "$@"
fi

[ -f "$fw/dmub_fw.h" ] || echo "note: $fw/dmub_fw.h is absent; display stages are compiled out (pass --vbios-size to add it)"

if [ "$tests" = 1 ]; then
    echo "== host tests =="
    (cd "$root" && make test)
fi

echo "== build (Navi 33) =="
if [ "$debug" = 1 ]; then
    (cd "$root" && make DEBUG=1 RN_FW_DIR="$fw" RN_FW_ASIC="Navi 33" RN_OUT_SUFFIX=-navi33)
    out=$root/build/Debug-navi33
else
    (cd "$root" && make RN_FW_DIR="$fw" RN_FW_ASIC="Navi 33" RN_OUT_SUFFIX=-navi33)
    out=$root/build/Release-navi33
fi

echo ""
echo "built for Navi 33 in $out:"
ls -1 "$out"/*.kext 2>/dev/null || true
echo ""
echo "Next: install per docs/NAVI33_RX7600XT.md (OpenCore for RedNavi.kext, AuxKC for RedNaviFB/RedNaviAccel2)."
echo "The write stages stay opt-in: start with rednavi_ladder33=1 (docs/NAVI33_LADDER.md)."
