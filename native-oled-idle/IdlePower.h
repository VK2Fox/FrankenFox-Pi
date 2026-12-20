#pragma once
#include <cstdint>
// UI-independent OLED idle state. Times are seconds in config, milliseconds in clock().
class IdlePower {
public:
 enum State { Bright, Dim, Sleep };
 IdlePower(unsigned int dimAfter, unsigned int sleepAfter, bool shift)
  : dimMs(uint64_t(dimAfter)*1000), sleepMs(uint64_t(sleepAfter)*1000), moving(shift) {}
 void reset() { elapsed=0; state=Bright; offset=0; }
 void tick(unsigned int ms) {
  elapsed+=ms;
  state=(sleepMs && elapsed>=sleepMs)?Sleep:(dimMs && elapsed>=dimMs)?Dim:Bright;
  offset=moving?unsigned((elapsed/30000)%3):0;
 }
 State state=Bright;
 unsigned int offset=0;
private:
 uint64_t dimMs,sleepMs,elapsed=0;
 bool moving;
};
