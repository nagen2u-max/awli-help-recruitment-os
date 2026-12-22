const fs=require('node:fs');
const path=require('node:path');
const dir=__dirname;
function edit(file,from,to) {
  const s=fs.readFileSync(file,'utf8');
  if(s.split(from).length!==2) throw Error('Unexpected anchor '+file+' / '+from.slice(0,80));
  fs.writeFileSync(file,s.replace(from,()=>to));
}
const main='../backend/app/main.py';
fs.appendFileSync(main,'\n'+fs.readFileSync(path.join(dir,'campaign.py'),'utf8'));
edit(main,"version='0.5.0'","version='0.9.0'");
edit(main,"'version':'0.5.0'","'version':'0.9.0'");
edit(main,"notice=os.getenv('PRIVACY_NOTICE_VERSION')","notice, notice_text=capture_notice()");
edit(main,"if not notice or not os.getenv('PRIVACY_NOTICE_TEXT'):","if not notice or not notice_text:");
edit(main,"return {'path':'/capture?ticket='+t,'expires_in_days':7}","registration_path='/capture?ticket='+t\n    origin=os.getenv('APP_ORIGIN','').rstrip('/')\n    return {'path':registration_path,'expires_in_days':7,'qr_data_uri':registration_qr(origin+registration_path) if origin.startswith('https://') else None,'demo':demo_staging()}");
edit(main,"if c['notice_version']!=os.getenv('PRIVACY_NOTICE_VERSION'): raise","if c['notice_version']!=capture_notice()[0]: raise");
edit(main,"'notice':os.getenv('PRIVACY_NOTICE_TEXT',''),'notice_version':c['notice_version']","'notice':capture_notice()[1],'notice_version':c['notice_version'],'demo':demo_staging()");
edit(main,"if c['notice_version']!=os.getenv('PRIVACY_NOTICE_VERSION'):raise","if c['notice_version']!=capture_notice()[0]:raise");
edit(main,"    phone=normalise('phone',body.phone)\n    with Session() as db:","    phone=normalise('phone',body.phone)\n    if demo_staging() and not valid_demo_capture(body,phone):\n        raise HTTPException(422,'Staging requires fictional Demo Prospect NN, +120255501NN, supported demo choices and no AI permission.')\n    with Session() as db:");
edit(main,"'capture_channel':c.get('channel','event')}","'capture_channel':c.get('channel','event'),'synthetic':demo_staging()}");
edit(main,"    if c.status=='RESOLVED':return {'student_id':c.student_id,'status':'RESOLVED'}","    if c.status=='RESOLVED':return {'student_id':c.student_id,'status':'RESOLVED'}\n    if demo_staging() and c.profile.get('synthetic') is not True: raise HTTPException(409,'Legacy capture is not marked synthetic; do not resolve it in staging.')");
edit(main,"        s=must(db,Student,p,body.student_id)\n        # A recruiter supplies evidence","        s=must(db,Student,p,body.student_id)\n        if demo_staging() and s.profile.get('synthetic') is not True: raise HTTPException(409,'Select a verified synthetic test record only.')\n        # A recruiter supplies evidence");
fs.appendFileSync('../backend/requirements.txt','\nqrcode==8.2\n');
fs.mkdirSync('app/campaign-studio',{recursive:true});
fs.copyFileSync(path.join(dir,'page.tsx'),'app/campaign-studio/page.tsx');
fs.copyFileSync(path.join(dir,'capture.tsx'),'app/capture/page.tsx');
edit('app/page.tsx','RECRUITMENT OPERATING SYSTEM · V0.8','RECRUITMENT OPERATING SYSTEM · V0.9');
edit('app/page.tsx','<a href="/director">Open Recruitment Director →</a>','<a href="/director">Recruitment Director →</a> · <a href="/campaign-studio">Campaign &amp; CRM Studio →</a>');
console.log('v0.9 campaign and CRM studio patch applied');
