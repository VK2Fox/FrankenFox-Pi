import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import upgrade,voice
PAGE=b'<?php // original server code\n?>\n<html><head></head><body><div class="container"><div class="header">Pi-Star</div><div class="nav">Radio</div><div class="content"><div id="lastHerd">Traffic</div></div><div class="footer">Original credits</div></div></body></html>'
WIFI=b"<?php header('Content-Type: text/css'); ?>\n.infobox{background:red}.intheader{color:white}.network{background:grey}"
class TestUpgrade(unittest.TestCase):
    def test_clean_base_and_repeat_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            tmp=Path(d);web=tmp/"web";(web/"css").mkdir(parents=True)
            wifi=web/"admin/wifi";wifi.mkdir(parents=True)
            (wifi/"styles.php").write_bytes(WIFI)
            (wifi/"styles.css").write_bytes(WIFI.split(b'?>\n')[1])
            index=web/"index.php";index.write_bytes(PAGE)
            (web/"admin/index.php").symlink_to(index)
            config=tmp/"p25gateway";original=b"[General]\nCallsign=VK2FOX\n";config.write_bytes(original)
            state=tmp/"state";state.mkdir()
            audio=tmp/"audio";audio.mkdir()
            (audio/"en_GB.imbe").write_bytes(bytes(11*32))
            (audio/"en_GB.indx").write_text("\n".join(f"{k}\t{i}\t1" for i,k in enumerate([*map(str,range(10)),"linked","notlinked"])))
            with patch.multiple(upgrade,WEB=web,CONFIG=config,STATE=state),patch.multiple(voice,DEFAULT=audio,readable_by_mmdvm=lambda p:True):
                upgrade.install()
                for marker in (b"FrankenFox RC6.1",b"FrankenFox RC7 -->",b"FrankenFox RC7.1 branding",b"FrankenFox RC7.3 refresh"):self.assertIn(marker,index.read_bytes())
                self.assertIn(b"FrankenFox RC7.2 Wi-Fi", (wifi/"styles.php").read_bytes())
                self.assertEqual(voice.settings(config.read_bytes())["Enabled"],"1")
                latest=(state/"latest").read_text()
                upgrade.install()
                self.assertEqual((state/"latest").read_text(),latest)
                upgrade.rollback()
                self.assertEqual(index.read_bytes(),PAGE)
                self.assertEqual(config.read_bytes(),original)
                self.assertEqual((wifi/"styles.php").read_bytes(),WIFI)
                self.assertFalse((web/"frankenfox-rc73.js").exists())
if __name__=="__main__":unittest.main()
