const $=s=>document.querySelector(s), app=$('#app');
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`);
let token=sessionStorage.t, user=JSON.parse(sessionStorage.u||'null'), installEvt;
addEventListener('beforeinstallprompt',e=>{e.preventDefault();installEvt=e});
if('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js');

async function api(path,body,method){
  let r;
  try{r=await fetch(window.API_URL+'/api/v1'+path,{method:method||(body?'POST':'GET'),
    headers:{'Content-Type':'application/json',...(token&&{Authorization:'Bearer '+token})},
    body:body&&JSON.stringify(body)})}
  catch{throw Error('Server is waking up or offline. Try again in a minute.')}
  const d=await r.json().catch(()=>({}));
  if(r.status==401&&token){logout();throw Error('Session expired.')}
  if(!r.ok) throw Error(typeof d.detail=='string'?d.detail:d.detail?.[0]?.msg||'Request failed');
  return d;
}
const fail=e=>{const x=$('#err');if(x)x.textContent=e.message};
function start(d){token=sessionStorage.t=d.access_token;user=d.user;sessionStorage.u=JSON.stringify(user);show('assess')}
function logout(){token=user=null;sessionStorage.clear();login()}
async function install(){
  if(installEvt){installEvt.prompt();installEvt=null}
  else alert('iPhone: Share → Add to Home Screen.\nAndroid/laptop: browser menu → Install app.')
}

const GH='https://github.com/samikhan7507', LI='https://www.linkedin.com/in/samikhan07', MAIL='samikhan57705@gmail.com';
const links=`<a href="mailto:${MAIL}">${MAIL}</a><a href="${GH}" target="_blank" rel="noopener">GitHub</a><a href="${LI}" target="_blank" rel="noopener">LinkedIn</a>`;
async function login(){
  app.innerHTML=`<div class="split"><aside><img src="logo.svg" alt="Triavia logo" width="96"><h1>Triavia</h1>
  <p class="tag">Explainable triage support, in seconds.</p>
  <ul><li><b>Four urgency levels</b> from a patient's vital signs</li><li><b>Clear reasons</b> for every result</li>
  <li><b>Safety rules</b> that can only raise urgency</li><li><b>Installs</b> on phone and laptop</li></ul>
  <p class="links">${links}</p></aside>
  <div class="side"><div class="card"><h2>Login</h2><form id="adm">
  <label>Email<input name="email" type="email" autocomplete="username" required></label>
  <label>Password<input name="password" type="password" autocomplete="current-password" required></label>
  <button>Login</button></form><p class="err" id="err" role="alert"></p><div id="g"></div>
  <button class="link" id="guest">Try the demo without an account</button>
  <button class="alt" id="inst">⬇ Install app</button>
  <p><small>Educational demo, not a medical device. Adults only.</small></p></div></div></div>`;
  $('#inst').onclick=install;
  $('#guest').onclick=()=>api('/auth/guest',null,'POST').then(start).catch(fail);
  $('#adm').onsubmit=e=>{e.preventDefault();api('/auth/admin',Object.fromEntries(new FormData(e.target))).then(start).catch(fail)};
  try{
    const p=await api('/auth/providers');
    if(!p.google_client_id) return;
    const s=document.createElement('script');s.src='https://accounts.google.com/gsi/client';
    s.onload=()=>{google.accounts.id.initialize({client_id:p.google_client_id,
      callback:r=>api('/auth/google',{credential:r.credential}).then(start).catch(fail)});
      google.accounts.id.renderButton($('#g'),{theme:'outline',size:'large',width:300})};
    document.head.append(s);
  }catch(e){fail(e)}
}

const NUM=[['age','Age (18+)',40,18,120],['heart_rate','Heart rate',78,20,300],['systolic_bp','Systolic BP',120,40,260],
['diastolic_bp','Diastolic BP',78,20,160],['temperature','Temperature °C',36.8,34,42.5],['respiratory_rate','Breaths/min',16,5,60],
['oxygen_saturation','SpO₂ %',98,50,100],['pain_scale','Pain 0–10',0,0,10]];
const SEL={chief_complaint:['headache','chest_pain','shortness_of_breath','abdominal_pain','fever','trauma','dizziness','syncope','palpitations','back_pain','nausea_vomiting','laceration','fracture','allergic_reaction','altered_mental_status'],
arrival_mode:['walk_in','ambulance','police','helicopter'],consciousness:['alert','verbal','pain_response','unresponsive']};
const nice=s=>{s=s.replace(/_/g,' ');return s[0].toUpperCase()+s.slice(1)};

const EX={'Normal adult':[40,78,120,78,36.8,16,98,0,'headache','walk_in','alert'],
'Chest pain with shock':[65,130,85,55,39.2,28,87,9,'chest_pain','ambulance','verbal'],
'Severe asthma':[22,124,130,82,37.2,28,91,3,'shortness_of_breath','ambulance','alert'],
'Fever for three days':[48,100,126,80,38.4,19,96,4,'fever','walk_in','alert'],
'Small cut':[24,74,122,80,36.7,15,99,2,'laceration','walk_in','alert']};
const bar=(label,v,text)=>`<div class="row"><span>${esc(label)}</span><span>${esc(text)}</span></div><div class="bar" style="width:${Math.min(100,v*100)}%"></div>`;
const views={
 async model(box){
  const m=await api('/metrics');
  box.innerHTML=`<h2>Model</h2><div class="card"><b>${esc(m.model_type)}</b> · ${esc(m.data_source)} data${[['Accuracy',m.accuracy,'Correct level'],['Macro F1',m.macro_f1,'Balance across all levels'],['Under-triage',m.under_triage,'Rated too low (lower is better)'],['Over-triage',m.over_triage,'Rated too high'],['Brier score',m.brier,'Probability error (lower is better)']].map(([k,v,h])=>`<div class="row"><span>${k}<small>${h}</small></span><b>${k=='Brier score'?v.toFixed(2):(v*100).toFixed(1)+'%'}</b></div>`).join('')}</div>
  <div class="card"><h3>Model comparison (CV macro F1)</h3>${Object.entries(m.comparison_cv_macro_f1).map(([k,v])=>bar(k,v,v)).join('')}</div>
  <div class="card"><h3>Calibration</h3>${m.reliability.map(x=>bar(`Confidence ${Math.round(x.confidence*100)}% (${x.n} cases)`,x.accuracy,`correct ${Math.round(x.accuracy*100)}%`)).join('')}</div>
  <div class="card"><h3>Confusion matrix (rows actual, columns predicted)</h3>${m.confusion_matrix.map(r=>`<div class="row">${r.map(v=>`<span>${v}</span>`).join('')}</div>`).join('')}</div>`;
 },
 about(box){
  box.innerHTML=`<h2>About and privacy</h2><div class="card"><p><b>Not a medical device.</b> Do not use for real clinical decisions. In an emergency call your local emergency number (112 in India).</p>
  <p>Adults only. The model learned from synthetic data.</p><p>Stored: your sign-in name and email (guests: a random ID), the values you assess, and any feedback you send. No patient names. You can delete your history at any time.</p><p></p><h3>Author</h3><p class="links">${links}</p></div>`;
 },
 assess(box){
  box.innerHTML=`<h2>Assess a patient</h2><div class="two"><div><p><label>Example patient<select id="ex">${Object.keys(EX).map(k=>`<option>${k}</option>`).join('')}</select></label></p><form class="card" id="f"><div class="grid">
  ${NUM.map(([n,l,v,a,b])=>`<label>${l}<input name="${n}" type="number" step="${n=='temperature'?0.1:1}" value="${v}" min="${a}" max="${b}" required></label>`).join('')}
  ${Object.entries(SEL).map(([n,o])=>`<label>${nice(n)}<select name="${n}">${o.map(x=>`<option value="${x}">${nice(x)}</option>`).join('')}</select></label>`).join('')}
  </div><button>Assess urgency</button><p class="err" id="err"></p></form></div><div id="out"><div class="card empty"><img src="logo.svg" alt="" width="56"><p>Enter the vital signs and press <b>Assess urgency</b>.</p></div></div></div>`;
  $('#ex').onchange=e=>[...NUM.map(x=>x[0]),...Object.keys(SEL)].forEach((n,i)=>$('#f').elements[n].value=EX[e.target.value][i]);
  $('#f').onsubmit=async e=>{e.preventDefault();$('#err').textContent='Analysing…';$('#out').innerHTML='';
   const d=Object.fromEntries(new FormData(e.target));NUM.forEach(([n])=>d[n]=+d[n]);
   try{const r=await api('/predict',d);$('#err').textContent='';
    $('#out').innerHTML=`<div class="card l${r.triage_level}"><h2>${esc(r.triage_label)}</h2><p>${esc(r.action_required)}</p>
    <p>Wait: <b>${esc(r.wait_time)}</b> · ${r.safety_override?'Raised by safety rule: '+r.override_reasons.map(esc).join(', '):'Model confidence '+Math.round(r.confidence*100)+'%'}</p></div>
    <div class="card"><h3>Probability by level</h3>${Object.entries(r.probabilities).map(([k,v])=>bar(k,v,Math.round(v*100)+'%')).join('')}</div>
    <div class="card"><h3>What influenced the model</h3>${r.explanation.map(x=>`<div class="row"><span>${esc(x.feature)}: ${esc(x.value)}</span><span>${esc(x.direction)} ${Math.abs(x.effect*100).toFixed(0)} pts</span></div>`).join('')||'No single value stood out.'}</div>`;
   }catch(x){fail(x)}};
 },
 async history(box){
  const h=await api('/history');
  box.innerHTML=`<h2>History</h2><div class="card">${h.map(x=>`<div class="row l${x.triage_level}"><span>${esc(new Date(x.created_at).toLocaleString([],{dateStyle:'medium',timeStyle:'short'}))} · ${esc(nice(x.chief_complaint))}</span><b>${esc(x.triage_label)}</b></div>`).join('')||'No assessments yet.'}</div><button class="alt" id="clr">Delete my history</button>`;
  $('#clr').onclick=()=>confirm('Delete all your history?')&&api('/history',null,'DELETE').then(()=>show('history'));
 },
 async admin(box){
  const d=await api('/auth/admin/summary');
  box.innerHTML=`<h2>Admin</h2><div class="card">${d.users} users · <b>${d.stats.total}</b> assessments${Object.entries(d.stats.by_level).map(([k,v])=>`<div class="row"><span>${esc(k)}</span><b>${v}</b></div>`).join('')}</div>
  <div class="card"><h3>Input drift (PSI, above 0.2 needs a look)</h3>${Object.entries(d.drift).map(([k,v])=>`<div class="row"><span>${esc(nice(k))}</span><b>${v}</b></div>`).join('')||'Needs 50 assessments.'}</div>
  <div class="card"><h3>Feedback</h3>${d.feedback.map(f=>`<div class="row"><span>${esc(f.message)}</span><span>${esc(f.rating||'')}</span></div>`).join('')||'None yet.'}</div>`;
 },
 feedback(box){
  box.innerHTML=`<h2>Feedback</h2><form class="card" id="fb"><textarea name="message" minlength="3" maxlength="2000" rows="5" required></textarea><p><button>Send</button></p><p id="err"></p></form>`;
  $('#fb').onsubmit=e=>{e.preventDefault();api('/feedback',Object.fromEntries(new FormData(e.target))).then(()=>{e.target.reset();$('#err').textContent='Thank you!'}).catch(fail)};
 }
};
async function show(name){
  const tabs=['assess','model','history','feedback','about',...(user.provider=='admin'?['admin']:[])];
  app.innerHTML=`<div class="shell"><nav><b><img src="logo.svg" alt="" width="30">Triavia</b>${tabs.map(t=>`<button data-v="${t}" class="${t==name?'on':''}">${t[0].toUpperCase()+t.slice(1)}</button>`).join('')}<button id="inst">Install</button><button id="out_">Sign out</button></nav><section id="box">Loading…</section></div>`;
  document.querySelectorAll('[data-v]').forEach(b=>b.onclick=()=>show(b.dataset.v));
  $('#inst').onclick=install;$('#out_').onclick=logout;
  try{await views[name]($('#box'))}catch(e){$('#box')&&($('#box').textContent=e.message)}
}
token&&user?show('assess'):login();
