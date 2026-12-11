// Applies 199 to actual M1.132 composed model. No physical or production acceptance.
import fs from 'node:fs';
function apply199(input){
  const a=JSON.parse(JSON.stringify(input));
  if(a.status!=="SOURCE_COMPOSED_REVIEW_ONLY"||a.physical!==false||a.production!=="BLOCKED")throw Error("baseline identity/status");
  const by=new Map(a.parts.map(x=>[x.ref,x]));
  if(by.size!==553||a.parts.length!==553||a.parts.reduce((n,p)=>n+Object.keys(p.pins).length,0)!==1579)throw Error("baseline shape");
  function pin(ref,k,net){if(!by.has(ref)||by.get(ref).pins[k]!==net)throw Error("baseline pin "+ref+"."+k+" expected "+net);}
  const changes=[["J9","1","ADAPTER_5V",null],["J10","1","EXT_5V_RAW",null],["J11","1","USB_5V_RAW",null],["U952","1","RCB_EN2","GND_L"]];
  for(const [ref,k,from] of changes)pin(ref,k,from);
  for(const [ref,k,net] of [["J9","2","GND_A"],["J9","3","EXT_ADAPTER_TX"],["J9","4","EXT_ADAPTER_RX"],["J906","1","RX_VIO_A"],["L_MODULE/US950","6","USB_5V_RAW"],["U951","5","USB_5V_RAW"],["A_MODULE/A_MODULE_U951","6","ADAPTER_5V"],["A_MODULE/A_MODULE_U951","8","GND_A"],["UB101","14","ADAPTER_5V"],["UB101","7","GND_A"],["U952","5","EXT_5V_RAW"],["SW9","3","EXT_5V"]])pin(ref,k,net);
  for(const [prefix,np] of [["L_MODULE/",""],["A_MODULE/A_MODULE_","A_MODULE_"]]){
    for(const [r,k,n] of [["UL940","5","ARM_Q"],["UL940","6","OV4_CLEAR_N"],["B_UL940","5","B_ARM_Q"],["B_UL940","6","B_OV4_CLEAR_N"],["QN940","G","ARM_Q"],["US950","3","B_ARM_Q"],["B_RG941","1","B_ARM_Q"]])pin(prefix+r,k,np+n);
  }
  for(const [ref,k,from,to] of changes)by.get(ref).pins[k]=to;
  const nets=new Map();for(const p of a.parts)for(const [k,n] of Object.entries(p.pins))if(n!==null){if(!nets.has(n))nets.set(n,[]);nets.get(n).push(p.ref+"."+k);}
  function ends(n,required,forbidden=[]){const v=nets.get(n)||[];if(required.some(x=>!v.includes(x))||forbidden.some(x=>v.includes(x)))throw Error("net boundary "+n);}
  ends("ADAPTER_5V",["A_MODULE/A_MODULE_U951.6","UB101.14"],["J9.1","J906.1"]);
  ends("USB_5V_RAW",["L_MODULE/US950.6","U951.5"],["J11.1","J10.1"]);
  ends("EXT_5V_RAW",["U952.5"],["J10.1","J11.1"]);
  ends("GND_L",["U952.1"],["J9.2"]);
  if((nets.get("RX_VIO_A")||[]).slice().sort().join(",")!==["J906.1","U97101.5","RP97101.1","CP97101.1"].sort().join(","))throw Error("VIO boundary");
  if((nets.get("EXT_ADAPTER_TX")||[]).slice().sort().join(",")!==["J9.3","JTX101.1"].sort().join(",")||(nets.get("EXT_ADAPTER_RX")||[]).slice().sort().join(",")!==["J9.4","JRX101.1"].sort().join(","))throw Error("serial boundary");
  if([...nets.values()].some(x=>x.length===1))throw Error("new dangling net");
  const baseline_checks=a.checks;delete a.checks;
  a.baseline_checks=baseline_checks;a.baseline_delta=a.delta;delete a.delta;
  a.baseline_contracts=a.contracts;
  a.contracts=a.contracts.filter(x=>!["J9.1","J10.1","J11.1"].includes(x.source)&&!["J9.1","J10.1","J11.1"].includes(x.destination));
  a.contracts.push({source:"L_MODULE/US950.6",destination:"U951.5",net:"USB_5V_RAW"},{source:"A_MODULE/A_MODULE_U951.6",destination:"UB101.14",net:"ADAPTER_5V"});
  a.service=a.service.map(x=>x.port==="J9.1"?{...x,net:null,status:"NC; no external supply connection"}:x);
  a.delta199=changes.map(([ref,pin,old_net,new_net])=>({ref,pin,old_net,new_net}));
  a.checks199={refs:by.size,pins:a.parts.reduce((s,p)=>s+Object.keys(p.pins).length,0),nets:nets.size,nc:a.parts.reduce((s,p)=>s+Object.values(p.pins).filter(n=>n===null).length,0),external_supply_pins_nc:["J9.1","J10.1","J11.1"],unqualified_ext_branch_disabled:"U952.1=GND_L",independent_latch_paths:"verified source-level only",physical:false};
  a.status="SOURCE_PATCHED_REVIEW_ONLY_G1_BLOCKED_G2_OPEN";
  a.limits.push("J10 external selection deliberately unavailable in review until qualified source path exists; J11 power contact isolated, internal L path retained; J9 power contact isolated, internal A path retained. This is not final feature removal or hardware safety acceptance.");
  return a;
}
const [src,dst]=process.argv.slice(2);
if(!src||!dst)throw Error('usage: node apply199.mjs INPUT OUTPUT');
const original=JSON.parse(fs.readFileSync(src,'utf8'));
const result=apply199(original);
// New targeted negative: stale source must be rejected, and all original non-target pins unchanged.
const bad=JSON.parse(JSON.stringify(original));bad.parts.find(x=>x.ref==='J9').pins['1']='RX_VIO_A';let rejected=false;try{apply199(bad)}catch{rejected=true}if(!rejected)throw Error('stale source accepted');
const edits=new Set(result.delta199.map(x=>x.ref+'.'+x.pin));let untouched=0;for(let k=0;k<original.parts.length;k++){const x=original.parts[k],y=result.parts[k];if(x.ref!==y.ref||x.value!==y.value)throw Error('component changed');for(const p of Object.keys(x.pins))if(!edits.has(x.ref+'.'+p)){if(x.pins[p]!==y.pins[p])throw Error('unrelated pin changed');untouched++;}}
result.checks199.unchanged_pins=untouched;result.checks199.stale_source_rejected=rejected;
fs.writeFileSync(dst,JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result.checks199,null,2));
