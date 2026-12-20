import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import display_settings as s
class TestDisplay(unittest.TestCase):
 def test_defaults(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(s,'ROOT',Path(tmp)):
   self.assertEqual(s.config()['General']['Display'],'Dummy')
   self.assertEqual(s.guard(),1)
 def test_allowlist(self):
  for k,v in [('General.Display','RF'),('OLED.Type','0'),('OLED.Brightness','256'),('Nextion.ScreenLayout','1'),('Nextion.Port','/etc/passwd'),('MQTT.Host','attacker'),('Nextion.Brightness','101')]:
   with self.assertRaises(ValueError):s.validate(k,v)
  self.assertEqual(s.validate('Nextion.Port','modem'),'modem')
  self.assertEqual(s.validate('Nextion.ScreenLayout','3'),'3')
  self.assertEqual(s.validate('OLED.Type','6'),'6')
 def test_save_and_preserve_rf(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(s,'ROOT',Path(tmp)),patch.object(s.data,'stopped'),patch.object(s.data,'atomic',side_effect=lambda p,b,m:p.write_bytes(b)):
   h=Path(tmp)/'MMDVM-Host.ini';h.write_text('[General]\nCallsign=VK2FOX\n')
   s.save({'values':{'General.Display':'OLED','OLED.Type':'6','OLED.Rotate':'1'}})
   self.assertEqual(s.config()['OLED']['Type'],'6')
   self.assertEqual(s.config()['General']['Display'],'OLED')
   self.assertEqual(h.read_text(),'[General]\nCallsign=VK2FOX\n')
   self.assertEqual(s.config()['MQTT']['Host'],'127.0.0.1')
 def test_active_radio(self):
  with patch.object(s.data,'stopped',side_effect=ValueError('Stop radio')):
   with self.assertRaises(ValueError):s.save({'values':{'General.Display':'OLED'}})
 def test_port_conflict(self):
  with patch.object(s.os.path,'exists',return_value=True),patch.object(s.os,'stat') as st,patch.object(s.stat,'S_ISCHR',return_value=True),patch.object(s.os.path,'realpath',return_value='/dev/ttyAMA0'):
   with self.assertRaisesRegex(ValueError,'conflicts'):s.port_ok('/dev/serial0','/dev/ttyAMA0')
if __name__=='__main__':unittest.main()
