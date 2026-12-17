package main

import (
 "context"
 "encoding/json"
 "errors"
 "fmt"
 "net/http"
 "os"
 "os/exec"
 "path/filepath"
 "strings"
 "sync"
 "syscall"
 "time"
 "unsafe"
)

var probeLock sync.Mutex
type ProbeResult struct {
 Port string `json:"port,omitempty"`
 Baud int `json:"baud,omitempty"`
 Protocol byte `json:"protocol,omitempty"`
 Description string `json:"description,omitempty"`
 Error string `json:"error,omitempty"`
}
// Only the read-only MMDVM_GET_VERSION frame is sent.
func parseVersion(b []byte)(byte,string,bool){
 for i:=0;i+4<=len(b);i++{
  if b[i]!=0xe0||b[i+2]!=0{continue}
  n:=int(b[i+1]);if n<5||i+n>len(b){continue}
  v:=b[i+3];if v!=1&&v!=2{continue}
  // Version 1 has a text description. Version 2 has binary metadata before text.
  raw:=b[i+4:i+n]
  if v==2{start:=0;for j,c:=range raw{if c<32||c>126{start=j+1}};raw=raw[start:]}
  raw=[]byte(strings.TrimSpace(strings.TrimRight(string(raw),"\x00")))
  if len(raw)<3{continue}
  valid:=true;for _,c:=range raw{if c<32||c>126{valid=false}}
  if valid{return v,string(raw),true}
 }
 return 0,"",false
}
func ioctl(fd int,req uintptr,arg uintptr)error{
 _,_,e:=syscall.Syscall(syscall.SYS_IOCTL,uintptr(fd),req,arg);if e!=0{return e};return nil
}
func queryPort(path string)(ProbeResult,error){
 fd,e:=syscall.Open(path,syscall.O_RDWR|syscall.O_NOCTTY|syscall.O_NONBLOCK|syscall.O_CLOEXEC,0);if e!=nil{return ProbeResult{},e};defer syscall.Close(fd)
 if e=ioctl(fd,syscall.TIOCEXCL,0);e!=nil{return ProbeResult{},e};defer ioctl(fd,syscall.TIOCNXCL,0)
 var old syscall.Termios
 if e=ioctl(fd,syscall.TCGETS,uintptr(unsafe.Pointer(&old)));e!=nil{return ProbeResult{},e}
 defer ioctl(fd,syscall.TCSETS,uintptr(unsafe.Pointer(&old)))
 for _,rate:=range []struct{n int;flag uint32}{{115200,syscall.B115200},{230400,syscall.B230400},{460800,syscall.B460800}}{
  t:=old;t.Iflag=0;t.Oflag=0;t.Lflag=0;t.Cflag=rate.flag|syscall.CS8|syscall.CLOCAL|syscall.CREAD;t.Ispeed=rate.flag;t.Ospeed=rate.flag;t.Cc[syscall.VMIN]=0;t.Cc[syscall.VTIME]=0
  if e=ioctl(fd,syscall.TCSETS,uintptr(unsafe.Pointer(&t)));e!=nil{return ProbeResult{},e}
  // Discard stale input before sending a version request.
  if e=ioctl(fd,0x540b,0);e!=nil{return ProbeResult{},e}
  if n,e:=syscall.Write(fd,[]byte{0xe0,0x03,0x00});e!=nil||n!=3{return ProbeResult{},errors.New("Unable to send version request")}
  until:=time.Now().Add(1200*time.Millisecond);buf:=make([]byte,512);data:=make([]byte,0,1024)
  for time.Now().Before(until){
   n,e:=syscall.Read(fd,buf);if e!=nil&&e!=syscall.EAGAIN&&e!=syscall.EINTR{return ProbeResult{},e}
   if n>0{data=append(data,buf[:n]...);if v,d,ok:=parseVersion(data);ok{return ProbeResult{Port:path,Baud:rate.n,Protocol:v,Description:d},nil};if len(data)>4096{data=data[len(data)-255:]}}
   time.Sleep(20*time.Millisecond)
  }
 }
 return ProbeResult{},errors.New("No valid MMDVM version response at 115200, 230400 or 460800 baud; check GPIO UART, modem power, wiring and firmware")
}
func handleProbe(w http.ResponseWriter,r *http.Request){
 w.Header().Set("Content-Type","application/json")
 respond:=func(code int,msg string){w.WriteHeader(code);json.NewEncoder(w).Encode(ProbeResult{Error:msg})}
 if r.Method!="POST"{respond(405,"POST required");return}
 if r.Header.Get("X-FrankenFox-Probe")!="1"||r.Header.Get("Content-Type")!="application/json"{respond(403,"Explicit same-origin request required");return}
 var req struct{Port string `json:"port"`}
 if json.NewDecoder(http.MaxBytesReader(w,r.Body,1024)).Decode(&req)!=nil{respond(400,"Invalid request");return}
 if !probeLock.TryLock(){respond(409,"Another modem scan is in progress");return};defer probeLock.Unlock()
 allowed:=false;device:=""
 for _,p:=range discoverHat("/").Ports{if p.Path==req.Port&&!p.Console&&p.Device!="ttyAMA10"{allowed=true;device=p.Device;break}}
 if !allowed{respond(400,"Select a detected non-console modem port; Pi 5 debug UART is excluded");return}
 // Fail closed if service state cannot be established on systemd.
 ctx,cancel:=context.WithTimeout(r.Context(),3*time.Second);defer cancel()
 if _,e:=os.Stat("/run/systemd/system");e!=nil{respond(409,"Active scan currently supported on Raspberry Pi OS systemd only");return}
 for _,unit:=range []string{"mmdvmhost.service","MMDVMHost.service","mmdvmcal.service","serial-getty@"+device+".service"}{
  out,e:=exec.CommandContext(ctx,"systemctl","show","--property=ActiveState","--value",unit).Output()
  state:=strings.TrimSpace(string(out));if e!=nil||(state!="inactive"&&state!="failed"){respond(409,"Stop radio/calibration or serial console service before scanning: "+unit);return}
 }
 // Check for processes with known radio program names (not a complete ownership test).
 entries,_:=os.ReadDir("/proc");for _,entry:=range entries{n:=strings.ToLower(readHatText(filepath.Join("/proc",entry.Name(),"comm")));if n=="mmdvmhost"||n=="mmdvmcal"{respond(409,"Stop running MMDVM radio or calibration software first");return}}
 resolved,e:=filepath.EvalSymlinks(req.Port);if e!=nil||resolved!="/dev/"+device{respond(409,"Device changed; rescan");return}
 result,e:=queryPort(resolved);if e!=nil{respond(422,fmt.Sprintf("%s: %v",resolved,e));return};json.NewEncoder(w).Encode(result)
}
