"""Install MHz presentation only; keep API and on-disk frequencies in integer Hz."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);src=Path(__file__).parent
def rep(s,a,b):
 if s.count(a)!=1:raise ValueError("Unexpected source: "+a[:80])
 return s.replace(a,b,1)
html=root/'config.html';js=root/'config.js'
s=html.read_text();j=js.read_text()
if '<!-- FF_FREQ_MHZ -->' in s and '// FF_FREQ_MHZ:' in j:sys.exit(0)
if '<!-- FF_FREQ_MHZ -->' in s or '// FF_FREQ_MHZ:' in j:raise SystemExit("Partial MHz upgrade detected")
for label,name in [('RX','rx'),('TX','tx')]:
 s=rep(s,f'{label} frequency (Hz)<input name="{name}" type="number" min="1000000" max="1000000000" required>',f'{label} frequency (MHz)<input name="{name}" type="text" inputmode="decimal" maxlength="9" pattern="[0-9]{{1,4}}([.][0-9]{{0,4}})?" placeholder="440.5000" required>')
s=rep(s,'Enter frequencies in Hz (440.500 MHz is 440500000 Hz).','<!-- FF_FREQ_MHZ -->Enter frequencies in MHz (e.g. 440.5 becomes 440.5000). Up to four decimal places; unused places are filled with zeros.')
s=rep(s,'src="/admin/config.js"','src="/admin/config.js?v=mhz45"')
s=s.replace('V1.0 Test 4.4','V1.0 Test 4.5')
j=rep(j,'let busy=false,loaded=false,dirty=false;','let busy=false,loaded=false,dirty=false;\n'+(src/'frequency.js').read_text())
j=rep(j,'else el.value=v;}','''else if(k==="rx"||k==="tx"){el.setCustomValidity("");try{el.value=hzToMhz(v);}catch(e){el.value="";message(e.message);}}else el.value=v;}''')
j=rep(j,'data.callsign=data.callsign.toUpperCase();action({action:"save",...data},true);','''data.callsign=data.callsign.toUpperCase();try{for(const k of ["rx","tx"]){data[k]=mhzToHz(data[k]);form.elements[k].value=hzToMhz(data[k]);}}catch(e){message(e.message);return;}action({action:"save",...data},true);''')
j=rep(j,'form.addEventListener("input",e=>','''for(const name of ["rx","tx"]){const el=form.elements[name];el.addEventListener("blur",()=>formatFrequency(el));el.addEventListener("input",()=>el.setCustomValidity(""));}\nform.addEventListener("input",e=>''')
html.write_text(s);js.write_text(j)
