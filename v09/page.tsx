"use client";
import {useEffect,useState,FormEvent} from "react";
type Campaign={id:string;name:string;segment:{programme?:string};cadence_days:number;status:string};
type Overview={campaigns:Campaign[];events:{id:string;name:string}[];captures_pending:number;captures_resolved:number};
type Member={id:string;name:string;programme?:string;status:string;delivery:string};
type Audience={counts:Record<string,number>;items:Member[];total:number;shown:number;cadence_days:number};
type Mapping={awli_application_id:string;awli_student_id:string;student_name:string;programme:string;intake:string;application_status:string;documents_missing:number;crm_status:string;operation:string};
type CRM={items:Mapping[];total:number;excluded:number;pipeline:{
  registrations:number;pending:number;students:number;without_application:number;applicants:number
}};
function RegistrationProgress({pipeline:p}:{pipeline:CRM["pipeline"]}){
  return <section aria-label="Registration progress">
    <h3>Registration progress</h3>
    <dl style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(135px,1fr))",gap:10}}>
      {([["Registrations",p.registrations],["Awaiting review",p.pending],["Linked students",p.students],
         ["No application",p.without_application],["With applications",p.applicants]] as const).map(([label,n])=>
        <div key={label} style={{background:"#eaf5f2",color:"#153e39",padding:14,borderRadius:10}}>
          <dt>{label}</dt><dd style={{margin:0,fontSize:26,fontWeight:700}}>{n}</dd>
        </div>)}
    </dl>
    <p>Counts cover fictional registrations across all events. Each linked student counts once, even with multiple applications. Existing applications also count.</p>
    {p.pending>0&&<p><a href="/">Open Registration review on the dashboard</a> to check pending identities.</p>}
    <h3>All synthetic applications</h3>
  </section>
}
type QR={path:string;qr_data_uri:string|null;expires_in_days:number};
const labels:Record<string,string>={DRAFT_REVIEW:"Eligible for draft review",DO_NOT_CONTACT:"Do not contact",GUARDIAN_REVIEW:"Guardian review required",MARKETING_PERMISSION_MISSING:"Marketing permission missing",NOT_MARKED_SYNTHETIC:"Not marked synthetic",NO_UNAMBIGUOUS_CONVERSATION:"No verified conversation",IDENTITY_REVIEW:"Identity review required",HUMAN_OWNERSHIP_REQUIRED:"Human ownership required",SERVICE_WINDOW_CLOSED:"Service window closed",APPROVAL_REQUIRED_SENDING_DISABLED:"Approval required; sending disabled",BLOCKED:"Blocked",REFERENCE_RECORDED:"Reference recorded",NO_CRM_REFERENCE:"No CRM reference",REVIEW_MAPPING:"Review existing mapping",REVIEW_CREATE:"Review new mapping"};
const fmt=(x:string)=>labels[x]||x;
const box={padding:20,marginBottom:16};
async function request(path:string,method="GET",body?:unknown){
  const r=await fetch("/api/backend/"+path,{method,headers:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
  const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Request failed ("+r.status+")");return d
}
export default function Studio(){
  const [overview,setOverview]=useState<Overview|null>(null),[campaign,setCampaign]=useState(""),[event,setEvent]=useState(""),[audience,setAudience]=useState<Audience|null>(null),[selected,setSelected]=useState(""),[message,setMessage]=useState("Hello! This is a fictional AWLI recruitment follow-up for our staging demonstration. Thank you for your interest."),[qr,setQR]=useState<QR|null>(null),[crm,setCRM]=useState<CRM|null>(null),[tab,setTab]=useState("campaign"),[busy,setBusy]=useState(false),[error,setError]=useState(""),[notice,setNotice]=useState("");
  async function run(fn:()=>Promise<void>){setBusy(true);setError("");setNotice("");try{await fn()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
  async function load(){const d:Overview=await request("campaign-studio/overview");setOverview(d);setCampaign(old=>d.campaigns.some(x=>x.id===old)?old:d.campaigns[0]?.id||"");setEvent(old=>d.events.some(x=>x.id===old)?old:d.events[0]?.id||"")}
  useEffect(()=>{void run(load)},[]);
  async function create(e:FormEvent<HTMLFormElement>){e.preventDefault();const f=new FormData(e.currentTarget);await run(async()=>{const d=await request("campaigns","POST",{name:f.get("name"),programme:f.get("programme")||null,cadence_days:Number(f.get("cadence_days"))});await load();setCampaign(d.id);setAudience(null);setSelected("");setNotice("Campaign created. No messages sent.")})}
  const styles={border:"1px solid #dce5e8",borderRadius:12,padding:14};
  return <main style={{maxWidth:1100,margin:"0 auto",padding:"24px 16px"}}>
    <a href="/">← Recruitment dashboard</a> · <a href="/director">Recruitment Director</a>
    <h1>Campaign &amp; CRM Studio</h1><p>Review synthetic audiences, capture event registrations and prepare CRM mappings.</p>
    <section className="panel" style={{...box,background:"#eaf5f2"}}><strong>Staging sandbox</strong><p>Use fictional records only. WhatsApp sending, external AI and external CRM transfers are disabled.</p></section>
    {error&&<p role="alert" className="error">{error} · <a href="/">Return to sign in</a></p>}{notice&&<p role="status">{notice}</p>}
    <div style={{display:"flex",flexWrap:"wrap",gap:8,marginBottom:18}}>{[["campaign","Campaigns"],["capture","Lead capture"],["crm","CRM mapping"]].map(([key,name])=><button key={key} className={tab===key?"primary":"quiet"} disabled={busy} onClick={()=>{setTab(key);setError("");setNotice("")}}>{name}</button>)}<button className="quiet" disabled={busy} onClick={()=>void run(load)}>Refresh</button></div>
    {busy&&!overview&&<p>Loading staging workspace…</p>}
    {overview&&tab==="campaign"&&<>
      <section className="panel" style={box}><h2>Campaign plan</h2><label>Campaign<select style={{display:"block",width:"100%",padding:10}} value={campaign} disabled={busy} onChange={e=>{setCampaign(e.target.value);setAudience(null);setSelected("")}}><option value="">Select a campaign</option>{overview.campaigns.map(c=><option value={c.id} key={c.id}>{c.name}</option>)}</select></label><button className="primary" disabled={busy||!campaign} onClick={()=>void run(async()=>{setAudience(await request("campaign-studio/"+encodeURIComponent(campaign)+"/audience"));setSelected("")})}>Review audience</button>
      <details style={{marginTop:15}}><summary>Create another test campaign</summary><form onSubmit={create}><label>Campaign name<input name="name" required maxLength={200} placeholder="Demo January intake"/></label><label>Programme filter (optional)<input name="programme" maxLength={100} placeholder="Business"/></label><label>Cadence in days (planning only)<input name="cadence_days" type="number" min={7} max={90} defaultValue={7} required/></label><button className="primary" disabled={busy}>Create campaign</button></form></details></section>
      {audience&&<section className="panel" style={box}><h2>Audience review</h2><p>{audience.total} candidates · {audience.cadence_days}-day planned cadence · {audience.shown} synthetic records shown</p><div style={{display:"grid",gridTemplateColumns:"repeat(auto-fit,minmax(145px,1fr))",gap:9,marginBottom:14}}>{Object.entries(audience.counts).map(([k,v])=><div style={styles} key={k}><small>{fmt(k)}</small><h2>{v}</h2></div>)}</div>
      {audience.items.length===0?<p>No synthetic prospects match this campaign.</p>:<div style={{overflowX:"auto"}}><table><thead><tr><th>Prospect</th><th>Programme</th><th>Permission</th><th>Delivery readiness</th></tr></thead><tbody>{audience.items.map(s=><tr key={s.id}><td>{s.name}</td><td>{s.programme||"Unrecorded"}</td><td>{fmt(s.status)}</td><td>{fmt(s.delivery)}</td></tr>)}</tbody></table></div>}
      {audience.items.some(x=>x.status==="DRAFT_REVIEW")&&<form onSubmit={async e=>{e.preventDefault();await run(async()=>{const d=await request("campaign-studio/"+encodeURIComponent(campaign)+"/draft","POST",{student_id:selected,body:message});setNotice(d.created?"Draft saved for review. No message sent.":"Matching draft already exists. No message sent.")})}}><h3>Prepare one reviewed message</h3><p>Choose a fictional prospect with simulated consent. The draft is not approved, queued or sent.</p><label>Prospect<select value={selected} onChange={e=>setSelected(e.target.value)} required><option value="">Choose prospect</option>{audience.items.filter(x=>x.status==="DRAFT_REVIEW").map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><label>Draft message<textarea value={message} onChange={e=>setMessage(e.target.value)} minLength={10} maxLength={4000} required/></label><button className="primary" disabled={busy||!selected}>Save unapproved draft</button></form>}</section>}
    </>}
    {overview&&tab==="capture"&&<section className="panel" style={box}><h2>Event lead capture</h2><div style={{display:"grid",gridTemplateColumns:"1fr 1fr",gap:12}}><div style={styles}><small>Pending identity review</small><h2>{overview.captures_pending}</h2></div><div style={styles}><small>Resolved registrations</small><h2>{overview.captures_resolved}</h2></div></div><label>Event<select value={event} onChange={e=>{setEvent(e.target.value);setQR(null)}}><option value="">Select event</option>{overview.events.map(e=><option value={e.id} key={e.id}>{e.name}</option>)}</select></label><button className="primary" disabled={busy||!event} onClick={()=>void run(async()=>{setQR(await request("events/"+encodeURIComponent(event)+"/capture-link","POST"))})}>Generate 7-day test QR</button>
      {qr&&<div style={{marginTop:18}}>{qr.qr_data_uri&&<img src={qr.qr_data_uri} width={260} height={260} alt="Scan to open synthetic AWLI event registration" style={{display:"block",background:"white",maxWidth:"100%"}}/>}<p>Expires after {qr.expires_in_days} days. For staging testers only.</p><label>Registration link<input readOnly value={typeof window!=="undefined"?new URL(qr.path,window.location.origin).href:qr.path} onFocus={e=>e.currentTarget.select()}/></label><a href={qr.path} target="_blank" rel="noreferrer">Open test registration form</a>{qr.qr_data_uri&&<> · <a href={qr.qr_data_uri} download="AWLI-demo-registration.svg">Save QR code</a></>}</div>}
      <p>Open Registration review on the <a href="/">main dashboard</a> to resolve identity before creating a Student 360 record.</p></section>}
    {overview&&tab==="crm"&&<section className="panel" style={box}><h2>CRM field mapping</h2><p>Dry-run of synthetic applications. No Freshsales credentials are used and no external records are created or updated.</p><button className="primary" disabled={busy} onClick={()=>void run(async()=>{setCRM(await request("crm-preview"))})}>Preview mappings</button>
      {crm&&<><RegistrationProgress pipeline={crm.pipeline}/><p>{crm.total} synthetic applications · {crm.excluded} non-synthetic records excluded · {crm.items.length} shown.</p><div style={{overflowX:"auto"}}><table><thead><tr><th>Prospect / AWLI ID</th><th>Programme &amp; intake</th><th>Application status</th><th>Missing docs</th><th>CRM action review</th></tr></thead><tbody>{crm.items.map(x=><tr key={x.awli_application_id}><td>{x.student_name}<br/><small>{x.awli_application_id}</small></td><td>{x.programme} · {x.intake}</td><td>{x.application_status}</td><td>{x.documents_missing}</td><td>{fmt(x.crm_status)}<br/><small>{fmt(x.operation)}</small></td></tr>)}</tbody></table></div>{crm.items.length===0&&<p>No synthetic applications to map.</p>}</>}
      <p>Before live integration: confirm HELP's CRM schema, ownership rules, approved credentials and privacy approvals.</p></section>}
  </main>
}
