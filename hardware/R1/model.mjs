function sense(v, supply=5, gate=0, rt=330000, rb=10000, bias=33000, fb=10000000){return (v/rt+supply/bias+gate/fb)/(1/rt+1/rb+1/bias+1/fb)}
function threshold(top,supply=5,gate=0,rt=330000,rb=10000,bias=33000,fb=10000000,refbottom=10000,offset=0){const ref=supply*refbottom/(top+refbottom)+offset;return rt*(ref*(1/rt+1/rb+1/bias+1/fb)-supply/bias-gate/fb)}
function led(supply,vf,series,rdson){return Math.max(0,(supply-vf)/(series+rdson))}
export {sense,threshold,led};
