"""Read-only migration preview from a bounded Pi-Star backup; never extracts files."""
import base64, binascii, configparser, io, re, stat, tarfile, zipfile
from pathlib import PurePosixPath
import subprocess
from zoneinfo import available_timezones
import settings_tools as settings

LIMIT=2*1024*1024
MAX_MEMBER=128*1024
NAMES={x.lower():x for x in ("MMDVM-Host","DMRGateway","P25Gateway","YSFGateway","NXDNGateway")}
NAMES["mmdvmhost"]="MMDVM-Host"
def member_name(path):
    p=PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or "\\" in path:raise ValueError("Unsafe backup member path")
    return NAMES.get(p.name.lower().removesuffix(".ini"))
def archive(raw):
    if len(raw)>LIMIT:raise ValueError("Backup exceeds 2 MiB")
    found={}
    def add(name,size,read):
        if name in found:raise ValueError("Duplicate configuration in backup: "+name)
        if size>MAX_MEMBER:raise ValueError("Configuration file too large")
        b=read(MAX_MEMBER+1)
        if len(b)>MAX_MEMBER:raise ValueError("Configuration file too large")
        c=configparser.ConfigParser(interpolation=None,strict=False);c.optionxform=str
        try:c.read_string(b.decode("utf-8-sig"))
        except (UnicodeError,configparser.Error):raise ValueError("Invalid INI configuration: "+name) from None
        found[name]=c
    stream=io.BytesIO(raw)
    if zipfile.is_zipfile(stream):
        with zipfile.ZipFile(stream) as z:
            if len(z.infolist())>512:raise ValueError("Too many backup entries")
            for item in z.infolist():
                name=member_name(item.filename)
                if not name or item.is_dir():continue
                if stat.S_ISLNK(item.external_attr>>16):raise ValueError("Symbolic link in backup")
                with z.open(item) as f:add(name,item.file_size,f.read)
    else:
        # Restrict decompression before parsing tar, including ignored members.
        import gzip
        stream.seek(0)
        with gzip.GzipFile(fileobj=stream) as g:
            expanded=g.read(8*LIMIT+1)
        if len(expanded)>8*LIMIT:raise ValueError("Expanded backup too large")
        with tarfile.open(fileobj=io.BytesIO(expanded),mode="r:") as z:
            for i,item in enumerate(z):
                if i>=512:raise ValueError("Too many backup entries")
                name=member_name(item.name)
                if not name or item.isdir():continue
                if not item.isfile():raise ValueError("Non-regular configuration in backup")
                with z.extractfile(item) as f:add(name,item.size,f.read)
    if "MMDVM-Host" not in found:raise ValueError("No MMDVMHost configuration found in backup")
    return found

def preview(d):
    try:
        raw=base64.b64decode(d.get("archive",""),validate=True)
        configs=archive(raw)
    except (binascii.Error,TypeError,zipfile.BadZipFile,tarfile.TarError,RuntimeError,EOFError,OSError):
        raise ValueError("Invalid or unsupported backup; use an unencrypted Pi-Star ZIP or tar.gz") from None
    c=configs["MMDVM-Host"];basic={};expert={};notes=[]
    mapping={"callsign":("General","Callsign",r"[A-Z0-9]{3,10}",None),"id":("General","Id",r"\d{1,8}",(1,16777215)),
        "rx":("Modem","RXFrequency",r"\d{1,10}",(1000000,1000000000)),"tx":("Modem","TXFrequency",r"\d{1,10}",(1000000,1000000000)),
        "duplex":("General","Duplex",r"[01]",None),"color_code":("DMR","ColorCode",r"\d{1,2}",(0,15)),
        "rx_offset":("Modem","RXOffset",r"-?\d{1,5}",(-10000,10000)),"tx_offset":("Modem","TXOffset",r"-?\d{1,5}",(-10000,10000)),
        "rx_level":("Modem","RXLevel",r"\d{1,3}",(0,100)),"tx_level":("Modem","TXLevel",r"\d{1,3}",(0,100))}
    for key,(section,k,pattern,limits) in mapping.items():
        v=c.get(section,k,fallback=None)
        if v is None and key in ("rx","tx"):v=c.get("Info",k,fallback=None)
        if v is None:continue
        if not re.fullmatch(pattern,v) or (limits and not limits[0]<=int(v)<=limits[1]) or (key in ("rx","tx") and int(v)%100):
            notes.append("Skipped unsupported value: "+key);continue
        basic[key]=(v=="1") if key=="duplex" else v
    modes=[m for m,s in (("DMR","DMR"),("P25","P25"),("YSF","System Fusion"),("NXDN","NXDN"),("DSTAR","D-Star")) if c.get(s,"Enable",fallback="0")=="1"]
    if len(modes)==1:basic["mode"]=modes[0]
    else:notes.append("Select RF mode manually (backup has zero or multiple supported modes enabled).")
    for ident,f in settings.FIELDS.items():
        # No enable flags, secret, master ID or routing rules; review manually.
        if f["kind"]=="secret" or f["key"] in ("Enabled","Enable","Id","Password"):continue
        src=configs.get(f["file"].removesuffix(".ini"))
        if src is None:continue
        v=src.get(f["section"],f["key"],fallback=None)
        if v is None:continue
        try:expert[ident]=settings.validate(f,v)
        except ValueError:notes.append("Skipped unsupported value: "+f["label"])
    # Classic direct MMDVMHost DMR network is not always a remote master.
    if "DMRGateway" not in configs:notes.append("No DMRGateway file: set the master manually; direct DMR settings are not copied.")
    # Older Pi-Star stores site coordinates in MMDVMHost [Info].
    for ident,f in settings.FIELDS.items():
        if ident in expert or not f["group"].endswith(" location"):continue
        v=c.get("Info",f["key"],fallback=None)
        if v is not None:
            try:expert[ident]=settings.validate(f,v)
            except ValueError:pass
    notes.append("No modem ports, network enablement, Wi-Fi credentials, passwords, firewall rules, scripts or autostart flags are restored. Identify hardware and verify RF settings before saving.")
    return {"ok":True,"basic":basic,"expert":expert,"notes":notes}
def timezone(d):
    settings.data.stopped()
    v=d.get("value")
    if not isinstance(v,str) or v not in available_timezones():raise ValueError("Invalid IANA time zone")
    subprocess.run(["timedatectl","set-timezone",v],capture_output=True,check=True,timeout=15)
    return "System time zone saved: "+v
def current_timezone():
    try:return subprocess.run(["timedatectl","show","-p","Timezone","--value"],capture_output=True,text=True,check=True,timeout=5).stdout.strip()
    except (OSError,subprocess.SubprocessError):return ""
