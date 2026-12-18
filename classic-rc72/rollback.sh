#!/bin/bash
set -euo pipefail
[[ $EUID == 0 && -d /var/lib/frankenfox-rc72 && -f /etc/pistar-release ]] || exit 1
cd "$(dirname "$(realpath "$0")")"
nginx -t
wasro=0
findmnt -n -o OPTIONS / | tr ',' '\n' | grep -qx ro && wasro=1 || true
if ((wasro)); then mount -o remount,rw /; fi
trap 'sync; if ((wasro)); then mount -o remount,ro /; fi' EXIT
python3 overlay.py rollback
bash web-restart.sh
echo "Previous Wi-Fi stylesheet restored. Refresh browser."
