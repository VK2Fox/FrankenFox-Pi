#!/bin/bash
# Executed in mounted Raspberry Pi OS ARM64 chroot, never starts services.
set -euo pipefail
cd /tmp/ff-image-stage
. /etc/os-release
[[ "$VERSION_CODENAME" == trixie && $(dpkg --print-architecture) == arm64 ]]
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends nginx python3 apache2-utils openssl libmosquitto1 mosquitto ca-certificates curl python3-serial python3-paho-mqtt libi2c0 network-manager rfkill avahi-daemon
id frankenfox >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin frankenfox
id mmdvm >/dev/null 2>&1 || useradd --system --user-group --no-create-home --shell /usr/sbin/nologin mmdvm
getent group i2c >/dev/null || groupadd --system i2c
usermod -aG dialout,i2c mmdvm
install -d -m 755 /opt/frankenfox-native/web /etc/frankenfox /usr/local/lib/frankenfox
install -d -m 755 /var/lib/frankenfox-radio
install -m 644 app.py activity.py config_api.py p25_tools.py settings_tools.py display_settings.py display-info.py firstboot.py /opt/frankenfox-native/
install -m 644 web/* /opt/frankenfox-native/web/
install -m 755 radioctl.py /usr/local/sbin/frankenfoxctl
install -m 755 radio/{MMDVM-Host,DMRGateway,P25Gateway,P25Parrot,YSFGateway,NXDNGateway} /usr/local/lib/frankenfox/
install -m 644 radio/*-source.tar.gz radio/UPSTREAM_COMMIT radio/GATEWAY_COMMITS /usr/local/lib/frankenfox/
install -m 640 -o root -g mmdvm radio/MMDVM-Host.ini /etc/frankenfox/
for g in DMRGateway P25Gateway YSFGateway NXDNGateway; do
 install -d -m 750 -o root -g mmdvm "/var/lib/frankenfox-radio/$g" "/var/lib/frankenfox-radio/$g/private"
 install -m 640 -o root -g mmdvm "radio/$g.ini" /etc/frankenfox/
 if [[ -d radio/$g-Audio ]]; then
  install -d -m 755 "/var/lib/frankenfox-radio/$g/Audio"
  cp -a "radio/$g-Audio/." "/var/lib/frankenfox-radio/$g/Audio/"
  chmod -R a+rX "/var/lib/frankenfox-radio/$g/Audio"
 fi
done
install -m 755 oled/driver/MMDVM-Display /usr/local/lib/frankenfox/
install -d /usr/local/lib/frankenfox/display-source
install -m 644 oled/driver/*source.tar.gz oled/driver/UPSTREAM_DISPLAY_COMMITS oled/*.py oled/*.h oled/build.sh /usr/local/lib/frankenfox/display-source/
PYTHONPATH=/opt/frankenfox-native python3 - <<'PY'
import display_settings as s,io
c=s.config();b=io.StringIO();c.write(b,space_around_delimiters=False)
s.data.atomic(s.ROOT/s.FILE,b.getvalue().encode(),0o640)
PY
install -m 644 frankenfox-*.service frankenfox-activity.timer /etc/systemd/system/
install -d /etc/systemd/system/frankenfox-mmdvm.service.d /etc/systemd/system/frankenfox-config.service.d /etc/systemd/system/nginx.service.d
printf '[Unit]\nWants=frankenfox-display.service\n' >/etc/systemd/system/frankenfox-mmdvm.service.d/display.conf
printf '[Service]\nReadWritePaths=-/etc/NetworkManager/system-connections\n' >/etc/systemd/system/frankenfox-config.service.d/wifi.conf
printf '[Unit]\nWants=frankenfox-firstboot.service\nAfter=frankenfox-firstboot.service\n' >/etc/systemd/system/nginx.service.d/frankenfox.conf
for mode in P25 YSF NXDN; do
 dir="/etc/systemd/system/frankenfox-gateway@${mode}Gateway.service.d"
 install -d "$dir"
 printf '[Service]\nReadWritePaths=-/var/lib/frankenfox-radio/%sGateway/%sHosts.json\n' "$mode" "$mode" > "$dir/hosts.conf"
done
install -m 644 nginx.conf /etc/nginx/sites-available/frankenfox-native
rm -f /etc/nginx/sites-enabled/default
ln -sfn /etc/nginx/sites-available/frankenfox-native /etc/nginx/sites-enabled/frankenfox-native
# No shared private key/password, no pre-armed RF, and no shared wireless credentials.
rm -f /etc/frankenfox/radio-enabled /etc/frankenfox/radio-autostart /etc/frankenfox/admin.htpasswd /etc/frankenfox/tls.{key,crt}
systemctl enable NetworkManager.service avahi-daemon.service mosquitto.service nginx.service frankenfox-web.service frankenfox-config.service frankenfox-activity.timer frankenfox-firstboot.service frankenfox-radio-boot.service
# Keep stock first-boot and Imager customisation mechanisms; no password baked in.
echo frankenfox >/etc/hostname
sed -i 's/^127\.0\.1\.1.*/127.0.1.1 frankenfox/' /etc/hosts
# Driver support without opening UART or using RF.
grep -qxF 'dtparam=i2c_arm=on' /boot/firmware/config.txt || printf '\n[all]\ndtparam=i2c_arm=on\n' >> /boot/firmware/config.txt
# Assert shipped RF config is not enabled.
grep -q '^Protocol=null' /etc/frankenfox/MMDVM-Host.ini
! grep -E '^(Enable|Enabled|Beacons)=1$' /etc/frankenfox/MMDVM-Host.ini
for exe in /usr/local/lib/frankenfox/{MMDVM-Host,DMRGateway,P25Gateway,P25Parrot,YSFGateway,NXDNGateway,MMDVM-Display}; do
 ldd "$exe" | tee /tmp/ff-ldd
 ! grep -q 'not found' /tmp/ff-ldd
done
apt-get clean
rm -rf /var/lib/apt/lists/*
