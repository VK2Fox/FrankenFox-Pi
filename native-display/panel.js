// FF_DISPLAY
let displayOriginal={};
function displayType(){
 const type=$("display_type").value;
 $("oled_options").hidden=type!=="OLED";
 $("nextion_options").hidden=type!=="Nextion";
}
function displayValues(){
 const values={};for(const el of $("display_panel").querySelectorAll("[data-display]"))values[el.dataset.display]=el.type==="checkbox"?(el.checked?"1":"0"):el.value;
 return values;
}
function loadDisplay(d){
 const a=d.display??{},v=a.values??{};
 const list=$("nextion_port");list.replaceChildren();
 for(const port of new Set(["modem",v["Nextion.Port"],...(a.ports??[])].filter(Boolean))){
  const o=document.createElement("option");o.value=port;o.textContent=port==="modem"?"Modem (HAT display header)":port;list.append(o);
 }
 for(const el of $("display_panel").querySelectorAll("[data-display]")){
  const val=v[el.dataset.display];if(val===undefined)continue;
  if(el.type==="checkbox")el.checked=val==="1";else el.value=val;
 }
 displayOriginal=displayValues();
 $("display_status").textContent="Driver: "+(a.status??"unknown")+" · I²C interface: "+(a.i2c?"available":"not detected");
 displayType();
}
$("display_type").onchange=displayType;
$("display_save").onclick=()=>{
 const current=displayValues();
 const values=Object.fromEntries(Object.entries(current).filter(([key,val])=>val!==displayOriginal[key]));
 if(!Object.keys(values).length){$("display_result").textContent="No changes to save.";return;}
 action({action:"display_save",values},true);
};
