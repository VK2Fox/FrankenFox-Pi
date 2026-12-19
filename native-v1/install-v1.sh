#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install-v1.sh"; exit 1; }
cd "$(dirname "$(realpath "$0")")"
[[ ! -e /etc/pistar-release && ! -e /var/www/dashboard/index.php ]] || { echo "Do not install over classic Pi-Star."; exit 1; }
. /etc/os-release
[[ ${VERSION_CODENAME:-} == trixie && $(dpkg --print-architecture) == arm64 ]] || { echo "Requires Raspberry Pi OS Lite 64-bit Trixie";exit 1; }
[[ -f /proc/device-tree/model ]] && grep -aq 'Raspberry Pi' /proc/device-tree/model || exit 1
# Upgrade an RC8 native install only when the RF service is not active.
if [[ -e /etc/frankenfox/radio-enabled ]] || systemctl is-active --quiet frankenfox-mmdvm.service; then
    echo "Disarm/stop existing native radio before upgrading."; exit 1
fi
for g in DMRGateway P25Gateway YSFGateway NXDNGateway; do
    [[ -x radio/$g && -r radio/$g.ini ]] || { echo "Incomplete release package";exit 1; }
done
bash install.sh
DEBIAN_FRONTEND=noninteractive apt-get install -y python3-serial
install -d -m 755 -o root -g root /var/lib/frankenfox-radio
install -m 755 radioctl.py /usr/local/sbin/frankenfoxctl
install -m 755 radio/P25Parrot /usr/local/lib/frankenfox/
install -m 644 frankenfox-p25parrot.service frankenfox-gateway@.service frankenfox-activity.service frankenfox-activity.timer /etc/systemd/system/
install -m 644 activity.py /opt/frankenfox-native/
for g in DMRGateway P25Gateway YSFGateway NXDNGateway; do
    install -m 755 "radio/$g" /usr/local/lib/frankenfox/
    install -d -m 750 -o root -g mmdvm "/var/lib/frankenfox-radio/$g"
    install -d -m 750 -o root -g mmdvm "/var/lib/frankenfox-radio/$g/private"
    if [[ ! -f /etc/frankenfox/$g.ini ]]; then install -m 640 -o root -g mmdvm "radio/$g.ini" /etc/frankenfox/; fi
    if [[ -d radio/$g-Audio ]]; then
      install -d -m 755 "/var/lib/frankenfox-radio/$g/Audio"
      cp -a "radio/$g-Audio/." "/var/lib/frankenfox-radio/$g/Audio/"
      chmod -R a+rX "/var/lib/frankenfox-radio/$g/Audio"
    fi
done
install -m 644 radio/*-source.tar.gz radio/GATEWAY_COMMITS /usr/local/lib/frankenfox/
systemctl daemon-reload
systemctl enable --now frankenfox-activity.timer
systemctl restart frankenfox-web.service
echo "V1.0-test1 installed. No RF enabled. Read README-V1.md and run sudo frankenfoxctl status."
