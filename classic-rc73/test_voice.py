import tempfile
from pathlib import Path
import unittest
import voice
class TestVoice(unittest.TestCase):
    def test_missing_and_existing(self):
        original=b"[General]\nCallsign=VK2FOX\n[Network]\nPort=42010\n"
        updated=voice.rewrite(original,True,"en_GB",voice.DEFAULT)
        self.assertIn(original.rstrip(),updated)
        self.assertEqual(voice.settings(updated)["Enabled"],"1")
        self.assertEqual(voice.rewrite(updated,True,"en_GB",voice.DEFAULT),updated)
        current=b"[Voice]\nEnabled=1\nDirectory=\nLanguage=\nAnnounceStatic=1\n[Network]\nPort=42010\n"
        fixed=voice.rewrite(current,False,"en_GB",voice.DEFAULT)
        self.assertIn(b"AnnounceStatic=1\n[Network]\nPort=42010",fixed)
        self.assertEqual(voice.settings(fixed)["Enabled"],"0")
    def test_audio_pair(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            self.assertFalse(voice.valid_pair(p,"en_GB"))
            (p/"en_GB.imbe").write_bytes(bytes(11*32))
            (p/"en_GB.indx").write_text("\n".join(f"{k}\t{i}\t1" for i,k in enumerate([*map(str,range(10)),"linked","notlinked"])))
            self.assertTrue(voice.valid_pair(p,"en_GB"))
            (p/"en_GB.imbe").write_bytes(bytes(11))
            self.assertFalse(voice.valid_pair(p,"en_GB"))
if __name__=="__main__":unittest.main()
