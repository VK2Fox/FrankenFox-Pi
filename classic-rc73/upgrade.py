#!/usr/bin/env python3
"""Cumulative RC7.3 transaction. Rollback restores changed files only."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import voice

HERE=Path(__file__).resolve().parent
WEB=Path("/var/www/dashboard")
CONFIG=Path("/etc/p25gateway")
STATE=Path("/var/lib/frankenfox-rc73")
PHASES=[("classic-rc61","overlay.py"),("classic-rc7","overlay.py"),("classic-rc71","overlay.py"),("classic-rc72","overlay.py")]
MARKER=b"<!-- FrankenFox RC7.3 refresh -->"
ASSETS={Path("css/frankenfox-rc73.css"):(HERE/"refresh.css").read_bytes(),Path("frankenfox-rc73.js"):(HERE/"refresh.js").read_bytes()}
def sha(data):return hashlib.sha256(data).hexdigest()
LINK=MARKER+b'\n<link rel="stylesheet" href="/css/frankenfox-rc73.css?v='+sha(ASSETS[Path("css/frankenfox-rc73.css")])[:12].encode()+b'" />\n<script defer="defer" src="/frankenfox-rc73.js?v='+sha(ASSETS[Path("frankenfox-rc73.js")])[:12].encode()+b'"></script>\n'
def load(name,filename):
    spec=importlib.util.spec_from_file_location(name,HERE/"components"/name/filename)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def snapshot(path):
    if path.is_symlink():raise RuntimeError(f"Refusing unexpected symlink: {path}")
    if not path.exists():return None
    st=path.stat();return (path.read_bytes(),st.st_mode&0o7777,st.st_uid,st.st_gid)
def atomic(path,data,mode=0o644,uid=None,gid=None):
    if uid is None:uid=os.geteuid()
    if gid is None:gid=os.getegid()
    fd,name=tempfile.mkstemp(prefix=".ff73-",dir=path.parent);tmp=Path(name)
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.chown(tmp,uid,gid);tmp.chmod(mode);os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()
def put(path,data):
    old=snapshot(path)
    if old and old[0]==data:return
    atomic(path,data,*(old[1:] if old else (0o644,os.geteuid(),os.getegid())))
def restore(path,value):
    if value is None:
        if path.exists():path.unlink()
    else:atomic(path,*value)
def path_set(web,config):
    root=web.resolve();paths={p.resolve() for p in root.rglob("*.php") if p.is_file() and ".git" not in p.parts and root in p.resolve().parents}
    paths.update(root/p for p in (Path("css/frankenfox-rc61.css"),Path("css/frankenfox-rc7.css"),Path("frankenfox-rc7.js"),Path("frankenfox-rc7-health.php"),Path("css/frankenfox-rc71.svg"),Path("css/frankenfox-rc71.css"),Path("frankenfox-rc71.js"),Path("admin/wifi/styles.css"),*ASSETS.keys()))
    paths.add(config)
    paths.update(voice.DEFAULT/name for name in voice.FILES)
    return sorted(paths,key=str)
def apply_refresh(web,tokenizer):
    for rel,data in ASSETS.items():
        p=web/rel
        if p.exists() and p.read_bytes()!=data:raise RuntimeError(f"RC7.3 asset conflict: {p}")
        put(p,data)
    seen=set()
    for entry in (web/"index.php",web/"admin/index.php"):
        if not entry.is_file():continue
        path=entry.resolve()
        if web.resolve() not in path.parents or path in seen:continue
        seen.add(path);data=path.read_bytes()
        if MARKER in data:
            if LINK not in data:raise RuntimeError("Unrecognised RC7.3 refresh markup")
            continue
        offsets=tokenizer.head_offsets(data)
        if len(offsets)!=1:raise RuntimeError("Expected one literal HTML head: "+str(path))
        pos=offsets[0];new=data[:pos]+LINK+data[pos:];tokenizer.lint(new);put(path,new)
def update_voice(config):
    if not config.is_file():print("P25 configuration absent; skipped.");return
    original=config.read_bytes();s=voice.settings(original)
    lang=s.get("Language","en_GB");directory=Path(s.get("Directory","") or str(voice.DEFAULT))
    if not voice.valid_pair(directory,lang,voice.readable_by_mmdvm):
        lang="en_GB";directory=voice.DEFAULT
        if not voice.valid_pair(directory,lang,voice.readable_by_mmdvm):
            try:
                files=voice.fetch_pair()
                directory.mkdir(parents=True,exist_ok=True)
                for name,data in files.items():put(directory/name,data)
            except (OSError,ValueError) as e:print("WARNING: unable to obtain verified P25 audio:",e)
    enabled=voice.valid_pair(directory,lang,voice.readable_by_mmdvm)
    if not enabled:lang="en_GB";directory=voice.DEFAULT
    put(config,voice.rewrite(original,enabled,lang,directory))
    print("P25 voice announcements "+("enabled with validated audio." if enabled else "disabled safely; audio unavailable."))
def install():
    originals={p:snapshot(p) for p in path_set(WEB,CONFIG)}
    stage=STATE/("install-"+str(time.time_ns()));stage.mkdir(mode=0o700)
    try:
        modules={}
        for name,filename in PHASES:
            mod=load(name,filename);modules[name]=mod
            backup=stage/name;backup.mkdir(mode=0o700)
            mod.run(WEB,backup,"install")
        apply_refresh(WEB,modules["classic-rc71"])
        update_voice(CONFIG)
        records=[]
        for p,old in originals.items():
            new=snapshot(p)
            if new==old:continue
            n=len(records)
            item={"path":str(p),"before":None,"after":sha(new[0]) if new else None}
            if old:
                filename=str(n)+".before";(stage/filename).write_bytes(old[0]);item["before"]=[filename,*old[1:]]
            records.append(item)
        (stage/"manifest.json").write_text(json.dumps(records,indent=2))
        if records:(STATE/"latest").write_text(stage.name)
        print(f"RC7.3 cumulative installation: {len(records)} files changed.")
    except BaseException:
        for p,old in reversed(list(originals.items())):
            if snapshot(p)!=old:restore(p,old)
        raise
def rollback():
    stage=STATE/(STATE/"latest").read_text().strip()
    records=json.loads((stage/"manifest.json").read_text())
    for item in records:
        p=Path(item["path"]);cur=snapshot(p)
        if (sha(cur[0]) if cur else None)!=item["after"]:raise RuntimeError(f"Changed since RC7.3 install: {p}; rollback cancelled")
    for item in reversed(records):
        prior=item["before"]
        restore(Path(item["path"]),None if prior is None else ((stage/prior[0]).read_bytes(),*prior[1:]))
    (STATE/"latest").unlink()
    print("Restored previous dashboard and P25 configuration.")
if __name__=="__main__":
    if os.geteuid()!=0 or len(sys.argv)!=2 or sys.argv[1] not in ("install","rollback"):raise SystemExit("Use sudo bash install.sh or rollback.sh")
    STATE.mkdir(mode=0o700,exist_ok=True)
    (install if sys.argv[1]=="install" else rollback)()
