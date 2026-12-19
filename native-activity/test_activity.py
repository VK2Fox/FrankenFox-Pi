import unittest
import activity,p25_tools
class Tests(unittest.TestCase):
    def test_header(self):self.assertIsNone(activity.decode("P25, received RF header",1))
    def test_call(self):
        d=activity.decode("P25, received RF voice transmission from VK2FOX to TG 10",1)
        self.assertEqual((d["source"],d["target"],d["direction"]),("VK2FOX","TG 10","RF"))
    def test_end(self):
        d=activity.decode("P25, received RF end of voice transmission from 5050614 to TG 505, 1.2 seconds, BER: 0.1%",1)
        self.assertEqual((d["event"],d["duration"],d["ber"]),("End","1.2","0.1"))
    def test_network(self):
        self.assertEqual(activity.decode("P25, received network transmission from 1234 to 4321",1)["target"],"ID 4321")
    def test_hosts(self):
        d=p25_tools.convert("# test\n505 example.net 41000\n1234 ::1 41001\n99 invalid 999999")
        self.assertEqual(len(d["reflectors"]),2)
        self.assertEqual(d["reflectors"][1]["ipv6"],"::1")
    def test_bad(self):
        with self.assertRaises(ValueError):p25_tools.convert("<html>error</html>")
if __name__=="__main__":unittest.main()
