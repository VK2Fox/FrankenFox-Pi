"use strict";
const admin=document.body.dataset.page==="admin";
const $=id=>document.getElementById(id);
function put(id,value){if($(id))$(id).textContent=value??"—";}
function uptime(s){return s==null?"—":Math.floor(s/86400)+"d "+Math.floor(s%86400/3600)+"h "+Math.floor(s%3600/60)+"m";}
function row(parent,tag,value){const el=document.createElement(tag);el.textContent=value;parent.appendChild(el);}
let busy=false;
async function refresh(){if(busy)return;busy=true;try{
const res=await fetch(admin?"/api/admin":"/api/status",{cache:"no-store"});if(!res.ok)throw Error(res.status);const d=await res.json();
put("model",d.model);put("hostname",d.hostname);put("uptime",uptime(d.uptime));put("temperature",d.temperature==null?"—":d.temperature+" °C");put("memory",d.memory_percent==null?"—":d.memory_percent+"%");put("engine",d.engine_installed?d.engine_status:"Not installed");put("armed",d.radio_armed?"Armed":"Disabled");
if(admin){const services=$("services");services.replaceChildren();Object.entries(d.services).forEach(([name,state])=>{row(services,"dt",name);row(services,"dd",state);});const ports=$("ports");ports.replaceChildren();if(!d.serial_candidates.length){const tr=document.createElement("tr");row(tr,"td","None detected");row(tr,"td","—");ports.append(tr);}else d.serial_candidates.forEach(p=>{const tr=document.createElement("tr");row(tr,"td",p.path);row(tr,"td",p.target);ports.append(tr);});put("config",d.radio_config?"Configuration file present":"Configuration file missing");}
put("updated","Updated "+new Date(d.timestamp*1000).toLocaleTimeString());
}catch(e){put("updated","Connection unavailable — status may be stale");}finally{busy=false;}}
$("refresh").addEventListener("click",refresh);refresh();setInterval(()=>{if(!document.hidden)refresh();},admin?120000:60000);
