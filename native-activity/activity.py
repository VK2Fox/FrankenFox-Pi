#!/usr/bin/python3
"""Export structured P25 calls only from actual decoded radio logs."""
import json,os,re,subprocess,tempfile,time
from pathlib import Path
STATE=Path("/var/lib/frankenfox-radio")
UNITS=["frankenfox-mmdvm.service"]+["frankenfox-gateway@"+x+".service" for x in ("DMRGateway","P25Gateway","YSFGateway","NXDNGateway")]
PATTERN=re.compile(r"\b(?:received RF|received network|RF end|network end|RF voice|network voice|transmission|protocol version|linked to|unlinked|unlinking|switched to reflector|static talkgroup|not linked)\b",re.I)
CALL=re.compile(r"P25, (received RF voice transmission|received RF end of voice transmission|received network transmission|network end of transmission|transmission lost) from ([A-Za-z0-9/.-]{1,24}) to (TG )?(\d+)(?:, ([0-9.]+) seconds)?(?:, BER: ([0-9.]+)%)?",re.I)
def decode(m,t):
    match=CALL.search(m)
    if not match:return None
    event,source,group,dst,duration,ber=match.groups()
    direction="Network" if "network" in event.lower() else "RF"
    phase="Lost" if "lost" in event else "End" if "end of" in event else "Start"
    return {"time":t,"mode":"P25","direction":direction,"source":source,"target":("TG " if group else "ID ")+dst,"event":phase,"duration":duration,"ber":ber}
def main():
    rows=[];calls=[]
    for unit in UNITS:
        r=subprocess.run(["journalctl","-b","-u",unit,"-n","500","--no-pager","-o","json"],capture_output=True,text=True,timeout=5)
        for line in r.stdout.splitlines():
            try:
                o=json.loads(line);m=o.get("MESSAGE","")
                if not isinstance(m,str) or re.search(r"password|secret|token|credential|api.key",m,re.I):continue
                t=int(o.get("__REALTIME_TIMESTAMP","0"))//1_000_000
                if PATTERN.search(m):rows.append({"time":t,"service":unit,"message":m[:260]})
                if unit==UNITS[0]:
                    call=decode(m,t)
                    if call:calls.append(call)
            except (ValueError,TypeError):continue
    rows.sort(key=lambda x:x["time"],reverse=True);calls.sort(key=lambda x:x["time"],reverse=True)
    fd,tmp=tempfile.mkstemp(dir=STATE,prefix=".activity-")
    try:
        with os.fdopen(fd,"w") as f:json.dump({"time":int(time.time()),"rows":rows[:50],"calls":calls[:50]},f)
        os.chmod(tmp,0o644);os.replace(tmp,STATE/"activity.json")
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
if __name__=="__main__":main()
