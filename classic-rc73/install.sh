#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run with sudo"; exit 1; }
cd "$(dirname "$(realpath "$0")")"
[[ -f /etc/pistar-release && -f /var/www/dashboard/index.php ]] || { echo "Classic Pi-Star required"; exit 1; }
grep -Eq '4\.3\.7' /etc/pistar-release || { echo "RC7.3 targets classic Pi-Star 4.3.7"; exit 1; }
command -v php >/dev/null
command -v python3 >/dev/null
command -v curl >/dev/null
nginx -t
wasro=0
findmnt -n -o OPTIONS / | tr ',' '\n' | grep -qx ro && wasro=1 || true
if ((wasro)); then mount -o remount,rw /; fi
trap 'sync; if ((wasro)); then mount -o remount,ro /; fi' EXIT
before=$(sha256sum /etc/p25gateway 2>/dev/null || true)
python3 upgrade.py install
bash components/classic-rc7/web-restart.sh
after=$(sha256sum /etc/p25gateway 2>/dev/null || true)
if [[ "$before" != "$after" ]] && [[ -f /etc/p25gateway ]]; then
    if systemctl is-active --quiet p25gateway.service || [[ $(awk '/^\[P25 Network\]/{f=1;next} /^\[/{f=0} f && /^Enable=/{print $0;exit}' /etc/mmdvmhost) == Enable=1 ]]; then
        systemctl restart p25gateway.service || echo "Warning: inspect P25Gateway service status."
    fi
fi
verified=0
for host in 127.0.0.1 $(hostname -I); do
    [[ $host =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || continue
    if page=$(curl -ksSL --max-time 10 "http://$host/" 2>/dev/null) && grep -q 'frankenfox-rc73.js' <<<"$page"; then
        echo "Verified live RC7.3 dashboard at $host"
        verified=1; break
    fi
done
if ((!verified)); then
    echo "Files installed but live web verification failed; inspect services and URL. Do not reflash." >&2
    exit 2
fi
echo "RC7.3 installed. Ctrl+F5. Check P25Gateway after 60 seconds."
