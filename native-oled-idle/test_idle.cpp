#include "IdlePower.h"
#include <cassert>
int main(){
 IdlePower a(2,5,false);
 a.tick(1999);assert(a.state==IdlePower::Bright);
 a.tick(1);assert(a.state==IdlePower::Dim);
 a.tick(3000);assert(a.state==IdlePower::Sleep);
 a.reset();assert(a.state==IdlePower::Bright && a.offset==0);
 a.tick(2000);assert(a.state==IdlePower::Dim);
 IdlePower b(0,0,true);
 b.tick(30000);assert(b.state==IdlePower::Bright && b.offset==1);
 b.tick(30000);assert(b.offset==2);
 b.tick(30000);assert(b.offset==0);
 IdlePower c(10,2,false);c.tick(2000);assert(c.state==IdlePower::Sleep);
 IdlePower d(0,0,false);d.tick(86400000);assert(d.state==IdlePower::Bright && d.offset==0);
}
