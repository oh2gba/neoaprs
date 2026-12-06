document.querySelectorAll("[data-st]").forEach(e=>{e.style.cssText=e.dataset.st});

// all words the viewer reads live here, one block per language; calls, paths and packets are data and stay in the slides
const STR={en:{
 "title": "NeoAPRS Masterclass",
 "brand": "Masterclass",
 "prev": "Previous slide",
 "next": "Next slide",
 "t.h": "Masterclass APRS",
 "t.sub": "E-mail",
 "en.h": "E-mail",
 "en.2": "End of this part",
 "kd.msg": "Message",
 "kd.pos": "Position",
 "mc.flag": "Part of a series",
 "mc.h": "NeoAPRS Masterclass",
 "mc.lead": "How to send an e-mail from your radio, and how to get one back.",
 "mc.lang": "Language",
 "mc.p1": "Part 1: The basics",
 "mc.p2": "Part 2: The PATH",
 "mc.p3": "Messages",
 "mc.p4": "E-mail",
 "em.1": "A short e-mail, sent by radio",
 "em.2": "To any e-mail address",
 "em.h": "E-mail from your radio",
 "e2.1": "EMAIL-2 is a program on the Internet",
 "e2.2": "You send it a message, it sends the e-mail",
 "e2.h": "EMAIL-2",
 "k.you": "YOU",
 "k.igate": "IGATE",
 "wy.1": "By radio to an iGate",
 "wy.2": "Then over the Internet",
 "wy.h": "The way",
 "im.1": "The station you write to",
 "im.2": "First the address",
 "im.3": "Then the text",
 "im.h": "It is a message",
 "sh.1": "characters: the address counts too",
 "sh.h": "Short",
 "in.1": "The Email tab",
 "in.2": "Your mail, sent and received",
 "in.3": "Write an email",
 "in.h": "In NeoAPRS",
 "wr.1": "The address",
 "wr.2": "The text",
 "wr.3": "Press Send",
 "wr.h": "Example: write",
 "dl.1": "The tick: the ack of EMAIL-2 came back",
 "dl.2": "EMAIL-2 has your message",
 "dl.h": "Delivered",
 "an.1": "A message back from EMAIL-2",
 "an.2": "The e-mail has gone out",
 "an.h": "EMAIL-2 answers",
 "nc.1": "The answer of EMAIL-2 did not reach your radio",
 "nc.2": "Your e-mail has probably arrived anyway",
 "nc.h": "Sent, no answer heard",
 "g1.1": "Only people you have named can e-mail you",
 "g1.2": "Name them once: a short name and their address",
 "g1.3": "Send that to EMAIL-2. Now they can e-mail you",
 "g1.h": "Getting e-mail: first say who may write",
 "g2.1": "In To the short name, in Text the address",
 "g2.2": "EMAIL-2 answers: neo added.",
 "g2.h": "The shortcut, sent for real",
 "g3.1": "The address of EMAIL-2",
 "g3.2": "The address of the shortcut",
 "g3.3": "Your call, a colon, the text",
 "g3.4": "userid, the short name",
 "g3.5": "Anything else is dropped, without an error",
 "g3.h": "The e-mail to you",
 "g4.1": "From EMAIL-2: the short name, then the text",
 "g4.2": "You find it in the Email tab",
 "g4.h": "It arrives as a message",
 "rp.0": "EMAIL-2 e-mails a report back to the sender",
 "rp.1": "Your station has the message",
 "rp.2": "Four tries, your station did not answer",
 "rp.3": "You fetched it later with Check email",
 "rp.h": "The sender is told",
 "ck.1": "EMAIL-2 tries 4 times, then keeps the mail for 24 hours",
 "ck.2": "Check email asks for it",
 "ck.h": "Not at home?",
 "rx.you": "You",
 "rm.1": "Q1ABC-9, in a car in Helsinki",
 "rm.2": "Two digipeaters",
 "rm.3": "An iGate",
 "rm.h": "A real example",
 "ar.1": "YOU SEND A MESSAGE TO EMAIL-2",
 "ar.2": "THE DIGIPEATERS REPEAT IT",
 "ar.3": "OH2GBA hears it on the radio",
 "ar.h": "Example: on the air",
 "nt.1": "OH2GBA SENDS IT TO",
 "nt.2": "EMAIL-2 SENDS THE E-MAIL TO",
 "nt.3": "Jane has your e-mail",
 "nt.h": "Example: on the Internet",
 "st.1": "Then the e-mail goes straight over the Internet",
 "st.2": "And the answers of EMAIL-2 reach you",
 "st.h": "Your station is an iGate?",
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
