#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
input="$(realpath "${1:?supply clean upstream .img.xz}")"
mkdir -p build
out="$(realpath build)/FrankenFox-Pi-v0.1.img"
test ! -e "$out"
xz -t "$input"
xz -dc "$input" > "$out"
loop=""
mnt="$(mktemp -d)"
cleanup(){ if mountpoint -q "$mnt"; then sudo umount "$mnt"; fi; if [[ -n "$loop" ]]; then sudo losetup -d "$loop"; fi; rmdir "$mnt"; }
trap cleanup EXIT
loop="$(sudo losetup --find --show --partscan "$out")"
sudo udevadm settle
lsblk "$loop"
for p in 1 2 3 4; do test -b "${loop}p$p"; done
test "$(sudo blkid -s TYPE -o value "${loop}p2")" = ext4
# Only populate root slots that already contain the upstream MCP. Never initialize an empty rollback slot.
count=0
for p in 2 3; do
 part="${loop}p$p"
 if [[ "$(sudo blkid -s TYPE -o value "$part" || true)" != ext4 ]]; then continue; fi
 sudo mount "$part" "$mnt"
 if sudo test -x "$mnt/usr/bin/pistar-mcp"; then
   sudo test -d "$mnt/etc/runlevels/default"
   sudo test -d "$mnt/usr/local/bin"
   sudo test -d "$mnt/etc/init.d"
   sudo test ! -e "$mnt/usr/local/bin/frankenfox-dashboard"
   sudo install -m 0755 build/frankenfox-dashboard "$mnt/usr/local/bin/frankenfox-dashboard"
   sudo install -m 0755 overlay/etc/init.d/frankenfox-dashboard "$mnt/etc/init.d/frankenfox-dashboard"
   sudo ln -s /etc/init.d/frankenfox-dashboard "$mnt/etc/runlevels/default/frankenfox-dashboard"
   sudo cmp build/frankenfox-dashboard "$mnt/usr/local/bin/frankenfox-dashboard"
   count=$((count+1))
 fi
 sudo umount "$mnt"
 sudo e2fsck -fn "$part"
done
test "$count" -gt 0
sudo losetup -d "$loop"
loop=""
xz -T2 -3 "$out"
xz -t "$out.xz"
(cd build && sha256sum FrankenFox-Pi-v0.1.img.xz > SHA256SUMS.txt)
