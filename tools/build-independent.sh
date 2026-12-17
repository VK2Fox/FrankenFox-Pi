#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
input="$(realpath "${1:?clean RasPINE image required}")"
mkdir -p dist
out="$PWD/dist/FrankenFox-Pi-v1.0-rc1.img"
test ! -e "$out"
xz -t "$input"
xz -dc "$input" > "$out"
# Grow only the offline copy and its final root partition.
truncate -s +1536M "$out"
loop=""
root="$(mktemp -d)"
boot="$(mktemp -d)"
cleanup(){ for d in "$root/dev/pts" "$root/dev" "$root/proc" "$root/sys" "$boot" "$root"; do if mountpoint -q "$d"; then sudo umount "$d"; fi; done; if [ -n "$loop" ]; then sudo losetup -d "$loop"; fi; rmdir "$root" "$boot"; }
trap cleanup EXIT
loop="$(sudo losetup -fP --show "$out")"
sudo udevadm settle
test -b "${loop}p1"
test -b "${loop}p2"
test ! -b "${loop}p3"
test "$(sudo blkid -s TYPE -o value "${loop}p2")" = ext4
sudo parted -s "$loop" resizepart 2 100%
sudo partprobe "$loop"
sudo udevadm settle
sudo e2fsck -fp "${loop}p2" || test "$?" -eq 1
sudo resize2fs "${loop}p2"
sudo mount "${loop}p2" "$root"
sudo mount "${loop}p1" "$boot"
sudo test -f "$boot/config.txt"
sudo test -f "$boot/cmdline.txt"
sudo test -f "$root/etc/alpine-release"
sudo test ! -e "$root/usr/bin/pistar-mcp"
sudo install -m0755 dist/frankenfox-armv6 "$root/usr/local/bin/frankenfox"
sudo install -m0755 independent/overlay/etc/init.d/frankenfox "$root/etc/init.d/frankenfox"
sudo install -m0644 independent/overlay/hamradio.rsa.pub "$root/etc/apk/keys/hamradio.rsa.pub"
echo 'https://apk.pistar.uk/v3.23/community' | sudo tee -a "$root/etc/apk/repositories"
sudo cp -L /etc/resolv.conf "$root/etc/resolv.conf"
sudo install -m0755 /usr/bin/qemu-arm-static "$root/usr/bin/qemu-arm-static"
sudo mount -t proc proc "$root/proc"
sudo mount -t sysfs sysfs "$root/sys"
sudo mount --bind /dev "$root/dev"
sudo chroot "$root" /bin/sh -ec '
 apk add --no-cache openssl mmdvmhost dmrclients p25clients dstarclients dstarrepeater nxdnclients ysfclients aprsclients pocsagclients fmclients
 ! apk info -e pi-star
 test ! -e /usr/bin/pistar-mcp
 addgroup -S frankenfox
 adduser -S -D -H -G frankenfox -s /sbin/nologin frankenfox
 mkdir -p /etc/frankenfox
 chmod 0750 /etc/frankenfox
 chown root:frankenfox /etc/frankenfox
 rc-update add frankenfox default
 for svc in mmdvmhost mmdvminfo displaydriver dmrgateway p25gateway dstargateway dstarrepeater nxdngateway ysfgateway aprsgateway dapnetgateway fmgateway dgidgateway dmr2ysf dmr2nxdn nxdn2dmr ysf2dmr ysf2nxdn ysf2p25; do
   for level in boot default sysinit; do
     test ! -e /etc/runlevels/$level/$svc || rc-update del "$svc" "$level"
   done
 done
 # Disable password authentication and lock upstream default password.
 passwd -l raspine
 echo "DROPBEAR_OPTS=\"-s\"" > /etc/conf.d/dropbear
 echo frankenfox-pi > /etc/hostname
 apk info -v
 ' | tee dist/packages.txt
sudo rm "$root/usr/bin/qemu-arm-static"
sudo test ! -e "$root/etc/frankenfox/admin-token"
sudo sed -i 's/^wifi_country=GB/wifi_country=AU/;s/^hostname=.*/hostname=frankenfox-pi/;s|^timezone=.*|timezone=Australia/Sydney|' "$boot/raspine-config.txt.sample"
sudo tee "$boot/FRANKENFOX-README.txt" >/dev/null <<'EOF'
FrankenFox-Pi v1.0-rc1 — experimental, RF disabled.
Copy raspine-config.txt.sample to raspine-config.txt and set your WiFi,
unique user password, SSH public key, and enable_ssh_password=false.
The original default password is locked. Use SSH key authentication.
Dashboard: SSH tunnel local 8088 to 127.0.0.1:8088 on Pi.
Read token via sudo cat /etc/frankenfox/admin-token.
No MCP. No automatic A/B rollback. No browser radio configuration yet.
EOF
sudo umount "$root/dev" "$root/sys" "$root/proc" "$boot" "$root"
sudo e2fsck -fn "${loop}p2"
sudo losetup -d "$loop"
loop=""
xz -T2 -3 "$out"
xz -t "$out.xz"
(cd dist && sha256sum FrankenFox-Pi-v1.0-rc1.img.xz > SHA256SUMS.txt)
