from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
if 'FF_DISPLAY' not in s:raise SystemExit('Requires Test 4.2 Display tab')
if 'FF_OLED_IDLE' in s:sys.exit(0)
old='<label><input type="checkbox" data-display="OLED.LogoScreensaver"> Logo screensaver</label>'
if old not in s:raise SystemExit('Missing original Display option')
s=s.replace(old,'''<!-- FF_OLED_IDLE -->
<label>Dim after idle (seconds; 0 = off)<input type="number" min="0" max="86400" data-display="OLED.DimAfter"></label>
<label>Dimmed contrast (0–255)<input type="number" min="0" max="255" data-display="OLED.IdleBrightness"></label>
<label>Sleep after idle (seconds; 0 = off)<input type="number" min="0" max="86400" data-display="OLED.SleepAfter"></label>''')
s=s.replace('Scroll idle logo','Slow idle text shift (optional)')
s=s.replace('Four-wire I²C screens on /dev/i2c-1, address 0x3C. Enable I²C in raspi-config if unavailable.','Four-wire I²C screens on /dev/i2c-1, address 0x3C. The static FrankenFox idle screen replaces the legacy logo screensaver. Optional dimming and sleep apply only during idle; a call restores the display.')
s=s.replace('V1.0 Test 4.2','V1.0 Test 4.3')
p.write_text(s)
