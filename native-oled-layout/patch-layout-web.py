from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
if 'FF_OLED_LAYOUT' in s:sys.exit(0)
if 'FF_OLED_IDLE' not in s:raise SystemExit('Install Test 4.3 first')
anchor='<label>Sleep after idle (seconds; 0 = off)<input type="number" min="0" max="86400" data-display="OLED.SleepAfter"></label>'
if s.count(anchor)!=1:raise SystemExit('Missing idle settings')
fields=[
 ('ShowBrand','FrankenFox-Pi name'),('ShowCallsign','Callsign and idle status'),('ShowIP','IP address'),
 ('ShowTemperature','CPU temperature'),('ShowRadioID','Radio ID'),('ShowMode','Enabled digital modes'),
 ('ShowFrequency','RX and TX frequencies'),('ShowDuplex','Simplex / duplex'),('ShowClock','Local date and time')]
html='<!-- FF_OLED_LAYOUT --><div style="grid-column:1/-1"><h3>OLED idle information</h3><p>Choose what to show between calls. More than five lines rotate through pages. RF activity takes priority.</p></div>'
html+=''.join(f'<label><input type="checkbox" data-display="OLED.{k}"> {label}</label>' for k,label in fields)
html+='<label>Page interval (seconds)<input type="number" min="3" max="30" data-display="OLED.PageSeconds"></label>'
s=s.replace(anchor,anchor+'\n'+html).replace('V1.0 Test 4.3','V1.0 Test 4.4')
p.write_text(s)
