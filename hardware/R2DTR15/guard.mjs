// LA08-R15: separate undervoltage guard candidate, NOT a qualified safety circuit.
// Run: node hardware/R2DTR15/guard.mjs
// patchR14 consumes a JSON export of service_isolation.design(); never modifies the input.
function product(...xs){return xs.reduce((rows,vs)=>rows.flatMap(r=>vs.map(v=>[...r,v])),[[]]);}

function bounds(xs){return [Math.min(...xs),Math.max(...xs)];}

function requireThat(x,msg){if(!x)throw new Error(msg);}

function patchR14(blocks){
  // Exact intended R14 delta; refuses unknown pin baseline. No PCB or final safety claim.
  requireThat(Array.isArray(blocks)&&blocks.length===9,"nine R14 blocks required");
  const copy=JSON.parse(JSON.stringify(blocks)),logic=copy[8],by=Object.fromEntries(logic.map(p=>[p.ref,p]));
  const R="Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal",C="Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P2.50mm",Q="Package_TO_SOT_THT:TO-92_Inline";
  function part(ref,value,pins,foot=R,names={},roles={}){requireThat(!by[ref],"duplicate "+ref);const p={ref,value,pins,foot,names,roles};logic.push(p);by[ref]=p;}
  function pair(ref,value,a,b,foot=R){part(ref,value,{"1":a,"2":b},foot);}
  for(const [tag,num,other,rail,gnd] of [["A",101,102,"ADAPTER_5V","GND_A"],["B",102,101,"+5V_L","GND_L"]]){
    const ui=by["UI"+num],ux=by["UX"+other],qn=by["QN"+num];
    requireThat(ui&&ux&&qn&&ui.pins["3"]===gnd&&ui.pins["4"]===null&&ui.pins["5"]===gnd&&ui.pins["6"]===null&&ux.pins["7"]===rail&&qn.pins["2"]==="BASE_"+tag,"unexpected R14 interface "+tag);
    const rst="RST_"+tag,bad="UV_BAD_"+tag,pg="UV_PG_"+tag,clamp="CLAMP_BASE_"+tag;
    ui.pins["3"]=rst;ui.pins["4"]=bad;ui.pins["5"]=bad;ui.pins["6"]=pg;ux.pins["7"]=pg;
    part("US"+num,"DS1233-5+",{"1":gnd,"2":rst,"3":rail},Q,{"1":"GND","2":"RST","3":"VCC"},{"1":"power_in","2":"open_collector","3":"power_in"});
    pair("RRS"+num,"4.7k 1%",rail,rst);
    pair("CRS"+num,"1nF",rst,gnd,C);pair("CS"+num,"100nF",rail,gnd,C);
    pair("RCB"+num,"4.7k 1%",bad,clamp);pair("RCP"+num,"100k 1%",clamp,gnd);
    part("QCL"+num,"BC547",{"1":"BASE_"+tag,"2":clamp,"3":gnd},Q,{"1":"C","2":"B","3":"E"});
  }
  return copy;
}

function staticScreen(){
  const rows=[];
  for(const [v,rint,rext,rdrive,rbase,rpd,vbe,vcl,iq] of product([4.75,5.25],[3750,6250],[4653,4747],[2178,2222],[4653,4747],[99000,101000],[.55,.9],[.05,.3],[0,1e-6])){
    // Saturation and leakage assumptions, not measured transistor guarantees.
    const rup=1/(1/rint+1/rext),rstSink=(v-.4)/rup;
    const rstHigh=v-iq*rup,clampBase=(3.84-vbe)/rbase-vbe/rpd;
    const clampSink=(v-vcl)/rdrive;
    rows.push({rstSink_mA:1000*rstSink,rstHigh_V:rstHigh,clampBase_mA:1000*clampBase,clampSink_mA:1000*clampSink,forcedBeta:clampSink/clampBase,gateLoad_mA:1000*(v-vbe)/rbase});
  }
  const ranges=Object.fromEntries(Object.keys(rows[0]).map(k=>[k,bounds(rows.map(r=>r[k]))]));
  return {cases:rows.length,ranges,rxEnableLowSinkSpecified_mA:1.6,rxEnableOpenIsEnabled:true,physicalAcceptance:false};
}

function guardTrace(events,trip_mV=4625,hold_us=250000){
  // Event-exact idealized contract. 'seen' is a stipulated detector event, not a pulse guarantee.
  requireThat(Number.isInteger(hold_us)&&hold_us>0&&Number.isFinite(trip_mV),"invalid guard parameters");
  let readyAt=Infinity,previousBad=true,last=-1,rows=[];
  for(const e of events){
    requireThat(Number.isInteger(e.t)&&e.t>last&&Number.isFinite(e.v),"non-monotonic or invalid event");
    const rated=e.v>=4500&&e.v<=5500;
    const rawBad=e.v<trip_mV||!!e.externalBad;
    const seen=rawBad&&e.seen!==false;
    if(seen)readyAt=Infinity;
    else if(previousBad)readyAt=e.t+hold_us;
    // Unknown behavior outside rated rail is not represented as safe off.
    const pg= rated&&!seen&&e.t>=readyAt;
    const known=rated&&e.gateFault!==true;
    rows.push({t:e.t,v:e.v,rawBad,seen,pg,txInhibit:known?!pg:null,rxInhibit:known?!pg:null,contractViolation:rawBad&&pg,qualifiedRail:rated,physicalAcceptance:false});
    previousBad=seen;last=e.t;
  }
  return rows;
}

function backfeedScreen(){
  const rows=[];
  for(const [v,d,r,b,c] of product([4.75,5.25],[.3,.7],[217.8,222.2,9900,10100,46530,47470],[2178,2222],[80e-6,121e-6])){
    // One stipulated external powered driver through resistor and forward clamp into off rail.
    const source=v-d,eq=source*b/(r+b),initial_mA=1000*source/r;
    const tTo03=eq>=.3?null:(r*b/(r+b))*c*Math.log((v-eq)/(.3-eq));
    rows.push({v,d,r,b,c,eq,initial_mA,tTo03});
  }
  return {cases:rows.length,blockedDischarge:rows.filter(x=>x.tTo03===null).length,equilibrium_V:bounds(rows.map(x=>x.eq)),initialInjection_mA:bounds(rows.map(x=>x.initial_mA)),bleederBudget_uA:300000/2222,physicalAcceptance:false};
}

function tests(){
  const pass=[];const check=(name,f)=>{f();pass.push(name);};
  const ok=(x)=>requireThat(x,"assertion failed");
  // Fixture is only the pinned R14 interface, not a full imported Python design.
  const fixture=[...Array.from({length:8},(_,i)=>[{ref:"field"+i}]),[
    ...[["A",101,102,"ADAPTER_5V","GND_A"],["B",102,101,"+5V_L","GND_L"]].flatMap(([tag,n,o,rail,gnd])=>[
      {ref:"UI"+n,pins:{"3":gnd,"4":null,"5":gnd,"6":null}},
      {ref:"UX"+o,pins:{"7":rail}},{ref:"QN"+n,pins:{"2":"BASE_"+tag}}
    ])
  ]];
  check("overlay_preserves_input_and_fields",()=>{const b=JSON.stringify(fixture),p=patchR14(fixture);ok(JSON.stringify(fixture)===b);ok(JSON.stringify(p.slice(0,8))===JSON.stringify(fixture.slice(0,8)));ok(p[8].length===fixture[8].length+14);});
  check("overlay_correct_receiver_direction",()=>{const p=Object.fromEntries(patchR14(fixture)[8].map(x=>[x.ref,x]));ok(p.UX102.pins["7"]==="UV_PG_A"&&p.UX101.pins["7"]==="UV_PG_B");ok(p.US101.pins["1"]==="GND_A"&&p.US102.pins["3"]==="+5V_L");});
  check("overlay_rejects_wrong_baseline",()=>{const f=JSON.parse(JSON.stringify(fixture));f[8][0].pins["3"]="WRONG";let rejected=false;try{patchR14(f)}catch{rejected=true}ok(rejected);});
  check("static_corner_bounds",()=>{const s=staticScreen();ok(s.cases===512&&s.ranges.rstSink_mA[1]<8&&s.ranges.rstHigh_V[0]>3.3&&s.ranges.clampBase_mA[0]>0&&s.ranges.gateLoad_mA[1]<4&&s.ranges.forcedBeta[1]<5);});
  const seq=[{t:0,v:5000},{t:250000,v:5000},{t:300000,v:4400},{t:300100,v:5000},{t:550099,v:5000},{t:550100,v:5000}];
  check("startup_and_seen_short_dip",()=>{const r=guardTrace(seq);ok(!r[0].pg&&r[1].pg&&!r[2].pg&&!r[3].pg&&!r[4].pg&&r[5].pg);});
  check("missed_trigger_negative",()=>{const r=guardTrace([{t:0,v:5000},{t:250000,v:5000},{t:300000,v:4550,seen:false},{t:300100,v:5000}]);ok(r[2].contractViolation&&r[3].pg);});
  check("upper_fault_not_detected_negative",()=>{const r=guardTrace([{t:0,v:5000},{t:250000,v:5000},{t:300000,v:5400}]);ok(r[2].pg);});
  check("external_level_fault_stipulated",()=>{const r=guardTrace([{t:0,v:5000},{t:250000,v:5000},{t:300000,v:5400,externalBad:true},{t:300100,v:5000},{t:550100,v:5000}]);ok(!r[2].pg&&!r[3].pg&&r[4].pg);});
  check("collapse_is_unknown",()=>{const r=guardTrace([{t:0,v:5000},{t:250000,v:5000},{t:300000,v:0}]);ok(r[2].txInhibit===null&&r[2].rxInhibit===null);});
  check("shared_gate_fault_is_unknown",()=>{const r=guardTrace([{t:0,v:5000},{t:250000,v:5000,gateFault:true}]);ok(r[1].txInhibit===null);});
  check("threshold_blind_zone",()=>{const r=guardTrace([{t:0,v:5000},{t:250000,v:5000},{t:300000,v:4700}],4500);ok(r[2].pg);});
  check("chatter_resets_delay",()=>{const r=guardTrace([{t:0,v:5000},{t:100000,v:4400},{t:110000,v:5000},{t:200000,v:4400},{t:210000,v:5000},{t:459999,v:5000},{t:460000,v:5000}]);ok(!r[5].pg&&r[6].pg);});
  check("backfeed_prevents_discharge",()=>{const r=backfeedScreen();ok(r.cases===96&&r.blockedDischarge>0&&r.blockedDischarge<r.cases&&r.equilibrium_V[1]>4);});
  check("time_order_rejected",()=>{let fail=false;try{guardTrace([{t:0,v:5000},{t:0,v:5000}])}catch{fail=true}ok(fail);});
  return {passed:pass,static:staticScreen(),backfeed:backfeedScreen(),scope:"V8 mathematical model and interface fixture; no physical or complete source regression",physicalAcceptance:false};
}

export {patchR14,staticScreen,guardTrace,backfeedScreen,tests};
if(typeof process!=='undefined'&&process.argv[1]&&process.argv[1].endsWith('/guard.mjs')) console.log(JSON.stringify(tests(),null,2));
