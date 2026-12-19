"""Narrow data management operations for the native web configurator."""
import configparser, gzip, grp, ipaddress, json, os, re, subprocess, tempfile, urllib.request
from pathlib import Path
ROOT=Path("/etc/frankenfox")
STATE=Path("/var/lib/frankenfox-radio")
HOSTS=STATE/"P25Gateway/P25Hosts.json"
def atomic(path,data,mode):
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".ff-")
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.chown(tmp,0,grp.getgrnam("mmdvm").gr_gid);os.chmod(tmp,mode);os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def stopped():
    if (ROOT/"radio-enabled").exists() or subprocess.run(["systemctl","is-active","--quiet","frankenfox-mmdvm.service","frankenfox-gateway@P25Gateway.service"],capture_output=True).returncode==0:
        raise ValueError("Stop radio before changing data or talkgroups.")
def read_json(path):
    return json.loads(path.read_text())
def valid_host(x):
    return isinstance(x,str) and bool(re.fullmatch(r"[A-Za-z0-9_.:-]{1,253}",x))
def validate(data):
    if not isinstance(data,dict) or not isinstance(data.get("reflectors"),list):raise ValueError("Invalid reflector directory")
    result=[]
    for row in data["reflectors"]:
        if not isinstance(row,dict):continue
        tg=row.get("designator");port=row.get("port");v4=row.get("ipv4");v6=row.get("ipv6")
        if type(tg) is not int or not 1<=tg<=65535 or type(port) is not int or not 1<=port<=65535:continue
        if not (valid_host(v4) or valid_host(v6)):continue
        result.append(dict(designator=tg,port=port,ipv4=v4 if valid_host(v4) else None,ipv6=v6 if valid_host(v6) else None))
    if not result:raise ValueError("No valid reflector entries")
    return {"reflectors":result}
def convert(text):
    rows=[]
    for line in text.splitlines():
        fields=line.split()
        if len(fields)<3 or not fields[0].isdigit() or not fields[2].isdigit():continue
        tg,host,port=fields[:3]
        try:v6=ipaddress.ip_address(host).version==6
        except ValueError:v6=False
        rows.append(dict(designator=int(tg),port=int(port),ipv4=None if v6 else host,ipv6=host if v6 else None))
    return validate({"reflectors":rows})
def download(url,limit,agent="FrankenFox-Pi"):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":agent}),timeout=18) as r:
        raw=r.read(limit+1)
    if len(raw)>limit:raise ValueError("Directory exceeds size limit")
    return raw
def refresh():
    stopped()
    try:
        d=validate(json.loads(download("https://hostfiles.refcheck.radio/P25Hosts.json",16*1024*1024,"P25Gateway - G4KLX")))
        source="RefCheck"
    except (OSError,ValueError):
        d=convert(download("https://www.pistar.uk/downloads/P25_Hosts.txt",4*1024*1024).decode())
        source="Pi-Star fallback"
    atomic(HOSTS,json.dumps(d).encode(),0o664)
    return f"Downloaded {len(d['reflectors'])} P25 entries from {source}."
def directory():
    try:d=validate(read_json(HOSTS))["reflectors"]
    except (OSError,ValueError):d=[]
    c=configparser.ConfigParser(interpolation=None,strict=False);c.read(ROOT/"P25Gateway.ini")
    return {"directory":[{"tg":r["designator"],"host":r["ipv4"] or r["ipv6"]} for r in d],"static":c.get("Network","Static",fallback="")}
def set_static(value):
    stopped()
    if not isinstance(value,str) or len(value)>120 or not re.fullmatch(r"(?:[0-9]{1,5}(?:,[0-9]{1,5})*)?",value):raise ValueError("Use comma-separated TG numbers")
    ids=list(dict.fromkeys(int(x) for x in value.split(",") if x))
    known={x["tg"] for x in directory()["directory"]}
    if len(ids)>16 or any(x not in known or x in (10,20,9999) for x in ids):raise ValueError("Choose up to 16 listed external TGs (not local/reserved TGs)")
    path=ROOT/"P25Gateway.ini"; text=path.read_text(); section=None; out=[]; changed=False
    for line in text.splitlines():
        if line.startswith("["):section=line.strip()
        if section=="[Network]" and re.match(r"^Static\s*=",line):
            if not changed:out.append("Static="+",".join(map(str,ids)));changed=True
        else:out.append(line)
    if not changed:raise ValueError("Missing P25 Network Static setting")
    atomic(path.with_suffix(".ini.pre-talkgroups"),text.encode(),0o640)
    atomic(path,("\n".join(out)+"\n").encode(),0o640)
    return "Saved P25 static talkgroups. Start radio to apply them."
def parse_ids(text):
    ids={}
    for line in text.splitlines():
        f=re.split(r"[,\s]+",line.strip())
        if len(f)<2 or not f[0].isdigit() or not re.fullmatch(r"[A-Z0-9/-]{3,12}",f[1].upper()):continue
        n=int(f[0])
        if 1<=n<=16777215:ids[n]=f[1].upper()
    if len(ids)<100:raise ValueError("ID database missing or invalid")
    return ids
def refresh_ids():
    stopped()
    raw=download("https://www.pistar.uk/downloads/DMRIds.dat.gz",32*1024*1024)
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g:decoded=g.read(100*1024*1024+1)
    if len(decoded)>100*1024*1024:raise ValueError("ID database too large")
    ids=parse_ids(decoded.decode("utf-8","replace"))
    # Native host defaults to comma/tab UserDB format; gateway expects whitespace.
    atomic(STATE/"DMRIds.dat",("".join(f"{i},{c}\n" for i,c in ids.items())).encode(),0o644)
    atomic(STATE/"P25Gateway/DMRIds.dat",("".join(f"{i} {c}\n" for i,c in ids.items())).encode(),0o644)
    return f"Installed {len(ids)} ID-to-callsign entries. Start radio to load lookup tables."
def handle(d):
    a=d.get("action")
    if a=="hosts" and d.get("mode")=="P25":return refresh()
    if a=="p25_static":return set_static(d.get("value"))
    if a=="ids":return refresh_ids()
    raise ValueError("Unknown data action")
