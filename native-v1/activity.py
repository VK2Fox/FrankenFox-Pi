#!/usr/bin/python3
"""Export only radio activity lines from fixed native service logs, not arbitrary journals."""
import json,os,re,subprocess,tempfile,time
from pathlib import Path
STATE=Path("/var/lib/frankenfox-radio")
UNITS=["frankenfox-mmdvm.service"]+["frankenfox-gateway@"+x+".service" for x in ("DMRGateway","P25Gateway","YSFGateway","NXDNGateway")]
PATTERN=re.compile(r"\b(?:received RF|received network|RF end|network end|RF voice|network voice|transmission|protocol version|linked to|unlinked|not linked)\b",re.I)
def main():
    rows=[]
    for unit in UNITS:
        r=subprocess.run(["journalctl","-b","-u",unit,"-n","100","--no-pager","-o","json"],capture_output=True,text=True,timeout=5)
        for line in r.stdout.splitlines():
            try:
                o=json.loads(line);m=o.get("MESSAGE","")
                if isinstance(m,str) and PATTERN.search(m) and not re.search(r"password|secret|token|credential|api.key",m,re.I):
                    rows.append({"time":int(o.get("__REALTIME_TIMESTAMP","0"))//1_000_000,"service":unit,"message":m[:260]})
            except (ValueError,TypeError):continue
    rows.sort(key=lambda x:x["time"],reverse=True)
    fd,tmp=tempfile.mkstemp(dir=STATE,prefix=".activity-")
    try:
        with os.fdopen(fd,"w") as f:json.dump({"time":int(time.time()),"rows":rows[:50]},f)
        os.chmod(tmp,0o644);os.replace(tmp,STATE/"activity.json")
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
if __name__=="__main__":main()
