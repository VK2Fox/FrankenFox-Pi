"""P25 voice configuration, with verified upstream assets and fail-safe disabled state."""
import hashlib
import re
from pathlib import Path
import urllib.request
import subprocess
PIN="0e549af0ff32ce2ca5c3f8ab499e75ee1f853241"
URL="https://raw.githubusercontent.com/g4klx/P25Clients/"+PIN+"/P25Gateway/Audio/"
FILES={"en_GB.indx":"51356afb1df53d3b4b33edfe094b7fad5a75ddd028ee72b9041b12734655f891","en_GB.imbe":"66da7511af729b54b0838d88431672fdd43b3bf26a98d5bd5000303d7e93d4c1"}
DEFAULT=Path("/usr/local/etc/P25_Audio")
SECTION=re.compile(rb'(?m)^\[Voice\][ \t]*\r?\n')
NEXT=re.compile(rb'(?m)^\[[^\r\n]+\][ \t]*\r?$')
def section(data):
    matches=list(SECTION.finditer(data))
    if len(matches)>1:raise ValueError("Duplicate [Voice] sections; manual correction required")
    if not matches:return None,b""
    m=matches[0];n=NEXT.search(data,m.end())
    return (m.start(),n.start() if n else len(data)),data[m.end():n.start() if n else len(data)]
def settings(data):
    _,body=section(data)
    return {m.group(1).decode():m.group(2).strip().decode(errors="replace") for m in re.finditer(rb'(?m)^\s*(Enabled|Language|Directory)\s*=([^\r\n]*)',body)}
def rewrite(data,enabled,language,directory):
    span,body=section(data)
    kept=re.sub(rb'(?m)^[ \t]*(?:Enabled|Language|Directory)[ \t]*=[^\r\n]*(?:\r?\n|$)',b'',body)
    replacement=b"[Voice]\nEnabled="+(b"1" if enabled else b"0")+b"\nLanguage="+language.encode()+b"\nDirectory="+str(directory).encode()+b"\n"+kept
    if span:return data[:span[0]]+replacement+data[span[1]:]
    return data.rstrip(b"\r\n")+b"\n\n"+replacement
def valid_pair(directory,language,readable=None):
    if not directory.is_absolute() or not re.fullmatch(r'[A-Za-z0-9_-]+',language):return False
    idx=directory/(language+".indx");audio=directory/(language+".imbe")
    try:
        if readable and not all(readable(p) for p in (idx,audio)):return False
        size=audio.stat().st_size
        if size<=0 or size%11:return False
        entries={}
        for line in idx.read_text().splitlines():
            parts=line.split()
            if len(parts)!=3:return False
            key,start,length=parts;start=int(start);length=int(length)
            if start<0 or length<=0 or (start+length)*11>size:return False
            entries[key]=True
        return all(str(i) in entries for i in range(10)) and "notlinked" in entries and ("linkedto" in entries or "linked" in entries)
    except (OSError,ValueError,UnicodeError):return False
def fetch_pair():
    data={}
    for name,digest in FILES.items():
        with urllib.request.urlopen(URL+name,timeout=15) as response:raw=response.read(1024*1024)
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError("Voice asset checksum mismatch: "+name)
        data[name]=raw
    return data
def readable_by_mmdvm(path):
    return subprocess.run(["runuser","-u","mmdvm","--","test","-r",str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
