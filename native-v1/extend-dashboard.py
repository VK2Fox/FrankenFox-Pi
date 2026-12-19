"""Compose V1 native UI from RC8 source; no Pi-Star dashboard dependencies."""
from pathlib import Path
import sys
base=Path(sys.argv[1]);p=base/"app.py";s=p.read_text()
s=s.replace('"1.0-rc8.0"','"1.0-test1"')
s=s.replace('"ssh.service")','"ssh.service","frankenfox-gateway@DMRGateway.service","frankenfox-gateway@P25Gateway.service","frankenfox-gateway@YSFGateway.service","frankenfox-gateway@NXDNGateway.service")')
s=s.replace('    if admin:data.update(','''    for name in ("modem","selection","activity"):
        try:data[name]=json.loads(read("/var/lib/frankenfox-radio/"+name+".json"))
        except (ValueError,TypeError):data[name]=None
    if not admin:data.pop("modem",None)
    if admin:data.update(''')
p.write_text(s)
p=base/"web/dashboard.html";s=p.read_text()
s=s.replace("RC8.0","V1.0-test1").replace("Network gateways are not configured in V1.0-test1.","DMR, P25, YSF and NXDN gateways are bundled; D-Star RF only.")
s=s.replace('<div class="empty"><strong>No live traffic feed configured</strong><p>V1.0-test1 provides the native host foundation. Modem identification, gateway setup and activity decoding are next-stage features.</p></div><h3>Gateway activity</h3><div class="empty">No configured gateways.</div>', '<p id="selection" class="muted">No radio session configured.</p><table><thead><tr><th>Time</th><th>Service</th><th>Event</th></tr></thead><tbody id="activity"></tbody></table>')
s=s.replace("<span>M17</span>","<span>FM: not enabled</span>")
p.write_text(s)
p=base/"web/admin.html";s=p.read_text().replace("RC8.0 keeps the MMDVM service disabled. Native radio configuration is stored at","V1.0-test1 keeps RF disabled until you explicitly arm it using the local test controller. Native radio configuration is stored at")
s=s.replace('<p id="config">Checking configuration…</p>','<p id="config">Checking configuration…</p><p id="modem">No version response recorded.</p><p id="selection">No radio session configured.</p><p><code>sudo frankenfoxctl status</code> · use the installation guide to probe, configure and arm/disarm.</p>')
p.write_text(s)
p=base/"web/app.js";s=p.read_text()
s=s.replace('put("updated","Updated "', '''if(d.selection)put("selection",d.selection.mode+" · "+d.selection.callsign+" · RX "+d.selection.rx+" Hz · TX "+d.selection.tx+" Hz");
if(d.modem)put("modem","Detected "+d.modem.description+" · protocol "+d.modem.protocol);
if($("activity")){const body=$("activity");body.replaceChildren();const events=d.activity?.rows??[];if(!events.length){const tr=document.createElement("tr");row(tr,"td","—");row(tr,"td","—");row(tr,"td","No matching radio activity recorded.");body.append(tr);}else events.forEach(e=>{const tr=document.createElement("tr");row(tr,"td",new Date(e.time*1000).toLocaleTimeString());row(tr,"td",e.service);row(tr,"td",e.message);body.append(tr);});}
put("updated","Updated "''')
p.write_text(s)
