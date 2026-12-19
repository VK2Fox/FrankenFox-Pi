#!/usr/bin/python3
"""Narrow authenticated configuration API. Nginx is the TLS/auth boundary."""
import configparser, json, os, re, socketserver, subprocess, threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit
import glob
ROOT=Path("/etc/frankenfox")
STATE=Path("/var/lib/frankenfox-radio")
SOCK=Path("/run/frankenfox-config/config.sock")
CTL="/usr/local/sbin/frankenfoxctl"
LOCK=threading.Lock()
MODES={"DMR","P25","YSF","NXDN","DSTAR"}
def readini(name):
    c=configparser.ConfigParser(interpolation=None,strict=False); c.optionxform=str
    c.read(ROOT/name); return c
def jread(name):
    try:return json.loads((STATE/name).read_text())
    except (OSError,ValueError):return {}
def settings():
    c=readini("MMDVM-Host.ini")
    selection=jread("selection.json"); modem=jread("modem.json")
    def g(s,k,d=""):return c.get(s,k,fallback=d)
    return {"modem":modem,"selection":selection,"armed":(ROOT/"radio-enabled").exists(),
        "ports":sorted(set(p for pattern in ("/dev/ttyAMA*","/dev/ttyUSB*","/dev/ttyACM*","/dev/serial[01]","/dev/serial/by-id/*") for p in glob.glob(pattern) if os.path.exists(p))),
        "fields":{"callsign":g("General","Callsign",""),"id":g("General","Id",""),"port":selection.get("port",modem.get("real","")),"speed":modem.get("speed",115200),"rx":selection.get("rx",""),"tx":selection.get("tx",""),"duplex":g("General","Duplex")=="1","rx_offset":g("Modem","RXOffset","0"),"tx_offset":g("Modem","TXOffset","0"),"rx_level":g("Modem","RXLevel","50"),"tx_level":g("Modem","TXLevel","10"),"color_code":g("DMR","ColorCode","1"),"mode":selection.get("mode","DMR"),"network":selection.get("network",False)}}
def val(d,k,p):
    x=d.get(k)
    if not isinstance(x,str) or not re.fullmatch(p,x):raise ValueError("Invalid "+k)
    return x
def number(d,k,lo,hi):
    x=val(d,k,r"-?[0-9]{1,10}")
    if not lo<=int(x)<=hi:raise ValueError("Invalid "+k)
    return str(int(x))
def boolean(d,k):
    if type(d.get(k)) is not bool:raise ValueError("Invalid "+k)
    return d[k]
def args(d):
    action=d.get("action")
    if action in ("probe","save"):
        port=val(d,"port",r"/dev/(?:serial[01]|serial/by-id/[A-Za-z0-9_.:+-]+|tty(?:AMA|USB|ACM|S)[0-9]+)")
        speed=val(d,"speed",r"115200|230400|460800")
        if action=="probe":return ["probe",port,"--speed",speed]
        mode=val(d,"mode",r"DMR|P25|YSF|NXDN|DSTAR")
        a=["configure","--mode",mode,"--callsign",val(d,"callsign",r"[A-Z0-9]{3,10}"),"--id",number(d,"id",1,16777215),"--port",port,"--speed",speed,"--rx",number(d,"rx",1000000,1000000000),"--tx",number(d,"tx",1000000,1000000000),"--rx-offset",number(d,"rx_offset",-10000,10000),"--tx-offset",number(d,"tx_offset",-10000,10000),"--rx-level",number(d,"rx_level",0,100),"--tx-level",number(d,"tx_level",0,100),"--color-code",number(d,"color_code",0,15)]
        for k in ("duplex","network"):
            if boolean(d,k):a.append("--"+k)
        if mode=="DSTAR" and d["network"]:raise ValueError("D-Star network unavailable")
        if not d["duplex"] and int(d["rx"])!=int(d["tx"]):raise ValueError("Simplex requires equal frequencies")
        return a
    if action=="hosts":return ["hosts",val(d,"mode",r"P25|YSF|NXDN")]
    if action=="stop":return ["disarm"]
    if action=="start" and d.get("confirm") is True:return ["arm","--confirm-rf"]
    raise ValueError("Unknown or unconfirmed action")
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def respond(self,status,data):
        payload=json.dumps(data).encode()
        self.send_response(status);self.send_header("Content-Type","application/json");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(payload)));self.end_headers();self.wfile.write(payload)
    def do_GET(self):
        if self.path!="/api/config":return self.respond(404,{"error":"Not found"})
        with LOCK:
            try:self.respond(200,settings())
            except Exception:self.respond(500,{"error":"Unable to read configuration"})
    def do_POST(self):
        if self.path!="/api/config":return self.respond(404,{"error":"Not found"})
        # Browser custom header + exact TLS origin, no CORS or preflight support.
        origin=self.headers.get("Origin","")
        if self.headers.get("X-FrankenFox-Config")!="1" or self.headers.get("Content-Type")!="application/json" or origin!="https://"+self.headers.get("Host",""):
            return self.respond(403,{"error":"Request origin rejected"})
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=8192:raise ValueError("Invalid size")
            d=json.loads(self.rfile.read(size))
            if not isinstance(d,dict):raise ValueError("Invalid request")
            a=args(d)
        except (ValueError,TypeError):return self.respond(400,{"error":"Invalid configuration or action"})
        if not LOCK.acquire(blocking=False):return self.respond(409,{"error":"Another radio operation is running"})
        try:
            result=subprocess.run([CTL,*a],capture_output=True,text=True,timeout=70)
            self.respond(200 if result.returncode==0 else 422,{"ok":result.returncode==0,"message":(result.stdout if result.returncode==0 else result.stderr)[-2000:]})
        except (OSError,subprocess.TimeoutExpired):self.respond(503,{"error":"Radio operation failed or timed out; check status"})
        finally:LOCK.release()
class Server(socketserver.ThreadingMixIn,socketserver.UnixStreamServer):
    daemon_threads=True
if __name__=="__main__":
    SOCK.unlink(missing_ok=True)
    with Server(str(SOCK),Handler) as server:
        os.chmod(SOCK,0o660)
        server.serve_forever()
