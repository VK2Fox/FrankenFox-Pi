#!/usr/bin/env python3
"""Install/restore the presentation-only RC6 block, with preflight and backups."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OLD = b"/* FrankenFox RC5 theme */"
BEGIN = b"/* FrankenFox RC6 begin */"
END = b"/* FrankenFox RC6 end */"
CSS = (HERE / "frankenfox.css").read_bytes().strip()
OLD_CSS = (HERE / "rc5.css").read_bytes().strip()
BLOCK = b"\n" + BEGIN + b"\n" + CSS + b"\n" + END + b"\n"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def patch(original):
    if BEGIN in original or END in original:
        if original.endswith(BLOCK) and original.count(BEGIN) == original.count(END) == 1:
            return original
        raise ValueError("Unrecognised RC6 block; refusing to overwrite")
    if OLD in original:
        prefix, tail = original.split(OLD, 1)
        if tail.strip() != OLD_CSS:
            raise ValueError("RC5 block was edited; refusing to discard custom CSS")
        original = prefix
    if b"<?php" not in original or b"?>" not in original:
        raise ValueError("Unexpected PHP stylesheet layout")
    if original.rfind(b"<?") > original.rfind(b"?>"):
        original += b"\n?>\n"
    return original + BLOCK


def replace(path, data):
    # Atomic write, original owner and permissions preserved.
    fd, name = tempfile.mkstemp(prefix=".ff-theme-", dir=path.parent)
    temp = Path(name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        stat = path.stat()
        os.chown(temp, stat.st_uid, stat.st_gid)
        shutil.copystat(path, temp)
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()


def php_lint(data):
    with tempfile.NamedTemporaryFile(suffix=".php") as f:
        f.write(data)
        f.flush()
        subprocess.run(["php", "-l", f.name], check=True, stdout=subprocess.DEVNULL)


def run(root, backup, action, lint=php_lint):
    paths = sorted(p for p in root.rglob("pistar-css.php")
                   if p.is_file() and not p.is_symlink() and ".git" not in p.parts)
    if not paths:
        raise RuntimeError("No compatible stylesheets found")
    plans = []
    for path in paths:
        previous = path.read_bytes()
        saved = backup / path.relative_to(root)
        digest = saved.with_name(saved.name + ".installed-sha256")
        if action == "install":
            current = patch(previous)
            if previous == current:
                continue
        else:
            if BEGIN not in previous:
                continue
            if not saved.is_file() or not digest.is_file() or digest.read_text().strip() != sha(previous):
                raise RuntimeError(f"{path}: changed since install; rollback cancelled to preserve local edits")
            current = saved.read_bytes()
        lint(current)
        plans.append((path, previous, current, saved, digest))
    # All targets linted before writing anything.
    if action == "install":
        for path, previous, current, saved, digest in plans:
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_bytes(previous)
            digest.write_text(sha(current) + "\n")
    changed = []
    try:
        for path, previous, current, saved, digest in plans:
            replace(path, current)
            changed.append((path, previous))
    except BaseException:
        for path, previous in reversed(changed):
            replace(path, previous)
        raise
    print(f"RC6 {action}: {len(changed)} stylesheet(s) changed.")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("install", "rollback"):
        raise SystemExit("Usage: theme.py install|rollback")
    if os.geteuid() != 0:
        raise SystemExit("Run as root through install.sh or rollback.sh")
    run(Path("/var/www/dashboard"), Path("/var/lib/frankenfox-rc6"), sys.argv[1])
