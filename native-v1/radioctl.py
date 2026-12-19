#!/usr/bin/python3
"""Root-only native radio test controller; no automatic RF or arbitrary web commands."""
import argparse, configparser, glob, grp, json, os, re, stat, subprocess, sys, tempfile, time
from pathlib import Path

ETC=Path("/etc/frankenfox")
STATE=Path("/var/lib/frankenfox-radio")
HOST=ETC/"MMDVM-Host.ini"
ARM=ETC/"radio-enabled"
ENGINE="frankenfox-mmdvm.service"
PARROT="frankenfox-p25parrot.service"
MODES={"DMR":("DMR","DMRGateway"),"P25":("P25","P25Gateway"),"YSF":("System Fusion","YSFGateway"),"NXDN":("NXDN","NXDNGateway"),"DSTAR":("D-Star",None)}
GATEWAYS=[g for _,g in MODES.values() if g]
def unit(g):return "frankenfox-gateway@"+g+".service"
def run(*args,check=True):return subprocess.run(args,check=check,text=True)
def active(s):return subprocess.run(["systemctl","is-active","--quiet",s]).returncode==0
def readini(path):
    c=configparser.ConfigParser(interpolation=None,strict=False);c.optionxform=str
    with open(path) as f:c.read_file(f)
    return c
def setkey(c,s,k,v):
    if not c.has_section(s):c.add_section(s)
    c[s][k]=str(v)
def atomic(path,data,mode=0o640,group="mmdvm"):
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".ff-")
    try:
        with os.fdopen(fd,"w") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.chown(tmp,0,grp.getgrnam(group).gr_gid);os.chmod(tmp,mode);os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def writeini(path,c):
    import io
    out=io.StringIO();c.write(out,space_around_delimiters=False);atomic(path,out.getvalue())
def resolve_port(port):
    if not re.fullmatch(r"/dev/(?:serial[01]|serial/by-id/[A-Za-z0-9_.:+-]+|tty(?:AMA|USB|ACM|S)[0-9]+)",port):raise ValueError("Choose an actual listed UART or USB serial device.")
    real=os.path.realpath(port)
    if not re.fullmatch(r"/dev/tty(?:AMA|USB|ACM|S)[0-9]+",real) or not stat.S_ISCHR(os.stat(real).st_mode):raise ValueError("Not a supported serial character device")
    tty=Path(real).name
    if tty in Path("/sys/class/tty/console/active").read_text().split() or active("serial-getty@"+tty+".service"):raise ValueError("Port is a Linux serial console; disable serial login first.")
    return real
def parse_version(frame):
    if len(frame)<4 or frame[0]!=0xe0 or frame[1]!=len(frame) or frame[2]!=0:raise ValueError("Not an MMDVM GET_VERSION frame")
    version=frame[3];offset={1:4,2:23}.get(version)
    if offset is None or len(frame)<=offset:raise ValueError("Unsupported or short modem protocol response")
    description=frame[offset:].split(b"\0",1)[0].decode("ascii","replace").strip()
    if not description:raise ValueError("Empty modem description")
    return {"protocol":version,"description":description}
def probe(port,speed=115200):
    import serial
    if ARM.exists() or active(ENGINE):raise ValueError("Disarm RF before probing.")
    real=resolve_port(port)
    # Only GET_VERSION; no set-config, set-mode, calibration, firmware writes or transmit.
    with serial.Serial(real,speed,timeout=.3,exclusive=True) as ser:
        time.sleep(2);ser.reset_input_buffer()
        for _ in range(3):
            ser.write(b"\xe0\x03\x00");ser.flush()
            deadline=time.monotonic()+2
            while time.monotonic()<deadline:
                if ser.read(1)!=b"\xe0":continue
                size=ser.read(1)
                if not size or size[0]<4:continue
                rest=ser.read(size[0]-2)
                if len(rest)!=size[0]-2:continue
                try:
                    result=parse_version(b"\xe0"+size+rest)
                    result.update(port=port,real=real,speed=speed,time=int(time.time()))
                    atomic(STATE/"modem.json",json.dumps(result),0o644)
                    return result
                except ValueError:continue
    raise ValueError("No valid MMDVM version response. Check UART, console, HAT and baud rate.")
def stop():
    ARM.unlink(missing_ok=True)
    run("systemctl","stop",ENGINE,PARROT,*map(unit,GATEWAYS),check=False)
    run("systemctl","disable",ENGINE,PARROT,*map(unit,GATEWAYS),check=False)
def patch_sections(text,updates):
    # Keep repeatable upstream routing rules; only replace explicitly named keys.
    lines=text.splitlines();out=[];section=None;seen=set()
    def flush():
        if section in updates:
            for k,v in updates[section].items():
                if k not in seen:out.append(f"{k}={v}")
    for line in lines:
        m=re.fullmatch(r"\[([^]]+)\]",line.strip())
        if m:
            flush();section=m.group(1);seen=set();out.append(line);continue
        k=line.split("=",1)[0].strip() if "=" in line else ""
        if section in updates and k in updates[section]:
            if k not in seen:out.append(f"{k}={updates[section][k]}");seen.add(k)
        else:out.append(line)
    flush()
    return "\n".join(out)+"\n"
def refresh_hosts(mode):
    import urllib.request
    name={"P25":"P25","YSF":"YSF","NXDN":"NXDN"}[mode]
    g=MODES[mode][1];url=f"https://hostfiles.refcheck.radio/{name}Hosts.json"
    req=urllib.request.Request(url,headers={"User-Agent":g+" - FrankenFox"})
    with urllib.request.urlopen(req,timeout=30) as r: raw=r.read(16*1024*1024+1)
    if len(raw)>16*1024*1024:raise ValueError("Directory too large")
    parsed=json.loads(raw); 
    if not isinstance(parsed,(list,dict)) or not parsed:raise ValueError("Unexpected empty directory")
    atomic(STATE/g/(name+"Hosts.json"),raw.decode(),0o644)
    print("Updated",g,"host directory")
def configure(a):
    if ARM.exists() or active(ENGINE):raise ValueError("Disarm first.")
    if not re.fullmatch(r"[A-Z0-9]{3,10}",a.callsign):raise ValueError("Invalid callsign")
    if not 1<=a.id<=16777215:raise ValueError("Invalid radio ID")
    if not all(1_000_000<=f<=1_000_000_000 for f in (a.rx,a.tx)):raise ValueError("Frequency outside supported input range")
    if not a.duplex and a.rx!=a.tx:raise ValueError("Simplex must use equal frequencies")
    if not all(-10000<=x<=10000 for x in (a.rx_offset,a.tx_offset)):raise ValueError("Offset outside +/-10 kHz")
    if not all(0<=x<=100 for x in (a.rx_level,a.tx_level)):raise ValueError("Level must be 0–100")
    real=resolve_port(a.port)
    p=json.loads((STATE/"modem.json").read_text())
    if p["real"]!=real or p["speed"]!=a.speed:raise ValueError("Probe this modem and speed first")
    c=readini(HOST)
    for s in c.sections():
        for k in ("Enable","Enabled","Beacons"):
            if c.has_option(s,k):setkey(c,s,k,0)
    section,g=MODES[a.mode]
    if a.network and not g:raise ValueError("D-Star network gateway not bundled")
    for s,k,v in [("General","Callsign",a.callsign),("General","Id",a.id),("General","Duplex",int(a.duplex)),("General","Daemon",0),("Modem","Protocol","uart"),("Modem","UARTPort",real),("Modem","UARTSpeed",a.speed),("Modem","RXFrequency",a.rx),("Modem","TXFrequency",a.tx),("Modem","RXOffset",a.rx_offset),("Modem","TXOffset",a.tx_offset),("Modem","RXLevel",a.rx_level),("Modem","TXLevel",a.tx_level),(section,"Enable",1),(section+" Network","Enable",int(a.network)),("DMR","ColorCode",a.color_code)]:
        setkey(c,s,k,v)
    # Keep a private pre-change backup and make the change atomically.
    atomic(ETC/"MMDVM-Host.previous.ini",HOST.read_text())
    writeini(HOST,c)
    if g:
        gp=ETC/(g+".ini")
        updates={"General":{"Callsign":a.callsign,"Id":a.id,"Daemon":0},"Info":{"Callsign":a.callsign,"RXFrequency":a.rx,"TXFrequency":a.tx,"Duplex":int(a.duplex),"ColorCode":a.color_code}}
        atomic(gp,patch_sections(gp.read_text(),updates))
    atomic(STATE/"selection.json",json.dumps({"mode":a.mode,"network":a.network,"callsign":a.callsign,"port":real,"rx":a.rx,"tx":a.tx,"speed":a.speed}),0o644)
    print("Saved; RF remains disabled. Configure the selected gateway before arming.")
def arm(confirmation):
    if not confirmation:raise ValueError("Use --confirm-rf only after checking your licence, frequency, antenna, modem and levels.")
    d=json.loads((STATE/"selection.json").read_text())
    c=readini(HOST);section,g=MODES[d["mode"]]
    if c["Modem"]["Protocol"]!="uart" or c["Modem"]["UARTPort"]!=d["port"] or c[section]["Enable"]!="1":raise ValueError("Configuration changed; reconfigure first")
    if any(c.get(s,"Enable",fallback="0")!="0" for s,_ in MODES.values() if s!=section) or any(c.get(s,"Enable",fallback="0")!="0" for s in ("FM","POCSAG","CW Id","DMR Trunking")):raise ValueError("Unexpected enabled RF mode; reconfigure first")
    if c["Modem"]["RXFrequency"]!=str(d["rx"]) or c["Modem"]["TXFrequency"]!=str(d["tx"]):raise ValueError("Frequencies changed; reconfigure first")
    if d["network"] and not g:raise ValueError("No gateway")
    if d["network"] and g=="DMRGateway":
        n=readini(ETC/(g+".ini"))["DMR Network 1"]
        if n.get("Enabled")!="1" or not n.get("Password") or n.get("Password") in ("PASSWORD","passw0rd") or not n.get("Address"):raise ValueError("Configure DMR master credentials and enable Network 1 first.")
    if d["network"] and g in ("P25Gateway","YSFGateway","NXDNGateway"):
        filename={"P25Gateway":"P25Hosts.json","YSFGateway":"YSFHosts.json","NXDNGateway":"NXDNHosts.json"}[g]
        if not (STATE/g/filename).is_file():raise ValueError("Fetch the selected gateway directory with frankenfoxctl hosts first.")
    # Fresh version response protects against stale serial alias or missing HAT.
    probe(d["port"],d["speed"])
    atomic(ARM,"Explicit local RF opt-in\n",0o644)
    try:
        if d["network"]:
            if g=="P25Gateway":run("systemctl","start",PARROT)
            run("systemctl","start",unit(g))
        run("systemctl","start",ENGINE)
        time.sleep(2)
        if not active(ENGINE) or (d["network"] and not active(unit(g))):raise ValueError("A radio service failed; check journal")
    except BaseException:stop();raise
    print("RF host started for this session. Check journal. It is not enabled at boot.")
def main():
    p=argparse.ArgumentParser(prog="frankenfoxctl")
    sub=p.add_subparsers(dest="cmd",required=True)
    q=sub.add_parser("probe");q.add_argument("port");q.add_argument("--speed",type=int,choices=(115200,230400,460800),default=115200)
    q=sub.add_parser("configure")
    q.add_argument("--mode",choices=MODES,required=True);q.add_argument("--callsign",required=True);q.add_argument("--id",type=int,required=True);q.add_argument("--port",required=True);q.add_argument("--rx",type=int,required=True);q.add_argument("--tx",type=int,required=True)
    q.add_argument("--speed",type=int,choices=(115200,230400,460800),default=115200)
    q.add_argument("--duplex",action="store_true");q.add_argument("--network",action="store_true")
    q.add_argument("--rx-offset",type=int,default=0);q.add_argument("--tx-offset",type=int,default=0);q.add_argument("--rx-level",type=int,default=50);q.add_argument("--tx-level",type=int,default=10);q.add_argument("--color-code",type=int,choices=range(16),default=1)
    sub.add_parser("disarm");q=sub.add_parser("arm");q.add_argument("--confirm-rf",action="store_true")
    q=sub.add_parser("hosts");q.add_argument("mode",choices=("P25","YSF","NXDN"))
    sub.add_parser("status")
    a=p.parse_args()
    if os.geteuid()!=0:p.error("Run with sudo")
    try:
        if a.cmd=="probe":print(json.dumps(probe(a.port,a.speed),indent=2))
        elif a.cmd=="configure":configure(a)
        elif a.cmd=="arm":arm(a.confirm_rf)
        elif a.cmd=="disarm":stop()
        elif a.cmd=="hosts":
            if ARM.exists():raise ValueError("Disarm before replacing host files.")
            refresh_hosts(a.mode)
        else:
            for s in [ENGINE,PARROT,*map(unit,GATEWAYS)]:run("systemctl","is-active",s,check=False)
            for f in ("modem.json","selection.json"):
                if (STATE/f).exists():print(f,(STATE/f).read_text())
    except (ValueError,OSError,KeyError,subprocess.CalledProcessError) as e:p.exit(1,f"Error: {e}\n")
if __name__=="__main__":main()
