#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
input="$(realpath "${1:?supply verified Raspberry Pi OS Lite ARM64 image}")"
mkdir -p dist
out="$PWD/dist/FrankenFox-Pi-v1.0-rc2-arm64.img"
test ! -e "$out"
xz -t "$input"
xz -dc "$input" > "$out"
root="$(mktemp -d)"
boot="$(mktemp -d)"
loop=""
cleanup(){ for d in "$boot" "$root"; do if mountpoint -q "$d"; then sudo umount "$d"; fi; done; if [[ -n "$loop" ]]; then sudo losetup -d "$loop"; fi; rmdir "$root" "$boot"; }
trap cleanup EXIT
loop="$(sudo losetup -fP --show "$out")"
sudo udevadm settle
test -b "${loop}p1"
test -b "${loop}p2"
test ! -b "${loop}p3"
sudo mount "${loop}p1" "$boot"
sudo mount "${loop}p2" "$root"
sudo test -f "$boot/config.txt"
sudo test -f "$boot/cmdline.txt"
sudo test -f "$boot/kernel_2712.img"
sudo test -f "$boot/bcm2712-rpi-5-b.dtb"
sudo test -x "$root/usr/bin/openssl"
sudo test -x "$root/usr/bin/systemctl"
sudo test ! -e "$root/usr/bin/pistar-mcp"
# Verify actual ARM64 userspace and root PARTUUID; do not change partition layout.
sudo file "$root/usr/bin/bash" | grep -Ei 'aarch64|ARM aarch64'
partuuid="$(sudo blkid -s PARTUUID -o value "${loop}p2")"
sudo grep -qi "root=PARTUUID=$partuuid" "$boot/cmdline.txt"
# Offline system user allocation; no ARM chroot or changes to upstream networking.
sudo groupadd --root "$root" --system frankenfox
sudo useradd --root "$root" --system --gid frankenfox --no-create-home --shell /usr/sbin/nologin frankenfox
sudo install -D -m0755 dist/frankenfox-arm64 "$root/usr/local/bin/frankenfox"
sudo install -D -m0755 pi-os/frankenfox-provision "$root/usr/local/sbin/frankenfox-provision"
sudo install -D -m0644 pi-os/frankenfox.service "$root/etc/systemd/system/frankenfox.service"
sudo mkdir -p "$root/etc/systemd/system/multi-user.target.wants"
sudo ln -s ../frankenfox.service "$root/etc/systemd/system/multi-user.target.wants/frankenfox.service"
sudo tee "$boot/FRANKENFOX-README.txt" >/dev/null <<'EOF'
FrankenFox-Pi v1.0-rc2 ARM64 — experimental Pi 5 foundation.
Use Raspberry Pi Imager customisation for hostname, WiFi, unique user and SSH.
The underlying Raspberry Pi OS first-boot system is unchanged.
Dashboard uses an SSH tunnel to 127.0.0.1:8088.
After SSH login: sudo cat /etc/frankenfox/admin-token
Open http://127.0.0.1:8088 on the tunneled computer; username admin.
No MCP, no RF packages or transmit services in this foundation image.
EOF
sudo umount "$boot" "$root"
sudo e2fsck -fn "${loop}p2"
sudo losetup -d "$loop"
loop=""
python3 - "$out" <<'PY'
import sys,struct,os
p=sys.argv[1]
with open(p,'rb') as f: b=f.read(512)
assert b[510:512]==b'\x55\xaa'
for i in range(4):
    k=b[450+16*i]; start,n=struct.unpack_from('<II',b,454+16*i)
    if k and n: assert start>0 and (start+n)*512<=os.path.getsize(p)
PY
xz -T2 -3 "$out"
xz -t "$out.xz"
(cd dist && sha256sum FrankenFox-Pi-v1.0-rc2-arm64.img.xz > FrankenFox-Pi-v1.0-rc2-arm64.img.xz.sha256)
