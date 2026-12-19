#!/usr/bin/python3
"""Sanitise upstream gateway INIs: no default remote connections or static TGs."""
from pathlib import Path
import hashlib, re, sys
base=Path(sys.argv[1])
for g in ("DMRGateway","P25Gateway","YSFGateway","NXDNGateway"):
    p=base/(g+".ini");s=p.read_text()
    # Preserve actual local address settings, disable example masters and network startup.
    s=re.sub(r"(?mi)^(Daemon|Enabled|Enable)\s*=.*$",r"\1=0",s)
    s=re.sub(r"(?mi)^Callsign\s*=.*$","Callsign=NOCALL",s)
    s=re.sub(r"(?mi)^(Static|Startup)\s*=.*$",r"\1=",s)
    s=re.sub(r"(?mi)^Directory\s*=.*$",f"Directory=/var/lib/frankenfox-radio/{g}/Audio",s)
    if g=="DMRGateway":
        s=re.sub(r"(?mi)^(?:TGRewrite|PCRewrite|TypeRewrite|SrcRewrite|TGDynRewrite|PassAllTG|PassAllPC)\w*=.*\n","",s)
        s=re.sub(r"(?mi)^Password\s*=.*$","Password=",s)
        s=re.sub(r"(?mi)^Address=(?!127\.0\.0\.1$).*$","Address=",s)
        # MQTT uses anonymous localhost by default, not the DMR network password.
        s=s.replace("[DMR Network 1]\n","[DMR Network 1]\nPassAllTG=1\nPassAllTG=2\nPassAllPC=1\nPassAllPC=2\n")
    if g=="YSFGateway":
        # Allow YSF directory linking, no startup reflector; FCS stays disabled.
        s=s.replace("[YSF Network]\nEnable=0","[YSF Network]\nEnable=1")
    # P25 voice pair is included from the pinned source. Only enable if both exist and are nonempty.
    if g=="P25Gateway":
        audio=base/(g+"-Audio")
        digests={"en_GB.indx":"51356afb1df53d3b4b33edfe094b7fad5a75ddd028ee72b9041b12734655f891","en_GB.imbe":"66da7511af729b54b0838d88431672fdd43b3bf26a98d5bd5000303d7e93d4c1"}
        if all((audio/x).is_file() and hashlib.sha256((audio/x).read_bytes()).hexdigest()==h for x,h in digests.items()):
            s=s.replace("[Voice]\nEnabled=0","[Voice]\nEnabled=1")
    p.write_text(s)
