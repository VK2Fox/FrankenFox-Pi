#!/usr/bin/python3
"""Create per-device TLS and optional local SD-card setup. No default credentials."""
import json,os,re,subprocess,sys
from pathlib import Path
sys.path.insert(0,"/opt/frankenfox-native")
ETC=Path("/etc/frankenfox")
SETUP=Path("/boot/firmware/frankenfox-setup.json")
def run(args,**kw):
 return subprocess.run(args,check=True,**kw)
def password(value):
 if not isinstance(value,str) or not 12<=len(value)<=128 or any(ord(c)<32 for c in value):
  raise ValueError("Admin password must be 12–128 printable characters")
 run(["htpasswd","-ciB",str(ETC/"admin.htpasswd"),"admin"],input=value+"\n",text=True,capture_output=True)
 run(["chown","root:www-data",str(ETC/"admin.htpasswd")])
 os.chmod(ETC/"admin.htpasswd",0o640)
def main():
 os.umask(0o077)
 if not (ETC/"tls.key").is_file() or not (ETC/"tls.crt").is_file():
  run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","365","-subj","/CN=FrankenFox-Pi","-keyout",str(ETC/"tls.key"),"-out",str(ETC/"tls.crt")],capture_output=True)
 if not (ETC/"admin.htpasswd").exists():
  (ETC/"admin.htpasswd").write_text("admin:!\n")
  run(["chown","root:www-data",str(ETC/"admin.htpasswd")])
  os.chmod(ETC/"admin.htpasswd",0o640)
 if not SETUP.is_file():return
 try:
  d=json.loads(SETUP.read_text())
  if not isinstance(d,dict):raise ValueError("Invalid setup")
  if "admin_password" in d:password(d["admin_password"])
  if "wifi_ssid" in d or "wifi_password" in d:
   country=d.get("wifi_country")
   if not isinstance(country,str) or not re.fullmatch("[A-Z]{2}",country):raise ValueError("Invalid WLAN country")
   run(["raspi-config","nonint","do_wifi_country",country],capture_output=True,timeout=30)
   run(["rfkill","unblock","wifi"],capture_output=True,timeout=10)
   run(["nmcli","radio","wifi","on"],capture_output=True,timeout=10)
   import settings_tools
   settings_tools.wifi({"ssid":d.get("wifi_ssid"),"password":d.get("wifi_password"),"autoconnect":True})
  SETUP.unlink()
  print("FrankenFox setup consumed; check Wi-Fi address and web login.")
 except Exception:
  # Never log passwords or the input file; retain for recovery.
  print("FrankenFox boot setup failed. Check local SD setup fields and journal; the setup file was retained.",file=sys.stderr)
  return 1
if __name__=="__main__":sys.exit(main())
