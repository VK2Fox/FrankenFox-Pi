#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Run with sudo"; exit 1; }
cd "$(dirname "$(realpath "$0")")"
[[ -f /etc/pistar-release && -f /var/www/dashboard/index.php ]] || { echo "Classic Pi-Star installation required. Not for RC4 or MCP."; exit 1; }
grep -Eq '4\.3\.7' /etc/pistar-release || { echo "RC5 targets classic Pi-Star 4.3.7 only"; exit 1; }
[[ -f /var/www/dashboard/css/pistar-css.php ]] || { echo "Upstream stylesheet missing"; exit 1; }
command -v php >/dev/null
# Check before writes. Use the upstream mount helper and restore original mount state.
wasro=0
findmnt -n -o OPTIONS / | tr ',' '\n' | grep -qx ro && wasro=1 || true
if ((wasro)); then mount -o remount,rw /; fi
trap 'sync; if ((wasro)); then mount -o remount,ro /; fi' EXIT
backup=/var/lib/frankenfox-rc5
install -d -m 0700 "$backup"
# Use a managed CSS include, not a replacement for upstream PHP or authentication.
python3 - "$backup" <<'PY'
import pathlib,sys,shutil,re
root=pathlib.Path('/var/www/dashboard')
backup=pathlib.Path(sys.argv[1])
targets=[p for p in root.rglob('pistar-css.php') if p.is_file() and not p.is_symlink() and '.git' not in p.parts]
if not targets: raise SystemExit('No stylesheets found')
for p in targets:
    original=p.read_text()
    marker='/* FrankenFox RC5 theme */'
    if marker in original: continue
    # A final PHP block emits plain CSS irrespective of upstream PHP closing style.
    # Require a closing PHP tag at the end or literal CSS after the last closing tag.
    if '<?php' not in original or '?>' not in original: raise SystemExit('Unexpected stylesheet structure: '+str(p))
    saved=backup/p.relative_to(root)
    saved.parent.mkdir(parents=True,exist_ok=True)
    if not saved.exists(): shutil.copy2(p,saved)
    # CSS is emitted with a separate PHP file include at the start of the stylesheet,
    # but after upstream headers would be too late. Append in HTML mode after ?>.
    # Ensure the final PHP region is closed before appending.
    if original.rfind('<?')>original.rfind('?>'): original+='\n?>\n'
    p.write_text(original+'\n'+marker+'\n'+pathlib.Path('frankenfox.css').read_text()+'\n')
PY
# Validate all patched PHP; restore backups on lint failure.
if ! find /var/www/dashboard -name pistar-css.php -type f -print0 | xargs -0 -r -n1 php -l; then
  cp -a "$backup"/. /var/www/dashboard/
  echo "PHP validation failed; restored originals"; exit 1
fi
install -m 0644 frankenfox.css /var/www/dashboard/css/frankenfox-rc5.css
echo "FrankenFox RC5 theme installed. Refresh browser. Original Pi-Star radio and security settings preserved."
echo "After a Pi-Star dashboard update, rerun this installer if the theme is overwritten."
