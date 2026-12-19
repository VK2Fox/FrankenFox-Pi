#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run sudo bash install.sh"; exit 1; }
cd "$(dirname "$(realpath "$0")")"
[[ ! -e /etc/pistar-release && ! -e /var/www/dashboard/index.php ]] || { echo "Refusing to modify classic Pi-Star. Use a fresh Raspberry Pi OS card."; exit 1; }
. /etc/os-release
[[ ${VERSION_CODENAME:-} == trixie && $(dpkg --print-architecture) == arm64 ]] || { echo "Requires Raspberry Pi OS Lite 64-bit (Trixie)."; exit 1; }
[[ -f /proc/device-tree/model ]] && grep -aq 'Raspberry Pi' /proc/device-tree/model || { echo "Requires Raspberry Pi hardware."; exit 1; }
[[ -r radio/MMDVM-Host.ini && -x radio/MMDVM-Host ]] || { echo "Download the release tarball, not source code."; exit 1; }
if [[ -d /etc/nginx/sites-enabled ]]; then
  for site in /etc/nginx/sites-enabled/*; do
    [[ -e "$site" || -L "$site" ]] || continue
    [[ $(basename "$site") == default || $(basename "$site") == frankenfox-native ]] || { echo "Existing nginx site found; use fresh OS."; exit 1; }
  done
fi
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y nginx python3 apache2-utils openssl libmosquitto1 mosquitto ca-certificates curl
id frankenfox &>/dev/null || useradd --system --no-create-home --shell /usr/sbin/nologin frankenfox
id mmdvm &>/dev/null || useradd --system --user-group --no-create-home --shell /usr/sbin/nologin mmdvm
usermod -aG dialout mmdvm
install -d -m 755 /opt/frankenfox-native /opt/frankenfox-native/web /etc/frankenfox /usr/local/lib/frankenfox
install -d -m 750 -o mmdvm -g mmdvm /var/lib/frankenfox-radio
install -m 644 app.py /opt/frankenfox-native/
install -m 644 web/* /opt/frankenfox-native/web/
install -m 755 radio/MMDVM-Host /usr/local/lib/frankenfox/
install -m 644 radio/UPSTREAM_COMMIT radio/MMDVM-Host-source.tar.gz /usr/local/lib/frankenfox/
if [[ ! -e /etc/frankenfox/MMDVM-Host.ini ]]; then
  install -m 640 -o root -g mmdvm radio/MMDVM-Host.ini /etc/frankenfox/
fi
if [[ ! -e /etc/frankenfox/admin.htpasswd ]]; then
  echo "Choose a NEW password for web administration (username admin)."
  umask 027
  htpasswd -cB /etc/frankenfox/admin.htpasswd admin
fi
chown root:www-data /etc/frankenfox/admin.htpasswd
chmod 640 /etc/frankenfox/admin.htpasswd
if [[ ! -s /etc/frankenfox/tls.key || ! -s /etc/frankenfox/tls.crt ]]; then
  umask 077
  openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj '/CN=FrankenFox-Pi' -keyout /etc/frankenfox/tls.key -out /etc/frankenfox/tls.crt
fi
install -m 644 frankenfox-web.service frankenfox-mmdvm.service /etc/systemd/system/
install -m 644 nginx.conf /etc/nginx/sites-available/frankenfox-native
if [[ -L /etc/nginx/sites-enabled/default ]]; then
  rm /etc/nginx/sites-enabled/default
elif [[ -e /etc/nginx/sites-enabled/default ]]; then
  echo "Non-standard nginx default site; refusing to remove."; exit 1
fi
ln -sfn /etc/nginx/sites-available/frankenfox-native /etc/nginx/sites-enabled/frankenfox-native
nginx -t
systemctl daemon-reload
systemctl enable --now frankenfox-web.service
systemctl restart frankenfox-web.service
systemctl enable --now nginx.service
systemctl reload nginx.service
# RF service is deliberately not started or enabled.
for i in {1..10}; do
    if curl -fsS http://127.0.0.1/api/status >/dev/null; then
        echo "RC8.0 ready: http://$(hostname -I | awk '{print $1}')/"
        echo "Administration: HTTPS, username admin. Self-signed certificate warning expected."
        echo "No RF transmission enabled. Review README.md."
        exit 0
    fi
    sleep 1
done
echo "Dashboard verification failed; inspect journalctl -u frankenfox-web" >&2
exit 1
