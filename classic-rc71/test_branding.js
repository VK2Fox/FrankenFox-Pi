const assert=require('node:assert/strict');
const {replaceBrand}=require('./branding.js');
assert.equal(replaceBrand('Pi-Star Digital Voice Dashboard'),'FrankenFox-Pi Digital Voice Dashboard');
assert.equal(replaceBrand('Welcome to pi-star / PISTAR'),'Welcome to FrankenFox-Pi / FrankenFox-Pi');
assert.equal(replaceBrand('FrankenFox-Pi RC7'),'FrankenFox-Pi RC7');
console.log('Branding fixture tests passed');
