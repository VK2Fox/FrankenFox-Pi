"""Add explicit Wi-Fi autoconnect choice to native configuration."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);web=root/"web"
def rep(s,a,b):
 if s.count(a)!=1:raise ValueError("Unexpected source: "+a[:80])
 return s.replace(a,b,1)
p=root/"settings_tools.py";h=web/"config.html";j=web/"config.js"
s=p.read_text();html=h.read_text();js=j.read_text()
marks=["# FF_WIFI_BOOT" in s,"<!-- FF_WIFI_BOOT -->" in html,"autoconnect:$(\"wifi_autoconnect\").checked" in js]
if all(marks):sys.exit(0)
if any(marks):raise SystemExit("Partial Wi-Fi upgrade detected")
s=rep(s,'ssid=d.get("ssid");psk=d.get("password")','''ssid=d.get("ssid");psk=d.get("password")
    # FF_WIFI_BOOT: only an explicit boolean may enable automatic connections.
    auto=d.get("autoconnect",False)
    if type(auto) is not bool:raise ValueError("Invalid Wi-Fi autoconnect setting")''')
s=rep(s,'autoconnect=false\\n[wifi]','autoconnect={str(auto).lower()}\\n[wifi]')
s=rep(s,'return "Wi-Fi profile saved, not connected. To connect manually use sudo nmcli connection up uuid "+profile','''return ("Wi-Fi profile saved with automatic connection enabled. Check the live network status after saving/rebooting." if auto else "Wi-Fi profile saved with automatic connection disabled.")+" To connect manually use sudo nmcli connection up uuid "+profile''')
html=rep(html,'<button id="wifi_save" type="button">Save Wi-Fi profile</button><p class="muted">Profile is saved without joining the network. Activation remains manual to avoid losing access. Set Wi-Fi country first using raspi-config if required.</p>','''<!-- FF_WIFI_BOOT --><label class="check"><input type="checkbox" id="wifi_autoconnect" checked> Connect automatically, including at boot</label><button id="wifi_save" type="button">Save Wi-Fi profile</button><p class="muted">Keep Ethernet connected while testing. NetworkManager may connect immediately when automatic connection is enabled. Set Wi-Fi country using raspi-config if required. The network status above shows live connections after reloading saved settings.</p>''')
html=rep(html,'src="/admin/config.js?v=mhz45"','src="/admin/config.js?v=wifi46"') if 'src="/admin/config.js?v=mhz45"' in html else rep(html,'src="/admin/config.js"','src="/admin/config.js?v=wifi46"')
html=html.replace("V1.0 Test 4.5","V1.0 Test 4.6")
js=rep(js,'ssid:$("wifi_ssid").value,password','ssid:$("wifi_ssid").value,password,autoconnect:$("wifi_autoconnect").checked')
p.write_text(s);h.write_text(html);j.write_text(js)
