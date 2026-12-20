from pathlib import Path
import sys,re
root=Path(sys.argv[1]);web=root/"web";source=Path(__file__).parent
def replace(s,old,new):
    if old not in s:raise RuntimeError("Unexpected Test 3 source: "+old[:90])
    return s.replace(old,new,1)
def patch(p,fn):
    s=p.read_text()
    if "FF_TEST4" not in s:p.write_text(fn(s))
def api(s):
    s=replace(s,"import p25_tools # FF_TEST3","import p25_tools # FF_TEST3\nimport settings_tools # FF_TEST4")
    s=replace(s,'return {"p25":p25_tools.directory(),','return {"expert":settings_tools.fields(),"directories":settings_tools.directories(),"system":settings_tools.system_info(),"p25":p25_tools.directory(),')
    s=replace(s,'special=d.get("action") in ("p25_static","ids") or (d.get("action")=="hosts" and d.get("mode")=="P25")','advanced=d.get("action") in ("expert_save","backup","hostname","wifi") or (d.get("action")=="hosts" and d.get("mode") in ("YSF","NXDN"))\n            special=advanced or d.get("action") in ("p25_static","ids") or (d.get("action")=="hosts" and d.get("mode")=="P25")')
    s=replace(s,'try:self.respond(200,{"ok":True,"message":p25_tools.handle(d)})','try:self.respond(200,{"ok":True,"message":(settings_tools.handle(d) if advanced else p25_tools.handle(d))})')
    s=replace(s,'except (OSError,ValueError) as e:self.respond(422,{"error":str(e)[:300]})','except (OSError,ValueError) as e:self.respond(422,{"error":str(e)[:300]})\n                except (subprocess.CalledProcessError,subprocess.TimeoutExpired):self.respond(422,{"error":"System operation failed; check local service status"})')
    return s
def config(s):
    s=replace(s,'<form id="form">',(source/"panels.html").read_text()+'<form id="form">')
    return s.replace("V1.0 Test 3","V1.0 Test 4").replace("DMR master credentials currently require local editing of /etc/frankenfox/DMRGateway.ini.","Configure the DMR master in the DMR tab.")
def js(s):
    s=replace(s,'$("tg_result").textContent=s;', '$("tg_result").textContent=s;$("advanced_result").textContent=s;$("system_result").textContent=s;$("nav_result").textContent=s;')
    s=replace(s,'renderTG();}catch(e)', 'renderTG();loadAdvanced(d);}catch(e)')
    s=replace(s,'buttons();reload(true);',(source/"panels.js").read_text()+'\nbuttons();reload(true);')
    return s
def dashboard(s):
    pattern=r'<h3>Raw RF and gateway events</h3>(<p id="selection".*?</p>)<table><thead><tr><th>Time</th><th>Service</th><th>Event</th></tr></thead><tbody id="activity"></tbody></table>'
    s,n=re.subn(pattern,r'<!-- FF_TEST4 -->\1',s,count=1)
    if n!=1:raise RuntimeError("Raw activity table not found")
    return s.replace("V1.0-test3","V1.0-test4").replace("Only decoded calls have a source and destination. RF headers alone are shown below.","Decoded P25 voice calls.")
def admin(s):
    return replace(s,'</section></div></div><footer>','</section><!-- FF_TEST4 --><section class="panel"><h3>Radio diagnostics</h3><p class="muted">Recent RF and gateway events.</p><div style="overflow-x:auto"><table><thead><tr><th>Time</th><th>Service</th><th>Event</th></tr></thead><tbody id="activity"></tbody></table></div></section></div></div><footer>')
def app(s):
    s=replace(s,'    return data','    # FF_TEST4: raw diagnostics are available only on the authenticated API.\n    if not admin and isinstance(data.get("activity"),dict):data["activity"]={k:v for k,v in data["activity"].items() if k!="rows"}\n    return data')
    return s.replace('"1.0-test1"','"1.0-test4"')
def css(s):return s+"\n"+(source/"extra.css").read_text()
for path,fn in [(root/"config_api.py",api),(root/"app.py",app),(web/"config.html",config),(web/"config.js",js),(web/"config.css",css),(web/"dashboard.html",dashboard),(web/"admin.html",admin)]:patch(path,fn)
