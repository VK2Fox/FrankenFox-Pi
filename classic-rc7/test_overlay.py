import tempfile
import unittest
from pathlib import Path
from overlay import run, patch, LINK, ASSETS
PAGE=b'<?php // original authorization\n?>\n<html><head><!-- FrankenFox RC6.1 --></head><body><div class="container"><div class="header ff-hamhub-header">Brand</div><div id="lastHerd"></div></div></body></html>'
class Tests(unittest.TestCase):
    def test_patch(self):
        updated=patch(PAGE)
        self.assertIn(LINK,updated)
        self.assertEqual(patch(updated),updated)
        self.assertIn(b'<?php // original authorization\n?>',updated)
        with self.assertRaises(ValueError):patch(b'<head></head>')
    def test_transaction(self):
        with tempfile.TemporaryDirectory() as d:
            root,backup=Path(d)/"web",Path(d)/"backup"
            (root/"css").mkdir(parents=True);(root/"admin").mkdir()
            entry=root/"index.php";entry.write_bytes(PAGE)
            (root/"admin/index.php").symlink_to(entry)
            config=root/"admin/configure.php";config.write_bytes(PAGE)
            run(root,backup,"install")
            self.assertEqual(entry.read_bytes(),patch(PAGE))
            for rel,data in ASSETS.items():self.assertEqual((root/rel).read_bytes(),data)
            run(root,backup,"install")
            config.write_bytes(config.read_bytes()+b"changed")
            with self.assertRaises(RuntimeError):run(root,backup,"rollback")
            self.assertEqual(entry.read_bytes(),patch(PAGE))
            config.write_bytes(patch(PAGE))
            run(root,backup,"rollback")
            self.assertEqual(entry.read_bytes(),PAGE)
            self.assertEqual(config.read_bytes(),PAGE)
            for rel in ASSETS:self.assertFalse((root/rel).exists())
if __name__=="__main__":unittest.main()
