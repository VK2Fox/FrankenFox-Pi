import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import settings_tools as s
class Tests(unittest.TestCase):
    def test_nac(self):
        f=s.FIELDS["P25 RF.NAC"]
        self.assertEqual(s.validate(f,"a1f"),"A1F")
        for v in ("1234","ZZZ","12\n[General]"):
            with self.assertRaises(ValueError):s.validate(f,v)
    def test_preserve_rules(self):
        text="[DMR Network 1]\nPassword=old\nPassAllTG=1\nPassAllTG=2\n[General]\nDaemon=0\n"
        r=s.patch(text,{"DMR Network 1":{"Password":"new","Address":"master.example"}})
        self.assertIn("PassAllTG=1\nPassAllTG=2",r);self.assertIn("Password=new",r);self.assertIn("Daemon=0",r)
    def test_unknown_section(self):
        with self.assertRaises(ValueError):s.patch("[General]\nDaemon=0\n",{"Other":{"A":"B"}})
    def test_secret(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/"DMRGateway.ini").write_text("[DMR Network 1]\nPassword=secret456\n")
            with patch.object(s,"ROOT",root):
                f=next(x for x in s.fields() if x["id"]=="DMR master.Password")
                self.assertTrue(f["configured"]);self.assertEqual(f["value"],"")
    def test_protected_keys(self):
        self.assertFalse(any(f["key"] in ("Daemon","OverrideUIDCheck","RemoteGateway","Protocol","GatewayAddress") for f in s.FIELDS.values()))
        with patch.object(s.data,"stopped"):
            with self.assertRaises(ValueError):s.save({"values":{"MMDVM-Host.Daemon":"1"}})
    def test_ysf(self):
        d=s.ysf_convert("# test\n00009;GB-CQ-UK;Main Reflector;example.com;42000;000;")
        x=d["reflectors"][0];self.assertEqual(x["name"],"CQ-UK");self.assertEqual(x["country"],"GB");self.assertEqual(x["designator"],"00009")
    def test_nxdn_tg(self):
        f=s.FIELDS["NXDN gateway.Static"]
        self.assertEqual(s.validate(f,"505,5050"),"505,5050")
        with self.assertRaises(ValueError):s.validate(f,"65536")
if __name__=="__main__":unittest.main()
