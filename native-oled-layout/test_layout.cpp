#include "IdleLayout.h"
#include <cassert>
int main(){
 IdleFields f;IdleData d;d.callsign="VK2FOX";d.ip="192.168.78.66";d.temperatureKnown=true;d.temperature=46;d.id=5050614;d.rx=446100000;d.tx=449100000;d.modes="D-Star DMR YSF P25 NXDN";d.clock="20/12/26 18:00";d.duplex=true;
 auto lines=idleLines(f,d);assert(lines.size()==4 && lines[2]==d.ip && lines[3]=="CPU: 46 C");
 f.ShowRadioID=f.ShowMode=f.ShowFrequency=f.ShowDuplex=f.ShowClock=true;
 lines=idleLines(f,d);assert(lines.size()==11);for(auto& l:lines)assert(l.size()<=20);
 assert(idlePage(0,5,lines.size())==0);assert(idlePage(5000,5,lines.size())==1);assert(idlePage(10000,5,lines.size())==2);assert(idlePage(15000,5,lines.size())==0);
 assert(idlePage(5000,0,0)==0);assert(idlePageSeconds(99)==30);
 f.ShowBrand=f.ShowCallsign=f.ShowIP=f.ShowTemperature=f.ShowRadioID=f.ShowMode=f.ShowFrequency=f.ShowDuplex=f.ShowClock=false;
 assert(idleLines(f,d)==std::vector<std::string>{"IDLE"});
 f.ShowTemperature=true;d.fahrenheit=true;assert(idleLines(f,d)[0]=="CPU: 115 F");d.temperatureKnown=false;assert(idleLines(f,d)[0]=="CPU: unavailable");
}
