package main
import("testing";"net/http/httptest";"strings")
func TestVersionFrame(t *testing.T){b:=append([]byte{0xe0,0,0,1},[]byte("MMDVM_HS v1.6")...);b[1]=byte(len(b));v,d,ok:=parseVersion(b);if !ok||v!=1||d!="MMDVM_HS v1.6"{t.Fatal(v,d,ok)};if _,_,ok:=parseVersion([]byte{0xe0,3,0});ok{t.Fatal("accepted request echo")}}
func TestProbeSecurity(t *testing.T){for _,auth:=range []bool{false,true}{r:=httptest.NewRequest("POST","/api/admin/probe",strings.NewReader("{}"));if auth{r.SetBasicAuth("admin","secret")};w:=httptest.NewRecorder();routes("secret").ServeHTTP(w,r);want:=401;if auth{want=403};if w.Code!=want{t.Fatal(w.Code)}}}
