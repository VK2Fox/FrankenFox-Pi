# FrankenFox-Pi RC7.3 — full SD-card image

This builder transforms the official classic Pi-Star Raspberry Pi 4.3.7 image dated 01 May 2026. It retains the original MBR, boot files, kernel, firmware, hotspot software, first-boot logic, DHCP, and upstream authentication. It does not copy a configured live hotspot. The base has a 32-bit ARM userspace.

The built image applies RC6.1 through RC7.3 (Hamhub layout, FrankenFox logo, Wi-Fi styling, status overview, dashboard/admin refresh), and enables P25 voice with the compatible audio pair already present in the base. It does not enable any additional RF modes or supply user credentials. Upstream copyright and license notices are retained. It is not a new Pi-Star OS/Alpine image.

## Build on Linux
Install `python3 php-cli e2fsprogs xz-utils curl` on a Linux workstation with at least 10 GB free. No privileged disk access is needed; the builder never operates on a physical block device.

```sh
curl -fL https://www.pistar.uk/downloads/Pi-Star_RPi_V4.3.7_01-May-2026.zip -o base.zip
python3 classic-image/build.py base.zip dist
```

The builder validates the pinned original ZIP SHA-256, the contained original image checksum, partition bounds, MBR signature, ext4 filesystem before/after, and every modified file with metadata and PHP lint. It emits a compressed raw disk image and SHA256SUMS.txt. The image can be selected in Raspberry Pi Imager using **Use custom**. Flash a spare SD card: writing an image erases the selected card.

Use the base's network provisioning / Ethernet or its Wi-Fi configuration process. Initially use the upstream hostname and credentials, then set a unique hostname, change credentials, enter your callsign and radio settings, and select the correct modem type. Do not expose the administration interface to the internet. Upstream dashboard updates may overwrite local theming; reapply the matching FrankenFox upgrade if needed.

This is a release candidate, not a hardware-certified image. Boot, Wi-Fi, HAT recognition, RF transmit/receive and voice playback require physical testing. Before public redistribution of the complete image, review the upstream software licenses and associated source/notice distribution requirements.
