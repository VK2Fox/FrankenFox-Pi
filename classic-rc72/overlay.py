#!/usr/bin/env python3
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

CSS=(Path(__file__).resolve().parent/"wifi.css").read_bytes().strip()
BEGIN=b"/* FrankenFox RC7.2 Wi-Fi begin */"
END=b"/* FrankenFox RC7.2 Wi-Fi end */"
BLOCK=b"\n"+BEGIN+b"\n"+CSS+b"\n"+END+b"\n"
def sha(data):return hashlib.sha256(data).hexdigest()
def patch(data,php):
    if BEGIN in data or END in data:
        if data.endswith(BLOCK) and data.count(BEGIN)==data.count(END)==1:return data
        raise ValueError("Unrecognised existing RC7.2 block")
    if not all(t in data for t in (b".infobox",b".intheader",b".network")):raise ValueError("Unexpected Wi-Fi stylesheet")
    if php and (b"<?php" not in data or data.rfind(b"<?")>data.rfind(b"?>")):raise ValueError("Wi-Fi PHP stylesheet does not end in CSS/HTML mode")
    return data+BLOCK
def replace(path,data):
    fd,name=tempfile.mkstemp(prefix=".ff72-",dir=path.parent);tmp=Path(name)
    try:
        with os.fdopen(fd,"wb") as handle:handle.write(data);handle.flush();os.fsync(handle.fileno())
        st=path.stat();os.chown(tmp,st.st_uid,st.st_gid);shutil.copystat(path,tmp);os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()
def lint(data):
    with tempfile.NamedTemporaryFile(suffix=".php") as f:
        f.write(data);f.flush();subprocess.run(["php","-l",f.name],check=True,stdout=subprocess.DEVNULL)
def run(root,backup,action,check=lint):
    root=root.resolve();plans=[]
    for rel in (Path("admin/wifi/styles.php"),Path("admin/wifi/styles.css")):
        path=root/rel
        if not path.is_file():continue
        if path.is_symlink() or path.resolve()!=path:raise RuntimeError("Unexpected Wi-Fi stylesheet symlink")
        prev=path.read_bytes();saved=backup/rel;digest=saved.with_name(saved.name+".sha256")
        if action=="install":current=patch(prev,path.suffix==".php")
        else:
            if BEGIN not in prev:continue
            if not saved.is_file() or not digest.is_file() or digest.read_text().strip()!=sha(prev):raise RuntimeError("Wi-Fi stylesheet changed since install; rollback cancelled")
            current=saved.read_bytes()
        if current==prev:continue
        if path.suffix==".php":check(current)
        plans.append((path,prev,current,saved,digest))
    if not (root/"admin/wifi/styles.php").is_file() and not (root/"admin/wifi/styles.css").is_file():raise RuntimeError("Native Wi-Fi stylesheet not found")
    if action=="install":
        for path,prev,current,saved,digest in plans:
            saved.parent.mkdir(parents=True,exist_ok=True);saved.write_bytes(prev);digest.write_text(sha(current)+"\n")
    done=[]
    try:
        for path,prev,current,saved,digest in plans:
            replace(path,current);done.append((path,prev))
    except BaseException:
        for path,prev in reversed(done):replace(path,prev)
        raise
    print(f"RC7.2 {action}: {len(done)} Wi-Fi stylesheets changed.")
if __name__=="__main__":
    if os.geteuid()!=0 or len(sys.argv)!=2 or sys.argv[1] not in ("install","rollback"):raise SystemExit("Use sudo bash install.sh or rollback.sh")
    run(Path("/var/www/dashboard"),Path("/var/lib/frankenfox-rc72"),sys.argv[1])
