#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Use sudo on an ARM64 Linux runner";exit 1; }
[[ $(uname -m) == aarch64 ]]
stage=$(realpath "$1");dist=$(realpath "$2")
tmp=$(mktemp -d);loop="";root="$tmp/root";mkdir "$root"
cleanup(){
 set +e
 for p in dev proc sys boot/firmware; do mountpoint -q "$root/$p" && umount -R "$root/$p";done
 mountpoint -q "$root" && umount "$root"
 [[ -z "$loop" ]] || losetup -d "$loop"
 rm -rf "$tmp"
}
trap cleanup EXIT
url=$(curl -fsSL --retry 3 -o "$tmp/base.img.xz" -w '%{url_effective}' https://downloads.raspberrypi.com/raspios_lite_arm64_latest)
[[ "$url" == https://downloads.raspberrypi.com/* || "$url" == https://downloads.raspberrypi.org/* ]]
hash=$(curl -fsSL --retry 3 "$url.sha256" | awk 'NR==1{print $1}')
[[ "$hash" =~ ^[a-fA-F0-9]{64}$ ]]
printf '%s  %s\n' "$hash" "$tmp/base.img.xz" | sha256sum -c -
printf 'Upstream Raspberry Pi OS Lite ARM64\nURL: %s\nSHA256: %s\n' "$url" "$hash" > "$dist/BASE-IMAGE.txt"
xz -dc "$tmp/base.img.xz" > "$tmp/FrankenFox-Pi.img"
rm "$tmp/base.img.xz"
img="$tmp/FrankenFox-Pi.img"
# Preserve stock partition table and boot FAT; extend only root partition.
truncate -s +3G "$img"
parted -s -f "$img" resizepart 2 100%
loop=$(losetup --find --show --partscan "$img")
udevadm settle
for i in {1..15}; do [[ -b "${loop}p2" && -b "${loop}p1" ]] && break; sleep 1;done
e2fsck -pf "${loop}p2" || [[ $? == 1 ]]
resize2fs "${loop}p2"
mount "${loop}p2" "$root"
mount "${loop}p1" "$root/boot/firmware"
mount --rbind /dev "$root/dev";mount --make-rslave "$root/dev"
mount -t proc proc "$root/proc"
mount --bind /sys "$root/sys"
# Isolated DNS and no host systemd or service startup in the chroot.
cp -a "$root/etc/resolv.conf" "$tmp/resolv.original"
rm -f "$root/etc/resolv.conf"
cp -L /etc/resolv.conf "$root/etc/resolv.conf"
if [[ -e "$root/usr/sbin/policy-rc.d" ]]; then cp -a "$root/usr/sbin/policy-rc.d" "$tmp/policy.original";fi
printf '#!/bin/sh\nexit 101\n' > "$root/usr/sbin/policy-rc.d";chmod 755 "$root/usr/sbin/policy-rc.d"
cp -a "$stage" "$root/tmp/ff-image-stage"
chroot "$root" /bin/bash /tmp/ff-image-stage/provision.sh
rm -rf "$root/tmp/ff-image-stage"
rm -f "$root/usr/sbin/policy-rc.d" "$root/etc/resolv.conf"
[[ ! -e "$tmp/policy.original" ]] || cp -a "$tmp/policy.original" "$root/usr/sbin/policy-rc.d"
cp -a "$tmp/resolv.original" "$root/etc/resolv.conf"
# Raspberry Pi OS Imager customisation remains available. Also document boot-FAT fallback.
cat > "$root/boot/firmware/FRANKENFOX-SETUP.txt" <<'GUIDE'
FrankenFox-Pi fresh image. Use Raspberry Pi Imager to set your own Linux user,
Wi-Fi SSID/password/country and SSH. After boot, SSH in and run
sudo htpasswd -B /etc/frankenfox/admin.htpasswd admin
(choose your web password when prompted; the web username is admin).
Or, before boot, create frankenfox-setup.json on this FAT partition:
{"wifi_ssid":"YOUR_WIFI","wifi_password":"YOUR_WIFI_PASSWORD","wifi_country":"AU","admin_password":"YOUR_NEW_WEB_PASSWORD"}
Use a unique password of at least 12 characters. JSON must be valid.
The setup service removes the file after successful processing; remove any
remaining file manually after checking the network. It contains plaintext
credentials while present; keep the card private. No credentials are bundled.
Public dashboard at http://frankenfox.local/ or your assigned IP.
Admin at https://frankenfox.local/admin/ (unique self-signed certificate).
RF is disabled until configured and confirmed; opt in to automatic startup.
GUIDE
# Ensure GPIO UART enabled, no serial console on the radio UART.
printf '\n[all]\nenable_uart=1\n' >> "$root/boot/firmware/config.txt"
sed -i -E 's/(^| )console=(serial0|ttyAMA0|ttyS0),[0-9]+/ /g' "$root/boot/firmware/cmdline.txt"
# Verify no baked secrets/armed marker and required services exist.
test ! -e "$root/etc/frankenfox/radio-autostart"
test ! -e "$root/etc/frankenfox/radio-enabled"
test ! -e "$root/etc/frankenfox/tls.key"
test ! -e "$root/etc/frankenfox/admin.htpasswd"
test -f "$root/boot/firmware/config.txt"
test -x "$root/usr/local/lib/frankenfox/MMDVM-Host"
test -x "$root/usr/local/lib/frankenfox/MMDVM-Display"
grep -q 'FF_AUTO_BOOT' "$root/opt/frankenfox-native/web/config.html"
grep -q 'FF_FREQ_MHZ' "$root/opt/frankenfox-native/web/config.html"
grep -q 'FF_WIFI_BOOT' "$root/opt/frankenfox-native/web/config.html"
sync
for p in dev proc sys boot/firmware; do umount -R "$root/$p";done
umount "$root"
# Verify a detached regular-file copy rather than depending on runner loop
# teardown timing. No mounted filesystem is ever repaired.
blockdev --flushbufs "${loop}p2"
losetup -d "$loop";loop=""
udevadm settle
read -r offset length < <(parted -sm "$img" unit B print | awk -F: '$1=="2"{gsub(/B/,"",$2);gsub(/B/,"",$4);print $2,$4}')
[[ "$offset" =~ ^[0-9]+$ && "$length" =~ ^[0-9]+$ ]]
verified="$tmp/verified.img"
cp --reflink=auto --sparse=always "$img" "$verified"
# Extract only the root partition to a sparse regular file; replay journal offline.
dd if="$verified" of="$tmp/rootfs.ext4" bs=4M iflag=skip_bytes,count_bytes skip="$offset" count="$length" conv=sparse status=none
e2fsck -pf "$tmp/rootfs.ext4" || [[ $? == 1 ]]
e2fsck -fn "$tmp/rootfs.ext4"
dd if="$tmp/rootfs.ext4" of="$verified" bs=4M oflag=seek_bytes seek="$offset" conv=notrunc status=none
rm "$tmp/rootfs.ext4"
img="$verified"
# Verify actual MBR signature (0x55AA), and partition table.
[[ $(od -An -tx1 -j510 -N2 "$img" | tr -d ' \n') == 55aa ]]
parted -sm "$img" unit s print | tee "$dist/PARTITIONS.txt"
xz -T2 -3 -c "$img" > "$dist/FrankenFox-Pi-v1.0-test5-arm64.img.xz"
xz -t "$dist/FrankenFox-Pi-v1.0-test5-arm64.img.xz"
chown -R "${SUDO_UID:-0}:${SUDO_GID:-0}" "$dist"
