"""Allowlisted settings for the native hotspot; no arbitrary file or shell editor."""
import configparser, hashlib, json, os, re, shutil, subprocess, tempfile, time, uuid, socket
from pathlib import Path
import p25_tools as data
ROOT=data.ROOT
STATE=data.STATE
# (file, section, key, label, kind, default, min, max)
FIELDS={}
def add(group,file,section,rows):
    for key,label,kind,default,lo,hi in rows:
        id=group+"."+key
        FIELDS[id]={"group":group,"file":file+".ini","section":section,"key":key,"label":label,"kind":kind,"default":str(default),"lo":lo,"hi":hi}
def b(k,l,d=0):return (k,l,"bool",d,0,1)
def n(k,l,d,lo,hi):return (k,l,"int",d,lo,hi)
def t(k,l,d="",kind="text"):return (k,l,kind,d,None,None)
add("General","MMDVM-Host","General",[n("Timeout","Transmission timeout (s)",180,1,600),n("RFModeHang","RF mode hang (s)",10,1,120),n("NetModeHang","Network mode hang (s)",3,1,120)])
add("Modem","MMDVM-Host","Modem",[b("TXInvert","TX invert",1),b("RXInvert","RX invert"),b("PTTInvert","PTT invert"),n("TXDelay","TX delay (ms)",100,0,1000),n("DMRDelay","DMR delay",0,0,255),n("RXDCOffset","RX DC offset",0,-127,127),n("TXDCOffset","TX DC offset",0,-127,127),n("RFLevel","RF output level (%)",100,0,100),b("UseCOSAsLockout","COS lockout"),b("Debug","Modem debug")])
add("DMR RF","MMDVM-Host","DMR",[b("SelfOnly","Only own radio ID"),b("EmbeddedLCOnly","Embedded LC only"),b("DumpTAData","Log talker alias",1),b("TalkerAlias","Talker alias"),n("CallHang","Call hang (s)",3,0,60),n("TXHang","TX hang (s)",4,0,60)])
add("DMR network","MMDVM-Host","DMR Network",[b("Slot1","Slot 1",1),b("Slot2","Slot 2",1),n("Jitter","Jitter buffer (ms)",360,0,3600)])
add("DMR master","DMRGateway","DMR Network 1",[b("Enabled","Enable DMR master"),t("Name","Network label","BM"),t("Address","Master hostname or IP","","host"),n("Port","Master port",62031,1,65535),t("Password","Hotspot password (blank preserves)","","secret"),b("Location","Send location",0)])
add("DMR gateway","DMRGateway","General",[n("Timeout","Network timeout (s)",10,1,120),b("RuleTrace","Trace routing rules")])
add("P25 RF","MMDVM-Host","P25",[t("NAC","NAC (hex)","293","nac"),b("SelfOnly","Only own radio ID"),b("SoftId","Soft ID"),n("TXHang","TX hang (s)",5,0,60)])
add("P25 gateway","P25Gateway","Network",[n("RFHangTime","RF link hang (s)",120,1,3600),n("NetHangTime","Network link hang (s)",60,1,3600),n("ReloadTime","Host refresh interval (min)",60,1,1440)])
add("P25 voice","P25Gateway","Voice",[b("Enabled","Voice announcements",1),b("AnnounceStatic","Announce static talkgroups",1)])
add("YSF RF","MMDVM-Host","System Fusion",[b("LowDeviation","Low deviation"),b("SelfOnly","Only own radio ID"),n("TXHang","TX hang (s)",4,0,60)])
add("YSF gateway","YSFGateway","Network",[t("Startup","Startup reflector (name)","","reflector"),n("InactivityTimeout","Inactivity timeout (min)",10,0,1440),b("Reconnect","Reconnect"),b("Revert","Revert to startup")])
add("NXDN RF","MMDVM-Host","NXDN",[n("RAN","RAN",1,0,63),b("SelfOnly","Only own radio ID"),n("TXHang","TX hang (s)",5,0,60)])
add("NXDN gateway","NXDNGateway","Network",[t("Static","Static talkgroups (comma-separated)","","tglist"),n("RFHangTime","RF link hang (s)",120,1,3600),n("NetHangTime","Network link hang (s)",60,1,3600),n("ReloadTime","Host refresh interval (min)",60,1,1440)])
add("NXDN voice","NXDNGateway","Voice",[b("Enabled","Voice announcements"),b("AnnounceStatic","Announce static talkgroups",1)])
add("D-Star RF","MMDVM-Host","D-Star",[t("Module","Module","C","module"),b("SelfOnly","Only own radio ID"),b("AckReply","Acknowledgement",1),n("AckTime","Acknowledgement delay (ms)",750,0,5000),b("AckMessage","Acknowledgement message"),b("ErrorReply","Error reply",1)])
for gw in ("DMRGateway","P25Gateway","YSFGateway","NXDNGateway"):
    add(gw+" location",gw,"Info",[t("Latitude","Latitude","0.0","lat"),t("Longitude","Longitude","0.0","lon"),n("Height","Antenna height (m)",0,-100,10000)])
for gw in ("DMRGateway","YSFGateway","NXDNGateway"):
    add(gw+" information",gw,"Info",[n("Power","Power (W)",1,0,1000),t("Description","Description",""),t("Location" if gw=="DMRGateway" else "Name","Location or node name","")])
# Never allow editing service, paths, remote-control, local transport, enable modes or identity bypass.
def ini(name):
    c=configparser.ConfigParser(interpolation=None,strict=False);c.optionxform=str;c.read(ROOT/name);return c
def fields():
    cache={}
    out=[]
    for id,f in FIELDS.items():
        c=cache.setdefault(f["file"],ini(f["file"]))
        value=c.get(f["section"],f["key"],fallback=f["default"])
        out.append({**{k:v for k,v in f.items() if k not in ("file","key","section")},"id":id,"value":"" if f["kind"]=="secret" else value,"configured":bool(value) if f["kind"]=="secret" else None})
    return out
def validate(f,v):
    if not isinstance(v,str) or len(v)>250 or any(ord(c)<32 or ord(c)>126 for c in v):raise ValueError("Invalid "+f["label"])
    kind=f["kind"]
    if kind in ("int","bool"):
        if not re.fullmatch(r"-?\d{1,8}",v) or not f["lo"]<=int(v)<=f["hi"]:raise ValueError("Out of range: "+f["label"])
        return str(int(v))
    if kind=="nac":
        if not re.fullmatch(r"[A-Fa-f0-9]{3}",v):raise ValueError("NAC must be three hexadecimal digits")
        return v.upper()
    if kind=="module":
        if not re.fullmatch("[A-Z]",v):raise ValueError("Module must be A–Z")
    if kind=="host" and v and not re.fullmatch(r"[A-Za-z0-9.:-]{1,253}",v):raise ValueError("Invalid master host")
    if kind in ("lat","lon"):
        if not re.fullmatch(r"-?\d{1,3}(?:\.\d{1,6})?",v) or abs(float(v))>(90 if kind=="lat" else 180):raise ValueError("Invalid coordinate")
    if kind=="tglist" and (not re.fullmatch(r"(?:\d{1,5}(?:,\d{1,5})*)?",v) or any(not 1<=int(x)<=65535 for x in v.split(",") if x)):raise ValueError("Invalid NXDN TG list")
    if kind=="reflector" and not re.fullmatch(r"[A-Za-z0-9 _./-]{0,40}",v):raise ValueError("Invalid startup reflector")
    if kind in ("text","secret") and any(c in v for c in "#;"):raise ValueError("Unsupported character in "+f["label"])
    return v
def patch(text,updates):
    """Replace only allowed keys; preserve duplicate routing lines, comments and unrelated options."""
    out=[];section=None;seen=set()
    def flush():
        for key,value in updates.get(section,{}).items():
            if key not in seen:out.append(f"{key}={value}")
    for line in text.splitlines():
        m=re.fullmatch(r"\[([^]]+)\]",line.strip())
        if m:
            flush();section=m.group(1);seen=set();out.append(line);continue
        k=line.split("=",1)[0].strip() if "=" in line else ""
        if k in updates.get(section,{}):
            if k not in seen:out.append(f"{k}={updates[section][k]}");seen.add(k)
        else:out.append(line)
    flush()
    existing={m.group(1) for m in re.finditer(r"(?m)^\[([^]]+)\]\s*$",text)}
    for section,items in updates.items():
        if section not in existing:raise ValueError("Missing expected configuration section "+section)
    return "\n".join(out)+"\n"
def save(d):
    data.stopped()
    values=d.get("values")
    if not isinstance(values,dict) or not values or len(values)>len(FIELDS):raise ValueError("No settings selected")
    changes={}
    for id,v in values.items():
        if id not in FIELDS:raise ValueError("Unknown setting")
        f=FIELDS[id]
        v=validate(f,v)
        if f["kind"]=="secret" and not v:continue
        changes.setdefault(f["file"],{}).setdefault(f["section"],{})[f["key"]]=v
    # Validate enabled master using final values. Blank password means preserve existing.
    if "DMRGateway.ini" in changes and "DMR Network 1" in changes["DMRGateway.ini"]:
        c=ini("DMRGateway.ini");n1=dict(c["DMR Network 1"]);n1.update(changes["DMRGateway.ini"]["DMR Network 1"])
        if n1.get("Enabled")=="1" and (not n1.get("Address") or not n1.get("Password") or n1["Password"] in ("PASSWORD","passw0rd")):raise ValueError("Set master address and authorised hotspot password before enabling DMR")
    for gw in ("P25Gateway","NXDNGateway"):
        if changes.get(gw+".ini",{}).get("Voice",{}).get("Enabled")=="1":
            lang=ini(gw+".ini").get("Voice","Language",fallback="en_GB")
            audio=STATE/gw/"Audio"
            suffix="imbe" if gw=="P25Gateway" else "nxdn"
            if not (audio/(lang+".indx")).is_file() or not (audio/(lang+"."+suffix)).is_file():raise ValueError("Verified voice files not present for "+gw)
    files={name:patch((ROOT/name).read_text(),updates) for name,updates in changes.items()}
    for name,content in files.items():
        p=ROOT/name
        data.atomic(p.with_suffix(".ini.pre-settings"),p.read_bytes(),0o640)
        data.atomic(p,content.encode(),0o640)
    return "Saved "+str(len(values))+" settings. RF remains stopped."
def system_info():
    def cmd(*args):
        try:return subprocess.run(args,text=True,capture_output=True,timeout=5).stdout.strip()[:3000]
        except (OSError,subprocess.TimeoutExpired):return "Unavailable"
    return {"hostname":socket.gethostname(),"addresses":cmd("hostname","-I"),"network":cmd("nmcli","-t","-f","DEVICE,TYPE,STATE,CONNECTION","device","status")}
def backup():
    data.stopped()
    root=STATE/"backups";root.mkdir(mode=0o700,exist_ok=True)
    p=Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-"),dir=root))
    for f in [ROOT/x for x in ("MMDVM-Host.ini","P25Gateway.ini","DMRGateway.ini","YSFGateway.ini","NXDNGateway.ini")]+[STATE/"selection.json"]:
        if f.is_file():shutil.copy2(f,p/f.name);os.chmod(p/f.name,0o600)
    return "Local root-only radio backup: "+str(p)
def hostname(d):
    data.stopped()
    name=d.get("value")
    if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?",name):raise ValueError("Invalid hostname")
    subprocess.run(["hostnamectl","set-hostname",name],check=True,capture_output=True,timeout=15)
    return "Hostname saved. Existing IP address is unchanged by this operation."
def wifi(d):
    data.stopped()
    ssid=d.get("ssid");psk=d.get("password")
    if not isinstance(ssid,str) or not 1<=len(ssid.encode())<=32 or any(ord(c)<32 for c in ssid):raise ValueError("SSID must be 1–32 bytes")
    if not isinstance(psk,str) or not (re.fullmatch(r"[0-9a-fA-F]{64}",psk) or 8<=len(psk)<=63 and all(32<=ord(c)<=126 for c in psk)):raise ValueError("Enter WPA2 passphrase (8–63 ASCII characters) or 64 hex digits")
    if len(psk)!=64:psk=hashlib.pbkdf2_hmac("sha1",psk.encode(),ssid.encode(),4096,32).hex()
    profile=str(uuid.uuid4());path=Path("/etc/NetworkManager/system-connections")/("frankenfox-"+profile+".nmconnection")
    encoded="".join(str(x)+";" for x in ssid.encode())
    content=f"[connection]\nid=FrankenFox WiFi {profile[:8]}\nuuid={profile}\ntype=wifi\nautoconnect=false\n[wifi]\nmode=infrastructure\nssid={encoded}\n[wifi-security]\nkey-mgmt=wpa-psk\npsk={psk}\n[ipv4]\nmethod=auto\n[ipv6]\nmethod=auto\n"
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        with os.fdopen(fd,"w") as f:f.write(content)
        subprocess.run(["nmcli","connection","load",str(path)],check=True,capture_output=True,timeout=15)
    except Exception:
        path.unlink(missing_ok=True);raise
    data.atomic(STATE/"wifi-profile.json",json.dumps({"uuid":profile,"ssid":ssid}).encode(),0o640)
    return "Wi-Fi profile saved, not connected. To connect manually use sudo nmcli connection up uuid "+profile
def handle(d):
    action=d.get("action")
    if action=="expert_save":return save(d)
    if action=="backup":return backup()
    if action=="hostname":return hostname(d)
    if action=="wifi":return wifi(d)
    if action=="hosts":return hosts(d.get("mode"))
    raise ValueError("Unknown settings action")

def ysf_validate(d):
    if not isinstance(d,dict) or not isinstance(d.get("reflectors"),list):raise ValueError("Invalid YSF directory")
    out=[]
    for r in d["reflectors"]:
        if not isinstance(r,dict):continue
        if not all(isinstance(r.get(k),str) for k in ("designator","country","name","user_count")) or type(r.get("use_xx_prefix")) is not bool:continue
        if not re.fullmatch(r"\d{1,5}",r["designator"]) or type(r.get("port")) is not int or not 1<=r["port"]<=65535:continue
        if not (data.valid_host(r.get("ipv4")) or data.valid_host(r.get("ipv6"))):continue
        out.append({"designator":r["designator"],"country":r["country"][:2],"name":r["name"][:70],"use_xx_prefix":r["use_xx_prefix"],"user_count":r["user_count"][:10],"description":(r.get("description") or "")[:100] if isinstance(r.get("description"),str) else None,"port":r["port"],"ipv4":r.get("ipv4") if data.valid_host(r.get("ipv4")) else None,"ipv6":r.get("ipv6") if data.valid_host(r.get("ipv6")) else None})
    if not out:raise ValueError("No valid YSF entries")
    return {"reflectors":out}
def ysf_convert(text):
    rows=[]
    for line in text.splitlines():
        f=line.split(";")
        if len(f)<5 or not f[0].isdigit() or not f[4].isdigit():continue
        idx,name,desc,host,port=f[:5]
        prefix,sep,label=name.partition("-")
        country=prefix if sep and re.fullmatch("[A-Z]{2}",prefix) else "XX"
        label=label if sep and re.fullmatch("[A-Z]{2}",prefix) else name
        rows.append({"designator":idx,"country":country,"name":label,"use_xx_prefix":country=="XX","user_count":"000","description":desc,"ipv4":host if ":" not in host else None,"ipv6":host if ":" in host else None,"port":int(port)})
    return ysf_validate({"reflectors":rows})
def hosts(mode):
    data.stopped()
    if mode not in ("YSF","NXDN"):raise ValueError("Invalid mode")
    gw=mode+"Gateway";validator=ysf_validate if mode=="YSF" else data.validate
    try:
        result=validator(json.loads(data.download("https://hostfiles.refcheck.radio/"+mode+"Hosts.json",16*1024*1024,gw+" - G4KLX")))
        source="RefCheck"
    except (OSError,ValueError,TypeError):
        raw=data.download("https://www.pistar.uk/downloads/"+mode+"_Hosts.txt",8*1024*1024).decode("utf-8","replace")
        result=ysf_convert(raw) if mode=="YSF" else data.convert(raw)
        source="Pi-Star fallback"
    data.atomic(STATE/gw/(mode+"Hosts.json"),json.dumps(result).encode(),0o664)
    return f"Downloaded {len(result['reflectors'])} {mode} entries from {source}."

def directories():
    out={}
    for mode in ("YSF","NXDN"):
        try:
            d=(ysf_validate if mode=="YSF" else data.validate)(json.loads((STATE/(mode+"Gateway")/(mode+"Hosts.json")).read_text()))
            if mode=="YSF":
                out[mode]=[{"id":r["designator"],"label":(("XX" if r["use_xx_prefix"] else r["country"])+"-"+r["name"])[:16]} for r in d["reflectors"]]
            else:out[mode]=[{"id":str(r["designator"]),"label":r["ipv4"] or r["ipv6"]} for r in d["reflectors"]]
        except (OSError,ValueError,TypeError):out[mode]=[]
    return out
