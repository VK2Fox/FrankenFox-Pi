import importlib.util, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import sys
spec=importlib.util.spec_from_file_location("radioctl",sys.argv.pop(1))
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
class Boot(unittest.TestCase):
 def test_fresh_and_approved_boot(self):
  with tempfile.TemporaryDirectory() as t, patch.object(s,"active",return_value=False),patch.object(s,"arm") as arm,patch.object(s,"stop") as stop:
   root=Path(t)
   with patch.object(s,"ARM",root/"radio-enabled"),patch.object(s,"AUTO",root/"radio-autostart"):
    s.ARM.touch();s.boot();self.assertFalse(s.ARM.exists());arm.assert_not_called()
    s.AUTO.touch();s.ARM.touch();s.boot();arm.assert_called_once_with(True,True);self.assertFalse(s.ARM.exists())
    arm.side_effect=ValueError("No modem")
    with self.assertRaises(ValueError):s.boot()
    stop.assert_called_once()
 def test_explicit_stop_clears_both(self):
  with tempfile.TemporaryDirectory() as t,patch.object(s,"run"):
   root=Path(t)
   with patch.object(s,"ARM",root/"radio-enabled"),patch.object(s,"AUTO",root/"radio-autostart"):
    s.ARM.touch();s.AUTO.touch();s.stop()
    self.assertFalse(s.ARM.exists());self.assertFalse(s.AUTO.exists())
if __name__=="__main__":unittest.main()
