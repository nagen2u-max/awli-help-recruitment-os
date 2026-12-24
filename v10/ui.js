'use strict';
const el=id=>document.getElementById(id), put=(id,s)=>el(id).textContent=s;
const styles=['Explore','Offer a step','Give space','Refer to adviser'];
const key='awli.lab.coach.v1';
let scores=[0,0,0], turns=[], k=-1, strategy=0, hits=[], active=false, stop=false;
function persist(){
 try{
  if(el('save').checked)localStorage.setItem(key,JSON.stringify([el('voice').selectedIndex,scores]));
  else localStorage.removeItem(key);
 }catch{put('storage','Device storage unavailable. Check your browser settings to manage saved data.')}
}
try{
 const saved=JSON.parse(localStorage.getItem(key));
 if(saved && [0,1,2].includes(saved[0]) && Array.isArray(saved[1]) && saved[1].length===3 && saved[1].every(Number.isFinite)){
  el('voice').selectedIndex=saved[0]; scores=saved[1];el('save').checked=true;
 }
}catch{}
function buttons(id,labels,fn,selected){
 el(id).replaceChildren(...labels.map((label,i)=>{
  const b=document.createElement('button'); b.textContent=label;b.onclick=()=>fn(i);
  if(selected!==undefined)b.setAttribute('aria-pressed',String(i===selected));
  return b;
 }));
}
function state(){
 put('mode',!active?'Listening':stop?'Respect the pause':['Curious','Practical','Patient','Supportive'][strategy]);
 put('goal',!active?'Start with what the student said.':stop?'End this conversation without further contact.':['Clarify what matters most.','Offer one verifiable next step.','Let the student set the pace.','Ask permission for a human handoff.'][strategy]);
 put('learning','Style feedback · '+scores.map((s,i)=>styles[i]+' '+s).join(' / '));
 put('memory',turns.length?'Last '+turns.length+' simulated turns · cleared on reload':'No turns yet.');
 el('history').replaceChildren(...turns.map(t=>{const li=document.createElement('li');li.textContent=t;return li}));
}
function invalidate(){
 active=false;k=-1;stop=false;hits=[];el('reply').hidden=true;el('out').hidden=true;
 put('signal','');put('evidence','');el('choices').replaceChildren();state();
}
function choose(i){
 k=i;active=true;
 if(!stop)buttons('choices',[...topics.map(t=>t[0]),'Unsure'],j=>choose(j===5?-1:j),k<0?5:k);
 const pref=el('pref').selectedIndex;
 strategy=stop||el('feel').value==='Overwhelmed'?2:pref?pref-1:scores.indexOf(Math.max(...scores));
 if(k<0&&strategy===1)strategy=0;
 render();
}
function statedFeeling(msg){
 const match=msg.match(/\bi(?: am|'m| feel) (?:really |very )?(worried|curious|overwhelmed|excited)\b/i);
 return match?match[1].toLowerCase():'';
}
function analyse(){
 invalidate();
 const msg=el('line').value.trim();
 if(!msg){put('signal','Enter a fictional message to start.');return}
 stop=/\b(unsubscribe|stop|leave me alone|do not contact|don.t (?:contact|message|call)|jangan hubungi)\b/i.test(msg);
 if(stop){put('signal','Contact boundary detected');choose(-1);return}
 hits=classify(msg);
 buttons('choices',[...topics.map(t=>t[0]),'Unsure'],j=>choose(j===5?-1:j));
 put('signal',hits.length?'Possible topics · '+hits.map(x=>topics[x.k][0]).join(' / '):'No recognised topic');
 put('evidence',(hits.length?'Matched words: '+hits.flatMap(x=>x.hits).join(', ')+'. ':'')+(statedFeeling(msg)?'Check the stated feeling “'+statedFeeling(msg)+'” in Set the scene. ':'')+'Choose a focus or select Unsure.');
}
function render(){
 el("play").hidden=false;
 el('reply').hidden=false;el('out').hidden=true;
 buttons('styles',stop?[]:styles,i=>{strategy=i;render()},strategy);
 const prior=turns.length&&k>=0&&classify(turns[0].split(' → ')[0]).some(h=>h.k===k);
 const t=topics[k],feel=el('feel').value;
 const pre=['Thank you for sharing. ','','Let’s take this one thought at a time. '][el('voice').selectedIndex];
 const ack={Worried:'It’s understandable to feel worried. ',Overwhelmed:'We can slow down. ',Curious:'I welcome your questions. ',Excited:'It’s good to hear your excitement. '}[feel]||'';
 put('draft',stop?'Understood. We’ll end this conversation here.':pre+ack+[prior?'What still feels unresolved about '+t[0].toLowerCase()+'?':t?t[4]:'What would you like me to understand first?',t?t[3]:'Would it help to list your questions together?','We can pause here. You can come back whenever you choose.','Would you like to speak with a university adviser?'][strategy]);
 put('review',stop?'Simulation only. No contact permissions were changed.':(t?'Selected focus: '+t[0]+'. ':'No topic confirmed. ')+(t&&!hits.some(h=>h.k===k)?'You selected this without a keyword match. ':'')+(prior?'This topic came up last turn. Check what remains unanswered. ':'')+(hits.length>1?'Several topics surfaced. Ask which matters most. ':'')+'Check the student’s own priorities before offering advice. Verify fees, deadlines and entry rules separately.');
 state();
}
el('play').onclick=()=>{
 const pref=el('pref').selectedIndex, overwhelmed=el('feel').value==='Overwhelmed';
 const mismatch=pref&&pref!==strategy+1;
 const reaction=stop?'Conversation ended.':strategy===2?'Thanks. I’ll take some time to think.':overwhelmed?'Could we slow down and come back to this later?':strategy===3?'What could the adviser help me with?':mismatch?['','Could we talk through my options first?','Can we focus on one practical step?','I’d prefer some time to think.'][pref]:k<0?'I am still deciding what matters most.':strategy===1?'Yes, what should I check first?':topics[k][5];
 put('next',reaction);put('why','Scenario rule · '+(stop?'Contact boundary':strategy===2?'Pause offered':overwhelmed?'Overwhelmed selected':strategy===3?'Referral offered':mismatch?'Preference differs from approach':k<0?'Unclear focus':'Selected conversation approach'));
 turns.unshift(el('line').value+' → '+el('draft').textContent+' → '+reaction);turns=turns.slice(0,6);
 el('out').hidden=false;el('play').hidden=true;el('again').hidden=stop;
 for(const id of ['yes','no'])el(id).hidden=stop||strategy===3;
 state();
};
function feedback(d){
 scores[strategy]=Math.min(9,Math.max(-9,scores[strategy]+d));persist();state();
 el('yes').hidden=el('no').hidden=true;
 if(d<0){strategy=(strategy+1)%3;render()}
}
el('yes').onclick=()=>feedback(1);el('no').onclick=()=>feedback(-1);
el('again').onclick=()=>{el('line').value=el('next').textContent;analyse();el('line').focus()};
el('line').oninput=invalidate;el('run').onclick=analyse;
el('save').onchange=persist;
for(const id of ['feel','pref','voice'])el(id).onchange=()=>{if(id==='voice')persist();if(active)choose(k)};
el('reset').onclick=()=>{
 turns=[];scores=[0,0,0];el('save').checked=false;persist();
 for(const id of ['feel','pref','voice'])el(id).selectedIndex=0;
 el('line').value='';invalidate();put('draft','');put('next','');put('review','');put('why','');
};
buttons('samples',topics.map(t=>t[0]),i=>{el('line').value=topics[i][2];analyse()});
state();
