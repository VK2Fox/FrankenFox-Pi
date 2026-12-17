# FrankenFox-Pi v0.1 — Hamhub Edition

Independent ARMv6 dashboard alongside upstream Pi-Star OS. No encryption or radio protocol modifications. Original MCP remains authoritative for settings, activity, authentication and updates.

## Build
Use a clean official Pi-Star OS image, not a configured hotspot backup. On Linux with Go, xz, util-linux, e2fsprogs and sudo:
```sh
mkdir -p build
GO111MODULE=off go test ./dashboard
GO111MODULE=off CGO_ENABLED=0 GOOS=linux GOARCH=arm GOARM=6 go build -trimpath -o build/frankenfox-dashboard ./dashboard
bash tools/build-image.sh /path/to/Pi-Star_OS.img.xz
```
The result is a candidate SD image under build/. Flash to a spare card only. Hardware boot and RF tests are not yet performed. Visit http://HOTSPOT-IP:8088 on a trusted LAN; the original HTTPS dashboard remains at its existing address. Port 8088 serves only a public static landing page and its own health check; no credentials, live activity, logs, configuration, API proxy or controls. Do not port-forward it. Upstream upgrades or rollback to a previously empty slot may remove the add-on.

## Upstream
Based on https://github.com/MW0MWZ/Pi-Star_OS and original Pi-Star packages. Original licensing and attribution remain in the image. This repository contains only independently written add-on source and build instructions. Redistribution of complete upstream images requires confirming corresponding-source and licence obligations; no public image release is automatically published.
