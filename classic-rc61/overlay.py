#!/usr/bin/env python3
"""Direct stylesheet link + presentational brand, preserving PHP application logic."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ASSET = Path("css/frankenfox-rc61.css")
CSS = (HERE / "frankenfox.css").read_bytes()
TOKEN = hashlib.sha256(CSS).hexdigest()[:12].encode()
MARKER = b"<!-- FrankenFox RC6.1 -->"
LINK = MARKER + b'\n<link rel="stylesheet" type="text/css" href="/css/frankenfox-rc61.css?v=' + TOKEN + b'" />\n'
BRAND = (b'<div class="ff-hamhub-brand"><span class="ff-hamhub-mark" aria-hidden="true">FF</span>'
         b'<div><strong>FrankenFox-Pi</strong><small>VK2FOX Hamhub &middot; Digital voice hotspot</small></div></div>\n')
HEADER = re.compile(rb'(<div\s+class=["\'])header(["\'][^>]*>)', re.I)
HEAD = re.compile(rb'</head\s*>', re.I)


def patch(data):
    if MARKER in data:
        if LINK not in data or BRAND not in data:
            raise ValueError("Unexpected existing RC6.1 markup")
        return data
    if len(HEAD.findall(data)) != 1 or len(HEADER.findall(data)) != 1:
        raise ValueError("Expected one literal head and header in classic dashboard")
    extra = b""
    if not re.search(rb'<meta\b[^>]*name=["\']viewport["\']', data, re.I):
        extra = b'<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
    data = HEAD.sub(lambda m: extra + LINK + m.group(), data, count=1)
    return HEADER.sub(lambda m: m.group(1)+b"header ff-hamhub-header"+m.group(2)+b"\n"+BRAND, data, count=1)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, data):
    fd, name = tempfile.mkstemp(prefix=".ff61-", dir=path.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if path.exists():
            st = path.stat()
            os.chown(tmp, st.st_uid, st.st_gid)
            shutil.copystat(path, tmp)
        else:
            tmp.chmod(0o644)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def lint(data):
    with tempfile.NamedTemporaryFile(suffix=".php") as f:
        f.write(data)
        f.flush()
        subprocess.run(["php", "-l", f.name], check=True, stdout=subprocess.DEVNULL)


def candidates(root):
    # Target complete document entrypoints only, not AJAX/API endpoints or config includes.
    source = [root/"index.php"]
    admin = root/"admin"
    if admin.is_dir():
        source.extend(sorted(admin.glob("*.php")))
    seen = set()
    for entry in source:
        if not entry.is_file():
            continue
        path = entry.resolve()
        if root not in path.parents:
            raise RuntimeError("Dashboard entrypoint points outside document root")
        if path in seen:
            continue
        seen.add(path)
        data = path.read_bytes()
        if entry == root/"index.php" or (HEAD.search(data) and (HEADER.search(data) or MARKER in data)):
            yield path, data


def run(root, backup, action, check=lint):
    root = root.resolve()
    asset = root/ASSET
    if asset.is_symlink() or asset.parent.is_symlink():
        raise RuntimeError("Unexpected stylesheet symlink")
    if not asset.parent.is_dir() or not (root/"index.php").is_file():
        raise RuntimeError("Classic dashboard document root missing")
    plans = []
    for path, previous in candidates(root):
        saved = backup/path.relative_to(root)
        checksum = saved.with_name(saved.name+".sha256")
        if action == "install":
            current = patch(previous)
            if current == previous:
                continue
        else:
            if MARKER not in previous:
                continue
            if not saved.is_file() or not checksum.is_file() or checksum.read_text().strip() != digest(previous):
                raise RuntimeError(f"Modified since install: {path}; no rollback writes made")
            current = saved.read_bytes()
        check(current)
        plans.append((path, previous, current, saved, checksum))
    if action == "install":
        if asset.exists() and asset.read_bytes() != CSS:
            raise RuntimeError("Existing RC6.1 asset differs; refusing to overwrite")
        for path, previous, current, saved, checksum in plans:
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_bytes(previous)
            checksum.write_text(digest(current)+"\n")
        created = not asset.exists()
        if created:
            atomic(asset, CSS)
    else:
        created = False
    changed = []
    try:
        for path, previous, current, saved, checksum in plans:
            atomic(path, current)
            changed.append((path, previous))
    except BaseException:
        for path, previous in reversed(changed):
            atomic(path, previous)
        if created:
            asset.unlink()
        raise
    # Leave the unreferenced, harmless static asset after rollback to avoid breaking cached pages.
    print(f"RC6.1 {action}: {len(changed)} page(s) changed.")
    if action == "install":
        if LINK not in (root/"index.php").read_bytes() or asset.read_bytes()!=CSS:
            raise RuntimeError("Dashboard link or static stylesheet verification failed")
        print("Public dashboard contains the direct RC6.1 stylesheet link:", ASSET)


if __name__ == "__main__":
    if len(sys.argv)!=2 or sys.argv[1] not in ("install","rollback") or os.geteuid()!=0:
        raise SystemExit("Use sudo bash install.sh or rollback.sh")
    run(Path("/var/www/dashboard"), Path("/var/lib/frankenfox-rc61"), sys.argv[1])
