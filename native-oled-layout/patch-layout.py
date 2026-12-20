"""Apply after Test 4.3 patch to the pinned upstream OLED driver."""
from pathlib import Path
import sys,shutil
root=Path(sys.argv[1]);src=Path(__file__).parent
fields='ShowBrand ShowCallsign ShowIP ShowTemperature ShowRadioID ShowMode ShowFrequency ShowDuplex ShowClock'.split()
def rep(s,a,b):
 if s.count(a)!=1:raise ValueError('unexpected source: '+a[:90])
 return s.replace(a,b,1)
def edit(name,fn):
 p=root/name;p.write_text(fn(p.read_text()))
edit('IdlePower.h',lambda s:rep(s,' State state=Bright;', ' uint64_t elapsedMs() const {return elapsed;}\n State state=Bright;'))
def confh(s):
 s=rep(s,'#include <vector>','#include <vector>\n#include "IdleLayout.h"')
 s=rep(s,'unsigned int getOLEDSleepAfter() const { return m_oledSleepAfter; }','unsigned int getOLEDSleepAfter() const { return m_oledSleepAfter; }\n\tconst IdleFields& getOLEDIdleFields() const { return m_oledIdleFields; }')
 return rep(s,'unsigned int m_oledSleepAfter=0U;','unsigned int m_oledSleepAfter=0U;\n\tIdleFields m_oledIdleFields;')
edit('Conf.h',confh)
edit('Conf.cpp',lambda s:rep(s,'m_oledSleepAfter = (unsigned int)::strtoul(value, nullptr, 10);','m_oledSleepAfter = (unsigned int)::strtoul(value, nullptr, 10);'+''.join('\n            else if (::strcmp(key, "'+k+'") == 0)\n                m_oledIdleFields.'+k+' = ::atoi(value) == 1;' for k in fields)+'\n            else if (::strcmp(key, "PageSeconds") == 0)\n                m_oledIdleFields.PageSeconds = idlePageSeconds((unsigned int)::strtoul(value, nullptr, 10));'))
edit('MMDVM-Display.cpp',lambda s:rep(s,'m_conf.getOLEDSleepAfter())','m_conf.getOLEDSleepAfter(), m_conf.getOLEDIdleFields(), m_conf.getTemperatureInF())'))
def header(s):
 s=rep(s,'#include "IdlePower.h"','#include "IdlePower.h"\n#include "IdleLayout.h"')
 s=rep(s,'unsigned int sleepAfter);','unsigned int sleepAfter, const IdleFields& fields, bool fahrenheit);')
 s=rep(s,'virtual void writeCPUInt(float temperature, float frequency, float load) override;','virtual void writeCPUInt(float temperature, float frequency, float load) override;\n\tvirtual void writeInfoInt(unsigned int rx, unsigned int tx, const std::string& location) override;\n\tvirtual void writeModesInt(const CHostModes& modes) override;')
 return rep(s,'unsigned char m_idleBrightness;','unsigned char m_idleBrightness;\n    IdleFields m_idleFields;\n    IdleData m_idleData;')
edit('OLED.h',header)
def cpp(s):
 s=rep(s,'#include "OLED.h"','#include "OLED.h"\n#include <ctime>')
 s=rep(s,'unsigned int sleepAfter) :','unsigned int sleepAfter, const IdleFields& fields, bool fahrenheit) :')
 s=rep(s,'m_idleBrightness((unsigned char)(idleBrightness > 255U ? 255U : idleBrightness))\n{','m_idleBrightness((unsigned char)(idleBrightness > 255U ? 255U : idleBrightness)),\nm_idleFields(fields)\n{\n    m_idleData.fahrenheit = fahrenheit;')
 a=s.index('void COLED::drawIdle()');b=s.index('void COLED::setIdleInt()',a)
 s=s[:a]+'''void COLED::drawIdle()
{
    if (m_idlePower.state == IdlePower::Sleep) return;
    m_idleData.callsign = m_callsign;
    m_idleData.id = m_id;
    m_idleData.duplex = m_duplex;
    m_idleData.ip = m_ipaddress;
    std::time_t now = std::time(nullptr);
    std::tm local;
    char clock[24];
    if (localtime_r(&now, &local) && std::strftime(clock, sizeof(clock), "%d/%m/%y %H:%M", &local))
        m_idleData.clock = clock;
    const auto lines = idleLines(m_idleFields, m_idleData);
    const auto page = idlePage(m_idlePower.elapsedMs(), m_idleFields.PageSeconds, lines.size());
    const unsigned int x = m_idlePower.offset * 2;
    m_display.clearDisplay();
    m_display.setTextColor(WHITE);
    m_display.setTextSize(1);
    for (size_t i=0; i<5 && page*5+i<lines.size(); ++i) {
        m_display.setCursor(x, i*11);
        m_display.printf("%s", lines[page*5+i].c_str());
    }
    if (idlePageCount(lines.size()) > 1) {
        m_display.setCursor(x, 56);
        m_display.printf("%u/%u", (unsigned)(page+1), (unsigned)idlePageCount(lines.size()));
    }
    m_display.display();
}

'''+s[b:]
 s=rep(s,'const auto shift = m_idlePower.offset;','const auto shift = m_idlePower.offset;\n    const auto tick = m_idlePower.elapsedMs() / (1000ULL*idlePageSeconds(m_idleFields.PageSeconds));')
 s=rep(s,'if (shift != m_idlePower.offset) drawIdle();','if (shift != m_idlePower.offset || tick != m_idlePower.elapsedMs() / (1000ULL*idlePageSeconds(m_idleFields.PageSeconds))) drawIdle();')
 s=rep(s,'m_tempF = (temperature * 1.8F) + 32.0F;','''m_tempF = (temperature * 1.8F) + 32.0F;
    const bool known = std::isfinite(temperature) && temperature >= 0.0F && temperature < 150.0F;
    const bool changed = known != m_idleData.temperatureKnown || (known && std::round(temperature) != std::round(m_idleData.temperature));
    m_idleData.temperatureKnown = known;
    m_idleData.temperature = temperature;
    if (changed && m_idleFields.ShowTemperature && m_mode == MODE_IDLE) drawIdle();''')
 pos=s.index('void COLED::writeIPInt')
 s=s[:pos]+'''void COLED::writeInfoInt(unsigned int rx, unsigned int tx, const std::string&)
{
    bool changed = rx != m_idleData.rx || tx != m_idleData.tx;
    m_idleData.rx = rx; m_idleData.tx = tx;
    if (changed && m_idleFields.ShowFrequency && m_mode == MODE_IDLE) drawIdle();
}

void COLED::writeModesInt(const CHostModes& modes)
{
    std::string list;
    auto add = [&](const char* mode) { if (!list.empty()) list += " "; list += mode; };
    if (modes.dstar) add("D-Star");
    if (modes.dmr) add("DMR");
    if (modes.ysf) add("YSF");
    if (modes.p25) add("P25");
    if (modes.nxdn) add("NXDN");
    if (list == m_idleData.modes) return;
    m_idleData.modes = list;
    if (m_idleFields.ShowMode && m_mode == MODE_IDLE) drawIdle();
}

'''+s[pos:]
 return s
edit('OLED.cpp',cpp)
shutil.copyfile(src/'IdleLayout.h',root/'IdleLayout.h')
