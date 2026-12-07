import assert from 'node:assert/strict';
import {sense,threshold,led} from './model.mjs';
let count=0, out=[];
for(const [j,top] of [32400,31600,29400,25500].entries()){
 let min=Infinity,max=-Infinity, fallMin=Infinity,fallMax=-Infinity;
 for(const supply of [4.75,5.25])for(let mask=0;mask<64;mask++)for(const offset of [-.004,.004]){
  const [rt,rb,bias,fb,refbottom,tt]=[330000,10000,33000,10000000,10000,top].map((v,k)=>v*(1+((mask>>k)&1?1:-1)*(k===3?.01:.001)));
  const rise=threshold(tt,supply,0,rt,rb,bias,fb,refbottom,offset),fall=threshold(tt,supply,supply*.99,rt,rb,bias,fb,refbottom,offset);
  assert.ok(rise>fall && rise>0 && rise<[3.3,5,12,24][j]);count++;
  min=Math.min(min,rise);max=Math.max(max,rise);fallMin=Math.min(fallMin,fall);fallMax=Math.max(fallMax,fall);
 }
 out.push({range:[3.3,5,12,24][j],min,max,fallMin,fallMax});
}
let checks=0;
for(const v of [-28.8,0,3.3,5,12,24,28.8,48.4])for(const supply of [4.75,5,5.25])for(const gate of [0,supply*.99]){let x=sense(v,supply,gate);assert.ok(x>=0&&x<supply-2);checks++;}
assert.ok(led(5.25,1,465.3,0)<.01);assert.ok(led(4.75,1.4,474.7,10)>.005);
console.log(JSON.stringify({thresholdCorners:count,senseChecks:checks,ledChecks:2,results:out},null,2));
