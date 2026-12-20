// FF_FREQ_MHZ: use integer arithmetic to avoid floating-point RF frequency changes.
function mhzToHz(value){
 const m=/^([0-9]{1,4})(?:\.([0-9]{0,4}))?$/.exec(String(value).trim());
 if(!m)throw Error("Enter MHz with up to four decimal places (e.g. 438.0625).");
 const hz=Number(m[1])*1000000+Number((m[2]||"").padEnd(4,"0"))*100;
 if(hz<1000000||hz>1000000000)throw Error("Frequency must be between 1.0000 and 1000.0000 MHz.");
 return String(hz);
}
function hzToMhz(value){
 const raw=String(value??"");
 if(raw==="")return "";
 if(!/^[0-9]+$/.test(raw))throw Error("Invalid saved frequency.");
 const hz=Number(raw);
 if(!Number.isSafeInteger(hz)||hz<1000000||hz>1000000000||hz%100!==0)
  throw Error("Saved frequency "+raw+" Hz cannot be represented with four MHz decimals. Enter a frequency before saving.");
 return String(Math.floor(hz/1000000))+"."+String((hz%1000000)/100).padStart(4,"0");
}
function formatFrequency(el){
 el.setCustomValidity("");
 if(el.value.trim()==="")return;
 try{el.value=hzToMhz(mhzToHz(el.value));}
 catch(e){el.setCustomValidity(e.message);}
}
