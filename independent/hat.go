package main

import (
 "os"
 "path/filepath"
 "strings"
 "sort"
)

type HatPort struct {
 Path string `json:"path"`
 Device string `json:"device"`
 Kind string `json:"kind"`
 Description string `json:"description"`
 Console bool `json:"console"`
}
type HatDiscovery struct {
 Model string `json:"model"`
 Vendor string `json:"vendor"`
 Product string `json:"product"`
 ProductID string `json:"product_id"`
 ProductVersion string `json:"product_version"`
 State string `json:"state"`
 Ports []HatPort `json:"ports"`
 Suggested string `json:"suggested"`
 Firmware string `json:"firmware"`
}
func readHatText(p string) string {
 f,e:=os.Open(p);if e!=nil{return ""};defer f.Close()
 b:=make([]byte,1024);n,_:=f.Read(b);return strings.TrimSpace(strings.Trim(string(b[:n]),"\x00"))
}
func discoverHat(root string) HatDiscovery {
 at:=func(p string)string{return filepath.Join(root,strings.TrimPrefix(p,"/"))}
 d:=HatDiscovery{Ports:[]HatPort{},Firmware:"Not queried",State:"No HAT identity found"}
 d.Model=readHatText(at("/proc/device-tree/model"))
 for _,dir:=range []string{"/proc/device-tree/hat","/sys/firmware/devicetree/base/hat"}{
  if _,e:=os.Stat(at(dir));e==nil{
   d.Vendor=readHatText(at(dir+"/vendor"));d.Product=readHatText(at(dir+"/product"));d.ProductID=readHatText(at(dir+"/product_id"));d.ProductVersion=readHatText(at(dir+"/product_ver"));break
  }
 }
 identity:=strings.ToLower(d.Vendor+" "+d.Product)
 known:=strings.Contains(identity,"mmdvm")||strings.Contains(identity,"zumspot")||strings.Contains(identity,"jumbospot")
 if known{d.State="MMDVM-family HAT identity reported by firmware"}else if d.Product!=""||d.Vendor!=""{d.State="HAT EEPROM identity present; modem compatibility unknown"}
 consoles:=map[string]bool{}
 for _,line:=range strings.Split(readHatText(at("/proc/consoles")),"\n"){if fields:=strings.Fields(line);len(fields)>0{consoles[fields[0]]=true}}
 for _,field:=range strings.Fields(readHatText(at("/proc/cmdline"))){if strings.HasPrefix(field,"console="){consoles[strings.Split(strings.TrimPrefix(field,"console="),",")[0]]=true}}
 // Stable USB aliases and header alias first; never open serial nodes.
 patterns:=[]string{"/dev/serial/by-id/*","/dev/serial0","/dev/serial1","/dev/ttyUSB*","/dev/ttyACM*","/dev/ttyAMA*","/dev/ttyS0"}
 seen:=map[string]bool{}
 for _,pattern:=range patterns{
  matches,_:=filepath.Glob(at(pattern));sort.Strings(matches)
  for _,p:=range matches{
   resolved,e:=filepath.EvalSymlinks(p);if e!=nil{continue}
   st,e:=os.Stat(resolved);if e!=nil||st.Mode()&os.ModeCharDevice==0{continue}
   name:=filepath.Base(resolved);if seen[name]{continue};seen[name]=true
   display:="/"+strings.TrimPrefix(strings.TrimPrefix(p,root),"/")
   kind:="UART candidate";if strings.HasPrefix(name,"ttyUSB")||strings.HasPrefix(name,"ttyACM"){kind="USB serial candidate"}
   if display=="/dev/serial0"{kind="Primary UART alias (board dependent)"}
   desc:=""
   node,e:=filepath.EvalSymlinks(at("/sys/class/tty/"+name+"/device"));if e==nil{
    for i:=0;i<6;i++{a:=readHatText(filepath.Join(node,"manufacturer"));b:=readHatText(filepath.Join(node,"product"));if a!=""||b!=""{desc=strings.TrimSpace(a+" "+b);break};next:=filepath.Dir(node);if next==node{break};node=next}
   }
   busy:=consoles[name]||consoles[filepath.Base(p)]
   d.Ports=append(d.Ports,HatPort{display,name,kind,desc,busy})
  }
 }
 // Only suggest an unambiguous USB modem identity; GPIO UART aliases vary on Pi 5.
 candidates:=[]string{}
 for _,p:=range d.Ports{v:=strings.ToLower(p.Description+" "+p.Path);if !p.Console&&p.Kind=="USB serial candidate"&&(strings.Contains(v,"mmdvm")||strings.Contains(v,"zumspot")||strings.Contains(v,"jumbospot")){candidates=append(candidates,p.Path)}}
 if len(candidates)==1{d.Suggested=candidates[0]}
 if !known&&len(d.Ports)>0&&d.State=="No HAT identity found"{d.State="Serial interfaces detected; HAT not confirmed"}
 return d
}

const hatPage=head+`<nav><a href="/">Dashboard</a><a class="active" href="/config">Configuration</a><a href="/admin">Admin</a></nav><main><section><h2>MMDVM HAT discovery</h2><div class="body"><p>Automatically read HAT identity and list available modem interfaces. No serial commands, GPIO changes, configuration writes or RF transmission are performed.</p><button id="scan" style="background:#55d8dc;color:#0b1420;border:0;padding:10px 18px;border-radius:4px;font-weight:bold;cursor:pointer">Auto find HAT</button><p id="result" role="status">Scanning…</p><dl id="identity"></dl><div class="scroll"><table><thead><tr><th>Device path</th><th>Resolved device</th><th>Interface</th><th>USB identity</th><th>Console check</th></tr></thead><tbody id="ports"></tbody></table></div><p id="suggestion"></p><h2>Active modem identification</h2><p>Select the interface physically connected to your MMDVM modem. On Pi 5 GPIO HATs this is normally ttyAMA0, not ttyAMA10. Stop any radio or calibration software first.</p><select id="probeport"></select> <button id="probe" disabled>Identify modem</button><pre id="probeout" style="white-space:pre-wrap" role="status"></pre><p class="muted">Many MMDVM HS HATs have no identification EEPROM. An available UART is not proof of a modem. On Pi 5, the primary serial alias may refer to the debug UART instead of the GPIO header. Confirm the actual HAT wiring before configuring MMDVMHost. Console checks do not establish exclusive serial access. Use Identify modem to send a version-only query. No automatic GPIO reset or RF configuration is performed.</p></div></section></main><script>
async function scan(){const button=document.getElementById('scan');button.disabled=true;document.getElementById('result').textContent='Scanning…';try{const r=await fetch('/api/admin/hat',{cache:'no-store'});if(!r.ok)throw Error();const d=await r.json();document.getElementById('result').textContent=d.state;const info=document.getElementById('identity');info.textContent='';for(const pair of [['Pi model',d.model],['HAT vendor',d.vendor],['HAT product',d.product],['Product ID',d.product_id],['Product version',d.product_version],['Modem firmware',d.firmware]]){const a=document.createElement('dt');a.textContent=pair[0];const b=document.createElement('dd');b.textContent=pair[1]||'Not reported';info.append(a,b)}const sel=document.getElementById('probeport');sel.textContent='';const blank=document.createElement('option');blank.value='';blank.textContent='Select connected modem';sel.append(blank);for(const p of d.ports){if(p.console||p.device==='ttyAMA10')continue;const o=document.createElement('option');o.value=p.path;o.textContent=p.path+' ('+p.device+')';sel.append(o);if(p.device==='ttyAMA0'&&d.model.includes('Raspberry Pi 5'))sel.value=p.path}document.getElementById('probe').disabled=!sel.value;const body=document.getElementById('ports');body.textContent='';for(const p of d.ports){const tr=document.createElement('tr');for(const value of [p.path,p.device,p.kind,p.description||'Not reported',p.console?'Console in use — do not select':'No console detected']){const td=document.createElement('td');td.textContent=value;tr.append(td)}body.append(tr)}if(!d.ports.length){const tr=document.createElement('tr');const td=document.createElement('td');td.colSpan=5;td.textContent='No serial interfaces found';tr.append(td);body.append(tr)}document.getElementById('suggestion').textContent=d.suggested?'Suggested USB modem candidate: '+d.suggested+' (not yet verified)':'No unambiguous modem candidate; manual confirmation required.'}catch(e){document.getElementById('result').textContent='Discovery unavailable'}finally{button.disabled=false}}
document.getElementById('probeport').addEventListener('change',e=>document.getElementById('probe').disabled=!e.target.value);
document.getElementById('probe').addEventListener('click',async()=>{const b=document.getElementById('probe');const o=document.getElementById('probeout');const port=document.getElementById('probeport').value;if(!port||!confirm('Confirm this interface is connected to the MMDVM modem and no other program is using it.'))return;b.disabled=true;o.textContent='Querying modem…';try{const r=await fetch('/api/admin/probe',{method:'POST',headers:{'Content-Type':'application/json','X-FrankenFox-Probe':'1'},body:JSON.stringify({port:port})});const d=await r.json();o.textContent=d.error||('Modem identified\u005cnPort: '+d.port+'\u005cnBaud: '+d.baud+'\u005cnProtocol: '+d.protocol+'\u005cnFirmware: '+d.description)}catch(e){o.textContent='Probe request failed'}finally{b.disabled=false}});
document.getElementById('scan').addEventListener('click',scan);scan();
</script></html>`
