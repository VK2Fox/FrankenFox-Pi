import tempfile
import unittest
from pathlib import Path
from overlay import run, patch, LINK, BRAND, ASSET, CSS

PAGE = b'<?php // application logic\n?>\n<html><head><link rel="stylesheet" href="css/legacy.php"/></head><body><div class="container"><div class="header"><h1>Pi-Star</h1><a href="/admin/">Admin</a></div><div class="nav">Radio</div><div class="content"><div id="lastHerd">Live activity</div></div><div class="footer">Original credits</div></div></body></html>'
class OverlayTest(unittest.TestCase):
    def test_patch_link_order_and_idempotence(self):
        result=patch(PAGE)
        self.assertIn(LINK,result)
        self.assertIn(BRAND,result)
        self.assertLess(result.index(b"legacy.php"),result.index(LINK))
        self.assertIn(b'<?php // application logic\n?>',result)
        self.assertEqual(patch(result),result)
        with self.assertRaises(ValueError):
            patch(b"<?php echo 'nothing'; ?>")
    def test_install_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root, backup=Path(d)/"web",Path(d)/"backup"
            (root/"css").mkdir(parents=True)
            (root/"admin").mkdir()
            index=root/"index.php"
            index.write_bytes(PAGE)
            (root/"admin"/"index.php").symlink_to(index)
            config=root/"admin"/"configure.php"
            config.write_bytes(PAGE)
            ajax=root/"admin"/"ajax.php"
            ajax.write_bytes(b"<?php echo 'data'; ?>")
            run(root,backup,"install")
            self.assertEqual(index.read_bytes(),patch(PAGE))
            self.assertEqual(config.read_bytes(),patch(PAGE))
            self.assertEqual((root/ASSET).read_bytes(),CSS)
            self.assertEqual(ajax.read_bytes(),b"<?php echo 'data'; ?>")
            run(root,backup,"install")
            run(root,backup,"rollback")
            self.assertEqual(index.read_bytes(),PAGE)
            self.assertEqual(config.read_bytes(),PAGE)

if __name__=="__main__":
    unittest.main()
