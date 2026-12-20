"""Narrow display controls; no modem or RF changes."""
import configparser,glob,os,re,stat,subprocess,sys
from pathlib import Path
import p25_tools as data
ROOT=data.ROOT
FILE='MMDVM-Display.ini'
DEFAULTS={
 'General':{'Display':'Dummy','TemperatureInF':'0','Daemon':'0'},
 'Log':{'MQTTLevel':'0','DisplayLevel':'1'},
 'MQTT':{'Host':'127.0.0.1','Port':'1883','Keepalive':'60','Auth':'0','Name':'display','HostMQTTName':'host','InfoMQTTName':'info','HostConfName':'MMDVM-Host'},
 'OLED':{'Type':'3','Brightness':'0','Invert':'0','Scroll':'0','Rotate':'0','LogoScreensaver':'0','DimAfter':'0','IdleBrightness':'24','SleepAfter':'0','IdlePolicyVersion':'1','PageSeconds':'5','ShowBrand':'1','ShowCallsign':'1','ShowIP':'1','ShowTemperature':'1','ShowRadioID':'0','ShowMode':'0','ShowFrequency':'0','ShowDuplex':'0','ShowClock':'0'},
 'Nextion':{'Port':'modem','Speed':'9600','Brightness':'50','IdleBrightness':'20','ScreenLayout':'2','DisplayClock':'1','UTC':'0','SleepWhenIdle':'0'},
}
KEYS={'General.Display':('Dummy','OLED','Nextion'),'General.TemperatureInF':('0','1'),
 'OLED.Type':('3','6'),'OLED.Brightness':(0,255),'OLED.Invert':('0','1'),'OLED.Scroll':('0','1'),'OLED.Rotate':('0','1'),'OLED.DimAfter':(0,86400),'OLED.IdleBrightness':(0,255),'OLED.SleepAfter':(0,86400),
 'Nextion.Port':None,'Nextion.Speed':('9600','19200','38400','57600','115200'),'Nextion.Brightness':(0,100),'Nextion.IdleBrightness':(0,100),'Nextion.ScreenLayout':('0','2','3'),'Nextion.DisplayClock':('0','1'),'Nextion.UTC':('0','1'),'Nextion.SleepWhenIdle':(0,86400)}
KEYS.update({'OLED.'+k:('0','1') for k in ['ShowBrand', 'ShowCallsign', 'ShowIP', 'ShowTemperature', 'ShowRadioID', 'ShowMode', 'ShowFrequency', 'ShowDuplex', 'ShowClock']})
KEYS['OLED.PageSeconds']=(3,30)
PORT=r'/dev/(?:serial[01]|serial/by-id/[A-Za-z0-9_.:+-]+|tty(?:AMA|USB|ACM|S)[0-9]+)'
def read(name):
 c=configparser.ConfigParser(interpolation=None,strict=False);c.optionxform=str
 c.read(ROOT/name);return c
def config():
 c=configparser.ConfigParser(interpolation=None);c.optionxform=str
 c.read_dict(DEFAULTS);c.read(ROOT/FILE);return c
def migrate():
 c=config()
 old=read(FILE)
 if old.get('OLED','IdlePolicyVersion',fallback='')=='1':return False
 c['OLED']['Scroll']='0'
 c['OLED']['LogoScreensaver']='0'
 c['OLED']['IdlePolicyVersion']='1'
 import io
 result=io.StringIO();c.write(result,space_around_delimiters=False)
 data.atomic(ROOT/FILE,result.getvalue().encode(),0o640)
 return True
def ports():
 return sorted({p for pattern in ('/dev/serial[01]','/dev/serial/by-id/*','/dev/ttyAMA*','/dev/ttyUSB*','/dev/ttyACM*','/dev/ttyS*') for p in glob.glob(pattern) if re.fullmatch(PORT,p) and os.path.exists(p)})
def port_ok(port,host=None):
 if port=='modem':return
 if not re.fullmatch(PORT,port) or not os.path.exists(port) or not stat.S_ISCHR(os.stat(port).st_mode):raise ValueError('Select an available Nextion serial device')
 real=os.path.realpath(port)
 host=host or read('MMDVM-Host.ini').get('Modem','UARTPort',fallback='')
 if host and os.path.realpath(host)==real:raise ValueError('Nextion port conflicts with the RF modem; choose Modem or a separate port')
 if subprocess.run(['systemctl','is-active','--quiet','serial-getty@'+os.path.basename(real)+'.service','getty@'+os.path.basename(real)+'.service'],capture_output=True,timeout=3).returncode==0:raise ValueError('Nextion port is used by a serial login service')
 if Path('/sys/class/tty/console/active').exists() and Path('/sys/class/tty/console/active').read_text().split().count(os.path.basename(real)):raise ValueError('Nextion port is a Linux console')
def validate(key,v):
 if key not in KEYS or not isinstance(v,str):raise ValueError('Unknown display setting')
 rules=KEYS[key]
 if rules is None:
  if v!='modem' and not re.fullmatch(PORT,v):raise ValueError('Invalid display port')
 elif isinstance(rules[0],int):
  if not re.fullmatch(r'[0-9]{1,6}',v) or not rules[0]<=int(v)<=rules[1]:raise ValueError('Display setting out of range: '+key)
  v=str(int(v))
 elif v not in rules:raise ValueError('Invalid display setting: '+key)
 return v
def get():
 c=config()
 try: status=subprocess.run(['systemctl','is-active','frankenfox-display.service'],capture_output=True,text=True,timeout=3).stdout.strip()
 except (OSError,subprocess.TimeoutExpired):status='unknown'
 return {'values':{key:c.get(*key.split('.',1)) for key in KEYS},'ports':ports(),'i2c':Path('/dev/i2c-1').exists(),'status':status or 'unknown'}
def save(d):
 data.stopped()
 values=d.get('values')
 if not isinstance(values,dict) or not values:raise ValueError('No display settings supplied')
 c=config()
 for key,v in values.items():
  v=validate(key,v);sec,k=key.split('.',1);c.set(sec,k,v)
 if c['General']['Display']=='Nextion':port_ok(c['Nextion']['Port'])
 # Recreate only known configuration, never accept arbitrary paths or broker settings.
 for sec,keys in DEFAULTS.items():
  for key in keys:
   if sec+'.'+key not in KEYS:c.set(sec,key,keys[key])
 import io
 result=io.StringIO();c.write(result,space_around_delimiters=False)
 file=ROOT/FILE
 if file.is_file():data.atomic(file.with_suffix('.ini.backup'),file.read_bytes(),0o640)
 data.atomic(file,result.getvalue().encode(),0o640)
 return 'Display settings saved. Start radio to apply; no RF was started.'
def guard():
 c=config();mode=c['General']['Display']
 if mode=='Dummy':return 1
 if mode=='OLED':
  if c['OLED']['Type'] not in ('3','6') or not Path('/dev/i2c-1').exists():raise ValueError('Enable I2C in raspi-config; only type 3/6 supported')
 elif mode=='Nextion':port_ok(c['Nextion']['Port'])
 else:raise ValueError('Unsupported display')
 return 0
if __name__=='__main__':
 try:sys.exit(guard())
 except (ValueError,OSError) as e:print(e,file=sys.stderr);sys.exit(1)
