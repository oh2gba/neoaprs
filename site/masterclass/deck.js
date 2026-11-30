document.querySelectorAll("[data-st]").forEach(e=>{e.style.cssText=e.dataset.st});

// all words the viewer reads live here, one block per language; calls, paths and packets are data and stay in the slides
const STR={en:{
 "title": "NeoAPRS Masterclass",
 "brand": "Masterclass",
 "prev": "Previous slide",
 "next": "Next slide",
 "t.h": "Masterclass APRS",
 "t.sub": "The basics",
 "w2.h": "Two ways to use APRS",
 "w2.1": "Radio with APRS built in",
 "w2.2": "Computer connected to radio",
 "b.h": "APRS in brief",
 "b.h2": "What can be sent",
 "b.1": "Position",
 "b.2": "Messages",
 "b.3": "Weather",
 "s.h": "What a packet sounds like",
 "s.1": "A short burst, under a second",
 "s.2": "Two tones: 1200 and 2200 Hz",
 "s.play": "Play the sound",
 "b.4": "Status, bulletins and more",
 "a.1": "Short packets",
 "a.2": "sent digitally",
 "a.3": "over amateur radio",
 "a.4": "Many radios are APRS ready",
 "u.h": "Understanding APRS",
 "u.2": "A deep dive",
 "u.3": "What is in an APRS packet",
 "v.h": "Direct or repeated",
 "v.1": "Directly",
 "v.2": "Repeated",
 "v.3": "Repeated several times",
 "p.h": "APRS packet",
 "pk.h": "APRS packet",
 "bd.src": "Who sent it",
 "bd.dst": "What sent it",
 "bd.via": "How it travels",
 "bd.typ": "What kind of data",
 "bd.inf": "The data",

 "bk.src.1": "Source",
 "bk.src.2": "address",
 "bk.dst.1": "Destination",
 "bk.dst.2": "address",
 "bk.via.1": "Digipeater",
 "bk.via.2": "via PATH",
 "bk.typ.1": "Data type",
 "bk.typ.2": "identifier",
 "bk.inf.1": "Information",
 "bk.inf.2": "field",
 "dv.src.1": "Callsign",
 "dv.src.2": "Substation identifier (SSID)",
 "dv.dst.1": "Radio type",
 "dv.dst.2": "Computer program",
 "dv.dst.1x": "Kenwood TH-D75, Yaesu FT5D",
 "dv.dst.2x": "NeoAPRS",
 "dv.via.0": "Sent directly, not repeated",
 "dv.via.1": "Any digipeater may repeat it",
 "dv.via.2": "Only the digipeaters you choose",
 "dv.typ.1": "Position",
 "dv.typ.2": "Status",
 "dv.typ.3": "Message",
 "dv.typ.4": "Object",
 "dv.typ.5": "Weather",
 "dv.inf.1": "Text message",
 "dv.inf.2": "Weather report",
 "dv.inf.3": "Position",
 "sd.1": "Callsign",
 "sd.2": "Substation identifier (SSID)",
 "sd.h": "Source address",
 "dd.1": "Usually the first two letters",
 "dd.2": "Device identifier",
 "dd.h": "Destination address",
 "td.h": "Data type identifier",
 "q.6": "Weather",
 "im.1": "Data type: message",
 "im.2": "Addressee",
 "im.3": "Message text",
 "im.h": "Example: a message",
 "is.1": "Data type: status",
 "is.2": "Status text",
 "is.h": "Example: a status",
 "ip.1": "Data type: position",
 "ip.2": "Latitude",
 "ip.3": "Longitude",
 "ip.4": "Symbol: car",
 "ip.h": "Example: a position",
 "sx.h": "One callsign, several stations",
 "sx.0": "Primary station",
 "sx.7": "Handheld (HT)",
 "sx.9": "Primary mobile",
 "sx.10": "Internet, IGate",
 "sx.13": "Weather station",
 "dx.h": "One code per radio or program",
 "dx.1": "Kenwood radios",
 "dx.2": "Yaesu radios",
 "dx.3": "Icom radios",
 "dx.4": "WinAPRS",
 "dw.h": "Why it matters",
 "dw.1": "Shows which radio or program sent it",
 "dw.2": "The version helps when troubleshooting",
 "dw.3": "Some radios put part of the position here",
 "en.h": "The basics of APRS",
 "en.2": "End of part one",
 "fq.h": "Where it happens",
 "fq.1": "Europe",
 "fq.2": "North America",
 "fq.3": "Everyone shares the same frequency",
 "p.who": "Who sent it",
 "p.what": "What sent it",
 "p.how": "How it travels",
 "p.says": "Information field",
 "p.msg": "On my way",
 "p.kind": "What kind of data",
 "w.h": "Example: WIDE1-1",
 "g.h": "WIDE1 and WIDE2",
 "g.1": "Fill-in digipeater",
 "g.1b": "Local, short range",
 "g.2": "Wide-area digipeater",
 "g.2b": "Good location, wide coverage",
 "w.any": "Generic alias",
 "w.once": "Digipeater role: fill-in",
 "w.left": "Remaining hop count: 1",
 "r1.h": "Example: WIDE1-1",
 "z.h": "Example: WIDE2-2",
 "z.2": "Digipeater role: wide-area",
 "z.3": "Remaining hop count: 2",
 "sep.1": "separators",
 "m.h": "Who sent it",
 "m.2": "Name of the station",
 "m.3": "Substation identifier (SSID)",
 "d.h": "What sent it",
 "d.1": "Usually the first two letters",
 "d.2": "Device identifier",
 "h.h": "How it travels",
 "h.3": "The digipeaters that should repeat it",
 "kd.h": "What kind of data",
 "sp.h": "The PATH",
 "if.h": "The information field",
 "q.5": "The data",
 "q.4": "Object",
 "q.h": "Information field",
 "q.1": "Status",
 "q.2": "Position",
 "q.3": "Message",
 "t2.h": "Two ways to set the PATH",
 "t2.1": "Generic alias",
 "t2.2": "Specific digipeater names",
 "sg.h": "Generic digipeating: WIDEn-N",
 "sg.2": "No prior knowledge of the network is needed",
 "ss.h": "Specific digipeaters: manual routing",
 "ss.2": "Prior knowledge of the network is needed",
 "tr.h": "The PATH leaves a trail",
 "tr.1": "The PATH is rewritten while the packet travels",
 "tr.2": "leaving a trail",
 "st.1": "Example: Q2DIG-2",
 "st.2": "Example: Q2DIG-2,Q5DIG-3",
 "n.names": "the PATH names {0}",
 "n.names2": "the PATH names {0}, then {1}",
 "mx.h": "Example: Q2DIG-2,WIDE2-2",
 "mx.s": "Specific digipeater and generic alias",
 "mx.2": "Both can be in the same PATH",
 "mi.h": "Example: WIDE1-1,WIDE2-1",
 "n.mix": "{0} first, then {1}",
 "n.repeated": "{0} repeated it",
 "sr.h": "Sent and received",
 "sr.1": "SENT",
 "sr.2": "RECEIVED",
 "u2.h": "Leaving the trail",
 "u2.1": "The trail: who repeated it",
 "u2.2": "Who is transmitting now",
 "r2.h": "Example: WIDE2-2",
 "k.digi": "DIGIPEATER",
 "k.other": "ANOTHER STATION",
 "k.left": "REMAINING HOP COUNT",
 "n.once": "{0}: any fill-in digipeater may repeat it",
 "n.swap": "the digipeater address replaces {0}",
 "n.twice": "{0}: any wide-area digipeater may repeat it",
 "n.first": "the first digipeater inserts {0}, remaining hop count 1",
 "n.second": "the second digipeater replaces WIDE2-1 with {0}, remaining hop count 0",
}};
const LANG=new URLSearchParams(location.search).get("lang")||navigator.language.slice(0,2);
const words=k=>(STR[LANG]||STR.en)[k]??STR.en[k];
const t=(k,...a)=>words(k).replace(/\{(\d)\}/g,(m,i)=>`<tspan class="hot">${a[i]}</tspan>`);
function translate(){document.documentElement.lang=STR[LANG]?LANG:"en";document.title=words("title");
 document.querySelectorAll("[data-t]").forEach(e=>e.textContent=words(e.dataset.t));
 document.querySelectorAll("[data-t-aria]").forEach(e=>e.setAttribute("aria-label",words(e.dataset.tAria)))}
translate();
const $=id=>document.getElementById(id),ME="Q1ABC-9",DIGI="Q2DIG-2";
const X=[130,430,730],Y=318;
// each part: how long, where the packet is (from, to), what it says, who sends, the line under it
const PARTS=[
 {ms:2600,a:0,b:0,p:`WIDE1-1`,send:0,note:["n.once","WIDE1-1"]},
 {ms:2400,a:0,b:1,p:`WIDE1-1`,send:0,note:["n.once","WIDE1-1"]},
 {ms:2600,a:1,b:1,p:`${DIGI}*`,send:1,note:["n.swap","WIDE1-1"]},
 {ms:2400,a:1,b:2,p:`${DIGI}*`,send:1,note:["n.swap","WIDE1-1"]},
 {ms:5400,a:2,b:2,p:`${DIGI}*`,send:-1,heard:1,note:null}];
// a text that changes fades out, changes and fades back in; the same everywhere
// the packet goes out at once when the loop starts again, then comes back in at the car
function vanish(el){if(calm.matches)return;el.style.transition="none";el.classList.add("soft","out");void el.getBoundingClientRect();el.style.transition="";clearTimeout(el._v);el._v=setTimeout(()=>el.classList.remove("out"),450)}
const calm=matchMedia("(prefers-reduced-motion: reduce)");
function swap(el,change,soft,key){if(soft&&key!==undefined&&el._k===key)return;el._k=key;
 if(!soft||calm.matches){clearTimeout(el._t);el.classList.remove("out");change();return}
 el.classList.add("soft","out");clearTimeout(el._t);el._t=setTimeout(()=>{change();el.classList.remove("out")},350)}
const ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;
let part=-1,began=0;
function enter(i,sf){part=i;began=performance.now();const s=PARTS[i];if(i===0&&sf)vanish($("pk"));
 swap($("pktext"),()=>{$("pktext").textContent=s.p},sf,s.p);swap($("note"),()=>{$("note").innerHTML=s.note?t(...s.note):""},sf,JSON.stringify(s.note));
 $("w0").classList.toggle("on",s.send===0);$("w1").classList.toggle("on",s.send===1);
 $("r0").classList.toggle("on",s.send===0);$("r1").classList.toggle("on",s.send===1||!!s.heard);
 $("ok").classList.toggle("on",!!s.heard)}
function frame(now){const s=PARTS[part],t=Math.min(1,(now-began)/s.ms),x=X[s.a]+(X[s.b]-X[s.a])*ease(t);
 // the box stays inside the picture at both ends
 $("pk").setAttribute("transform",`translate(${Math.max(120,Math.min(740,x))} ${Y})`);
 if(t>=1)enter((part+1)%PARTS.length,true);
 requestAnimationFrame(frame)}
enter(0);requestAnimationFrame(frame);
// slide 4: two digipeaters, the count going down
const D1="Q2DIG-2",D2="Q5DIG-3",X4=[100,320,540,760],S4=$("s4");
const PARTS4=[
 {ms:2600,a:0,b:0,p:`WIDE2-2`,send:0,n:2,note:["n.twice","WIDE2-2"]},
 {ms:2400,a:0,b:1,p:`WIDE2-2`,send:0,n:2,note:["n.twice","WIDE2-2"]},
 {ms:2600,a:1,b:1,p:`${D1}*,WIDE2-1`,send:1,n:1,note:["n.first",D1+"*"]},
 {ms:2400,a:1,b:2,p:`${D1}*,WIDE2-1`,send:1,n:1,note:["n.first",D1+"*"]},
 {ms:2600,a:2,b:2,p:`${D1},${D2}*`,send:2,n:0,note:["n.second",D2+"*"]},
 {ms:2400,a:2,b:3,p:`${D1},${D2}*`,send:2,n:0,note:["n.second",D2+"*"]},
 {ms:5400,a:3,b:3,p:`${D1},${D2}*`,send:-1,n:0,heard:1,note:null}];
let part4=0,began4=0,w4=220;
function enter4(i,sf){part4=i;began4=performance.now();const s=PARTS4[i];if(i===0&&sf)vanish($("pk4"));
 swap($("note4"),()=>{$("note4").innerHTML=t(...s.note)},sf,JSON.stringify(s.note));
 swap($("pktext4"),()=>{$("pktext4").textContent=s.p;w4=($("pktext4").getComputedTextLength()||220)+32;
  $("pkbox4").setAttribute("x",-w4/2);$("pkbox4").setAttribute("width",w4)},sf,s.p);
 swap($("cnt"),()=>{$("cnt").textContent=s.n;$("cnt").style.fill=s.n?"":"var(--muted)"},sf,s.n);
 [["a",0],["b",1],["c",2]].forEach(([k,j])=>{$("w4"+k).classList.toggle("on",s.send===j);$("r4"+k).classList.toggle("on",s.send===j)});
 $("r4c").classList.toggle("on",s.send===2||!!s.heard);
 $("ok4").classList.toggle("on",!!s.heard)}
function frame4(now){if(!S4.hidden){const s=PARTS4[part4],t=Math.min(1,(now-began4)/s.ms),x=X4[s.a]+(X4[s.b]-X4[s.a])*ease(t);
 $("pk4").setAttribute("transform",`translate(${Math.max(w4/2+10,Math.min(850-w4/2,x))} ${Y})`);
 if(t>=1)enter4((part4+1)%PARTS4.length,true)}
 requestAnimationFrame(frame4)}
requestAnimationFrame(frame4);
// slide 3: a short message travels from the car to the house
const X3=[560,790],S3=$("s3"),P3=[{ms:1400,a:0,b:0,send:1},{ms:2600,a:0,b:1,send:1},{ms:2600,a:1,b:1,send:0,heard:1}];
let part3=0,began3=0;
function enter3(i){part3=i;began3=performance.now();const q=P3[i];
 $("w3").classList.toggle("on",!!q.send);$("ok3").classList.toggle("on",!!q.heard)}
function frame3(now){if(!S3.hidden){const q=P3[part3],u=Math.min(1,(now-began3)/q.ms);
 const e=ease(u),A=635,B=745,x=q.a===q.b?(q.a?B:A):A+(B-A)*e,y=q.a===q.b?100:100-66*Math.sin(Math.PI*e);
 $("pk3").setAttribute("transform",`translate(${x} ${y})`);
 if(u>=1)enter3((part3+1)%P3.length)}
 requestAnimationFrame(frame3)}
requestAnimationFrame(frame3);
// slide 2: the pictures take turns, each with its bullet
function cycle(i){const sl=slides[at];sl.querySelectorAll(".bul,.pic").forEach(e=>e.classList.toggle("on",Number(e.dataset.i)===i));
 const n=sl.querySelectorAll(".pic").length;ticks.push(setTimeout(()=>cycle((i+1)%n),4500))}
// the packet page keeps lighting its rows one after another
function spin(i){const sl=slides[at],big=sl.querySelector(".big"),cur=PK[i%PK.length];
 big.classList.add("focus");big.querySelectorAll(".part").forEach(x=>x.classList.toggle("hot",x.id===cur[0]));
 swap($("cap"),()=>{$("cap").textContent=words(cur[1])},true);ticks.push(setTimeout(()=>spin(i+1),2500))}
const PK=[["qa","p.who"],["qb","p.what"],["qc","p.how"],["qe","p.kind"],["qd","p.says"]];
// slide 3: one packet at 1200 baud
const snd=$("snd"),clip=new Audio();clip.preload="none";clip.src="packet-1200.wav";
function stopClip(){clip.pause();clip.currentTime=0;snd.classList.remove("on")}
function toggleClip(){if(clip.paused){clip.play().catch(()=>{});snd.classList.add("on")}else stopClip()}
snd.onclick=toggleClip;snd.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();toggleClip()}};
clip.onended=()=>snd.classList.remove("on");clip.onerror=()=>snd.classList.remove("on");
// page 7: arrows pointing at the separators
function drawSeps(){const g=$("seps");g.textContent="";
 slides[at].querySelectorAll(".big .part.dim").forEach(t=>{const e=t.getExtentOfChar(0),x=e.x+e.width/2;
  const a=document.createElementNS("http://www.w3.org/2000/svg","path");a.setAttribute("class","arrow");
  a.setAttribute("d",`M${x} 52V98M${x-7} 89L${x} 98L${x+7} 89`);g.appendChild(a)})}
// two more travelling pages: a set path through one digipeater and through two
function travelPage(cfg){const sl=document.querySelector(cfg.sel).closest("section"),$$=i=>sl.querySelector("#"+i+cfg.suf);const T={part:0,began:0,w:150};
 function enter(i,sf){T.part=i;T.began=performance.now();const s=cfg.parts[i];if(i===0&&sf)vanish($$("pk"));
  swap($$("pktext"),()=>{$$("pktext").textContent=s.p;T.w=($$("pktext").getComputedTextLength()||120)+32;$$("pkbox").setAttribute("x",-T.w/2);$$("pkbox").setAttribute("width",T.w)},sf,s.p);
  swap($$("note"),()=>{$$("note").innerHTML=s.note?t(...s.note):""},sf,JSON.stringify(s.note));
  cfg.waves.forEach((w,j)=>$$(w).classList.toggle("on",s.send===j));
  cfg.reach.forEach((r,j)=>$$(r).classList.toggle("on",s.send===j||(!!s.heard&&j===cfg.reach.length-1)));
  $$("ok").classList.toggle("on",!!s.heard)}
 function frame(now){if(!sl.hidden){const s=cfg.parts[T.part],u=Math.min(1,(now-T.began)/s.ms),x=cfg.X[s.a]+(cfg.X[s.b]-cfg.X[s.a])*ease(u);
  $$("pk").setAttribute("transform",`translate(${Math.max(T.w/2+10,Math.min(850-T.w/2,x))} ${Y})`);if(u>=1)enter((T.part+1)%cfg.parts.length,true)}
  requestAnimationFrame(frame)}
 requestAnimationFrame(frame);sl.__enter=enter}
travelPage({sel:"#ttlb",suf:"_b",X:[130,430,730],waves:["w0","w1"],reach:["r0","r1"],parts:[
 {ms:2600,a:0,b:0,p:"Q2DIG-2",send:0,note:["n.names","Q2DIG-2"]},{ms:2400,a:0,b:1,p:"Q2DIG-2",send:0,note:["n.names","Q2DIG-2"]},
 {ms:2600,a:1,b:1,p:"Q2DIG-2*",send:1,note:["n.repeated","Q2DIG-2*"]},{ms:2400,a:1,b:2,p:"Q2DIG-2*",send:1,note:["n.repeated","Q2DIG-2*"]},
 {ms:5400,a:2,b:2,p:"Q2DIG-2*",send:-1,heard:1,note:null}]});
travelPage({sel:"#ttlc",suf:"_c",X:[100,320,540,760],waves:["w4a","w4b","w4c"],reach:["r4a","r4b","r4c"],parts:[
 {ms:2600,a:0,b:0,p:"Q2DIG-2,Q5DIG-3",send:0,note:["n.names2","Q2DIG-2","Q5DIG-3"]},{ms:2400,a:0,b:1,p:"Q2DIG-2,Q5DIG-3",send:0,note:["n.names2","Q2DIG-2","Q5DIG-3"]},
 {ms:2600,a:1,b:1,p:"Q2DIG-2*,Q5DIG-3",send:1,note:["n.repeated","Q2DIG-2*"]},{ms:2400,a:1,b:2,p:"Q2DIG-2*,Q5DIG-3",send:1,note:["n.repeated","Q2DIG-2*"]},
 {ms:2600,a:2,b:2,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.repeated","Q5DIG-3*"]},{ms:2400,a:2,b:3,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.repeated","Q5DIG-3*"]},
 {ms:5400,a:3,b:3,p:"Q2DIG-2,Q5DIG-3*",send:-1,heard:1,note:null}]});
travelPage({sel:"#ttld2",suf:"_d",X:[70,270,450,625,790],waves:["w0","w1","w2","w3"],reach:["r0","r1","r2","r3"],parts:[
 {ms:2600,a:0,b:0,p:"Q2DIG-2,WIDE2-2",send:0,note:["n.names2","Q2DIG-2","WIDE2-2"]},{ms:2400,a:0,b:1,p:"Q2DIG-2,WIDE2-2",send:0,note:["n.names2","Q2DIG-2","WIDE2-2"]},
 {ms:2600,a:1,b:1,p:"Q2DIG-2*,WIDE2-2",send:1,note:["n.repeated","Q2DIG-2*"]},{ms:2400,a:1,b:2,p:"Q2DIG-2*,WIDE2-2",send:1,note:["n.repeated","Q2DIG-2*"]},
 {ms:2600,a:2,b:2,p:"Q2DIG-2,Q5DIG-3*,WIDE2-1",send:2,note:["n.repeated","Q5DIG-3*"]},{ms:2400,a:2,b:3,p:"Q2DIG-2,Q5DIG-3*,WIDE2-1",send:2,note:["n.repeated","Q5DIG-3*"]},
 {ms:2600,a:3,b:3,p:"Q2DIG-2,Q5DIG-3,Q6DIG-4*",send:3,note:["n.repeated","Q6DIG-4*"]},{ms:2400,a:3,b:4,p:"Q2DIG-2,Q5DIG-3,Q6DIG-4*",send:3,note:["n.repeated","Q6DIG-4*"]},
 {ms:5400,a:4,b:4,p:"Q2DIG-2,Q5DIG-3,Q6DIG-4*",send:-1,heard:1,note:null}]});
// the data type identifier page: one after the other
const KINDS=[[">","q.1"],["=","q.2"],[":","q.3"],[";","q.4"],["_","q.6"]];let kindTimer;
function payload(i){const big=$("plbig"),cap=$("plcap");clearTimeout(kindTimer);if(!big||slides[at].querySelector("#plbig")!==big)return;
 if(i===0)big._k=cap._k=undefined;const [c,k]=KINDS[i%KINDS.length];
 swap(big,()=>{big.textContent=c},true,c);swap(cap,()=>{cap.textContent=words(k)},true,k);
 kindTimer=setTimeout(()=>payload(i+1),2400)}
travelPage({sel:"#ttle",suf:"_e",X:[100,320,540,760],waves:["w0","w1","w2"],reach:["r0","r1","r2"],parts:[
 {ms:2600,a:0,b:0,p:"WIDE1-1,WIDE2-1",send:0,note:["n.mix","WIDE1-1","WIDE2-1"]},{ms:2400,a:0,b:1,p:"WIDE1-1,WIDE2-1",send:0,note:["n.mix","WIDE1-1","WIDE2-1"]},
 {ms:2600,a:1,b:1,p:"Q2DIG-2*,WIDE2-1",send:1,note:["n.swap","WIDE1-1"]},{ms:2400,a:1,b:2,p:"Q2DIG-2*,WIDE2-1",send:1,note:["n.swap","WIDE1-1"]},
 {ms:2600,a:2,b:2,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.swap","WIDE2-1"]},{ms:2400,a:2,b:3,p:"Q2DIG-2,Q5DIG-3*",send:2,note:["n.swap","WIDE2-1"]},
 {ms:5400,a:3,b:3,p:"Q2DIG-2,Q5DIG-3*",send:-1,heard:1,note:null}]});
// the slides
const slides=[...document.querySelectorAll("[data-slide]")];let at=0,ticks=[];
function open(n){const prev=at;const flipFrom=slides[at].querySelector("#recv")?.getBoundingClientRect(),was={};slides[at].querySelectorAll("[data-blk]").forEach(e=>was[e.dataset.blk]=e.getBoundingClientRect());stopClip();at=Math.max(0,Math.min(slides.length-1,n));slides.forEach((s,i)=>s.hidden=i!==at);
 $("no").textContent=`${at+1} / ${slides.length}`;$("prev").disabled=at===0;$("next").disabled=at===slides.length-1;
 ticks.forEach(clearTimeout);ticks=[];
 const steps=[...slides[at].querySelectorAll(".step")];steps.forEach(s=>s.classList.remove("on","fade"));
 const big=slides[at].querySelector(".big");if(big){big.classList.remove("focus");big.querySelectorAll(".part").forEach(p=>p.classList.remove("hot"))}
 steps.forEach(s=>ticks.push(setTimeout(()=>{s.classList.add("on");if(s.dataset.mk){const m=slides[at].querySelector(".mini");m.querySelectorAll("tspan[data-k]").forEach(x=>x.classList.toggle("on",x.dataset.k===s.dataset.mk))}
  if(s.dataset.hl){big.classList.add("focus");big.querySelectorAll(".part").forEach(p=>p.classList.toggle("hot",p.id===s.dataset.hl||(!!p.id&&p.id===s.dataset.hl2)))}},300+1500*Number(s.dataset.at))));
 if(big){const end=300+1500*(Math.max(...steps.map(x=>Number(x.dataset.at)))+3);
  ticks.push(setTimeout(()=>big.dataset.loop!==undefined?0:big.classList.remove("focus"),end));if(big.dataset.loop!==undefined)ticks.push(setTimeout(()=>spin(0),700))}
 if(slides[at].querySelector("#pk"))enter(0);
 if(slides[at]===S4)enter4(0);
 if(slides[at]===S3)enter3(0);
 if(slides[at].__enter)slides[at].__enter(0);
 if(slides[at].querySelector(".pic"))cycle(0);
 if(slides[at].querySelector("#seps"))drawSeps();
 const mini=slides[at].querySelector(".mini");
 if(mini&&mini.dataset.from&&flipFrom&&flipFrom.width&&prev!==at){const sv=mini.ownerSVGElement.getBoundingClientRect(),u=sv.width/860,d=mini.getBoundingClientRect();
  mini.style.transition="none";mini.style.transform="none";const d0=mini.getBoundingClientRect();const k=flipFrom.width/d0.width;
  const cx=v=>(v.left+v.width/2-sv.left)/u,cy=v=>(v.top+v.height/2-sv.top)/u,O=[840,28];
  mini.style.transform=`translate(${cx(flipFrom)-O[0]-k*(cx(d0)-O[0])}px,${cy(flipFrom)-O[1]-k*(cy(d0)-O[1])}px) scale(${k})`;
  void mini.getBoundingClientRect();mini.style.transition="";mini.style.transform=""}
 if(prev!==at)slides[at].querySelectorAll(".fblk[data-blk]").forEach(fb=>{const r=was[fb.dataset.blk];fb.style.transition="none";fb.style.transform="";if(!r||!r.width)return;
  const u=fb.ownerSVGElement.getBoundingClientRect().width/860,d0=fb.getBoundingClientRect(),dx=(r.left-d0.left)/u,dy=(r.top-d0.top)/u;if(Math.abs(dx)<1&&Math.abs(dy)<1)return;
  fb.style.transform=`translate(${dx}px,${dy}px)`;void fb.getBoundingClientRect();fb.style.transition="transform .9s ease";fb.style.transform=""});
 if(mini){mini.querySelectorAll("tspan[data-k]").forEach(x=>x.classList.toggle("on",x.dataset.k===mini.dataset.hl));}
 if(slides[at].querySelector("#plbig")){["plbig","plcap"].forEach(id=>$(id).classList.add("soft","out"));ticks.push(setTimeout(()=>payload(0),300))}
 if($("cap")&&slides[at].contains($("cap")))$("cap").classList.add("soft","out");}
// the list of boxes: a click opens that box's deep dive; every deep-dive page has a way back
const HUB=slides.findIndex(x=>x.hasAttribute("data-hub"));
function dive(g){const i=slides.findIndex(x=>x.dataset.sec===g.dataset.go);if(i>=0)open(i)}
addEventListener("click",e=>{const g=e.target.closest("[data-go]");if(g)dive(g)});
addEventListener("keydown",e=>{const g=e.target.closest&&e.target.closest("[data-go]");if(g&&(e.key==="Enter"||e.key===" ")){e.preventDefault();dive(g)}});
slides.forEach((x,i)=>{if(HUB<0||i<=HUB)return;const slot=x.querySelector(".brand>span:last-child");if(!slot)return;
 const b=document.createElement("button");b.className="back";b.setAttribute("aria-label",words("pk.h"));
 [1,2,3,4,5].forEach(n=>{const q=document.createElement("span");q.className="sq";q.style.background=`var(--c${n})`;b.appendChild(q)});b.onclick=()=>open(HUB);slot.replaceWith(b)});
$("prev").onclick=()=>open(at-1);$("next").onclick=()=>open(at+1);
addEventListener("keydown",e=>{if(e.key==="ArrowRight")open(at+1);if(e.key==="ArrowLeft")open(at-1)});
open(Number(location.hash.slice(1)||1)-1);
