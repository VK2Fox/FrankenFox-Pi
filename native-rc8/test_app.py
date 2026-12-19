import http.client,json,os,socket,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
import app

class Client(http.client.HTTPConnection):
    def __init__(self,path):super().__init__("localhost");self.path=str(path)
    def connect(self):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);self.sock.connect(self.path)

class DashboardTests(unittest.TestCase):
    def test_metrics(self):
        with patch.object(app,"status",return_value="inactive"):
            self.assertNotIn("serial_candidates",app.metrics())
            self.assertIn("serial_candidates",app.metrics(True))
    def test_http(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"sock"
            try: server=app.Server(str(path),app.Handler)
            except PermissionError:
                if os.environ.get("CI"): raise
                self.skipTest("Unix sockets blocked in local sandbox; mandatory in CI")
            with server:
                t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
                try:
                    with patch.object(app,"status",return_value="inactive"):
                        for route,code in [("/",200),("/admin/",200),("/assets/app.js",200),("/assets/frankenfox.svg",200),("/etc/passwd",404),("/assets/../app.py",404),("/api/admin/extra",404)]:
                            c=Client(path);c.request("GET",route);r=c.getresponse();self.assertEqual(r.status,code);r.read();c.close()
                        c=Client(path);c.request("GET","/api/status");r=c.getresponse();data=json.loads(r.read());self.assertNotIn("serial_candidates",data);self.assertIn("engine_status",data);c.close()
                        c=Client(path);c.request("GET","/api/admin");r=c.getresponse();data=json.loads(r.read());self.assertIn("serial_candidates",data);self.assertIn("services",data);c.close()
                        c=Client(path);c.request("POST","/api/admin");self.assertEqual(c.getresponse().status,501);c.close()
                finally:server.shutdown();t.join()
if __name__=="__main__":unittest.main()
