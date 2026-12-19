"""Native FrankenFox dashboard. No Pi-Star dependencies or privileged controls."""
import json, os, glob, socket, socketserver, subprocess, time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parent
WEB=ROOT/"web"
SOCKET=Path(os.environ.get("FRANKENFOX_SOCKET","/run/frankenfox/web.sock"))
ENGINE=Path("/usr/local/lib/frankenfox/MMDVM-Host")
CONFIG=Path("/etc/frankenfox/MMDVM-Host.ini")
ARM=Path("/etc/frankenfox/radio-enabled")
SERVICES=("frankenfox-web.service","frankenfox-mmdvm.service","mosquitto.service","NetworkManager.service","ssh.service")

def read(path,default=""):
    try:return Path(path).read_text().strip().replace("\x00","")
    except OSError:return default

def status(name):
    if name not in SERVICES:return "unknown"
    try:
        p=subprocess.run(["systemctl","is-active",name],capture_output=True,text=True,timeout=2)
        return p.stdout.strip() or "unknown"
    except (OSError,subprocess.TimeoutExpired):return "unknown"

def mem():
    try:
        info={k:int(v.strip().split()[0]) for k,v in (s.split(":",1) for s in read("/proc/meminfo").splitlines())}
        total=info["MemTotal"];return round((total-info["MemAvailable"])/total*100)
    except (KeyError,ValueError,ZeroDivisionError):return None

def serial_candidates():
    patterns=("/dev/serial0","/dev/serial1","/dev/serial/by-id/*","/dev/ttyUSB*","/dev/ttyACM*","/dev/ttyAMA*","/dev/ttyS0")
    return [{"path":p,"target":os.path.realpath(p)} for p in sorted({p for g in patterns for p in glob.glob(g) if os.path.exists(p)})]

def metrics(admin=False):
    try:temperature=round(int(read("/sys/class/thermal/thermal_zone0/temp"))/1000,1)
    except ValueError:temperature=None
    try:uptime=int(float(read("/proc/uptime").split()[0]))
    except (ValueError,IndexError):uptime=None
    data={"version":"1.0-rc8.0","hostname":socket.gethostname(),"model":read("/proc/device-tree/model","Unknown hardware"),"uptime":uptime,"temperature":temperature,"memory_percent":mem(),"engine_installed":ENGINE.is_file(),"engine_status":status("frankenfox-mmdvm.service"),"radio_armed":ARM.is_file(),"timestamp":int(time.time())}
    if admin:data.update({"services":{s:status(s) for s in SERVICES},"serial_candidates":serial_candidates(),"radio_config":CONFIG.is_file(),"os":read("/etc/os-release").splitlines()[0:2]})
    return data

class Handler(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args):pass
    def do_GET(self):
        path=urlsplit(self.path).path
        files={"/":("dashboard.html","text/html; charset=utf-8"),"/admin/":("admin.html","text/html; charset=utf-8"),"/assets/style.css":("style.css","text/css"),"/assets/app.js":("app.js","text/javascript"),"/assets/frankenfox.svg":("frankenfox.svg","image/svg+xml")}
        if path in ("/api/status","/api/admin"):
            payload=json.dumps(metrics(path=="/api/admin")).encode();content="application/json"
        elif path in files:
            name,content=files[path];payload=(WEB/name).read_bytes()
        else:
            self.send_error(404);return
        self.send_response(200);self.send_header("Content-Type",content);self.send_header("Content-Length",str(len(payload)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff");self.end_headers();self.wfile.write(payload)

class Server(socketserver.ThreadingMixIn,socketserver.UnixStreamServer):
    daemon_threads=True

if __name__=="__main__":
    SOCKET.unlink(missing_ok=True)
    with Server(str(SOCKET),Handler) as server:
        SOCKET.chmod(0o660)
        server.serve_forever()
