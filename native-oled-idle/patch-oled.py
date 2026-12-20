"""Use normal Linux I2C instead of legacy BCM peripheral memory on Pi 5.
Four-wire OLEDs only; no GPIO reset line, SPI, or /dev/mem.
"""
from pathlib import Path
import sys,re
p=Path(sys.argv[1])/'ArduiPi_OLED.cpp'
s=p.read_text()
def change(old,new):
 global s
 if s.count(old)!=1:raise ValueError("Unexpected OLED source: "+old)
 s=s.replace(old,new,1)
change('if (!bcm2835_init())','if (oled_is_spi_proto(OLED_TYPE))')
change('if (bcm2835_i2c_begin()==0)','if (bcm2835_i2c_begin() < 0)')
change('bcm2835_i2c_setSlaveAddress(_i2c_addr) ;','''if (bcm2835_i2c_setSlaveAddress(_i2c_addr) < 0) { bcm2835_i2c_end(); return false; }
  const char probe[] = {0x00, (char)0xAE};
  if (bcm2835_i2c_write(probe, sizeof(probe)) < 0) { bcm2835_i2c_end(); return false; }''')
# I2C initializer must not configure/reset a GPIO, which could belong to the HAT.
start=s.index('// initializer for I2C -');end=s.index('void ArduiPi_OLED::close',start)
s=s[:start]+s[start:end].replace('bcm2835_gpio_fsel(rst, BCM2835_GPIO_FSEL_OUTP);','/* no reset GPIO on four-wire OLED */')+s[end:]
change('bcm2835_close();','/* No peripheral memory was mapped. */')
start=s.index('  // Setup reset pin direction (used by both SPI and I2C)',s.index('void ArduiPi_OLED::begin'))
end=s.index('  // depends on OLED type',start)
s=s[:start]+'  // Four-wire I2C screens have no separate reset pin.\n'+s[end:]
p.write_text(s)
p=p.with_name('bcm2835.c');s=p.read_text()
change('bcm2835_get_pi_version() == 1 ? "/dev/i2c-0":"/dev/i2c-1"','"/dev/i2c-1"')
# Linux raw writes preserve OLED control bytes, including payloads longer than SMBus's 32 byte limit.
start=s.index('int bcm2835_i2c_write(const char * buf, uint32_t len)');end=s.index('// Read an number',start)
s=s[:start]+'''int bcm2835_i2c_write(const char *buf, uint32_t len)
{
    if (!i2c_fd) return -1;
    return write(i2c_fd, buf, len) == (ssize_t)len ? 0 : -1;
}

'''+s[end:]
p.write_text(s)
