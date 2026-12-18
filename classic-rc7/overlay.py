#!/usr/bin/env python3
"""Install the RC7 read-only front end on an existing RC6.1 dashboard."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ASSETS={
    Path("css/frankenfox-rc7.css"): (HERE/"frankenfox.css").read_bytes(),
    Path("frankenfox-rc7.js"): (HERE/"dashboard.js").read_bytes(),
    Path("frankenfox-rc7-health.php"): (HERE/"health.php").read_bytes(),
}
MARKER=b"<!-- FrankenFox RC7 -->"
def sha(data): return hashlib.sha256(data).hexdigest()
CSS_HASH=sha(ASSETS[Path("css/frankenfox-rc7.css")])[:12].encode()
JS_HASH=sha(ASSETS[Path("frankenfox-rc7.js")])[:12].encode()
LINK=MARKER+b'\n<link rel="stylesheet" type="text/css" href="/css/frankenfox-rc7.css?v='+CSS_HASH+b'" />\n<script defer="defer" src="/frankenfox-rc7.js?v='+JS_HASH+b'"></script>\n'
HEAD=re.compile(rb'</head\s*>',re.I)
def patch(data):
    if MARKER in data:
        if LINK not in data: raise ValueError("Unexpected RC7 markup")
        return data
    if b"<!-- FrankenFox RC6.1 -->" not in data or b'ff-hamhub-header' not in data or len(HEAD.findall(data))!=1:
        raise ValueError("Compatible RC6.1 full page required")
    return HEAD.sub(lambda m: LINK+m.group(),data,count=1)

def atomic(path,data):
    fd,name=tempfile.mkstemp(prefix=".ff7-",dir=path.parent)
    tmp=Path(name)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        if path.exists():
            st=path.stat(); os.chown(tmp,st.st_uid,st.st_gid); shutil.copystat(path,tmp)
        else: tmp.chmod(0o644)
        os.replace(tmp,path)
    finally:
        if tmp.exists(): tmp.unlink()

def lint(data):
    with tempfile.NamedTemporaryFile(suffix=".php") as f:
        f.write(data); f.flush()
        subprocess.run(["php","-l",f.name],check=True,stdout=subprocess.DEVNULL)

def run(root,backup,action,check=lint):
    root=root.resolve()
    if not (root/"index.php").is_file() or not (root/"css").is_dir(): raise RuntimeError("Classic dashboard missing")
    plans=[]; seen=set()
    for entry in (root/"index.php",root/"admin/index.php",root/"admin/configure.php"):
        if not entry.is_file(): continue
        path=entry.resolve()
        if root not in path.parents: raise RuntimeError("Page outside document root")
        if path in seen: continue
        seen.add(path)
        previous=path.read_bytes()
        if entry!=root/"index.php" and b"<!-- FrankenFox RC6.1 -->" not in previous: continue
        saved=backup/path.relative_to(root)
        digest=saved.with_name(saved.name+".sha256")
        if action=="install":
            current=patch(previous)
        else:
            if MARKER not in previous: continue
            if not saved.is_file() or not digest.is_file() or digest.read_text().strip()!=sha(previous):
                raise RuntimeError(f"Page modified since install: {path}; rollback cancelled")
            current=saved.read_bytes()
        if previous!=current:
            check(current); plans.append((path,previous,current,saved,digest))
    # Preflight all assets before writing anything.
    for rel,data in ASSETS.items():
        path=root/rel
        if path.is_symlink() or path.parent.is_symlink(): raise RuntimeError("Unexpected asset symlink")
        if action=="install" and path.exists() and path.read_bytes()!=data: raise RuntimeError(f"Asset conflict: {path}")
        if action=="install" and rel.suffix==".php": check(data)
    if action=="install":
        for path,previous,current,saved,digest in plans:
            saved.parent.mkdir(parents=True,exist_ok=True)
            saved.write_bytes(previous); digest.write_text(sha(current)+"\n")
    created=[]; changed=[]
    try:
        if action=="install":
            for rel,data in ASSETS.items():
                p=root/rel
                if not p.exists(): atomic(p,data);created.append(p)
        for path,previous,current,saved,digest in plans:
            atomic(path,current);changed.append((path,previous))
    except BaseException:
        for path,previous in reversed(changed): atomic(path,previous)
        for p in created: p.unlink()
        raise
    if action=="install":
        if LINK not in (root/"index.php").read_bytes(): raise RuntimeError("Public dashboard RC7 link missing")
    else:
        # Remove only our exact assets; leave locally edited assets intact.
        for rel,data in ASSETS.items():
            p=root/rel
            if p.is_file() and p.read_bytes()==data: p.unlink()
    print(f"RC7 {action}: {len(changed)} page(s) changed.")

if __name__=="__main__":
    if len(sys.argv)!=2 or sys.argv[1] not in ("install","rollback") or os.geteuid()!=0: raise SystemExit("Use sudo bash install.sh or rollback.sh")
    run(Path("/var/www/dashboard"),Path("/var/lib/frankenfox-rc7"),sys.argv[1])
