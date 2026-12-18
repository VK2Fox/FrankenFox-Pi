# FrankenFox-Pi RC7 — Hamhub live dashboard
In-place upgrade for **classic Pi-Star 4.3.7 with RC6.1 installed**. No image reflash.
- Live summary of native gateway RF/network streams, callsigns and current/last-heard targets. Log-derived indicators do not prove physical transmitter PTT. Existing native activity/reflector tables and refresh logic remain unchanged.
- Configured digital mode tiles read the native mode table and mark unrecognised states unconfirmed. CPU temperature, memory and uptime are read-only aggregate health metrics, refreshed every 15 seconds. Unknown metrics display unavailable.
- Modem setup links to the existing protected Pi-Star configuration; there is no new configuration-writing API. Existing forms, security, gateway services and radio settings are retained.
- Installer backs up RC6.1 page content, validates PHP, restarts active PHP-FPM and Nginx only, and verifies the served page plus health JSON. Rollback restores the previous markup and restarts the same web services.
Download the tar.gz and SHA256SUMS.txt, verify with sha256sum -c SHA256SUMS.txt, extract, cd classic-rc7, then sudo bash install.sh. Refresh with Ctrl+F5. If needed sudo bash rollback.sh. If the installer reports live web verification failed, the files may already be installed; inspect the served page and web services instead of reflashing.
Test live display and RF on your own Pi. This is an experimental release; back up the working SD card. Original Pi-Star and contributor notices are retained.
