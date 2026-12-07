// Full screen and a remark on the slide shown, for every deck of the Masterclass
(()=>{
const T={"en": {"fs": "Full screen", "fsOff": "Leave full screen", "fb": "Feedback on this slide", "q": "What is wrong on this slide?", "send": "Send", "cancel": "Cancel", "thanks": "Thank you — sent to the project", "fail": "Could not be sent; try again"}, "de": {"fs": "Vollbild", "fsOff": "Vollbild beenden", "fb": "Rückmeldung zu dieser Folie", "q": "Was ist auf dieser Folie falsch?", "send": "Senden", "cancel": "Abbrechen", "thanks": "Danke – an das Projekt gesendet", "fail": "Konnte nicht gesendet werden; bitte noch einmal versuchen"}, "es": {"fs": "Pantalla completa", "fsOff": "Salir de pantalla completa", "fb": "Comentario sobre esta diapositiva", "q": "¿Qué está mal en esta diapositiva?", "send": "Enviar", "cancel": "Cancelar", "thanks": "Gracias: enviado al proyecto", "fail": "No se pudo enviar; inténtelo de nuevo"}, "fi": {"fs": "Koko näyttö", "fsOff": "Poistu koko näytöstä", "fb": "Palaute tästä diasta", "q": "Mikä tässä diassa on väärin?", "send": "Lähetä", "cancel": "Peruuta", "thanks": "Kiitos – lähetetty projektille", "fail": "Lähetys ei onnistunut; yritä uudelleen"}, "fr": {"fs": "Plein écran", "fsOff": "Quitter le plein écran", "fb": "Remarque sur cette diapositive", "q": "Qu’est-ce qui ne va pas sur cette diapositive ?", "send": "Envoyer", "cancel": "Annuler", "thanks": "Merci — envoyé au projet", "fail": "Envoi impossible ; réessayez"}, "it": {"fs": "Schermo intero", "fsOff": "Esci da schermo intero", "fb": "Commento su questa diapositiva", "q": "Che cosa non va in questa diapositiva?", "send": "Invia", "cancel": "Annulla", "thanks": "Grazie — inviato al progetto", "fail": "Invio non riuscito; riprova"}, "ja": {"fs": "全画面", "fsOff": "全画面を終了", "fb": "このスライドへのご意見", "q": "このスライドのどこが間違っていますか?", "send": "送信", "cancel": "キャンセル", "thanks": "ありがとうございます。プロジェクトに送信しました", "fail": "送信できませんでした。もう一度お試しください"}, "nl": {"fs": "Volledig scherm", "fsOff": "Volledig scherm verlaten", "fb": "Opmerking over deze dia", "q": "Wat klopt er niet op deze dia?", "send": "Verzenden", "cancel": "Annuleren", "thanks": "Bedankt — naar het project gestuurd", "fail": "Kon niet worden verzonden; probeer het opnieuw"}, "pt-BR": {"fs": "Tela cheia", "fsOff": "Sair da tela cheia", "fb": "Comentário sobre este slide", "q": "O que está errado neste slide?", "send": "Enviar", "cancel": "Cancelar", "thanks": "Obrigado — enviado ao projeto", "fail": "Não foi possível enviar; tente de novo"}},NAMES={"masterclass": "basics", "path": "path", "messages": "messages", "email": "email"};
const deck=document.getElementById("deck"),nav=deck&&deck.querySelector(".nav");
if(!nav)return;
const api=new URL("../api/v1/deckfeedback.php",document.currentScript.src),codes=Object.keys(T);
function pick(){const want=[new URLSearchParams(location.search).get("lang"),...(navigator.languages||[navigator.language])];
 for(const w of want){if(!w)continue;const l=w.toLowerCase();const e=codes.find(h=>h.toLowerCase()===l)||codes.find(h=>h.toLowerCase().split("-")[0]===l.split("-")[0]);if(e)return e}return"en"}
let L=pick();const w=k=>T[L][k];
const slides=()=>[...deck.querySelectorAll("[data-slide]")],shown=()=>slides().findIndex(s=>!s.hidden);
// how far the reader got, said once when the deck is left; only on the site itself, as site.js says a view
if(location.hostname==="neo.oh2gba.eu"&&navigator.sendBeacon){
 let far=Math.max(1,shown()+1),said=false;
 new MutationObserver(()=>{far=Math.max(far,shown()+1)}).observe(deck,{subtree:true,attributes:true,attributeFilter:["hidden"]});
 const bye=()=>{if(said)return;said=true;
  try{const zone=Intl.DateTimeFormat().resolvedOptions().timeZone||null,lang=document.documentElement.lang||null;
   const body={kind:"deck",path:location.pathname,slide:far,slides:slides().length,zone,lang,w:innerWidth};
   navigator.sendBeacon("/api/v1/view",new Blob([JSON.stringify(body)],{type:"application/json"}))}catch(e){}};
 addEventListener("pagehide",bye);
 document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="hidden")bye()})}
const SVG=d=>'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'+d+"</svg>";
function button(cls,icon){const b=document.createElement("button");b.type="button";b.className=cls;b.innerHTML=SVG(icon);nav.append(b);return b}
// Full screen: the deck alone, the slide as large as the screen allows in its own shape
const full=()=>document.fullscreenElement||document.webkitFullscreenElement||null;
const ask=deck.requestFullscreen||deck.webkitRequestFullscreen,leave=document.exitFullscreen||document.webkitExitFullscreen;
let fs=null;
function fit(){const on=deck.classList.contains("mc-full"),all=slides(),s=all[shown()];all.forEach(x=>{x.style.zoom=""});if(!on||!s)return;
 const d=getComputedStyle(deck),n=getComputedStyle(nav);
 const aw=deck.clientWidth-parseFloat(d.paddingLeft)-parseFloat(d.paddingRight);
 const ah=deck.clientHeight-parseFloat(d.paddingTop)-parseFloat(d.paddingBottom)-nav.offsetHeight-parseFloat(n.marginTop)-parseFloat(n.marginBottom);
 s.style.zoom=String(Math.max(.1,Math.min(aw/s.offsetWidth,ah/s.offsetHeight)))}
if((document.fullscreenEnabled||document.webkitFullscreenEnabled)&&ask&&leave){
 fs=button("mc-fs",'<path class="mc-on" d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/><path class="mc-off" d="M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5"/>');
 fs.addEventListener("click",()=>{const p=full()?leave.call(document):ask.call(deck);if(p&&p.catch)p.catch(()=>{})});
 const change=()=>{deck.classList.toggle("mc-full",full()===deck);label();fit()};
 document.addEventListener("fullscreenchange",change);document.addEventListener("webkitfullscreenchange",change);
 addEventListener("resize",fit);
 new MutationObserver(fit).observe(deck,{subtree:true,attributes:true,attributeFilter:["hidden"]})}
// a remark on the slide shown
const seg=location.pathname.replace(/index\.html$/,"").split("/").filter(Boolean).pop(),name=NAMES[seg]||null;
let fb=null,box,q,ta,fail,send,cancel,done,at=1,timer=0,busy=false;
if(name){
 fb=button("mc-fb",'<path d="M4 5h16v11h-9l-5 4v-4H4z"/>');
 box=document.createElement("dialog");box.className="mc-box";box.setAttribute("aria-labelledby","mc-q");
 box.innerHTML='<div class="mc-in"><div class="mc-form"><label class="mc-q" id="mc-q" for="mc-text"></label><textarea id="mc-text" rows="5" maxlength="1000"></textarea>'
  +'<p class="mc-fail" aria-live="polite"></p><div class="mc-row"><button type="button" class="btn ghost mc-cancel"></button><button type="button" class="btn mc-send"></button></div></div>'
  +'<button type="button" class="mc-done"></button></div>';
 deck.append(box);
 [q,ta,fail,send,cancel,done]=[".mc-q","textarea",".mc-fail",".mc-send",".mc-cancel",".mc-done"].map(s=>box.querySelector(s));
 const ready=()=>{send.disabled=busy||[...ta.value.trim()].length<3};
 fb.addEventListener("click",()=>{at=shown()+1;box.classList.remove("mc-sent");fail.textContent="";ready();box.showModal();ta.focus()});
 ta.addEventListener("input",ready);
 cancel.addEventListener("click",()=>box.close());
 done.addEventListener("click",()=>box.close());
 box.addEventListener("close",()=>{clearTimeout(timer);box.classList.remove("mc-sent");fail.textContent="";fb.focus()});
 // keys typed here never reach the deck; Tab stays in the box
 box.addEventListener("keydown",e=>{e.stopPropagation();if(e.key!=="Tab")return;
  const f=[...box.querySelectorAll("textarea,button")].filter(x=>!x.disabled&&x.getClientRects().length&&getComputedStyle(x).visibility==="visible");
  if(!f.length)return;const i=f.indexOf(document.activeElement);
  if(e.shiftKey&&i<=0){e.preventDefault();f[f.length-1].focus()}else if(!e.shiftKey&&(i===-1||i===f.length-1)){e.preventDefault();f[0].focus()}});
 ["keyup","keypress"].forEach(k=>box.addEventListener(k,e=>e.stopPropagation()));
 send.addEventListener("click",async()=>{const text=ta.value.trim();if(busy||[...text].length<3)return;busy=true;ready();fail.textContent="";
  const lang=codes.includes(document.documentElement.lang)?document.documentElement.lang:"en";
  try{const r=await fetch(api,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({deck:name,slide:at,lang,text}),cache:"no-store",credentials:"omit"});
   const j=await r.json();if(!r.ok||!j||j.ok!==true)throw new Error("not sent");
   ta.value="";if(box.open){box.classList.add("mc-sent");done.focus();timer=setTimeout(()=>box.close(),4000)}}
  catch(e){fail.textContent=w("fail")}
  busy=false;ready()})}
function label(){
 if(fs){const on=!!full();fs.lang=L;fs.setAttribute("aria-label",w(on?"fsOff":"fs"));fs.classList.toggle("mc-is-full",on)}
 if(fb){fb.lang=L;box.lang=L;fb.setAttribute("aria-label",w("fb"));q.textContent=w("q");send.textContent=w("send");cancel.textContent=w("cancel");done.textContent=w("thanks");if(fail.textContent)fail.textContent=w("fail")}}
document.querySelectorAll(".langs [data-lang]").forEach(b=>b.addEventListener("click",()=>{L=codes.includes(b.dataset.lang)?b.dataset.lang:"en";label()}));
label();
})();
