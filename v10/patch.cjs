const fs=require('node:fs');
const page='app/page.tsx';
let source=fs.readFileSync(page,'utf8');
const anchor='<a href="/campaign-studio">Campaign &amp; CRM Studio →</a>';
if(source.split(anchor).length!==2)throw Error('Dashboard navigation changed');
fs.writeFileSync(page,source.replace(anchor,anchor+' · <a href="/lab/index.html">Conversation Lab →</a>').replace('RECRUITMENT OPERATING SYSTEM · V0.9','RECRUITMENT OPERATING SYSTEM · V0.10'));
fs.mkdirSync('public/lab',{recursive:true});
for(const f of ['index.html','model.js','ui.js'])fs.copyFileSync(__dirname+'/'+f,'public/lab/'+f);
