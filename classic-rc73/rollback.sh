#!/bin/bash
set -euo pipefail
[[ $EUID == 0 && -f /var/lib/frankenfox-rc73/latest ]] || exit 1
cd "$(dirname "$(realpath "$0")")"
nginx -t
wasro=0
findmnt -n -o OPTIONS / | tr ',' '\n' | grep -qx ro && wasro=1 || true
if ((wasro)); then mount -o remount,rw /; fi
trap 'sync; if ((wasro)); then mount -o remount,ro /; fi' EXIT
before=$(sha256sum /etc/p25gateway 2>/dev/null || true)
python3 upgrade.py rollback
bash components/classic-rc7/web-restart.sh
after=$(sha256sum /etc/p25gateway 2>/dev/null || true)
if [[ "$before" != "$after" ]] && systemctl is-active --quiet p25gateway.service; then
    systemctl restart p25gateway.service || true
fi
echo "Previous installation restored."
