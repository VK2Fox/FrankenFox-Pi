import tempfile
import unittest
from pathlib import Path
from theme import run, patch, OLD, OLD_CSS, BLOCK

ORIGINAL = b"<?php header('Content-Type: text/css'); ?>\nbody {color:black;}\n"
RC5 = ORIGINAL + b"\n" + OLD + b"\n" + OLD_CSS + b"\n"

class ThemeTest(unittest.TestCase):
    def test_patch(self):
        result = patch(RC5)
        self.assertNotIn(OLD, result)
        self.assertTrue(result.endswith(BLOCK))
        self.assertEqual(patch(result), result)
        with self.assertRaises(ValueError):
            patch(RC5 + b"\ncustom")

    def test_install_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root, backup = Path(d)/"dashboard", Path(d)/"backup"
            p = root/"css"/"pistar-css.php"
            p.parent.mkdir(parents=True)
            p.write_bytes(RC5)
            b = root/"admin"/"css"/"pistar-css.php"
            b.parent.mkdir(parents=True)
            b.write_bytes(ORIGINAL)
            run(root, backup, "install")
            installed = p.read_bytes()
            run(root, backup, "install")
            self.assertEqual(p.read_bytes(), installed)
            b.write_bytes(b.read_bytes()+b"\ncustom")
            with self.assertRaises(RuntimeError):
                run(root, backup, "rollback")
            self.assertEqual(p.read_bytes(), installed)
            b.write_bytes(patch(ORIGINAL))
            run(root, backup, "rollback")
            self.assertEqual(p.read_bytes(), RC5)
            self.assertEqual(b.read_bytes(), ORIGINAL)

if __name__ == "__main__":
    unittest.main()
