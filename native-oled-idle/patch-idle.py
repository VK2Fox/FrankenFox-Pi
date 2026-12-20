"""Patch pinned G4KLX OLED driver; no controller hardware scrolling."""
from pathlib import Path
import shutil,sys,re
root=Path(sys.argv[1]);src=Path(__file__).parent
def edit(name,fn):
 p=root/name;s=p.read_text();p.write_text(fn(s))
def rep(s,a,b):
 if s.count(a)!=1:raise ValueError("unexpected source: "+a[:90])
 return s.replace(a,b,1)
def confh(s):
 s=rep(s,'bool           getOLEDLogoScreensaver() const;','bool           getOLEDLogoScreensaver() const;\n\tunsigned int getOLEDDimAfter() const { return m_oledDimAfter; }\n\tunsigned int getOLEDIdleBrightness() const { return m_oledIdleBrightness; }\n\tunsigned int getOLEDSleepAfter() const { return m_oledSleepAfter; }')
 return rep(s,'bool          m_oledLogoScreensaver;','bool          m_oledLogoScreensaver;\n\tunsigned int m_oledDimAfter=0U;\n\tunsigned int m_oledIdleBrightness=24U;\n\tunsigned int m_oledSleepAfter=0U;')
def confcpp(s):
 s=rep(s,'m_oledLogoScreensaver(true)','m_oledLogoScreensaver(false)')
 return rep(s,'m_oledLogoScreensaver = ::atoi(value) == 1;','''m_oledLogoScreensaver = ::atoi(value) == 1;
            else if (::strcmp(key, "DimAfter") == 0)
                m_oledDimAfter = (unsigned int)::strtoul(value, nullptr, 10);
            else if (::strcmp(key, "IdleBrightness") == 0)
                m_oledIdleBrightness = (unsigned int)::strtoul(value, nullptr, 10);
            else if (::strcmp(key, "SleepAfter") == 0)
                m_oledSleepAfter = (unsigned int)::strtoul(value, nullptr, 10);''')
def main(s):
 return rep(s,'new COLED(type, brightness, invert, scroll, rotate, logosaver)','new COLED(type, brightness, invert, scroll, rotate, logosaver, m_conf.getOLEDDimAfter(), m_conf.getOLEDIdleBrightness(), m_conf.getOLEDSleepAfter())')
def header(s):
 s=rep(s,'#include "Display.h"','#include "Display.h"\n#include "IdlePower.h"')
 s=rep(s,'bool displayLogoScreensaver);','bool displayLogoScreensaver, unsigned int dimAfter, unsigned int idleBrightness, unsigned int sleepAfter);')
 s=rep(s,'virtual void setIdleInt() override;','virtual void setIdleInt() override;\n\tvirtual void clockInt(unsigned int ms) override;')
 return rep(s,'void OLED_statusbar();','''void OLED_statusbar();
    void drawIdle();
    void wake();
    unsigned char activeContrast() const;
    IdlePower m_idlePower;
    unsigned char m_idleBrightness;''')
def cpp(s):
 s=rep(s,'bool displayLogoScreensaver) :','bool displayLogoScreensaver, unsigned int dimAfter, unsigned int idleBrightness, unsigned int sleepAfter) :')
 s=rep(s,'m_display()\n{','m_display(),\nm_idlePower(dimAfter, sleepAfter, displayScroll),\nm_idleBrightness((unsigned char)(idleBrightness > 255U ? 255U : idleBrightness))\n{')
 s=rep(s,'m_display.begin();','m_display.begin();\n\tif (m_displayType == 3U) m_display.stopscroll();')
 # Remove every legacy hardware scrolling call, including CW and close.
 s=re.sub(r'(?m)^\s*if \(m_displayScroll(?: && m_displayLogoScreensaver)?\)\s*\n\s*m_display\.startscroll[^\n]*\n','\n',s)
 s=rep(s,'\tm_display.stopscroll();\n','') # statusbar only (open stop is conditional)
 start=s.index('void COLED::setIdleInt()');end=s.index('void COLED::setErrorInt()',start)
 s=s[:start]+'''unsigned char COLED::activeContrast() const
{
    return m_displayBrightness ? m_displayBrightness : (m_displayType == 6U ? 0x80U : 0xcfU);
}

void COLED::wake()
{
    if (m_idlePower.state == IdlePower::Sleep)
        m_display.sendCommand(0xAF);
    if (m_idlePower.state != IdlePower::Bright)
        m_display.setBrightness(activeContrast());
    m_idlePower.reset();
}

void COLED::drawIdle()
{
    if (m_idlePower.state == IdlePower::Sleep) return;
    const unsigned int x = m_idlePower.offset * 2;
    m_display.clearDisplay();
    m_display.setTextColor(WHITE);
    m_display.setTextSize(1);
    m_display.setCursor(x, 0);
    m_display.print("FrankenFox-Pi");
    m_display.setCursor(x, 14);
    m_display.printf("%.10s  IDLE", m_callsign.empty() ? "Hotspot" : m_callsign.c_str());
    m_display.setCursor(x, 29);
    m_display.printf("%.19s", m_ipaddress.c_str());
    if (m_tempC > 0.0F) {
        m_display.setCursor(x, 45);
        m_display.printf("Temp: %.0f C", m_tempC);
    }
    m_display.display();
}

void COLED::setIdleInt()
{
    // Periodic info/idle messages must not reset the inactivity timer.
    if (m_mode != MODE_IDLE) wake();
    m_mode = MODE_IDLE;
    drawIdle();
}

void COLED::clockInt(unsigned int ms)
{
    if (m_mode != MODE_IDLE) return;
    const auto previous = m_idlePower.state;
    const auto shift = m_idlePower.offset;
    m_idlePower.tick(ms);
    if (m_idlePower.state != previous) {
        if (m_idlePower.state == IdlePower::Sleep)
            m_display.sendCommand(0xAE);
        else if (m_idlePower.state == IdlePower::Dim)
            m_display.setBrightness(m_idleBrightness < activeContrast() ? m_idleBrightness : activeContrast());
    }
    if (shift != m_idlePower.offset) drawIdle();
}

'''+s[end:]
 # Wake on every traffic entry and error/lockout/quit; not on periodic telemetry.
 for method in ('setErrorInt','setLockoutInt','setQuitInt','writeDStarInt','writeDMRInt','writeFusionInt','writeP25Int','writeNXDNInt','writePOCSAGInt','writeFMInt','writeCWInt','close'):
  pattern=r'(void COLED::'+method+r'\([^\n]*\)\n\{)'
  s,n=re.subn(pattern,r'\1\n\twake();',s,count=1)
  if n!=1:raise ValueError(method)
 s=rep(s,'void COLED::writeCWInt()\n{\n\twake();','void COLED::writeCWInt()\n{\n\twake();\n\tm_mode = MODE_CW;')
 start=s.index('void COLED::clearCWInt()');end=s.index('void COLED::writeGeneralInt',start)
 s=s[:start]+'''void COLED::clearCWInt()
{
    setIdleInt();
}

'''+s[end:]
 # Repaint idle only on changed data; never wake or reset idle timers.
 s=rep(s,'\tm_callsign = callsign;','\tconst bool changed = m_callsign != callsign || m_id != id || m_duplex != duplex;\n\tm_callsign = callsign;')
 s=rep(s,'\tif (m_mode == MODE_IDLE)\n\t\tsetIdle();\n}\n\nvoid COLED::close()', '\tif (changed && m_mode == MODE_IDLE)\n\t\tdrawIdle();\n}\n\nvoid COLED::close()')
 s=rep(s,'\tif (m_mode == MODE_IDLE)\n\t\tsetIdle();','\tif (m_mode == MODE_IDLE)\n\t\tdrawIdle();')
 s=rep(s,'\telse if (m_displayLogoScreensaver)\n\t\tm_display.drawBitmap(0, 0, logo_glcd_bmp, 128, 16, WHITE);','\telse\n\t\tm_display.print("FrankenFox-Pi");')
 # Screen may be inverted; existing driver controls that setting independently.
 if 'startscroll' in s:raise ValueError('hardware scrolling remains')
 return s
for name,fn in [('Conf.h',confh),('Conf.cpp',confcpp),('MMDVM-Display.cpp',main),('OLED.h',header),('OLED.cpp',cpp)]:edit(name,fn)
shutil.copyfile(src/'IdlePower.h',root/'IdlePower.h')
