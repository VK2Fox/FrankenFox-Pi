const assert=require("node:assert/strict"),fs=require("node:fs"),vm=require("node:vm");
const context=vm.createContext({});
vm.runInContext(fs.readFileSync(__dirname+"/frequency.js","utf8"),context);
const hz=context.mhzToHz,mhz=context.hzToMhz;
for(const [input,raw,display] of [["446.1","446100000","446.1000"],["449","449000000","449.0000"],["438.0625","438062500","438.0625"],["440.","440000000","440.0000"],["1","1000000","1.0000"],["1000","1000000000","1000.0000"]]){
 assert.equal(hz(input),raw);assert.equal(mhz(raw),display);
}
for(const x of ["","0","1000.0001","446.12345","446100000","1e2","-440","NaN","440,5"])assert.throws(()=>hz(x));
assert.equal(mhz(""),"");assert.throws(()=>mhz("446100001"));
const input={value:"446.1",setCustomValidity(v){this.error=v;}};
context.formatFrequency(input);assert.equal(input.value,"446.1000");assert.equal(input.error,"");
input.value="449.12345";context.formatFrequency(input);assert.notEqual(input.error,"");
console.log("MHz conversion and padding passed");
