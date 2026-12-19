# FrankenFox-Pi RC8.0 Native Edition

Independent proof-of-foundation release for Raspberry Pi OS Lite 64-bit (Debian 13 Trixie). No Pi-Star installation or files required. RC7.3 Classic is unchanged.

## Installation
Flash a spare card using Raspberry Pi Imager (Raspberry Pi OS Lite 64-bit). Use Imager's settings to create your own user/password, set Wi-Fi/country, and enable SSH. Boot and connect over SSH. Download the **release** archive (not GitHub Source code), verify its SHA-256, extract and run the installer interactively. It installs nginx, Python, Mosquitto and the bundled native ARM64 MMDVM-Host engine. Create a unique admin password at the prompt. The initial install requires internet access and a current Trixie Raspberry Pi.

```sh
cd /tmp
mkdir -p frankenfox-native
cd frankenfox-native
curl -fLO https://github.com/VK2Fox/FrankenFox-Pi/releases/download/v1.0-rc8.0-native/FrankenFox-Pi-v1.0-rc8.0-native-arm64.tar.gz
curl -fLO https://github.com/VK2Fox/FrankenFox-Pi/releases/download/v1.0-rc8.0-native/SHA256SUMS.txt
sha256sum -c SHA256SUMS.txt &&
tar -xzf FrankenFox-Pi-v1.0-rc8.0-native-arm64.tar.gz &&
cd native-rc8 &&
sudo bash install.sh
```

Open http://DEVICE-IP/ for the public dashboard. Administration redirects to HTTPS and requires username `admin` and the password you chose. A locally generated self-signed certificate will trigger a browser warning; verify the certificate on your own trusted LAN before accepting. Do not expose the hotspot to the internet. To print its SHA-256 fingerprint: `sudo openssl x509 -in /etc/frankenfox/tls.crt -noout -fingerprint -sha256`.

RC8.0 exposes real local uptime, memory, CPU temperature, service states, and serial device candidates. Auto-refresh is 60 seconds public and 120 seconds admin. It does **not** identify modem type, configure gateways, transmit, or decode live RF traffic. Serial enumeration only; no RF or serial probing. Configuration is a safe default INI with null modem and modes disabled. The MMDVM engine unit is installed but deliberately not enabled/started, additionally gated by an explicit arm marker. Do not remove that guard or configure RF without confirming modem, UART mapping, callsign, frequencies, offsets and licensing. On Pi 5 serial0 may point to the debug connector rather than GPIO HAT.

Native MMDVM-Host by Jonathan Naylor G4KLX and contributors is compiled from pinned upstream commit 84afb18238186f0e2091f9e4556d020ec5e8fadd. Full corresponding upstream source is bundled in radio/MMDVM-Host-source.tar.gz and installed with the executable. The original license/copyright notices remain in that source. The build script is included. The browser interface is the original FrankenFox Hamhub design.

RC8.0 is not a complete hotspot, not a bootable image, and not a migration tool. Test on a spare card. Pi 5 and Zero 2 W physical boot/modem tests pending. Future work: real modem identification, UART configuration, network gateways, protected RF configuration and Pi-Star backup import. 
