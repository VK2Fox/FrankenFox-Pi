import tempfile
import unittest
from pathlib import Path
from overlay import run, patch, LINK, ASSETS
PAGE=b'<?php // native code\n?>\n<html><head><!-- FrankenFox RC6.1 --></head><body><div class="footer">Pi-Star upstream credits</div></body></html>'
PARTIAL=b'<?php echo "<html><head></head><body>no literal markup</body></html>"; ?>'
class Tests(unittest.TestCase):
    def test_patch(self):
        p=patch(PAGE)
        self.assertIn(LINK,p)
        self.assertEqual(patch(p),p)
        self.assertIn(b'Pi-Star upstream credits',p)
        self.assertIsNone(patch(PARTIAL))
    def test_nested_and_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root,backup=Path(d)/"web",Path(d)/"backup"
            (root/"css").mkdir(parents=True)
            (root/"admin/expert").mkdir(parents=True)
            index=root/"index.php"; index.write_bytes(PAGE)
            expert=root/"admin/expert/index.php";expert.write_bytes(PAGE)
            ajax=root/"admin/ajax.php";ajax.write_bytes(PARTIAL)
            run(root,backup,"install")
            self.assertEqual(index.read_bytes(),patch(PAGE))
            self.assertEqual(expert.read_bytes(),patch(PAGE))
            self.assertEqual(ajax.read_bytes(),PARTIAL)
            for rel,data in ASSETS.items():self.assertEqual((root/rel).read_bytes(),data)
            run(root,backup,"install")
            run(root,backup,"rollback")
            self.assertEqual(index.read_bytes(),PAGE)
            self.assertEqual(expert.read_bytes(),PAGE)
if __name__=="__main__":unittest.main()
