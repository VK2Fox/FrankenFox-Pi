#pragma once
#include <string>
#include <vector>
#include <cstdio>
#include <cmath>
#include <cstdint>

struct IdleFields {
 bool ShowBrand=true, ShowCallsign=true, ShowIP=true, ShowTemperature=true;
 bool ShowRadioID=false, ShowMode=false, ShowFrequency=false, ShowDuplex=false, ShowClock=false;
 unsigned int PageSeconds=5;
};
struct IdleData {
 std::string callsign, ip, modes, clock;
 unsigned int id=0, rx=0, tx=0;
 bool duplex=false, fahrenheit=false, temperatureKnown=false;
 float temperature=0;
};
inline std::vector<std::string> idleLines(const IdleFields& f,const IdleData& d) {
 std::vector<std::string> lines;
 auto add=[&](const std::string& s){lines.push_back(s.substr(0,20));};
 char buf[40];
 if(f.ShowBrand) add("FrankenFox-Pi");
 if(f.ShowCallsign) add((d.callsign.empty()?"Hotspot":d.callsign)+" IDLE");
 if(f.ShowIP) add(d.ip.empty()?"IP: unavailable":d.ip);
 if(f.ShowTemperature){
  if(d.temperatureKnown && std::isfinite(d.temperature)){
   std::snprintf(buf,sizeof(buf),"CPU: %.0f %c",d.fahrenheit?d.temperature*1.8+32:d.temperature,d.fahrenheit?'F':'C');add(buf);
  } else add("CPU: unavailable");
 }
 if(f.ShowRadioID) add(d.id?"ID: "+std::to_string(d.id):"ID: not set");
 if(f.ShowMode){
  std::string s="Mode: "+(d.modes.empty()?"None":d.modes);
  while(s.size()>20){auto pos=s.rfind(' ',20);if(pos==std::string::npos||pos==0)pos=20;add(s.substr(0,pos));s=s.substr(pos+(s[pos]==' '));}
  if(!s.empty())add(s);
 }
 if(f.ShowFrequency){
  if(d.rx){std::snprintf(buf,sizeof(buf),"RX: %.6f MHz",d.rx/1000000.0);add(buf);}else add("RX: not set");
  if(d.tx){std::snprintf(buf,sizeof(buf),"TX: %.6f MHz",d.tx/1000000.0);add(buf);}else add("TX: not set");
 }
 if(f.ShowDuplex) add(d.duplex?"Duplex":"Simplex");
 if(f.ShowClock) add(d.clock.empty()?"Time: unavailable":d.clock);
 if(lines.empty()) add("IDLE");
 return lines;
}
inline unsigned int idlePageSeconds(unsigned int s){return s<3?3:s>30?30:s;}
inline size_t idlePageCount(size_t n){return (n+4)/5;}
inline size_t idlePage(uint64_t elapsed,unsigned int seconds,size_t n){return n?(elapsed/(1000ULL*idlePageSeconds(seconds)))%idlePageCount(n):0;}
