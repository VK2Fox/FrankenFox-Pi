#!/bin/bash
set -euo pipefail
[[ $EUID == 0 && -d /var/lib/frankenfox-rc7 && -f /etc/pistar-release ]] || exit 1
cd "$(dirname "$(realpath "$0")")"
nginx -t
wasro=0
findmnt -n -o OPTIONS / | tr ',' '\n' | grep -qx ro && wasro=1 || true
if ((wasro)); then mount -o remount,rw /; fi
trap 'sync; if ((wasro)); then mount -o remount,ro /; fi' EXIT
python3 overlay.py rollback
bash web-restart.sh
echo "Previous RC6.1 pages restored. Refresh browser."
