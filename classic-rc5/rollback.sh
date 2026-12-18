#!/bin/bash
set -euo pipefail
[[ $EUID == 0 && -d /var/lib/frankenfox-rc5 && -f /etc/pistar-release ]] || exit 1
wasro=0
findmnt -n -o OPTIONS / | tr ',' '\n' | grep -qx ro && wasro=1 || true
if ((wasro)); then mount -o remount,rw /; fi
trap 'sync; if ((wasro)); then mount -o remount,ro /; fi' EXIT
# Remove only our appended block, preserving upstream edits since installation.
python3 - <<'PY'
from pathlib import Path
for p in Path('/var/www/dashboard').rglob('pistar-css.php'):
    if p.is_symlink(): continue
    text=p.read_text()
    marker='/* FrankenFox RC5 theme */'
    if marker in text: p.write_text(text.split(marker,1)[0])
PY
rm -f /var/www/dashboard/css/frankenfox-rc5.css
echo "FrankenFox theme removed."
