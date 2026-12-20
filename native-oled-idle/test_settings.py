import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import display_settings as s
class Test(unittest.TestCase):
 def test_migration(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(s,'ROOT',Path(tmp)),patch.object(s.data,'atomic',side_effect=lambda p,b,m:p.write_bytes(b)):
   f=Path(tmp)/s.FILE
   f.write_text('[General]\nDisplay=OLED\n[OLED]\nType=6\nBrightness=48\nScroll=1\nLogoScreensaver=1\n[Nextion]\nBrightness=77\n')
   self.assertTrue(s.migrate());c=s.config()
   self.assertEqual(c['OLED']['Scroll'],'0');self.assertEqual(c['OLED']['LogoScreensaver'],'0')
   self.assertEqual(c['OLED']['Type'],'6');self.assertEqual(c['OLED']['Brightness'],'48')
   self.assertEqual(c['Nextion']['Brightness'],'77')
   self.assertEqual(c['OLED']['SleepAfter'],'0')
   c['OLED']['Scroll']='1'
   with f.open('w') as o:c.write(o)
   self.assertFalse(s.migrate());self.assertEqual(s.config()['OLED']['Scroll'],'1')
 def test_validation(self):
  for k,v in [('OLED.DimAfter','86401'),('OLED.SleepAfter','-1'),('OLED.IdleBrightness','256'),('OLED.LogoScreensaver','1')]:
   with self.assertRaises(ValueError):s.validate(k,v)
  self.assertEqual(s.validate('OLED.SleepAfter','300'),'300')
if __name__=='__main__':unittest.main()
