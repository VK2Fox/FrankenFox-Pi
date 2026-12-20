// FF_TEST4
let advancedFields=[],systemInfo={},directories={},currentTab="basic";
const groups={expert:["General","Modem"],dmr:["DMR RF","DMR network","DMR master","DMR gateway","DMRGateway location","DMRGateway information"],p25:["P25 RF","P25 gateway","P25 voice","P25Gateway location"],ysf:["YSF RF","YSF gateway","YSFGateway location","YSFGateway information"],nxdn:["NXDN RF","NXDN gateway","NXDN voice","NXDNGateway location","NXDNGateway information"],dstar:["D-Star RF"]};
function renderAdvanced(){
 const parent=$("advanced_fields");parent.replaceChildren();
 for(const name of groups[currentTab]??[]){
  const section=document.createElement("section");const title=document.createElement("h3");title.textContent=name;section.append(title);
  const fields=document.createElement("div");fields.className="fields";
  for(const f of advancedFields.filter(x=>x.group===name)){
   const label=document.createElement("label");label.textContent=f.label;
   const el=document.createElement("input");el.dataset.setting=f.id;el.dataset.kind=f.kind;
   if(f.kind==="bool"){el.type="checkbox";el.checked=f.value==="1";el.dataset.initial=el.checked?"1":"0";}
   else {el.type=f.kind==="secret"?"password":f.kind==="int"?"number":"text";el.value=f.value;el.dataset.initial=f.value;if(f.kind==="int"){el.min=f.lo;el.max=f.hi;el.step=1;}if(f.kind==="secret"){el.autocomplete="new-password";el.placeholder=f.configured?"Password configured":"Enter password";}}
   label.append(el);fields.append(label);
  }
  section.append(fields);parent.append(section);
 }
 $("advanced_host").hidden=!["p25","ysf","nxdn"].includes(currentTab);
 $("advanced_directory").hidden=!["ysf","nxdn"].includes(currentTab);renderDirectory();
 $("advanced_title").textContent=currentTab==="expert"?"Modem and advanced radio settings":currentTab.toUpperCase()+" settings";
}
function tabs(tab){
 currentTab=tab;form.hidden=tab!=="basic";$("p25").hidden=tab!=="p25"&&tab!=="basic";$("advanced_panel").hidden=!groups[tab];$("system_panel").hidden=tab!=="system";
 for(const b of $("setting_tabs").querySelectorAll("button"))b.classList.toggle("active",b.dataset.tab===tab);
 renderAdvanced();
}
function loadAdvanced(d){advancedFields=d.expert??[];systemInfo=d.system??{};directories=d.directories??{};$("sys_hostname").value=systemInfo.hostname??"";$("sys_addresses").textContent="IP addresses: "+(systemInfo.addresses??"");$("sys_network").textContent=systemInfo.network??"";renderAdvanced();}
function renderDirectory(){const q=$("advanced_search").value.toLowerCase(),sel=$("advanced_tg");sel.replaceChildren();for(const item of (directories[currentTab.toUpperCase()]??[]).filter(r=>r.id.includes(q)||r.label.toLowerCase().includes(q))){const opt=document.createElement("option");opt.value=item.id;opt.textContent=item.id+" · "+item.label;sel.append(opt);}}
$("advanced_search").oninput=renderDirectory;
$("advanced_choose").onclick=()=>{const id=$("advanced_tg").value,item=(directories[currentTab.toUpperCase()]??[]).find(r=>r.id===id);if(!item)return;const el=Array.from($("advanced_fields").querySelectorAll("input[data-setting]")).find(x=>x.dataset.setting===(currentTab==="ysf"?"YSF gateway.Startup":"NXDN gateway.Static"));if(el){if(currentTab==="ysf")el.value=item.label;else el.value=[...new Set([...el.value.split(",").filter(Boolean),id])].join(",");}};
$("stop_all").onclick=()=>action({action:"stop"},true);
$("setting_tabs").addEventListener("click",e=>{if(e.target.dataset.tab){const changed=Array.from($("advanced_fields").querySelectorAll("input[data-setting]")).some(el=>(el.type==="checkbox"?(el.checked?"1":"0"):el.value)!==el.dataset.initial);if(changed&&!window.confirm("Discard unsaved expert changes?"))return;tabs(e.target.dataset.tab);}});
$("advanced_host").onclick=()=>action({action:"hosts",mode:currentTab.toUpperCase()},true);
$("advanced_save").onclick=()=>{const values={};for(const el of $("advanced_fields").querySelectorAll("input[data-setting]")){const v=el.dataset.kind==="bool"?(el.checked?"1":"0"):el.value;if(v!==el.dataset.initial)values[el.dataset.setting]=v;}if(!Object.keys(values).length){$("advanced_result").textContent="No changes to save.";return;}action({action:"expert_save",values},true);};
$("host_save").onclick=()=>action({action:"hostname",value:$("sys_hostname").value},true);
$("wifi_save").onclick=()=>{const password=$("wifi_password").value; $("wifi_password").value="";action({action:"wifi",ssid:$("wifi_ssid").value,password});};
$("backup_save").onclick=()=>action({action:"backup"});
tabs(location.hash==="#p25"?"p25":"basic");
