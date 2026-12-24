FROM node:22-bookworm-slim AS web
WORKDIR /src
RUN apt-get update && apt-get install -y --no-install-recommends unzip && rm -rf /var/lib/apt/lists/*
COPY AWLI-HELP-Recruitment-OS-v0.5-Campus360.zip /tmp/source.zip
RUN unzip -q /tmp/source.zip -d /src
WORKDIR /src/awli-recruitment-os/frontend
ENV NEXT_TELEMETRY_DISABLED=1
RUN node <<'AWLI_LOGIN_PATCH'
const fs = require('node:fs');
function edit(path, replacements) {
  let s=fs.readFileSync(path,'utf8');
  for (const [from,to] of replacements) {
    if(s.split(from).length!==2) throw Error('Unexpected source: '+path+' / '+from.slice(0,80));
    s=s.replace(from,()=>to);
  }
  fs.writeFileSync(path,s);
}
edit('app/api/backend/[...path]/route.ts',[
 ['import { cookies } from "next/headers";',`import { cookies } from "next/headers";
import { createHmac, scryptSync, timingSafeEqual } from "node:crypto";
const failures: number[] = [];
function staffToken(username: unknown,password: unknown): string | null {
  const salt=process.env.STAGING_LOGIN_SALT || "";
  const hash=process.env.STAGING_LOGIN_HASH || "";
  const secret=process.env.AUTH_SECRET || "";
  if(process.env.AWLI_ENV!=="staging" || process.env.DEMO_MODE!=="true" || !/^[a-f0-9]{32}$/.test(salt) || !/^[a-f0-9]{64}$/.test(hash) || secret.length<48) return null;
  if(typeof username!=="string" || typeof password!=="string" || username.length>100 || password.length>256) return null;
  const actual=scryptSync(password,Buffer.from(salt,"hex"),32,{N:32768,r:8,p:1,maxmem:64*1024*1024});
  if(!timingSafeEqual(actual,Buffer.from(hash,"hex")) || username!=="nagen") return null;
  const iat=Math.floor(Date.now()/1000);
  const encode=(x:object)=>Buffer.from(JSON.stringify(x)).toString("base64url");
  const msg=encode({alg:"HS256",typ:"JWT"})+"."+encode({sub:"nagen",tenant_id:"help-pilot",role:"manager",iat,exp:iat+3600,iss:"awli",aud:"awli-api"});
  return msg+"."+createHmac("sha256",secret).update(msg).digest("base64url");
}`],
 ['    const { token } = await req.json();',`    let input;
    try {
      const raw=await req.text();
      if(raw.length>8192) return NextResponse.json({detail:"Invalid request"},{status:400});
      input=JSON.parse(raw);
      if(!input || typeof input!=="object" || Array.isArray(input)) throw new Error();
    } catch { return NextResponse.json({detail:"Invalid request"},{status:400}); }
    let token=input.token;
    if("username" in input || "password" in input) {
      const now=Date.now();
      while(failures.length && failures[0] <= now-15*60*1000) failures.shift();
      if(failures.length>=10) return NextResponse.json({detail:"Too many attempts. Try again in 15 minutes."},{status:429});
      token=staffToken(input.username,input.password);
      if(!token) {
        failures.push(now);
        return NextResponse.json({detail:"Invalid staff credentials"},{status:401});
      }
      failures.length=0;
    }`]
]);
edit('app/page.tsx',[
 ['[token, setToken] = useState(""),',`[token, setToken] = useState(""),
    [username, setUsername] = useState(""),
    [password, setPassword] = useState(""),
    [tokenMode, setTokenMode] = useState(false),`],
 ['setUser(await api("session", "POST", { token }));',`setUser(await api("session", "POST", tokenMode ? { token } : { username,password }));
              setPassword("");`],
 ['RECRUITMENT OPERATING SYSTEM · V0.1','RECRUITMENT OPERATING SYSTEM · V0.6'],
 [`          <p>Use the access token provided by your deployment administrator.</p>
          <label>
            Access token
            <textarea
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              autoComplete="off"
              placeholder="Paste your short-lived access token"
            />
          </label>`, `          <p>Sign in with your staging staff account. Demonstration data only.</p>
          {tokenMode ? <label>Access token<textarea required value={token} onChange={e=>setToken(e.target.value)} autoComplete="off" placeholder="Paste your short-lived access token"/></label> : <>
            <label>Username<input required value={username} onChange={e=>setUsername(e.target.value)} autoComplete="username" maxLength={100}/></label>
            <label>Password<input required type="password" value={password} onChange={e=>setPassword(e.target.value)} autoComplete="current-password" maxLength={256}/></label>
          </>}
          <button type="button" onClick={()=>{setTokenMode(!tokenMode);setError("");setToken("");setPassword("");}}>{tokenMode?"Use staff password":"Use temporary access token instead"}</button>`]
]);
console.log("Staging login source patch applied successfully");
AWLI_LOGIN_PATCH
RUN node <<'AWLI_SCHOOL_PATCH'
const fs=require('node:fs');
function edit(path,from,to){let s=fs.readFileSync(path,'utf8');if(s.split(from).length!==2)throw Error('Unexpected anchor '+path+' '+from.slice(0,80));fs.writeFileSync(path,s.replace(from,()=>to));}
fs.appendFileSync('../backend/app/main.py',"\n# v0.7: portfolio metadata; source evidence is kept separately from relationship stage.\nclass SchoolPortfolioEdit(S.Input):\n    type: Literal['HPI','SMK','Other','Unverified']\n    curriculum: str = S.Field(max_length=150)\n    location: str = S.Field(max_length=150)\n    portfolio_status: Literal['KEEP','KIV','TO REVIEW','UNREVIEWED']\n    tier: int | None = S.Field(default=None,ge=1,le=3)\n    source: str = S.Field(min_length=5,max_length=300)\n    evidence: str = S.Field(min_length=10,max_length=1000)\n\nclass SchoolImportRow(S.Input):\n    name: str = S.Field(min_length=6,max_length=200)\n    type: Literal['HPI','SMK','Other','Unverified']='Unverified'\n    portfolio_status: Literal['KEEP','KIV','TO REVIEW','UNREVIEWED']='UNREVIEWED'\n    tier: int | None = S.Field(default=None,ge=1,le=3)\n\nclass SchoolImportBatch(S.Input):\n    rows: list[SchoolImportRow] = S.Field(min_length=1,max_length=100)\n    confirm: bool=False\n\n@app.patch('/schools/{id}/portfolio')\ndef edit_school_portfolio(id:str,body:SchoolPortfolioEdit,p:P,db:D):\n    require(p,'manager','admin')\n    s=must(db,School,p,id)\n    values=body.model_dump(exclude={'evidence'})\n    s.profile={**s.profile,**values}\n    audit(db,p,'school.portfolio_updated',id,{'fields':list(values),'evidence':body.evidence})\n    db.flush()\n    return school_view(db,p,s)\n\n@app.get('/schools/{id}/history')\ndef school_history(id:str,p:P,db:D):\n    require(p,*STAFF)\n    must(db,School,p,id)\n    items=db.scalars(select(Audit).where(Audit.tenant_id==p.tenant_id,Audit.entity_id==id,Audit.action.in_(['school.created','school.engagement_recorded','school.portfolio_updated','school.synthetic_imported'])).order_by(Audit.created_at.desc()).limit(100)).all()\n    return {'items':[record(x) for x in items]}\n\n@app.post('/school-import')\ndef school_import(body:SchoolImportBatch,p:P,db:D):\n    require(p,'manager','admin')\n    if os.getenv('AWLI_ENV')!='staging' or os.getenv('DEMO_MODE')!='true':\n        raise HTTPException(403,'Synthetic staging import only')\n    if any(not x.name.startswith('Demo ') for x in body.rows):\n        raise HTTPException(422,'Use fictional school names beginning with Demo . No institutional records in staging.')\n    if engine.dialect.name=='postgresql' and body.confirm:\n        db.execute(text(\"SELECT pg_advisory_xact_lock(hashtext(:key)::bigint)\"),{'key':p.tenant_id+':school-import'})\n    normalize=lambda name:' '.join(name.casefold().split())\n    existing={normalize(x.name) for x in rows(db,School,p.tenant_id)}\n    seen=set()\n    preview=[]\n    added=0\n    for row in body.rows:\n        key=normalize(row.name)\n        status='DUPLICATE' if key in existing or key in seen else 'READY'\n        seen.add(key)\n        preview.append({**row.model_dump(),'status':status})\n        if body.confirm and status=='READY':\n            profile={**row.model_dump(exclude={'name'}),'synthetic':True,'source':'Synthetic staging batch'}\n            school=School(name=row.name,tenant_id=p.tenant_id,owner_id=p.user_id,stage='DISCOVERED',profile=profile)\n            db.add(school);db.flush();audit(db,p,'school.synthetic_imported',school.id,{'source':'Synthetic staging batch'})\n            added+=1\n    return {'items':preview,'created':added,'preview':not body.confirm}\n");
fs.writeFileSync('app/SchoolPortfolio.tsx',"\"use client\";\nimport {useState,useEffect} from \"react\";\ntype Row={id:string;name?:string;profile?:Record<string,unknown>};\nasync function request(path:string,method=\"GET\",body?:unknown){\n const r=await fetch(\"/api/backend/\"+path,{method,headers:{\"Content-Type\":\"application/json\"},body:body===undefined?undefined:JSON.stringify(body),cache:\"no-store\"});\n const d=await r.json();if(!r.ok)throw new Error(typeof d.detail===\"string\"?d.detail:JSON.stringify(d.detail));return d;\n}\nexport function SchoolHistory({id}:{id:string}){\n const [items,setItems]=useState<Record<string,unknown>[]>([]),[error,setError]=useState(\"\"),[busy,setBusy]=useState(true);\n useEffect(()=>{let active=true;setBusy(true);setError(\"\");request(\"schools/\"+id+\"/history\").then(d=>{if(active)setItems(d.items)}).catch(e=>{if(active)setError(e.message)}).finally(()=>{if(active)setBusy(false)});return()=>{active=false}},[id]);\n return <section><h3>School engagement history</h3>{error&&<p role=\"alert\">{error}</p>}{busy?<p>Loading…</p>:items.length===0?<p>No recorded history.</p>:items.map(x=><div key={String(x.id)}><strong>{String(x.action).replaceAll(\"school.\",\"\").replaceAll(\"_\",\" \")}</strong><small> · {new Date(String(x.created_at)).toLocaleString(\"en-MY\",{timeZone:\"Asia/Kuala_Lumpur\"})}</small><p>{String((x.details as Record<string,unknown>)?.evidence||\"\")}</p></div>)}</section>;\n}\nexport default function SchoolPortfolio({rows,role,onChange}:{rows:Row[];role:string;onChange:()=>Promise<void>}){\n const [input,setInput]=useState('[{\"name\":\"Demo Academy A\",\"type\":\"HPI\",\"portfolio_status\":\"KEEP\",\"tier\":1},{\"name\":\"Demo Secondary B\",\"type\":\"SMK\",\"portfolio_status\":\"TO REVIEW\",\"tier\":2}]');\n const [preview,setPreview]=useState<Record<string,unknown>[]>([]),[snapshot,setSnapshot]=useState(\"\"),[error,setError]=useState(\"\"),[message,setMessage]=useState(\"\"),[busy,setBusy]=useState(false);\n const manage=[\"manager\",\"admin\"].includes(role);\n async function run(confirm:boolean){setBusy(true);setError(\"\");setMessage(\"\");try{if(confirm&&snapshot!==input)throw Error(\"Preview the current rows first\");const data=await request(\"school-import\",\"POST\",{rows:JSON.parse(input),confirm});setPreview(data.items);setSnapshot(confirm?\"\":input);if(confirm){setMessage(data.created+\" synthetic schools created.\");await onChange()}}catch(e){setError((e as Error).message);setSnapshot(\"\")}finally{setBusy(false)}}\n return <section className=\"panel\" style={{padding:16,marginBottom:12}}><h3>Portfolio intelligence</h3><p>{rows.length} schools · {rows.filter(r=>r.profile?.type===\"HPI\").length} HPI · {rows.filter(r=>r.profile?.type===\"SMK\").length} SMK · {rows.filter(r=>r.profile?.tier==null).length} tier unrecorded</p><p>Portfolio status and tier are distinct from relationship stage and score. Use verified evidence when updating profiles.</p>{manage&&<details><summary>Synthetic school import – preview and review</summary><p>Demonstration only. Paste a JSON array of fictional schools beginning with Demo. Do not paste real school masterlists, contacts or student information.</p><textarea aria-label=\"Synthetic school JSON\" value={input} onChange={e=>{setInput(e.target.value);setSnapshot(\"\");setPreview([])}} rows={5} disabled={busy} style={{width:\"100%\"}}/><button disabled={busy} onClick={()=>run(false)}>Preview import</button>{\" \"}<button className=\"primary\" disabled={busy||snapshot!==input||!preview.some(r=>r.status===\"READY\")} onClick={()=>run(true)}>Confirm synthetic import</button>{error&&<p role=\"alert\">{error}</p>}{message&&<p role=\"status\">{message}</p>}{preview.length>0&&<table><thead><tr><th>School</th><th>Type</th><th>Portfolio status</th><th>Review</th></tr></thead><tbody>{preview.map((r,i)=><tr key={i}><td>{String(r.name)}</td><td>{String(r.type)}</td><td>{String(r.portfolio_status)}</td><td>{String(r.status)}</td></tr>)}</tbody></table>}</details>}</section>;\n}\n");
edit('app/RecordActions.tsx','import EventWorkspace from "./EventWorkspace";','import EventWorkspace from "./EventWorkspace";\nimport {SchoolHistory} from "./SchoolPortfolio";');
edit('app/RecordActions.tsx','    {view==="schools" && canWrite && <form',"    {view===\"schools\" && [\"manager\",\"admin\"].includes(role) && <details><summary>Edit school portfolio profile</summary><form onSubmit={e=>submit(e,`schools/${record.id}/portfolio`,\"PATCH\",f=>({...Object.fromEntries(f),tier:f.get(\"tier\")?Number(f.get(\"tier\")):null}))}>\n      <label>School type<select name=\"type\" defaultValue={[\"HPI\",\"SMK\",\"Other\"].includes(String(record.profile?.type))?String(record.profile?.type):\"Unverified\"}>{[\"Unverified\",\"HPI\",\"SMK\",\"Other\"].map(x=><option key={x}>{x}</option>)}</select></label>\n      <label>Curriculum<input name=\"curriculum\" defaultValue={String(record.profile?.curriculum||\"\")} maxLength={150}/></label><label>Location<input name=\"location\" defaultValue={String(record.profile?.location||\"\")} maxLength={150}/></label>\n      <label>Portfolio status<select name=\"portfolio_status\" defaultValue={String(record.profile?.portfolio_status||\"UNREVIEWED\")}>{[\"UNREVIEWED\",\"KEEP\",\"KIV\",\"TO REVIEW\"].map(x=><option key={x}>{x}</option>)}</select></label>\n      <label>Tier<select name=\"tier\" defaultValue={String(record.profile?.tier||\"\")}><option value=\"\">Unrecorded</option>{[1,2,3].map(x=><option key={x} value={x}>{x}</option>)}</select></label>\n      <label>Source / provenance<input name=\"source\" required minLength={5} maxLength={300} defaultValue={String(record.profile?.source||\"\")}/></label>{evidence}{save}\n    </form></details>}\n    {view===\"schools\" && <SchoolHistory id={record.id}/>}\n    {view===\"schools\" && canWrite && <form");
edit('app/page.tsx','import RecordActions from "./RecordActions";','import RecordActions from "./RecordActions";\nimport SchoolPortfolio from "./SchoolPortfolio";');
edit('app/page.tsx','[search, setSearch] = useState(""),','[search, setSearch] = useState(""),\n    [schoolType,setSchoolType]=useState(""),\n    [schoolStatus,setSchoolStatus]=useState(""),\n    [schoolTier,setSchoolTier]=useState(""),');
edit('app/page.tsx','JSON.stringify(r).toLowerCase().includes(search.toLowerCase()),','JSON.stringify(r).toLowerCase().includes(search.toLowerCase()) && (view!=="schools" || ((!schoolType || String(r.profile?.type||"Unverified")===schoolType)&&(!schoolStatus||String(r.profile?.portfolio_status||"UNREVIEWED")===schoolStatus)&&(!schoolTier||String(r.profile?.tier??"unknown")===schoolTier))),');
edit('app/page.tsx','              <div className="toolbar">','              {view==="schools" && <SchoolPortfolio rows={rows} role={user.role} onChange={load}/>}\n              {view==="schools" && <div className="toolbar"><label>Type <select value={schoolType} onChange={e=>setSchoolType(e.target.value)}><option value="">All types</option><option>HPI</option><option>SMK</option><option>Other</option><option>Unverified</option></select></label><label>Portfolio <select value={schoolStatus} onChange={e=>setSchoolStatus(e.target.value)}><option value="">All statuses</option>{["KEEP","KIV","TO REVIEW","UNREVIEWED"].map(x=><option key={x}>{x}</option>)}</select></label><label>Tier <select value={schoolTier} onChange={e=>setSchoolTier(e.target.value)}><option value="">All tiers</option><option>1</option><option>2</option><option>3</option><option value="unknown">Unrecorded</option></select></label></div>}\n              <div className="toolbar">');
edit('app/page.tsx','<small>{fmt(r.profile?.location)}</small>','<small>{fmt(r.profile?.location)}</small><small>{fmt(r.profile?.type)} · {fmt(r.profile?.portfolio_status||"UNREVIEWED")} · Tier {fmt(r.profile?.tier)}</small>');
edit('app/page.tsx','RECRUITMENT OPERATING SYSTEM · V0.6','RECRUITMENT OPERATING SYSTEM · V0.7');
console.log("School portfolio patch applied");
AWLI_SCHOOL_PATCH
RUN node <<'AWLI_DIRECTOR_PATCH'
const fs=require('node:fs');
fs.appendFileSync('../backend/app/main.py',"\n@app.get('/director/plan')\ndef director_plan(p:P,db:D):\n    require(p,*WRITE)\n    from zoneinfo import ZoneInfo\n    malaysia=ZoneInfo('Asia/Kuala_Lumpur')\n    current=now()\n    today=utc(current).astimezone(malaysia).date()\n    school_rows=rows(db,School,p.tenant_id)\n    student_rows=rows(db,Student,p.tenant_id)\n    student_names={s.id:s.name for s in student_rows}\n    school_names={s.id:s.name for s in school_rows}\n    active=[t for t in rows(db,Task,p.tenant_id) if t.status=='OPEN']\n    my_tasks=[t for t in active if t.owner_id==p.user_id]\n    task_ids={t.id for t in active}\n    recommendations=priorities(p,db)['items']\n    pending=[r for r in recommendations if r['priority']>0 and r.get('status')=='ACTIVE' and r.get('task_id') not in task_ids]\n    def task_view(t):\n        due=utc(t.deadline)\n        return {'id':t.id,'title':t.title,'reason':t.reason,'priority':t.priority,'deadline':due.isoformat(),'entity_type':'student' if t.student_id else 'school' if t.school_id else 'general','name':student_names.get(t.student_id) or school_names.get(t.school_id) or 'General task','overdue':due<utc(current),'due_today':due.astimezone(malaysia).date()==today}\n    blockers=[a for a in rows(db,Application,p.tenant_id) if a.missing_documents and a.status not in ['REJECTED','WITHDRAWN','ENROLLED','OFFER']]\n    return {'mode':'deterministic','date':today.isoformat(),'timezone':'Asia/Kuala_Lumpur','demo':os.getenv('DEMO_MODE')=='true',\n        'counts':{'my_open_tasks':len(my_tasks),'overdue_tasks':sum(utc(t.deadline)<utc(current) for t in my_tasks),'due_today':sum(utc(t.deadline).astimezone(malaysia).date()==today for t in my_tasks),'unaccepted_recommendations':len(pending),'school_recommendations':sum(r['entity_type']=='school' for r in pending),'application_blockers':len(blockers)},\n        'tasks':[task_view(t) for t in sorted(my_tasks,key=lambda t:(utc(t.deadline),-t.priority,t.id))[:100]],\n        'recommendations':pending[:100],\n        'blockers':[{'id':a.id,'name':student_names.get(a.student_id,'Unknown student'),'programme':a.programme,'missing_documents':a.missing_documents} for a in blockers[:100]],\n        'notice':'Rule-based suggestions only. Verify permission and evidence before outreach. No message is sent or award approved.'}\n");
fs.mkdirSync('app/director',{recursive:true});
fs.writeFileSync('app/director/page.tsx',"\"use client\";\nimport {useCallback,useEffect,useState} from \"react\";\ntype Recommendation={entity_type:string;entity_id:string;name:string;recommended_action:string;reason:string;priority:number;deadline:string;confidence:number;supporting_signals:string[]};\ntype Task={id:string;title:string;reason:string;priority:number;deadline:string;entity_type:string;name:string;overdue:boolean;due_today:boolean};\ntype Plan={mode:string;date:string;timezone:string;demo:boolean;counts:Record<string,number>;tasks:Task[];recommendations:Recommendation[];blockers:{id:string;name:string;programme:string;missing_documents:string[]}[];notice:string};\nconst names:Record<string,string>={my_open_tasks:\"My open tasks\",overdue_tasks:\"Overdue tasks\",due_today:\"Due today\",unaccepted_recommendations:\"New recommendations\",school_recommendations:\"School follow-ups\",application_blockers:\"Application blockers\"};\nasync function request(path:string,method=\"GET\",body?:unknown){const r=await fetch(\"/api/backend/\"+path,{method,headers:{\"Content-Type\":\"application/json\"},body:body===undefined?undefined:JSON.stringify(body),cache:\"no-store\"});const d=await r.json();if(!r.ok)throw Error(typeof d.detail===\"string\"?d.detail:\"Request failed (\"+r.status+\")\");return d}\nconst due=(s:string)=>new Date(s).toLocaleString(\"en-MY\",{timeZone:\"Asia/Kuala_Lumpur\",dateStyle:\"medium\",timeStyle:\"short\"});\nexport default function Director(){\n const [plan,setPlan]=useState<Plan|null>(null),[error,setError]=useState(\"\"),[busy,setBusy]=useState(false),[kind,setKind]=useState(\"all\"),[message,setMessage]=useState(\"\");\n const load=useCallback(async()=>{setBusy(true);setError(\"\");try{setPlan(await request(\"director/plan\"))}catch(e){setError((e as Error).message)}finally{setBusy(false)}},[]);\n useEffect(()=>{void load()},[load]);\n async function act(path:string,method:string,body?:unknown){setBusy(true);setError(\"\");setMessage(\"\");try{await request(path,method,body);setMessage(\"Task updated successfully.\");await load()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}\n return <main style={{maxWidth:1100,margin:\"0 auto\",padding:\"24px 16px\"}}><a href=\"/\">← Recruitment dashboard</a><h1>Recruitment Director</h1><p>Daily action plan · Malaysia time · Rule-based intelligence (external AI disabled)</p><button disabled={busy} onClick={()=>void load()}>Refresh plan</button>{error&&<p role=\"alert\">{error}. <a href=\"/\">Sign in or return to dashboard</a></p>}{message&&<p role=\"status\">{message}</p>}{busy&&!plan&&<p>Loading…</p>}{plan&&<><p>{plan.date} · {plan.demo?\"Synthetic staging records only\":\"Review data permissions\"} · {plan.notice}</p><section style={{display:\"grid\",gridTemplateColumns:\"repeat(auto-fit,minmax(140px,1fr))\",gap:12}}>{Object.entries(plan.counts).map(([k,v])=><div key={k} className=\"panel\" style={{padding:16,border:\"1px solid #aaa\",borderRadius:10}}><small>{names[k]||k}</small><h2>{v}</h2></div>)}</section><h2>Application blockers</h2>{plan.blockers.length===0?<p>No recorded missing-document blockers.</p>:plan.blockers.map(b=><article key={b.id} style={{borderBottom:\"1px solid #aaa\",padding:\"10px 0\"}}><strong>{b.name} · {b.programme}</strong><p>{b.missing_documents.join(\", \")}</p></article>)}<h2>My open tasks</h2>{plan.tasks.length===0?<p>No open tasks assigned to your account.</p>:plan.tasks.map(t=><article key={t.id} style={{borderBottom:\"1px solid #aaa\",padding:\"12px 0\"}}><strong>{t.title}</strong><p>{t.name} · {t.overdue?\"Overdue · \":t.due_today?\"Due today · \":\"\"}{due(t.deadline)}</p><p>{t.reason}</p><button disabled={busy} onClick={()=>void act(\"tasks/\"+encodeURIComponent(t.id),\"PATCH\",{status:\"DONE\"})}>Mark complete</button></article>)}<h2>New recommendations</h2><label>Show <select value={kind} onChange={e=>setKind(e.target.value)}><option value=\"all\">All</option><option value=\"school\">Schools</option><option value=\"student\">Students</option></select></label>{plan.recommendations.filter(r=>kind===\"all\"||kind===r.entity_type).length===0?<p>No new recommendations in this category.</p>:plan.recommendations.filter(r=>kind===\"all\"||kind===r.entity_type).map(r=><article key={r.entity_type+\":\"+r.entity_id} style={{borderBottom:\"1px solid #aaa\",padding:\"12px 0\"}}><strong>{r.name} · {r.recommended_action}</strong><p>Priority {r.priority}/100 · Due {due(r.deadline)}</p><p>{r.reason}</p><details><summary>Supporting signals</summary><ul>{r.supporting_signals.map((s,i)=><li key={i}>{s}</li>)}</ul></details><button disabled={busy} onClick={()=>void act(\"priorities/\"+r.entity_type+\"/\"+encodeURIComponent(r.entity_id)+\"/accept\",\"POST\")}>Accept as my task</button></article>)}<small>Up to 100 records per section. Accepting a recommendation creates a task, not a communication.</small></>}</main>;\n}\n");
let s=fs.readFileSync('app/page.tsx','utf8');
const anchor='RECRUITMENT OPERATING SYSTEM · V0.7';
if(s.split(anchor).length!==2)throw Error('Version anchor missing');
s=s.replace(anchor,'RECRUITMENT OPERATING SYSTEM · V0.8');
const toolbar='              <div className="toolbar">';
if(s.split(toolbar).length!==2)throw Error('Toolbar anchor missing');
s=s.replace(toolbar,'              <p><a href="/director">Open Recruitment Director →</a></p>\n'+toolbar);
fs.writeFileSync('app/page.tsx',s);
console.log("Recruitment Director patch applied");
AWLI_DIRECTOR_PATCH
COPY v09 /tmp/v09
RUN node /tmp/v09/patch.cjs
COPY v10 /tmp/v10
RUN node /tmp/v10/check.cjs && node /tmp/v10/patch.cjs
RUN npm ci --no-audit --no-fund && npm run build
FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 BACKEND_URL=http://127.0.0.1:8000
COPY --from=web /usr/local/bin/node /usr/local/bin/node
COPY --from=web /src/awli-recruitment-os/backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m -u 10001 awli
COPY --from=web /src/awli-recruitment-os/backend/app ./app
COPY --from=web /src/awli-recruitment-os/agents ./agents
COPY --from=web --chown=awli:awli /src/awli-recruitment-os/frontend/.next/standalone ./web
COPY --from=web --chown=awli:awli /src/awli-recruitment-os/frontend/.next/static ./web/.next/static
COPY --from=web --chown=awli:awli /src/awli-recruitment-os/frontend/public ./web/public
COPY v09/check.py /tmp/v09_check.py
RUN PYTHONPATH=/app python /tmp/v09_check.py && rm /tmp/v09_check.py
COPY railway-start.py ./railway-start.py
USER awli
CMD ["python","railway-start.py"]
