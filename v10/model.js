// Small deterministic bag-of-words MLP trained only on these invented examples.
const topics = [
 ['Family','parents family mum dad father mother guardian discuss permission talk over keluarga ibu bapa bincang','I want to talk to my parents before deciding.','Would you like a summary to share, or time to discuss it privately?','Who, if anyone, would you like involved in the decision?','My parents and I could read a summary together.'],
 ['Cost','fees tuition price cost budget afford expensive money scholarship aid funding payment yuran mahal biasiswa','The fees are higher than I expected.','Would it help to compare total costs and check current funding criteria?','Which costs would you like to understand first?','Can we check what is included in the fees?'],
 ['Course fit','career job work future interests course enjoy choose fit passion kerjaya minat kerja','I enjoy psychology but I am unsure about future jobs.','Shall we compare two courses using examples of the work you enjoy?','What would you like a typical working day to look like?','Could we explore a sample project for each course?'],
 ['Entry','grades results qualification eligibility qualify requirements maths credits spm igcse marks subject syarat keputusan layak','Will my SPM grades meet the requirements?','Would you like to check the published requirements with an adviser?','Which qualification or subject should we check together?','I would like to confirm the maths requirement.'],
 ['Timing','time later wait deadline intake rush ready pause postpone defer break masa tangguh nanti','I need more time before the next intake.','Would you prefer to pause here or review the intake dates together?','What timing would work for you?','I would like to review the dates at my own pace.']
];
function train(){
 let seed=42;
 const random=()=>((seed=seed*16807%2147483647)/2147483647-.5)*.4;
 const groups=topics.map(t=>t[1].split(' ')), words=groups.flat();
 const matrix=(n,m)=>Array.from({length:n},()=>Array.from({length:m},random));
 const w=matrix(words.length,12), v=matrix(12,groups.length);
 function forward(ids){
  const h=v.map((_,j)=>Math.tanh(ids.reduce((s,i)=>s+w[i][j],0)/ids.length));
  const z=groups.map((_,k)=>Math.exp(h.reduce((s,a,j)=>s+a*v[j][k],0)));
  return {h,p:z.map(x=>x/z.reduce((a,b)=>a+b))};
 }
 for(let epoch=0;epoch<65;epoch++)for(let i=0;i<words.length;i++){
  const {h,p}=forward([i]), d=p.map((a,k)=>a-Number(groups[k].includes(words[i])));
  h.forEach((a,j)=>{
   w[i][j]-=.12*(1-a*a)*d.reduce((s,b,k)=>s+b*v[j][k],0);
   d.forEach((b,k)=>v[j][k]-=.12*a*b);
  });
 }
 return phrase=>{
  const tokens=phrase.toLowerCase().match(/[a-z]+/g)||[];
  const ids=words.map((x,i)=>tokens.includes(x)?i:-1).filter(i=>i>=0);
  if(!ids.length)return [];
  const {p}=forward(ids);
  return groups.map((g,k)=>({k,weight:p[k],hits:g.filter(x=>tokens.includes(x))}))
   .filter(x=>x.hits.length).sort((a,b)=>b.weight-a.weight);
 };
}
const classify=train();
if(typeof module!=='undefined')module.exports={topics,classify};
