package main
import("testing";"net/http/httptest";"strings")
func TestRoutes(t *testing.T){for _,v:=range []struct{method,path string;code int;body string}{{"GET","/",200,"FrankenFox-Pi"},{"GET","/health",200,"ok"},{"POST","/health",405,""},{"GET","/admin",404,""}}{w:=httptest.NewRecorder();handler(w,httptest.NewRequest(v.method,v.path,nil));if w.Code!=v.code||!strings.Contains(w.Body.String(),v.body){t.Fatalf("%s: %d %s",v.path,w.Code,w.Body.String())}}}
