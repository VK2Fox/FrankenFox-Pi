import unittest
from config_api import args
class Test(unittest.TestCase):
    def test_probe(self):
        self.assertEqual(args(dict(action="probe",port="/dev/ttyAMA0",speed="115200")),["probe","/dev/ttyAMA0","--speed","115200"])
    def test_injection(self):
        with self.assertRaises(ValueError):args(dict(action="probe",port="/dev/ttyAMA0;id",speed="115200"))
    def test_start(self):
        with self.assertRaises(ValueError):args(dict(action="start",confirm="true"))
        self.assertEqual(args(dict(action="start",confirm=True)),["arm","--confirm-rf"])
    def test_save(self):
        d=dict(action="save",mode="P25",callsign="VK2FOX",id="12345",port="/dev/ttyAMA0",speed="115200",rx="440500000",tx="440500000",rx_offset="0",tx_offset="0",rx_level="50",tx_level="10",color_code="1",duplex=False,network=True)
        self.assertIn("--network",args(d))
        d["tx"]="430500000"
        with self.assertRaises(ValueError):args(d)
if __name__=="__main__":unittest.main()
