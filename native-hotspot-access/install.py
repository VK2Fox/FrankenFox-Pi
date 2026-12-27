#!/usr/bin/env python3
"""Install the FrankenFox-Pi native DMR/P25/NXDN hotspot-access UI add-on."""
import argparse
import datetime
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

MARK = "FF_HOTSPOT_ACCESS_V1"
FILES = ("settings_tools.py", "web/config.html", "web/config.js")
MODES = ("DMR", "P25", "NXDN")

FIELDS = '''
# FF_HOTSPOT_ACCESS_V1: store the inactive private list separately in the INI.
# MMDVM-Host ignores FFPrivateWhiteList; only WhiteList controls RF.
for _mode in ("DMR","P25","NXDN"):
    add(_mode+" RF","MMDVM-Host",_mode,[
        t("WhiteList","Active radio ID allowlist","","ffaccessids"),
        t("FFPrivateWhiteList","Saved private radio IDs","","ffaccessids")])
'''
VALIDATE = '''
    if kind=="ffaccessids":
        if not v.strip():return ""
        parts=[x.strip() for x in v.split(",")]
        maximum=65535 if f["section"]=="NXDN" else 16777215
        if any(not re.fullmatch(r"[0-9]{1,8}",x) or not 1<=int(x)<=maximum for x in parts):
            raise ValueError("Invalid radio ID list for "+f["section"])
        return ",".join(dict.fromkeys(str(int(x)) for x in parts))
'''
PANEL = '''
<!-- FF_HOTSPOT_ACCESS_V1 -->
<section class="panel" id="ff_access" hidden>
  <h3>Hotspot access control</h3>
  <p class="muted">Private: configured owner ID or an approved ID. Public: any valid radio ID, subject to protocol and network restrictions. Changes apply to the selected protocol only. Stop RF before saving.</p>
  <div class="fields">
    <label>Digital protocol<select id="ff_access_protocol"><option>DMR</option><option>P25</option><option>NXDN</option></select></label>
    <label>Access mode<select id="ff_access_mode"><option value="private">Private — owner and approved IDs</option><option value="public">Public — any radio ID</option></select></label>
    <label>Additional private radio IDs<input id="ff_access_ids" maxlength="250" placeholder="Comma-separated radio IDs"></label>
  </div>
  <p id="ff_access_hint" class="muted"></p>
  <button type="button" id="ff_access_save">Save access settings</button>
  <p id="ff_access_result" role="status" aria-live="polite"></p>
</section>
'''
JS = '''
// FF_HOTSPOT_ACCESS_V1
function ffAccessField(f){
 return /^(DMR|P25|NXDN) RF\\.(SelfOnly|WhiteList|FFPrivateWhiteList)$/.test(f.id);
}
function ffAccessLoad(){
 const mode=$("ff_access_protocol").value, prefix=mode+" RF.";
 const value=key=>advancedFields.find(f=>f.id===prefix+key)?.value??"";
 const selfOnly=value("SelfOnly")==="1", active=value("WhiteList"), saved=value("FFPrivateWhiteList");
 const restricted=selfOnly||(mode==="DMR"&&!!active);
 $("ff_access_mode").value=restricted?"private":"public";
 $("ff_access_ids").value=restricted?active:(saved||active);
 ffAccessHint();
}
function ffAccessHint(){
 const m=$("ff_access_protocol").value, privateMode=$("ff_access_mode").value==="private";
 $("ff_access_ids").disabled=!privateMode;
 $("ff_access_hint").textContent=privateMode?
  "Your configured owner ID is automatically allowed. Additional IDs can be separated by commas.":
  "The active allowlist is cleared. Your private list is retained for later use.";
 if(m==="NXDN")$("ff_access_hint").textContent+=" NXDN IDs must be 1–65535; RF voice access requires hardware testing.";
}
$("ff_access_protocol").onchange=ffAccessLoad;
$("ff_access_mode").onchange=ffAccessHint;
$("ff_access_save").onclick=()=>{
 if(dirty){$("ff_access_result").textContent="Save or reload pending radio setup changes first.";return;}
 const mode=$("ff_access_protocol").value,prefix=mode+" RF.";
 const privateMode=$("ff_access_mode").value==="private", raw=$("ff_access_ids").value.trim();
 const parts=raw?raw.split(",").map(x=>x.trim()):[];
 const maximum=mode==="NXDN"?65535:16777215;
 if(parts.some(x=>!/^\\d{1,8}$/.test(x)||Number(x)<1||Number(x)>maximum)){
  $("ff_access_result").textContent="Invalid radio ID for "+mode;return;
 }
 const ids=[...new Set(parts.map(x=>String(Number(x))))].join(",");
 if(!privateMode&&!window.confirm("Allow all valid radio IDs on "+mode+"?"))return;
 action({action:"expert_save",values:{[prefix+"SelfOnly"]:privateMode?"1":"0",
 [prefix+"WhiteList"]:privateMode?ids:"",[prefix+"FFPrivateWhiteList"]:ids}},true);
};
'''
def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Incompatible native source: "+old[:100])
    return text.replace(old,new,1)

def patch(s,h,j):
    present=[MARK in x for x in (s,h,j)]
    if all(present):return None
    if any(present):raise ValueError("Partial installation detected; restore backup first.")
    s=replace_once(s,"# Never allow editing",FIELDS+"\n# Never allow editing")
    s=replace_once(s,'    if kind in ("int","bool"):',VALIDATE+'    if kind in ("int","bool"):')
    h=replace_once(h,'data-tab="basic">Radio setup</button>','data-tab="basic">Radio setup</button><button type="button" data-tab="access">Hotspot access</button>')
    h=replace_once(h,'<form id="form">',PANEL+'<form id="form">')
    h,n=re.subn(r'(/admin/config\.js)(?:\?v=[^"]+)?',r'\1?v=hotspot-access1',h,count=1)
    if n!=1:raise ValueError("Configuration script reference not found")
    j=replace_once(j,'currentTab=tab;','currentTab=tab;$("ff_access").hidden=tab!=="access";if(tab==="access")ffAccessLoad();')
    j=replace_once(j,'advancedFields.filter(x=>x.group===name)','advancedFields.filter(x=>x.group===name&&!ffAccessField(x))')
    j=replace_once(j,'advancedFields=d.expert??[];','advancedFields=d.expert??[];ffAccessLoad();')
    j=replace_once(j,'$("nav_result").textContent=s;','$("nav_result").textContent=s;$("ff_access_result").textContent=s;')
    # Install before the existing initial tabs()/reload() calls. Functions are hoisted.
    j=replace_once(j,'function renderAdvanced(){',JS+'\nfunction renderAdvanced(){')
    return s,h,j

def run(*argv):
    subprocess.run(argv,check=True)

def install(root):
    if os.geteuid()!=0:raise SystemExit("Run with sudo.")
    root=Path(root)
    originals=[root/f for f in FILES]
    if not all(p.is_file() for p in originals):raise SystemExit("Requires native Test 4 or later with Advanced settings.")
    updated=patch(*(p.read_text() for p in originals))
    if updated is None:
        print("Hotspot access update already installed.");return
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp)
        for name,content in zip(FILES,updated):
            p=stage/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
        run("python3","-m","py_compile",str(stage/FILES[0]))
        if shutil.which("node"):run("node","--check",str(stage/FILES[2]))
        run("systemctl","is-active","--quiet","frankenfox-config.service")
        backup=Path(tempfile.mkdtemp(prefix="frankenfox-access-backup.",dir="/root"))
        backups=[backup/name for name in FILES]
        for p,b in zip(originals,backups):
            b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,b)
        try:
            for name,p in zip(FILES,originals):
                shutil.copyfile(stage/name,p)
            run("systemctl","restart","frankenfox-config.service")
            run("systemctl","is-active","--quiet","frankenfox-config.service")
        except BaseException:
            for p,b in zip(originals,backups):shutil.copy2(b,p)
            subprocess.run(["systemctl","restart","frankenfox-config.service"],check=False)
            raise
    print("Hotspot access installed. Existing RF settings and passwords unchanged.")
    print("Refresh /admin/config/ and select Hotspot access. Stop RF before saving.")
    print("Backup:",backup)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",default="/opt/frankenfox-native")
    args=parser.parse_args()
    install(args.root)

if __name__=="__main__":
    main()
