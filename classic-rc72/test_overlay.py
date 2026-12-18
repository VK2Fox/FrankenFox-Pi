import tempfile,unittest,subprocess
from pathlib import Path
from overlay import patch,run,BLOCK
BASE=b".infobox{background:#dd4b39}.intheader{color:white}.network{background:gray}.red{color:red}.green{color:green}"
PHP=b"<?php header('Content-Type: text/css'); ?>\n"+BASE
class Tests(unittest.TestCase):
    def test_patch(self):
        self.assertEqual(patch(PHP,True),PHP+BLOCK)
        self.assertEqual(patch(PHP+BLOCK,True),PHP+BLOCK)
        self.assertEqual(patch(BASE,False),BASE+BLOCK)
        with self.assertRaises(ValueError):patch(PHP+BLOCK+b"custom",True)
    def test_transaction(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"web";backup=Path(d)/"backup";wifi=root/"admin/wifi";wifi.mkdir(parents=True)
            p=wifi/"styles.php";s=wifi/"styles.css";p.write_bytes(PHP);s.write_bytes(BASE)
            run(root,backup,"install")
            self.assertEqual(p.read_bytes(),PHP+BLOCK);self.assertEqual(s.read_bytes(),BASE+BLOCK)
            output=subprocess.check_output(["php",str(p)])
            self.assertIn(BLOCK,output)
            run(root,backup,"install")
            run(root,backup,"rollback")
            self.assertEqual(p.read_bytes(),PHP);self.assertEqual(s.read_bytes(),BASE)
if __name__=="__main__":unittest.main()
