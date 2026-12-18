#!/bin/bash
# Restart web services only. Never restart MMDVMHost or a gateway.
set -euo pipefail
nginx -t
mapfile -t services < <(systemctl list-units --type=service --state=running --no-legend 'php*-fpm.service' | awk '{print $1}')
if (("${#services[@]}" == 0)); then
    echo "Warning: no active PHP-FPM service found. Check the web service manually." >&2
else
    for svc in "${services[@]}"; do systemctl restart "$svc"; done
fi
systemctl restart nginx
