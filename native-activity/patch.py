from pathlib import Path
import sys
root=Path(sys.argv[1]);web=root/"web"
def replace(s,old,new):
    if old not in s:raise RuntimeError("Unexpected Test 2 source: "+old[:75])
    return s.replace(old,new,1)
def patch(p,fn):
    s=p.read_text()
    if "FF_TEST3" not in s:p.write_text(fn(s))
def api(s):
    s=replace(s,"import glob","import glob\nimport p25_tools # FF_TEST3")
    s=replace(s,'return {"modem":modem','return {"p25":p25_tools.directory(),"modem":modem')
    s=replace(s,"            a=args(d)",'''            special=d.get("action") in ("p25_static","ids") or (d.get("action")=="hosts" and d.get("mode")=="P25")
            a=None if special else args(d)''')
    s=replace(s,"            result=subprocess.run([CTL,*a]",'''            if special:
                try:self.respond(200,{"ok":True,"message":p25_tools.handle(d)})
                except (OSError,ValueError) as e:self.respond(422,{"error":str(e)[:300]})
                return
            result=subprocess.run([CTL,*a]''')
    return s
def html(s):
    add="""<!-- FF_TEST3 --><section class="panel" id="p25"><h3>P25 reflector directory and static talkgroups</h3><p class="muted">Download the directory with the host button above. Static talkgroups stay linked while the gateway runs. For a temporary link, select a TG on your radio. Stop RF before changing saved talkgroups or updating IDs.</p><div class="fields"><label>Find talkgroup or host<input id="tg_search" placeholder="Search by TG or hostname"></label><label>Available talkgroups<select id="tg_list"></select></label></div><button type="button" id="tg_add">Add selected TG</button><div class="fields"><label>Static TGs (comma separated, blank clears)<input id="tg_static" placeholder="e.g. 505, 5050"></label></div><div class="actions"><button id="tg_save" type="button">Save static talkgroups</button><button id="ids" type="button">Update callsign database</button></div><p id="tg_status" class="muted"></p><p id="tg_result" role="status"></p></section>"""
    return replace(s,"</form><footer>","</form>"+add+"<footer>").replace("V1.0 Test 2","V1.0 Test 3")
def js(s):
    s=replace(s,'function message(s){$("result").textContent=s;}','function message(s){$("result").textContent=s;$("tg_result").textContent=s;} // FF_TEST3')
    s=replace(s,'dirty=false;loaded=true;', 'dirty=false;loaded=true;tgData=d.p25?.directory??[];$("tg_static").value=d.p25?.static??"";renderTG();')
    extra=r'''
let tgData=[];
function renderTG(){const q=$("tg_search").value.trim().toLowerCase(), list=$("tg_list");list.replaceChildren();for(const item of tgData.filter(x=>String(x.tg).includes(q)||x.host.toLowerCase().includes(q))){const opt=document.createElement("option");opt.value=item.tg;opt.textContent="TG "+item.tg+" · "+item.host;list.append(opt);}$("tg_status").textContent=list.options.length+" matching entries / "+tgData.length+" loaded";}
$("tg_search").oninput=renderTG;
$("tg_add").onclick=()=>{const v=$("tg_list").value;if(!v)return;const a=$("tg_static").value.split(",").map(x=>x.trim()).filter(Boolean);if(!a.includes(v))a.push(v);$("tg_static").value=a.join(",");};
$("tg_save").onclick=()=>action({action:"p25_static",value:$("tg_static").value.replace(/\s/g,"")},true);
$("ids").onclick=()=>action({action:"ids"});
'''
    return replace(s,'buttons();reload(true);',extra+'\nbuttons();reload(true);')
def dashboard(s):
    h='''<!-- FF_TEST3 --><h3>P25 last heard</h3><p><a href="/admin/config/#p25">Talkgroup directory and configuration</a></p><p class="muted">Only decoded calls have a source and destination. RF headers alone are shown below.</p><div style="overflow-x:auto"><table><thead><tr><th>Time</th><th>Source</th><th>Callsign / ID</th><th>Target</th><th>Event</th><th>Duration</th><th>BER</th></tr></thead><tbody id="calls"></tbody></table></div><h3>Raw RF and gateway events</h3>'''
    return replace(s,'<h3>RF activity</h3>',h).replace("V1.0-test1","V1.0-test3").replace("Auto-refresh: 60 seconds","Auto-refresh: 10 seconds")
def dashjs(s):
    addition='''// FF_TEST3
if($("calls")){const body=$("calls");body.replaceChildren();const list=d.activity?.calls??[];if(!list.length){const tr=document.createElement("tr");const td=document.createElement("td");td.colSpan=7;td.textContent="No decoded P25 voice calls yet.";tr.append(td);body.append(tr);}for(const c of list){const tr=document.createElement("tr");for(const v of [new Date(c.time*1000).toLocaleTimeString(),c.direction,c.source,c.target,c.event,c.duration==null?"—":c.duration+" s",c.ber==null?"—":c.ber+"%"])row(tr,"td",v);body.append(tr);}}
'''
    return replace(s,'put("updated","Updated "',addition+'put("updated","Updated "').replace('admin?120000:60000','admin?120000:10000')
for path,fn in [(root/"config_api.py",api),(web/"config.html",html),(web/"config.js",js),(web/"dashboard.html",dashboard),(web/"app.js",dashjs)]:patch(path,fn)
