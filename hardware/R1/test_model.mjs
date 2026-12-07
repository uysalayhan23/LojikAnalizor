import assert from "node:assert/strict";
import {sense,threshold,led} from "./model.mjs";
import fs from "node:fs";
const topo=JSON.parse(fs.readFileSync(new URL("./05_TOPOLOGY.json",import.meta.url)));
const ep=Object.values(topo.nets).flat();assert.equal(new Set(ep).size,ep.length);
for(let i=1;i<=8;i++){assert.ok(topo.nets["SIG"+i].includes("U9.D"+(i+1)));for(const [net,pins] of Object.entries(topo.nets)){if(net.startsWith("F"+i+"_"))assert.ok(pins.every(p=>new RegExp("^[A-Z]+"+i+"(?![0-9])").test(p)));}}
for(const v of [-48.4,-28.8,0,3.3,5,12,24,28.8,48.4])for(const supply of [4.75,5,5.25])for(const gate of [0,supply*.99]){const x=sense(v,supply,gate);if(v>=-28.8)assert.ok(x>=0&&x<supply-2);}
for(const [j,r] of [32400,31600,29400,25500].entries()){assert.ok(threshold(r)<[3.3,5,12,24][j]);assert.ok(threshold(r)>threshold(r,5,4.95));}
assert.ok(led(5.25,1,465.3,0)<.01);assert.ok(led(4.75,1.4,474.7,10)>.005);
console.log("R1 structural and simplified DC model checks PASS; no hardware validation");
