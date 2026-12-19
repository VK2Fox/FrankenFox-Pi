import unittest
import radioctl
class RadioTests(unittest.TestCase):
    def test_version_v1(self):
        data=b"HS_Hat v1.5.2"
        self.assertEqual(radioctl.parse_version(bytes([224,4+len(data),0,1])+data)["description"],data.decode())
    def test_version_v2(self):
        data=b"MMDVM";frame=bytes([224,23+len(data),0,2])+bytes(19)+data
        self.assertEqual(radioctl.parse_version(frame)["protocol"],2)
    def test_malformed(self):
        for frame in (b"",b"\xe0\x04\x01\x01",b"\xe0\x04\x00\x02"):
            with self.assertRaises(ValueError):radioctl.parse_version(frame)
    def test_repeat_rules(self):
        text="[General]\nId=1\n[DMR Network 1]\nPassAllTG=1\nPassAllTG=2\n"
        actual=radioctl.patch_sections(text,{"General":{"Id":5}})
        self.assertIn("Id=5",actual);self.assertIn("PassAllTG=1\nPassAllTG=2",actual)
if __name__=="__main__":unittest.main()
