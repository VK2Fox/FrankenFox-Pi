"""Publish only the small allowlisted subset that the native display needs."""
import configparser,json,subprocess,time
from pathlib import Path
import paho.mqtt.client as mqtt
ROOT=Path('/etc/frankenfox')
def read(name):
 c=configparser.ConfigParser(interpolation=None,strict=False);c.optionxform=str;c.read(ROOT/name);return c
def messages():
 h=read('MMDVM-Host.ini'); sections={'General':['Callsign','Id','Duplex'],'Modem':['RXFrequency','TXFrequency']}
 sections.update({s:['Enable'] for s in ('D-Star','DMR','System Fusion','P25','NXDN','D-Star Network','DMR Network','System Fusion Network','P25 Network','NXDN Network')})
 yield {'MMDVM-Host':{s:{k:h.get(s,k,fallback='') for k in keys} for s,keys in sections.items()}}
 try:
  a=json.loads(subprocess.check_output(['ip','-j','address','show','up'],text=True,timeout=3))
  addresses=[{'name':i['ifname'],'ipv4':v['local'],'ipv6':''} for i in a if i['ifname']!='lo' for v in i.get('addr_info',[]) if v.get('family')=='inet' and v.get('scope')=='global']
  yield {'Addresses':addresses}
 except (OSError,ValueError,subprocess.SubprocessError):pass
 try:
  temp=float(Path('/sys/class/thermal/thermal_zone0/temp').read_text().strip())/1000
  if 0 <= temp < 150:yield {'CPU':{'temperature':temp}}
 except (OSError,ValueError):pass
 yield {'DMRGateway':{'Info':{'Location':read('DMRGateway.ini').get('Info','Location',fallback='')}}}
def main():
 client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='frankenfox-display-info')
 client.connect('127.0.0.1',1883,60)
 client.loop_start()
 while True:
  for message in messages():client.publish('info/json',json.dumps(message),qos=0,retain=False)
  time.sleep(5)
if __name__=='__main__':main()
