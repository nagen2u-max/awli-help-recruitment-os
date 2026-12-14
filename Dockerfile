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
COPY railway-start.py ./railway-start.py
USER awli
CMD ["python","railway-start.py"]
