import base64, io, tarfile, zipfile, unittest
import setup_tools as t
HOST='''[General]
Callsign=VK2FOX
Id=5051202
Duplex=1
[Info]
RXFrequency=440150000
TXFrequency=443150000
Latitude=-34.0528
Longitude=150.8725
[DMR]
Enable=1
ColorCode=1
WhiteList=5051202,5053435
EmbeddedLCOnly=0
[Modem]
Port=/dev/ttyAMA0
RXOffset=100
'''
GATEWAY='''[DMR Network 1]
Address=example.test
Password=SECRET
Enabled=1
Options=StartRef=1910;RelinkTime=15
Id=505120201
'''
def make(entries,tar=False):
    b=io.BytesIO()
    if tar:
        with tarfile.open(fileobj=b,mode="w:gz") as f:
            for name,content in entries:
                info=tarfile.TarInfo(name);raw=content.encode();info.size=len(raw);f.addfile(info,io.BytesIO(raw))
    else:
        with zipfile.ZipFile(b,"w") as f:
            for name,content in entries:f.writestr(name,content)
    return {"archive":base64.b64encode(b.getvalue()).decode()}
class Setup(unittest.TestCase):
    def test_import(self):
        for tar in (False,True):
            d=t.preview(make([("etc/mmdvmhost",HOST),("etc/dmrgateway",GATEWAY),("etc/wpa_supplicant.conf","PASSWORD")],tar))
            self.assertEqual(d["basic"]["rx"],"440150000")
            self.assertEqual(d["basic"]["mode"],"DMR")
            self.assertEqual(d["expert"]["DMR RF.WhiteList"],"5051202,5053435")
            self.assertEqual(d["expert"]["DMR master.Options"],"StartRef=1910;RelinkTime=15")
            self.assertNotIn("SECRET",str(d))
            self.assertNotIn("port",d["basic"])
            self.assertNotIn("network",d["basic"])
    def test_bad(self):
        for entries in [[("../mmdvmhost",HOST)],[("mmdvmhost",HOST),("etc/mmdvmhost",HOST)],[("mmdvmhost","X"*140000)],[("mmdvmhost","not ini")]]:
            with self.assertRaises(ValueError):t.preview(make(entries))
    def test_multi(self):
        d=t.preview(make([("mmdvmhost",HOST+"\n[P25]\nEnable=1")]))
        self.assertNotIn("mode",d["basic"])
    def test_validate(self):
        for ident,value in [("DMR RF.WhiteList","0"),("DMR master.Options","a=1\nfoo=2"),("DMRGateway information.URL","javascript:hi")]:
            with self.assertRaises(ValueError):t.settings.validate(t.settings.FIELDS[ident],value)
if __name__=="__main__":unittest.main()
