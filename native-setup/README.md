# FrankenFox-Pi V1.0 Test 5.1 – Simple and Advanced Setup

Upgrade for native Test 4.6 and full Test 5 image. Preserves installed radio binaries, settings, passwords, Wi-Fi and boot settings. Stop RF before making changes; after review and verification start radio again and select autostart if desired.

- Simple Setup: radio, site location, network/system, restore backup. Browser geolocation (requires permission and a suitable HTTPS context), Maidenhead grid, QRZ address, and browser time zone.
- Advanced Setup: existing protocol, modem and display tabs plus DMR radio-ID access list, master options, master login ID with optional ESSID, and DMR node URL. Enter master credentials manually. DMR gateway support is currently Network 1 only.
- Pi-Star ZIP/tar.gz preview reads supported INI values without extracting files or copying credentials. Select reviewed basic values to load in Simple Setup, then save; select advanced values separately to save them. Modem needs a successful local probe. Multiple enabled modes require manual selection. Existing host directory download and RF authorisation workflow still apply.
- No automatic import of host identity, Wi-Fi credentials, password hashes, firewall, GPS/APRS, UPnP, scripts or autostart. APRS/GPS, public-facing firewall and language translation are not implemented here. Only one digital mode is supported per session.
- Install: verify SHA256SUMS.txt, extract the tar.gz, run sudo bash install.sh in native-setup. Refresh browser Ctrl+F5.
- Hardware and real-world Pi-Star backup compatibility require field testing; validation uses synthetic backup archives.
