// FF_SETUP51
let imported=null;
function fieldValue(id){return advancedFields.find(f=>f.id===id)?.value??"";}
function loadSetup(d){
 $("site_lat").value=fieldValue("DMRGateway location.Latitude");
 $("site_lon").value=fieldValue("DMRGateway location.Longitude");
 $("site_town").value=fieldValue("DMRGateway information.Location");
 $("site_url").value=fieldValue("DMRGateway information.URL");
 $("site_timezone").value=d.timezone||"";
}
function gridSquare(lat,lon){
 let x=Math.min(lon+180,359.999999),y=Math.min(lat+90,179.999999);
 const a=Math.floor(x/20),b=Math.floor(y/10);x%=20;y%=10;
 const c=Math.floor(x/2),d=Math.floor(y);x%=2;y%=1;
 return String.fromCharCode(65+a,65+b)+c+d+String.fromCharCode(97+Math.floor(x*12),97+Math.floor(y*24));
}
$("auto_location").onclick=()=>{
 if(!navigator.geolocation){$("location_result").textContent="Location unavailable. Enter coordinates manually.";return;}
 $("location_result").textContent="Waiting for browser location permission…";
 navigator.geolocation.getCurrentPosition(p=>{
  const {latitude:lat,longitude:lon}=p.coords;
  $("site_lat").value=lat.toFixed(6);$("site_lon").value=lon.toFixed(6);
  const grid=gridSquare(lat,lon);$("location_grid").textContent="Maidenhead grid: "+grid+" · accuracy approximately "+Math.round(p.coords.accuracy)+" m";
  if(!$("site_town").value)$("site_town").value=grid;
  $("location_result").textContent="Review the coordinates and town/country, then save.";
 },()=>{$("location_result").textContent="Location unavailable or denied. Use trusted HTTPS or enter coordinates manually.";},{enableHighAccuracy:false,timeout:12000,maximumAge:60000});
};
$("auto_url").onclick=()=>{const c=form.elements.callsign.value.trim().toUpperCase();if(/^[A-Z0-9]{3,10}$/.test(c))$("site_url").value="https://www.qrz.com/db/"+c;else $("location_result").textContent="Enter a callsign in Simple Setup first.";};
$("save_location").onclick=()=>{
 if(dirty){$("location_result").textContent="Save or reload unsaved radio settings first.";return;}
 const values={};
 for(const f of advancedFields)if(f.group.endsWith(" location")&&["Latitude","Longitude"].some(k=>f.id.endsWith("."+k)))values[f.id]=f.id.endsWith(".Latitude")?$("site_lat").value.trim():$("site_lon").value.trim();
 values["DMRGateway information.Location"]=$("site_town").value.trim();
 values["DMRGateway information.URL"]=$("site_url").value.trim();
 action({action:"expert_save",values},true);
};
$("browser_timezone").onclick=()=>{$("site_timezone").value=Intl.DateTimeFormat().resolvedOptions().timeZone;};
$("save_timezone").onclick=()=>action({action:"timezone",value:$("site_timezone").value.trim()});
async function setupRequest(a){
 const r=await fetch("/api/config",{method:"POST",headers:{"Content-Type":"application/json","X-FrankenFox-Config":"1"},body:JSON.stringify(a)});
 const d=await r.json();if(!r.ok)throw Error(d.error||d.message||"HTTP "+r.status);return d;
}
$("preview_backup").onclick=async()=>{
 if(busy||!loaded)return;
 const f=$("backup_file").files[0];if(!f||f.size>2*1024*1024){$("import_result").textContent="Select a backup file under 2 MiB.";return;}
 busy=true;buttons();imported=null;$("import_review").hidden=true;
 try{
  const bytes=new Uint8Array(await f.arrayBuffer());let str="";for(let i=0;i<bytes.length;i+=16384)str+=String.fromCharCode(...bytes.subarray(i,i+16384));
  imported=await setupRequest({action:"backup_preview",archive:btoa(str)});
  const container=$("import_fields");container.replaceChildren();
  for(const group of ["basic","expert"]){
   const title=document.createElement("h3");title.textContent=group==="basic"?"Radio setup":"Advanced settings";container.append(title);
   for(const [id,value] of Object.entries(imported[group])){
    const label=document.createElement("label");label.className="check";const input=document.createElement("input");input.type="checkbox";input.dataset.group=group;input.dataset.key=id;input.checked=group==="basic";
    let display=value;if(group==="basic"&&["rx","tx"].includes(id))display=hzToMhz(value)+" MHz";
    label.append(input,document.createTextNode(" "+(advancedFields.find(x=>x.id===id)?.label??id)+": "+display));container.append(label);
   }
  }
  $("import_result").textContent=imported.notes.join(" ");$("import_review").hidden=false;
 }catch(e){$("import_result").textContent=e.message;}finally{busy=false;buttons();}
};
function selectedImport(group){const values={};if(imported)for(const el of $("import_fields").querySelectorAll("input:checked"))if(el.dataset.group===group)values[el.dataset.key]=imported[group][el.dataset.key];return values;}
$("apply_basic").onclick=()=>{
 const values=selectedImport("basic");if(!Object.keys(values).length)return;
 for(const [k,v] of Object.entries(values)){const el=form.elements[k];if(!el)continue;if(el.type==="checkbox")el.checked=v;else el.value=["rx","tx"].includes(k)?hzToMhz(v):v;}
 form.elements.network.checked=false;dirty=true;$("confirm").checked=false;tabs("basic");message("Imported radio values are not saved. Review frequencies, mode and hardware; then Save configuration. Network remains unchecked.");buttons();
};
$("apply_expert").onclick=async()=>{
 const values=selectedImport("expert");if(!Object.keys(values).length){$("import_result").textContent="Select at least one advanced setting.";return;}
 if(dirty){$("import_result").textContent="Save or reload the pending radio setup first.";return;}
 if(!confirm("Save selected advanced settings while radio is stopped?"))return;
 await action({action:"expert_save",values},true);
};
