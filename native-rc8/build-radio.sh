#!/bin/bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
PIN=84afb18238186f0e2091f9e4556d020ec5e8fadd
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git init -q "$work/source"
git -C "$work/source" remote add origin https://github.com/g4klx/MMDVM-Host.git
git -C "$work/source" fetch --depth=1 origin "$PIN"
git -C "$work/source" checkout --detach FETCH_HEAD
[[ $(git -C "$work/source" rev-parse HEAD) == "$PIN" ]]
make -C "$work/source" -j2
mkdir -p radio
install -m 755 "$work/source/MMDVM-Host" radio/MMDVM-Host
git -C "$work/source" archive --format=tar.gz --prefix=MMDVM-Host-source/ -o "$(pwd)/radio/MMDVM-Host-source.tar.gz" "$PIN"
printf '%s\n' "$PIN" >radio/UPSTREAM_COMMIT
# Disable every radio and network mode, beacon, CW ID and modem transport.
python3 - "$work/source/MMDVM-Host.ini" radio/MMDVM-Host.ini <<'PY'
import pathlib,re,sys
s=pathlib.Path(sys.argv[1]).read_text()
s=re.sub(r'(?mi)^(Enable|Enabled|Beacons|Daemon)\s*=.*$',r'\1=0',s)
s=re.sub(r'(?mi)^Protocol\s*=.*$','Protocol=null',s)
s=re.sub(r'(?mi)^Callsign\s*=.*$','Callsign=NOCALL',s)
pathlib.Path(sys.argv[2]).write_text(s)
PY
file radio/MMDVM-Host
