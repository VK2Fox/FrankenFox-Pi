import unittest,tempfile,os
from pathlib import Path
from unittest.mock import patch
import settings_tools as s
class Wifi(unittest.TestCase):
 def test_profile(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   orig=s.Path
   def path(x):return root if x=="/etc/NetworkManager/system-connections" else orig(x)
   with patch.object(s,"Path",side_effect=path),patch.object(s.data,"stopped"),patch.object(s.data,"atomic"),patch.object(s.subprocess,"run") as run:
    for auto in (True,False):
     result=s.wifi({"ssid":"Lab WiFi","password":"testpassword","autoconnect":auto})
     f=Path(run.call_args.args[0][-1])
     self.assertIn("autoconnect="+str(auto).lower(),f.read_text())
     self.assertNotIn("testpassword",f.read_text()+result)
     self.assertEqual(f.stat().st_mode&0o777,0o600)
    with self.assertRaises(ValueError):s.wifi({"ssid":"Lab WiFi","password":"testpassword","autoconnect":"true"})
if __name__=="__main__":unittest.main()
