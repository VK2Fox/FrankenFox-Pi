#!/usr/bin/env python3
"""Insert branding assets only into real HTML heads; retain original program text."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ASSETS={
  Path("css/frankenfox-rc71.svg"):(HERE/"frankenfox.svg").read_bytes(),
  Path("css/frankenfox-rc71.css"):(HERE/"branding.css").read_bytes(),
  Path("frankenfox-rc71.js"):(HERE/"branding.js").read_bytes()
}
def sha(data):return hashlib.sha256(data).hexdigest()
MARKER=b"<!-- FrankenFox RC7.1 branding -->"
LINK=(MARKER+b'\n<link rel="stylesheet" href="/css/frankenfox-rc71.css?v='+sha(ASSETS[Path("css/frankenfox-rc71.css")])[:12].encode()+b'" />\n'
      b'<script defer="defer" src="/frankenfox-rc71.js?v='+sha(ASSETS[Path("frankenfox-rc71.js")])[:12].encode()+b'"></script>\n')
# PHP tokenizer distinguishes real literal markup from PHP strings and comments.
TOKENIZER=r"""
$data=stream_get_contents(STDIN); $offset=0; $heads=[]; $body=false;
foreach(token_get_all($data) as $token) {
  $text=is_array($token)?$token[1]:$token;
  if(is_array($token)&&$token[0]===T_INLINE_HTML) {
    if(preg_match('/<body(?:\s|>)/i',$text)) $body=true;
    preg_match_all('/<\/head\s*>/i',$text,$m,PREG_OFFSET_CAPTURE);
    foreach($m[0] as $match) $heads[]=$offset+$match[1];
  }
  $offset+=strlen($text);
}
echo json_encode($body?$heads:[]);
"""
def head_offsets(data):
    return json.loads(subprocess.run(["php","-r",TOKENIZER],input=data,stdout=subprocess.PIPE,check=True).stdout)
def patch(data, locate=head_offsets):
    if MARKER in data:
        if LINK not in data:raise ValueError("Unrecognised previous RC7.1 markup")
        return data
    offsets=locate(data)
    if not offsets:return None
    if len(offsets)!=1:raise ValueError("Multiple literal HTML heads")
    pos=offsets[0]
    return data[:pos]+LINK+data[pos:]

def atomic(path,data):
    fd,name=tempfile.mkstemp(prefix=".ff71-",dir=path.parent);tmp=Path(name)
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        if path.exists():
            st=path.stat();os.chown(tmp,st.st_uid,st.st_gid);shutil.copystat(path,tmp)
        else:tmp.chmod(0o644)
        os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()
def lint(data):
    with tempfile.NamedTemporaryFile(suffix=".php") as f:
        f.write(data);f.flush()
        subprocess.run(["php","-l",f.name],check=True,stdout=subprocess.DEVNULL)
def run(root,backup,action,check=lint,locate=head_offsets):
    root=root.resolve()
    main=root/"index.php"
    if not main.is_file() or not (root/"css").is_dir():raise RuntimeError("Classic dashboard root missing")
    if action=="install" and b"<!-- FrankenFox RC6.1 -->" not in main.read_bytes():raise RuntimeError("Install RC6.1 or RC7 first")
    # Full document templates across the dashboard and nested admin/expert pages.
    # Only literal HTML heads are modified; partials, language files and APIs are skipped.
    plans=[];seen=set()
    for entry in sorted(root.rglob("*.php")):
        if ".git" in entry.parts or not entry.is_file():continue
        path=entry.resolve()
        if root not in path.parents or path in seen:continue
        seen.add(path)
        previous=path.read_bytes()
        if MARKER not in previous and (b"</head" not in previous.lower() or b"<body" not in previous.lower()):continue
        saved=backup/path.relative_to(root);digest=saved.with_name(saved.name+".sha256")
        if action=="install":
            current=patch(previous,locate)
            if current is None or current==previous:continue
        else:
            if MARKER not in previous:continue
            if not saved.is_file() or not digest.is_file() or digest.read_text().strip()!=sha(previous):raise RuntimeError(f"Modified since installation: {path}; rollback cancelled")
            current=saved.read_bytes()
        check(current);plans.append((path,previous,current,saved,digest))
    if action=="install" and MARKER not in main.read_bytes() and not any(path==main.resolve() for path,*_ in plans):raise RuntimeError("No compatible public HTML page")
    for rel,data in ASSETS.items():
        p=root/rel
        if p.is_symlink() or p.parent.is_symlink():raise RuntimeError("Unexpected asset symlink")
        if action=="install" and p.exists() and p.read_bytes()!=data:raise RuntimeError(f"Asset conflict: {p}")
    if action=="install":
        for path,previous,current,saved,digest in plans:
            saved.parent.mkdir(parents=True,exist_ok=True);saved.write_bytes(previous);digest.write_text(sha(current)+"\n")
    created=[];changed=[]
    try:
        if action=="install":
            for rel,data in ASSETS.items():
                p=root/rel
                if not p.exists():atomic(p,data);created.append(p)
        for path,previous,current,saved,digest in plans:
            atomic(path,current);changed.append((path,previous))
    except BaseException:
        for path,previous in reversed(changed):atomic(path,previous)
        for p in created:p.unlink()
        raise
    if action=="rollback":
        for rel,data in ASSETS.items():
            p=root/rel
            if p.is_file() and p.read_bytes()==data:p.unlink()
    print(f"RC7.1 {action}: {len(changed)} complete page template(s) changed.")
    for path,_ in changed:print("  "+str(path.relative_to(root)))
if __name__=="__main__":
    if len(sys.argv)!=2 or sys.argv[1] not in ("install","rollback") or os.geteuid()!=0:raise SystemExit("Use sudo bash install.sh or rollback.sh")
    run(Path("/var/www/dashboard"),Path("/var/lib/frankenfox-rc71"),sys.argv[1])
