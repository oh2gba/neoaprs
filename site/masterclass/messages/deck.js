document.querySelectorAll("[data-st]").forEach(e=>{e.style.cssText=e.dataset.st});

// all words the viewer reads live here, one block per language; calls, paths and packets are data and stay in the slides
const STR={en:{
 "title": "NeoAPRS Masterclass",
 "brand": "Masterclass",
 "prev": "Previous slide",
 "next": "Next slide",
 "t.h": "Masterclass APRS",
 "t.sub": "Messages",
 "en.h": "Messages",
 "en.2": "End of this part",
 "kd.msg": "Message",
 "kd.ack": "Ack",
 "mc.flag": "Part of a series",
 "mc.h": "NeoAPRS Masterclass",
 "mc.lead": "How a message reaches one station, and how you know it arrived.",
 "mc.lang": "Language",
 "mc.p1": "Part 1: The basics",
 "mc.p2": "Part 2: The PATH",
 "mc.p3": "Messages",
 "mc.p4": "E-mail",
 "am.1": "From one station to one station",
 "am.2": "Others hear it too, but it is not for them",
 "am.h": "A message",
 "ak.h": "The ack",
 "n.msg": "a message to {0}",
 "n.ack": "{0} answers with an ack",
 "n.done": "{0}: message 7 has arrived",
 "ta.1": "NeoAPRS tries up to 4 times",
 "ta.h": "No ack: try again",
 "la.1": "The message arrived, the ack did not",
 "la.2": "The message may still have arrived",
 "la.h": "A lost ack",
 "sh.1": "characters in one message",
 "sh.h": "Short",
 "in.1": "The Messages tab",
 "in.2": "One line for each station",
 "in.3": "Write here, press Send",
 "in.h": "In NeoAPRS",
 "dl.1": "The tick: the ack came back",
 "dl.2": "Under it: the way the message went",
 "dl.h": "Delivered",
 "tw.1": "The first try got no ack",
 "tw.2": "The second try did",
 "tw.h": "Sent twice",
 "fl.1": "4 tries, and no ack came",
 "fl.2": "Retry sends it again",
 "fl.h": "No answer",
 "rm.1": "The station you write to",
 "rx.you": "You",
 "rm.2": "Q1ABC-9, in Helsinki",
 "rm.3": "Two digipeaters in between",
 "rm.h": "A real example",
 "wr.1": "Open the conversation with OH2GBA",
 "wr.2": "Write the text",
 "wr.3": "Press Send",
 "wr.h": "Example: write",
 "ar.1": "YOU SEND",
 "ar.2": "THE DIGIPEATERS REPEAT IT",
 "ar.3": "OH2GBA has your message",
 "ar.h": "Example: on the air",
 "bk.1": "OH2GBA ANSWERS",
 "bk.2": "THE DIGIPEATERS REPEAT IT BACK",
 "bk.3": "The tick appears: delivered",
 "bk.h": "Example: the ack",
}};
function detectLang(){const have=["en"],want=[new URLSearchParams(location.search).get("lang"),...(navigator.languages||[navigator.language])];
 for(const w of want){if(!w)continue;const l=w.toLowerCase();const e=have.find(h=>h.toLowerCase()===l)||have.find(h=>h.toLowerCase().split("-")[0]===l.split("-")[0]);if(e)return e}return"en"}
let LANG=detectLang();
const words=k=>(STR[LANG]||STR.en)[k]??STR.en[k];
const t=(k,...a)=>words(k).replace(/\{(\d)\}/g,(m,i)=>`<tspan class="hot">${a[i]}</tspan>`);
function translate(){document.documentElement.lang=STR[LANG]?LANG:"en";document.title=words("title");
 document.querySelectorAll("[data-t]").forEach(e=>e.textContent=words(e.dataset.t));
 document.querySelectorAll("[data-t-aria]").forEach(e=>e.setAttribute("aria-label",words(e.dataset.tAria)))}
translate();
const $=id=>document.getElementById(id),Y=318;
// a text that changes fades out, changes and fades back in; the same everywhere
// the packet goes out at once when the loop starts again, then comes back in at the sender
function vanish(el){if(calm.matches)return;el.style.transition="none";el.classList.add("soft","out");void el.getBoundingClientRect();el.style.transition="";clearTimeout(el._v);el._v=setTimeout(()=>el.classList.remove("out"),450)}
const calm=matchMedia("(prefers-reduced-motion: reduce)");
function swap(el,change,soft,key){if(soft&&key!==undefined&&el._k===key)return;el._k=key;
 if(!soft||calm.matches){clearTimeout(el._t);el.classList.remove("out");change();return}
 el.classList.add("soft","out");clearTimeout(el._t);el._t=setTimeout(()=>{change();el.classList.remove("out")},350)}
const ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;
// a travelling page: each part says how long, where the packet is (from, to), what it says, who sends, the line under it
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
 requestAnimationFrame(frame);sl.__enter=enter;sl.__ms=cfg.parts.reduce((a,x)=>a+x.ms,0)}
// a message over, its ack back
travelPage({sel:"#ttlak",suf:"_a",X:[150,710],waves:["w0","w1"],reach:["r0","r1"],parts:[
 {ms:1300,a:0,b:0,p:":Q8FAR    :Hello{7",send:0,note:["n.msg","Q8FAR"]},{ms:1500,a:0,b:1,p:":Q8FAR    :Hello{7",send:0,note:["n.msg","Q8FAR"]},
 {ms:1300,a:1,b:1,p:":Q1ABC-9  :ack7",send:1,note:["n.ack","Q8FAR"]},{ms:1500,a:1,b:0,p:":Q1ABC-9  :ack7",send:1,note:["n.ack","Q8FAR"]},
 {ms:2700,a:0,b:0,p:":Q1ABC-9  :ack7",send:-1,heard:1,note:["n.done","ack7"]}]});
// a text that is too wide for its page (a long translation) gets a smaller size, never more than it needs
function fitText(sl){const sv=sl.querySelector('svg[viewBox="0 0 860 400"]');if(!sv)return;const R=sv.getBoundingClientRect();if(!R.width)return;const u=R.width/860;
 sv.querySelectorAll("text").forEach(t=>{if(t.closest("[id^=pk_]"))return;
  if(t._fs===undefined)t._fs=t.style.fontSize;else t.style.fontSize=t._fs;
  const b=t.getBoundingClientRect();if(!b.width)return;const l=(b.left-R.left)/u,r=(b.right-R.left)/u;if(l>=4&&r<=856)return;
  const x=Number(t.getAttribute("x")||0),a=t.getAttribute("text-anchor"),avail=a==="middle"?2*Math.min(x-4,856-x):a==="end"?x-4:856-l,w=r-l;
  if(avail<=0||w<=avail)return;t.style.fontSize=(parseFloat(getComputedStyle(t).fontSize)*avail/w*.98)+"px"})}
// the slides
const slides=[...document.querySelectorAll("[data-slide]")];let at=0,ticks=[];
// Next waits until a page's animation has run once; a page already seen lets go at once
const seen=new Set();
function playMs(sl){const at=[...sl.querySelectorAll(".step")].map(x=>Number(x.dataset.at));
 return Math.max(at.length?450+750*Math.max(...at):0,sl.__ms||0)}
function waitNext(){const last=at===slides.length-1,sl=slides[at],b=$("next");b.disabled=last||!seen.has(sl);
 if(!last&&b.disabled)ticks.push(setTimeout(()=>{seen.add(sl);b.disabled=false},playMs(sl)));else seen.add(sl)}
function open(n){at=Math.max(0,Math.min(slides.length-1,n));slides.forEach((s,i)=>s.hidden=i!==at);
 $("no").textContent=`${at+1} / ${slides.length}`;$("prev").disabled=at===0;
 ticks.forEach(clearTimeout);ticks=[];waitNext();
 const steps=[...slides[at].querySelectorAll(".step")];steps.forEach(s=>s.classList.remove("on"));
 const big=slides[at].querySelector(".big");if(big){big.classList.remove("focus");big.querySelectorAll(".part").forEach(p=>p.classList.remove("hot"))}
 steps.forEach(s=>ticks.push(setTimeout(()=>{s.classList.add("on");
  if(s.dataset.hl){big.classList.add("focus");big.querySelectorAll(".part").forEach(p=>p.classList.toggle("hot",p.id===s.dataset.hl))}},150+750*Number(s.dataset.at))));
 if(big){const end=150+750*(Math.max(...steps.map(x=>Number(x.dataset.at)))+3);ticks.push(setTimeout(()=>big.classList.remove("focus"),end))}
 if(slides[at].__enter)slides[at].__enter(0);
 fitText(slides[at])}
$("prev").onclick=()=>open(at-1);$("next").onclick=()=>open(at+1);
addEventListener("keydown",e=>{if(e.key==="ArrowRight"&&!$("next").disabled)open(at+1);if(e.key==="ArrowLeft")open(at-1)});
open(Number(location.hash.slice(1)||1)-1);

document.querySelectorAll(".langs [data-lang]").forEach(b=>{b.onclick=()=>{setLang(b.dataset.lang);mark();history.replaceState(null,"",location.pathname+"?lang="+b.dataset.lang)}});
function mark(){document.querySelectorAll(".langs [data-lang]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.lang===LANG)));
 document.querySelectorAll(".parts a").forEach(a=>a.setAttribute("href",a.dataset.to+"?lang="+LANG))}
mark();
