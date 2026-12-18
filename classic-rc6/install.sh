#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run with sudo"; exit 1; }
cd "$(dirname "$(realpath "$0")")"
[[ -f /etc/pistar-release && -f /var/www/dashboard/index.php && -f /var/www/dashboard/css/pistar-css.php ]] || { echo "Classic Pi-Star dashboard required"; exit 1; }
grep -Eq '4\.3\.7' /etc/pistar-release || { echo "RC6 targets classic Pi-Star 4.3.7 only"; exit 1; }
command -v php >/dev/null
command -v python3 >/dev/null
wasro=0
findmnt -n -o OPTIONS / | tr ',' '\n' | grep -qx ro && wasro=1 || true
if ((wasro)); then mount -o remount,rw /; fi
trap 'sync; if ((wasro)); then mount -o remount,ro /; fi' EXIT
install -d -m 0700 /var/lib/frankenfox-rc6
python3 theme.py install
echo "Refresh the dashboard (Ctrl+F5). No radio services or settings changed."
