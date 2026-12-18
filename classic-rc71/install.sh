#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run with sudo"; exit 1; }
cd "$(dirname "$(realpath "$0")")"
[[ -f /etc/pistar-release && -f /var/www/dashboard/index.php ]] || { echo "Classic Pi-Star dashboard required"; exit 1; }
grep -Eq '4\.3\.7' /etc/pistar-release || { echo "RC7.1 targets classic Pi-Star 4.3.7 with RC6.1 or RC7"; exit 1; }
command -v php >/dev/null
command -v python3 >/dev/null
command -v curl >/dev/null
nginx -t
wasro=0
findmnt -n -o OPTIONS / | tr ',' '\n' | grep -qx ro && wasro=1 || true
if ((wasro)); then mount -o remount,rw /; fi
trap 'sync; if ((wasro)); then mount -o remount,ro /; fi' EXIT
install -d -m 0700 /var/lib/frankenfox-rc71
python3 overlay.py install
bash web-restart.sh
# Use local addresses only, including the LAN address if the loopback vhost differs.
verified=0
for host in 127.0.0.1 $(hostname -I); do
    [[ $host =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || continue
    if page=$(curl -ksSL --max-time 10 "http://$host/" 2>/dev/null) && grep -q 'frankenfox-rc71.js' <<<"$page"; then
        if logo=$(curl -ksSL --max-time 10 "http://$host/css/frankenfox-rc71.svg" 2>/dev/null) && grep -q '<svg ' <<<"$logo"; then
            echo "Verified live RC7.1 page and FrankenFox logo at $host"
            verified=1; break
        fi
    fi
done
if (( ! verified )); then
    echo "RC7.1 files installed but live web verification failed. Check the URL and service status; do not reflash." >&2
    exit 2
fi
echo "RC7.1 installed. Refresh with Ctrl+F5. No radio services or settings changed."
