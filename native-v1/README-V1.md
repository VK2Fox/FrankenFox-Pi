# FrankenFox-Pi V1.0-test1 — Native ARM64 hardware test candidate

This is an **experimental test release**, not a certified production hotspot or pre-flashed disk image. Start from Raspberry Pi OS Lite 64-bit (Debian 13 Trixie), or a clean RC8.0 native installation. Do not run on Classic Pi-Star.

## Installation
Flash Raspberry Pi OS Lite 64-bit, configure your own user/Wi-Fi and SSH with Imager, boot, then SSH to the Pi. Download the release archive, verify its SHA-256 and use:
```bash
cd /tmp
mkdir -p frankenfox-v1
cd frankenfox-v1
curl -fLO https://github.com/VK2Fox/FrankenFox-Pi/releases/download/v1.0.0-test1/FrankenFox-Pi-v1.0-test1-native-arm64.tar.gz
curl -fLO https://github.com/VK2Fox/FrankenFox-Pi/releases/download/v1.0.0-test1/SHA256SUMS.txt
sha256sum -c SHA256SUMS.txt &&
tar -xzf FrankenFox-Pi-v1.0-test1-native-arm64.tar.gz &&
cd native-v1 &&
sudo bash install-v1.sh
```
Use the existing RC8 admin password or create one when prompted. Dashboard: http://PI-IP/. Admin: https://PI-IP/admin/ (username admin, self-signed TLS cert). The dashboard shows actual system status and filtered radio-service journal entries; not a decoded last-heard database. Network and RF settings are configured by the CLI, not browser forms yet.

## Hardware commissioning
1. Keep a spare-card backup, connect the correct HAT and antenna or suitable load. Confirm your licensed frequencies, equipment specifications and offsets before arming RF.
2. In admin, inspect serial candidates. On Pi 5 /dev/serial0 can point to the dedicated debug UART rather than GPIO. Configure GPIO UART and disable serial login using Raspberry Pi documentation and raspi-config as appropriate. Reboot if UART config changed. Do not scan unrelated serial devices.
3. `sudo frankenfoxctl probe /dev/ttyAMA0` (example only; choose your verified HAT port). This sends only GET_VERSION, not RF configuration or transmission. It reports protocol version and firmware description, and records the result. An empty response is not a successful identification.
4. Configure one mode at a time with actual values. Replace every example placeholder:
```bash
sudo frankenfoxctl configure --mode DMR --callsign YOURCALL --id YOURID --port YOURPORT --rx RX_HZ --tx TX_HZ --rx-offset RX_OFFSET --tx-offset TX_OFFSET
```
For simplex RX and TX must match. For duplex add --duplex. Set --rx-level / --tx-level from the modem's validated calibration, and --color-code as appropriate. Modes: DMR, P25, YSF, NXDN, DSTAR (local RF only). Default TX level is 10, not a validated safe calibration; choose appropriate values for your hardware. The command does not start RF.

## Network test
For DMR, P25, YSF or NXDN, repeat configure with --network. DMR: use `sudoedit /etc/frankenfox/DMRGateway.ini`, set [DMR Network 1] Enabled=1, Address, Port and Password to your authorised master credentials; other master networks are disabled. Existing routing rules are preserved. Do not share credentials. For P25, YSF or NXDN, fetch the current upstream directory using `sudo frankenfoxctl hosts P25` (or YSF/NXDN), and review corresponding /etc/frankenfox/GATEWAY.ini. No default static reflector or talkgroup is linked. P25 voice data is bundled where verified present; P25 local parrot service is included. FCS, D-Star network and M17 are not integrated.
5. Only after all checks, explicitly start a radio session:
```bash
sudo frankenfoxctl arm --confirm-rf
sudo frankenfoxctl status
sudo journalctl -u frankenfox-mmdvm -n 80 --no-pager
```
Radio service is not enabled at boot; disarm before changing mode:
```bash
sudo frankenfoxctl disarm
```
If failures occur inspect the corresponding gateway service journal (e.g. frankenfox-gateway@P25Gateway.service). The arm command rechecks modem firmware before starting. A running service does not prove RF/network operation. Never transmit until configuration is correct.

## Test checklist
- [ ] Pi 5 fresh OS network boot, SSH, public dashboard and protected HTTPS admin.
- [ ] Zero 2 W fresh OS and memory/temperature stability.
- [ ] Correct GPIO/USB modem version response; no RF while disarmed.
- [ ] Simplex/duplex mode, calibration, radio receive/transmit and safe disarm.
- [ ] DMR master connection and talkgroup audio.
- [ ] P25 reflector, local parrot and voice prompts.
- [ ] YSF reflector and NXDN reflector.
- [ ] D-Star local RF only.
- [ ] Activity events, restart and failed-modem behaviour.
- [ ] Verify credentials remain private.

V1.0-test1 includes the pinned G4KLX MMDVM-Host and DMRGateway, P25Gateway/P25Parrot, YSFGateway and NXDNGateway, their corresponding upstream source archives and build scripts. Raspberry Pi OS is installed separately. No existing Pi-Star OS files are required. D-Star internet gateway, M17, automatic calibration, graphical RF editor, backup migration and a prebuilt flashable image remain outstanding. Hardware testing is required before a stable V1.0.0.
