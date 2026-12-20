from pathlib import Path
import re,sys
root=Path(sys.argv[1]);src=Path(__file__).parent;web=root/"web"
def rep(s,a,b):
    if s.count(a)!=1:raise ValueError("Unexpected source: "+a[:100])
    return s.replace(a,b,1)
files={k:(root/k).read_text() for k in ["settings_tools.py","config_api.py","web/config.html","web/config.js","web/config.css"]}
if all("FF_SETUP51" in s for s in files.values()):sys.exit(0)
if any("FF_SETUP51" in s for s in files.values()):raise ValueError("Partial setup upgrade")
s=files["settings_tools.py"]
s=rep(s,"# Never allow editing",(src/"extra_fields.py").read_text()+"\n# Never allow editing")
s=rep(s,'    if kind in ("text","secret")', '''    if kind=="idlist":
        if not re.fullmatch(r"(?:[0-9]{1,8}(?:,[0-9]{1,8})*)?",v) or any(not 1<=int(x)<=16777215 for x in v.split(",") if x):raise ValueError("Invalid DMR access list")
    if kind=="masterid" and (not re.fullmatch(r"[0-9]{1,9}",v) or int(v)>999999999):raise ValueError("Invalid DMR master login ID")
    if kind=="dmroptions" and not re.fullmatch(r"(?:[A-Za-z0-9_]+=[A-Za-z0-9_,.:-]*(?:;[A-Za-z0-9_]+=[A-Za-z0-9_,.:-]*)*;?)?",v):raise ValueError("Invalid DMR options; use key=value separated by semicolons")
    if kind=="url" and v and not re.fullmatch(r"https?://[A-Za-z0-9.-]+(?::[0-9]{1,5})?(?:/[A-Za-z0-9_./?=&%+-]*)?",v):raise ValueError("Enter an HTTP or HTTPS node URL")
    if kind in ("text","secret")''')
s=rep(s,'        value=c.get(f["section"],f["key"],fallback=f["default"])','        if f["group"].endswith(" location") and not c.has_section(f["section"]):continue\n        value=c.get(f["section"],f["key"],fallback=f["default"])')
files["settings_tools.py"]=s
s=files["config_api.py"]
s=rep(s,"import settings_tools # FF_TEST4","import settings_tools # FF_TEST4\nimport setup_tools # FF_SETUP51")
s=rep(s,'return {"display":','return {"timezone":setup_tools.current_timezone(),"display":')
s=rep(s,'if not 0<size<=8192:','if not 0<size<=3*1024*1024:')
s=rep(s,'if not isinstance(d,dict):raise ValueError("Invalid request")','if not isinstance(d,dict):raise ValueError("Invalid request")\n            if size>8192 and d.get("action")!="backup_preview":raise ValueError("Invalid size")')
s=rep(s,'special=advanced or','special=d.get("action") in ("backup_preview","timezone") or advanced or')
s=rep(s,'            if special:\n','''            if d.get("action") in ("backup_preview","timezone"):
                try:
                    self.respond(200,setup_tools.preview(d) if d["action"]=="backup_preview" else {"ok":True,"message":setup_tools.timezone(d)})
                except (ValueError,OSError) as e:self.respond(422,{"error":str(e)[:300]})
                except (subprocess.SubprocessError):self.respond(422,{"error":"Time zone operation failed"})
                return
            if special:
''')
files["config_api.py"]=s
h=files["web/config.html"]
h=rep(h,'<h3>Configuration sections</h3>','<!-- FF_SETUP51 --><h3>Simple setup</h3>')
h=rep(h,'data-tab="basic">Radio setup</button><button type="button" data-tab="expert">','data-tab="basic">Radio setup</button><button type="button" data-tab="location">Location</button><button type="button" data-tab="system">Network &amp; system</button><button type="button" data-tab="migration">Restore backup</button><span class="setup-break">Advanced setup</span><button type="button" data-tab="expert">')
h=rep(h,'<button type="button" data-tab="system">Network &amp; system</button><button id="stop_all"','<button id="stop_all"')
h=rep(h,'<form id="form">',(src/"panel.html").read_text()+'<form id="form">')
h=rep(h,'<h3>Backup</h3>','<h3>System time zone</h3><div class="fields"><label>IANA time zone<input id="site_timezone" placeholder="Australia/Sydney"></label></div><button type="button" id="browser_timezone">Use browser time zone</button> <button type="button" id="save_timezone">Save time zone</button><h3>Backup</h3>')
h=re.sub(r'(/admin/config\.js)(?:\?v=[^"]+)?',r'\1?v=setup51',h,count=1)
h=re.sub(r'FrankenFox-Pi V1\.0 [^·<]+·','FrankenFox-Pi V1.0 Test 5.1 ·',h)
files["web/config.html"]=h
j=files["web/config.js"]
j=rep(j,'$( "not real" )','') if False else j
j=rep(j,'$("display_result").textContent=s;', '$("display_result").textContent=s;$("location_result").textContent=s;$("import_result").textContent=s;')
j=rep(j,'renderTG();loadAdvanced(d);loadDisplay(d);','renderTG();loadAdvanced(d);loadDisplay(d);loadSetup(d);')
j=rep(j,'currentTab=tab;','currentTab=tab;$("location_panel").hidden=tab!=="location";$("migration_panel").hidden=tab!=="migration";')
j=rep(j,'tabs(location.hash===',(src/"panel.js").read_text()+'\ntabs(location.hash===')
files["web/config.js"]=j
files["web/config.css"]+="\n/* FF_SETUP51 */\n.setup-break{flex-basis:100%;font-weight:700;color:#55d8dc;margin-top:12px} #import_fields{max-height:420px;overflow:auto} #import_fields label{display:flex;align-items:center;gap:8px;margin:8px 0} #import_fields input{width:auto}\n"
for k,s in files.items():(root/k).write_text(s)
