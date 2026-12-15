'use strict';
const $=s=>document.querySelector(s),id=k=>$('#'+k),sample=null;
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let data,section='Overview',filter='All',page=0,query='',busy=false,timer;
const paths={'Overview':'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','Requests':'M3 5h18v14H3z M3 6l9 7 9-7','Review':'M12 3L2 21h20z M12 10v4 M12 17v.2','Outbox':'M3 11l18-8-7 18-3-8z M11 13L21 3','Automation':'M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0 M12 6v6l4 3','Directory':'M3 21V4h12v17M15 9h6v12H3M7 8h4M7 12h4M7 16h4','Activity':'M2 12h5l3-9 4 18 3-9h5','Settings':'M4 7h7m4 0h5M4 17h3m4 0h9M11 4h4v6h-4zM7 14h4v6H7z'};
const group=r=>r.review.length?'Needs review':({done:'Deletion reported',no_record:'No record',sent:'Waiting',acknowledged:'Waiting',draft:'Draft'}[r.state]||'Other');
const btn=(label,cmd,val='',cls='')=>`<button type="button" class="${cls}" data-c="${cmd}" data-v="${esc(val)}">${esc(label)}</button>`;
const note=s=>{id('notice').textContent=s;id('notice').hidden=false;clearTimeout(timer);timer=setTimeout(()=>id('notice').hidden=true,6500)};
function login(){id('modal').close();id('shell').hidden=true;id('login').hidden=false;id('content').innerHTML='';id('detail').innerHTML='';data=null}
async function api(path,body){
 if(sample){if(path==='/api/dashboard')return sample;if(body?.op==='detail')return sample.details[body.ref];throw Error('This demo uses fictional records. Changes are disabled.')}
 let r=await fetch(path,body?{method:'POST',headers:{'Content-Type':'application/json','X-Desk':'1'},body:JSON.stringify(body)}:{});
 if(r.status===401)login();
 let d=await r.json();if(!r.ok)throw Error(d.error||'Request failed');return d
}
async function guard(fn){if(busy)return;busy=true;try{await fn()}catch(e){if(id('modal').open)alert(e.message);else note(e.message)}finally{busy=false}}
async function refresh(){data=await api('/api/dashboard');id('login').hidden=true;id('shell').hidden=false;render()}
function go(name,f='All'){section=name;filter=f;page=0;query='';render()}
const time=x=>String(Math.floor(x/60)).padStart(2,'0')+':'+String(x%60).padStart(2,'0');
const stamp=x=>String(x||'').replace('T',' ').slice(0,19);
function activity(){
 const list=[...data.events,...data.jobs.map(j=>({date:j.started,text:(j.source||'Mailbox')+' • '+j.stage+' • '+(j.error||((j.processed||0)+' processed, '+(j.accepted||0)+' sent'))}))];
 for(let r of data.items)for(let line of r.history)list.push({date:line.slice(0,10),text:r.broker+' · '+line.slice(10).trim(),ref:r.ref});
 return list.reverse().sort((a,b)=>b.date.localeCompare(a.date))
}
function events(max){return activity().slice(0,max).map(x=>`<div class="event"><time>${esc(stamp(x.date))}</time>${esc(x.text)} ${x.ref?btn(x.ref,'open',x.ref,'link'):''}</div>`).join('')||'<p>No activity recorded yet.</p>'}
function overview(){
 let s=data.stats,sets=[['Requests sent',s.original_requests_sent,s.brokers_known+' directory entries','Sent'],['Needs review',s.manual_reviews,'Manual checks','Needs review'],['Deletion reported',data.items.filter(r=>r.state==='done').length,'Broker responses','Deletion reported'],['Daily allowance',s.remaining_today+' / '+s.daily_cap,'Attempts left today','Settings']];
 let groups=['Waiting','Needs review','Deletion reported','No record','Draft','Other'].map((g,i)=>({g,n:data.items.filter(r=>group(r)===g).length,color:['#33998a','#efa846','#65a1e1','#a89ad4','#9aaeb0','#bb7979'][i]})).filter(x=>x.n);
 return `<div class="stats">${sets.map(([title,val,caption,cmd])=>`<button class="stat" data-c="metric" data-v="${cmd}"><span>${title}</span><strong>${val}</strong><small>${caption}</small></button>`).join('')}</div>
 <div class="grid"><div class="card"><h2>Campaign progress</h2><p>${data.items.length} requests · Each request appears once, with reviews shown first.</p>
 <div class="segment">${groups.map(x=>`<span style="flex:${x.n};background:${x.color}"></span>`).join('')}</div>
 <div class="legend">${groups.map(x=>`<button data-c="metric" data-v="${x.g}"><i class="dot" style="background:${x.color}"></i>${x.g}<b>${x.n}</b></button>`).join('')}</div></div>
 <div class="card"><div class="spread"><h2>Latest activity</h2>${btn('View all →','nav','Activity','link')}</div>${events(2)}</div></div>
 <div class="card table"><div class="spread"><h2>Needs review</h2>${btn('All requests →','nav','Requests','link')}</div>${table(data.items.filter(r=>r.review.length).slice(0,6),false)}</div>`
}
function table(rows,dir){
 let headers=dir?['Broker','Contact','Campaign','']:['Broker','Status','Sent','Due',''];
 return `<div class="line labels ${dir?'dir':''}">${headers.map(h=>'<span>'+h+'</span>').join('')}</div>`+(rows.map(r=>dir?
 `<button class="line dir" data-c="broker" data-v="${esc(r.key)}"><b>${esc(r.name)}</b><span>${r.email?'Email listed':'No email'}</span><span class="pill ${r.excluded?'warm':''}">${r.excluded?'Excluded':'Listed'}</span><span>›</span></button>`:
 `<button class="line" data-c="open" data-v="${esc(r.ref)}"><span><b>${esc(r.broker)}</b><small>${esc(r.ref)}</small></span><span><span class="pill ${r.review.length?'warm':''}">${group(r)}</span>${r.review.length?'<small>'+esc(r.review.join(', ').replaceAll('_',' '))+'</small>':''}</span><small>${esc(r.sent||'—')}</small><small>${esc(r.due||'—')}</small><span>›</span></button>`).join('')||'<div class="empty">No matching records.</div>')
}
function list(){
 const dir=section==='Directory',items=(dir?data.brokers:data.items).filter(r=>{
 if(!(r.name||r.broker).toLowerCase().includes(query.toLowerCase())&&!(r.ref||'').includes(query.toLowerCase()))return false;
 if(dir)return filter==='All'||(filter==='Excluded'?r.excluded:!r.excluded);
 return section==='Review'?r.review.length:filter==='All'||(filter==='Sent'?r.originally_sent:group(r)===filter)
 });
 page=Math.max(0,Math.min(page,Math.ceil(items.length/12)-1));
 id('list').innerHTML=table(items.slice(page*12,page*12+12),dir)+`<div class="spread"><small>${items.length?page*12+1:0}–${Math.min(page*12+12,items.length)} of ${items.length}</small><div class="flex">${page?btn('← Previous','page','-1'):''}${items.length>(page+1)*12?btn('Next →','page','1'):''}</div></div>`
}
function render(){
 let s=data.stats,j=s.last_job;
 id('mode').textContent=sample?'Interactive demo':data.preview?'Preview · Local copy':'Personal campaign';
 id('title').textContent=section==='Overview'?'Removal requests':section;
 id('nav').innerHTML=Object.entries(paths).map(([n,path])=>`<button data-c="nav" data-v="${n}" class="${section===n?'active':''}"><svg viewBox="0 0 24 24"><path d="${path}"/></svg>${n}${n==='Review'?'<i>'+s.manual_reviews+'</i>':''}</button>`).join('');
 id('banner').innerHTML=`<span class="pill ${s.delivery_paused?'warm':''}">${s.delivery_paused?'Delivery blocked':s.automatic_mode?'Sending enabled':'Sending off'}</span> &nbsp; ${sample?'Fictional examples • No live data':data.preview?'Setup mode · Sending locked':j?esc('Last job '+stamp(j.started)+' • '+j.stage):'No worker activity recorded'}`;
 id('foot').textContent=s.pending_emails+' outgoing emails queued · '+s.overdue+' overdue · Europe/London';
 if(section==='Overview')id('content').innerHTML=(data.preview&&!sample&&!data.items.length?'<div class="card actions"><h2>Set up your campaign</h2><p>Save your personal details, verify a dedicated Gmail account and refresh the directory in Settings. Run the activation command in the installation guide to start inbox monitoring. Sending stays off.</p>'+btn('Open settings','nav','Settings','primary')+'</div>':'')+overview();
 else if(section==='Activity')id('content').innerHTML='<div class="card"><h2>Recent events</h2>'+events(200)+'</div>';
 else if(section==='Automation'){id('content').innerHTML=automation();countdown()}
 else if(section==='Outbox'&&!data.profile.email)id('content').innerHTML=btn('Set up your profile first','nav','Settings');
 else if(section==='Outbox'){id('content').innerHTML='<p>Checking queue…</p>';loadPlan().catch(e=>note(e.message))}
 else if(section==='Settings')id('content').innerHTML=settings();
 else{
 const choices=section==='Directory'?['All','Listed','Excluded']:['All','Sent','Waiting','Needs review','Deletion reported','No record','Draft','Other'];
 id('content').innerHTML=`<div class="card table"><div class="spread"><input id="search" type="search" aria-label="Search" placeholder="Search name or reference" value="${esc(query)}">${section==='Review'?'Check replies before acting':`<select id="filter" aria-label="Filter">${choices.map(x=>`<option ${x===filter?'selected':''}>${x}</option>`).join('')}</select>`}</div><div id="list"></div></div>`;
 id('search').oninput=e=>{query=e.target.value;page=0;list()};if(id('filter'))id('filter').onchange=e=>{filter=e.target.value;page=0;list()};list()
 }
}
function field(key,label,val='',type='text',extra=''){return `<label>${label}<input type="${type}" name="${key}" value="${esc(val)}" ${extra}></label>`}
function settings(){
 let p=data.profile,c=data.config;
 return `<details class="card" style="padding:18px 21px;margin-bottom:16px"><summary>Account · Change password</summary>
 <form data-op="password" style="max-width:530px">
 <input type="hidden" name="username" autocomplete="username" value="admin">
 <p>Change the admin dashboard login. All devices will need to sign in again. Gmail and MCP credentials stay the same.</p>
 ${field('current','Current password','','password','autocomplete="current-password" required')}
 ${field('new','New password · 15–256 characters','','password','autocomplete="new-password" required')}
 ${field('confirm','Confirm new password','','password','autocomplete="new-password" required')}
 <div class="flex"><button class="primary" ${sample?'disabled':''}>Change password</button><button type="button" id="showPasswords">Show passwords</button></div>
 </form></details><div class="pair"><form data-op="profile" class="card"><h2>Personal details</h2><p>Only unsent letters are rewritten. Changing details creates a snapshot.</p>
 ${field('name','Full name',p.name)}${field('email','Reply-only Gmail account',p.email,'email')}${field('email2','Lookup email addresses, comma-separated',p.email2)}
 ${field('city','City',p.city)}${field('region','Region',p.region)}${field('country','Country',p.country)}
 <label>Jurisdiction<select name="place" required><option value="">Select a jurisdiction</option>${Object.entries(data.places).map(([k,v])=>`<option value="${esc(k)}" ${p.place===k?'selected':''}>${esc(v)}</option>`).join('')}</select></label>
 <button ${data.preview?'':'disabled'}>Save profile</button></form>
 <div><div class="card"><h2>Daily schedule</h2><p>Prepare at ${time(c.start)} · Limit ${c.limit}</p>${btn('Manage automation','nav','Automation')}</div>
 <form data-op="gmail" class="card" style="margin-top:16px"><h2>Gmail</h2><p>${data.connection?'Last verified '+esc(stamp(data.connection.date)):data.gmail?'Key stored • Test needed':'No key configured'}</p>
 ${data.preview?field('password','App password (leave blank to retest)','','password','autocomplete="new-password"')+'<p>Uses SMTP and IMAP login only. Stores the key on this host after success. Use HTTPS or an SSH tunnel.</p><button>Test and save</button>':btn('Check inbox','sync')}</form></div></div>
 <div class="pair"><div class="card"><h2>Snapshots</h2><p>Local records, including correspondence. Credentials are separate.</p>${btn('Create snapshot','backup')}${data.backups.map(x=>`<div class="event spread"><small>${esc(x)}</small>${data.preview?btn('Restore','restore',x):''}</div>`).join('')}</div>
 <div class="card"><h2>System</h2><p>Unlisted 0.4.0 · Read-only MCP and report key</p><code>SHA-256 · ${esc(data.fingerprint)}</code><div class="flex actions">${btn('Rotate key','rotate')}${btn('Refresh directory','refresh')}</div><p>Refreshing the registry may change brokers and draft recipients.</p></div></div>
 <div class="card"><h2>Mailbox jobs</h2>${data.jobs.length?data.jobs.map(x=>'<details><summary>'+esc(stamp(x.started)+' • '+x.stage)+'</summary><pre>'+esc(JSON.stringify(x,null,2))+'</pre></details>').join(''):'No jobs recorded in this instance.'}</div>`
}
function show(html){id('detail').innerHTML=html;if(!id('modal').open)id('modal').showModal();id('modal').scrollTop=0}
function broker(key){
 const r=data.brokers.find(x=>x.key===key);
 show(`<small>Directory</small><h2>${esc(r.name)}</h2><p>${r.excluded?'Excluded from automatic sending':'Listed in the directory'}</p>${btn(r.excluded?'Include broker':'Exclude broker','exclude',key)}<h3 style="margin-top:22px">Linked requests</h3>${data.items.filter(x=>x.key===key).map(x=>btn(x.ref,'open',x.ref)).join(' ')||'None'}`)
}
function letter(m,tag,extra=''){
 return `<details><summary>${esc(tag)}</summary><p>${esc(m.date||'')} ${esc(m.to||m.sender||'')}</p><b>${esc(m.subject)}</b><pre>${esc(m.body||'No body available')}</pre>${extra}</details>`
}
async function openRow(ref){
 let r=data.items.find(x=>x.ref===ref),d=await api('/api/action',{op:'detail',ref});
 show(`<small>${esc(ref)}</small><h2>${esc(r.broker)}</h2><p>${esc(r.state)} · Sent ${esc(r.sent||'—')} · Due ${esc(r.due||'—')}</p>
 ${r.review.length?`<p class="pill warm">${esc(r.review.join(' · ').replaceAll('_',' '))}</p><p>Review the original message. A browser opt-out alone does not confirm erasure.</p>`:''}
 <div class="flex actions">${r.review.length?btn('Close review','resolve',ref):r.resolved?btn('Reopen review','reopen',ref):''}${r.state==='form'?btn('Record form submission','form',ref):''}${btn('Broker details','broker',r.key)}</div>
 ${d.url?'<p>Registry website or policy page</p><code>'+esc(d.url)+'</code>':''}
 <h3 style="margin-top:18px">Correspondence</h3>
 ${d.sent.map(m=>letter(m,m.bounced?'Failed submission':m.imported?'Matching saved .eml copy':'Submitted letter')).join('')}
 ${d.sent.length?'':letter(d,'Current stored text • original email unavailable')}
 ${d.incoming.map(m=>letter(m,'Incoming • '+m.date)).join('')||'<p>No incoming message text stored. Check Gmail using the request reference.</p>'}
 ${d.queue.map(m=>letter(m,'Queued • '+m.label+(m.approved?' • Approved':''),m.approved?btn('Revoke approval','revoke',ref):/^(answer-|final-notice)/.test(m.label)?data.preview?'<p>Approvals are locked in preview.</p>':btn('Approve for next dispatch','approve',ref+':'+m.hash)+' '+btn('Reject reply','reject',ref+':'+m.hash,'danger'):'')).join('')}
 <h3 style="margin-top:20px">History</h3>${r.history.slice().reverse().map(h=>'<div class="event">'+esc(h)+'</div>').join('')}`)
}
const prompts={reject:'Set this reply aside without sending it?',run:'Send these emails through Gmail now?',prepare:'Create real drafts for review? Sending stays paused.',form:'Record a form you already submitted? This updates the tracking deadline. No form is submitted here.',resolve:'Close this review? This does not confirm deletion or release a sending hold.',approve:'Queue this exact reply for the next enabled dispatch?',rotate:'Replace the key? Existing MCP and report clients will stop working.',enable:'Permit real Gmail submissions at the scheduled time?',restore:'Replace local records with this snapshot? Your current records will be backed up.',refresh:'Refresh from public registries? This can change contact addresses.',profile:'Save these details and regenerate pending letters?',exclude:'Change this broker’s inclusion in future automatic sends?'};
async function change(op,vals={}){
 if(prompts[op]&&!confirm(prompts[op]))return;
 let result=await api('/api/action',{op,...vals});
 id('modal').close();
 await refresh();
 if(result.token)show('<h2>New read-only key</h2><p>Copy it now. Update your MCP clients.</p><pre>'+esc(result.token)+'</pre>');
 else note(result.message||'Updated')
}
document.addEventListener('click',e=>{
 if(e.target.id==='showPasswords'){
   const fields=e.target.form.elements,show=fields.namedItem('current').type==='password';
   for(const field of ['current','new','confirm'])fields.namedItem(field).type=show?'text':'password';
   e.target.textContent=show?'Hide passwords':'Show passwords';return
 }
 let a=e.target.closest('[data-c]');if(!a)return;
 let {c,v}=a.dataset;
 guard(async()=>{
 if(c==='dry'||c==='reviewRun')return inspectRun(c==='reviewRun');
 if(c==='run'){let [day,hash]=v.split(':');return change(c,{day,hash})}
 if(c==='reload')return refresh();
 if(c==='nav')return go(v);
 if(c==='metric')return v==='Settings'?go(v):go('Requests',v);
 if(c==='page'){page+=Number(v);return list()}
 if(c==='open')return openRow(v);
 if(c==='broker')return broker(v);
 if(c==='exclude')return change(c,{key:v,excluded:!data.brokers.find(x=>x.key===v).excluded});
 if(c==='restore')return change(c,{name:v});
 let [ref,hash]=v.split(':');return change(c,{ref,hash})
 })
});
document.addEventListener('submit',e=>{
 const form=e.target;if(form.method==='dialog'||form.getAttribute('method')==='dialog')return;
 e.preventDefault();let vals=Object.fromEntries(new FormData(form));
 guard(async()=>{if(form.id==='access'){await api('/login',vals);form.reset();await refresh()}else if(form.dataset.op==='password'){
 if(vals.new!==vals.confirm)throw Error('The new passwords do not match.');
 await api('/api/password',vals);form.reset();login();note('Password changed. Sign in with your new password.')
 }else await change(form.dataset.op,vals)})
});
id('refresh').onclick=()=>guard(refresh);
id('logout').onclick=()=>guard(async()=>{if(sample){note('Offline demo');return}await api('/logout',{});login()});
function theme(t){document.documentElement.dataset.theme=t==='system'?(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'):t;id('theme').textContent={dark:'☾ Dark',light:'☀ Light',system:'◐ System'}[t];id('theme').dataset.choice=t}
id('theme').onclick=()=>{let t={dark:'light',light:'system',system:'dark'}[id('theme').dataset.choice];theme(t);try{localStorage.setItem('appearance',t)}catch{}};
function monitor(a){
 return '<div class="flex"><span class="pill '+(a.worker?'':'warm')+'">Worker '+(a.worker?'online':'offline')+'</span><span class="pill">Gmail '+(a.listener?'listening':!a.master||!a.receive?'listener off':'disconnected')+'</span></div><p>'+esc(a.queued.join(', ')||'No jobs queued')+'</p>'
}
function automation(){
 const a=data.automation,c=data.config,s=data.stats;
 return '<div class="pair"><div class="card"><h2>Automation</h2><p>Background services · Europe/London</p><div id="signals">'+monitor(a)+'</div>'+
 (data.preview?'<p>Finish setup to activate the worker. You can still save a schedule and run a simulation.</p>':
 '<div class="event spread">Master '+btn(a.master?'Stop automation':'Resume automation',a.master?'stop':'resume')+'</div>'+
 '<div class="event spread">Inbox listener '+btn(a.receive?'Turn off':'Turn on',a.receive?'mute':'receive')+'</div>'+
 '<div class="event spread">Sending '+(s.automatic_mode?btn('Pause sending','pause','','danger'):a.master?btn('Enable sending','enable'):'Paused')+'</div>'+
 '<p>Stopping automation also disarms sending. Manual checks remain available. Every dispatch checks Gmail first.</p>')+
 '<div class="flex">'+btn('Dry run','dry')+(data.preview?'':btn('Sync inbox','sync')+(s.automatic_mode?btn('Run now','reviewRun','','primary'):''))+'</div></div>'+
 '<form class="card" data-op="schedule"><h2>Daily schedule</h2><p id="countdown"></p>'+field('limit','Daily attempt limit',c.limit,'number','min="1" max="20" required')+field('time','Prepare at · London time',time(c.start),'time','max="23:00" required')+
 '<p>Dispatch '+time(c.start+15)+' · Fallback '+time(c.start+30)+'<br>One dispatch per London day, including Run now.</p><button>Save schedule</button></form></div>'+
 '<div class="card"><div class="spread"><h2>Execution history</h2>'+btn('Reload','reload')+'</div>'+ (data.jobs.map(j=>'<details><summary>'+esc(stamp(j.started)+' · '+j.source+' · '+j.stage+' · '+(j.error||j.paused||((j.processed||0)+' processed, '+(j.accepted||0)+' sent')))+'</summary><pre>'+esc(JSON.stringify(j,null,2))+'</pre></details>').join('')||'<p>No jobs recorded yet.</p>')+'</div>'
}
function countdown(){
 if(!data||section!=='Automation')return;
 const a=data.automation,left=Math.max(0,Math.ceil((Date.parse(a.next)-Date.now())/1000));
 id('countdown').textContent=a.next?a.phase+' in '+Math.floor(left/3600)+'h '+Math.floor(left%3600/60)+'m '+left%60+'s · '+stamp(a.next):'Scheduled sending paused'
}
if(!sample){
 setInterval(countdown,1000);
 setInterval(async()=>{
  if(!data||section!=='Automation'||document.hidden||busy)return;
  const current=data;
  try{const a=await api('/api/action',{op:'health'});if(current===data&&section==='Automation'){data.automation=a;id('signals').innerHTML=monitor(a);countdown()}}
  catch{if(data&&section==='Automation')id('signals').textContent='Status unavailable. Retrying…'}
 },15000)
}
function projected(p){
 return '<h2>Tomorrow’s forecast</h2><p>Assumes today’s queue stays unchanged. New references are provisional. Replies, exclusions and deadlines can change this list.</p>'+p.tomorrow.map(m=>letter(m,m.broker+' · '+m.label,btn('Exclude broker','exclude',m.key))).join('')+(p.tomorrow.length?'':'<p>No projected messages.</p>')
}
async function loadPlan(){
 const p=sample?sample.plan:await api('/api/action',{op:'plan'});
 if(section!=='Outbox'||!data)return;
 const s=data.stats;
 id('content').innerHTML='<div class="card"><div class="spread"><h2>Current queue</h2><b>'+s.remaining_today+' / '+s.daily_cap+' attempts left</b></div><p>'+(p.dispatched?'Today’s dispatch has already run. ':'')+'Open a request to approve or reject a reply. Exclusions persist until restored in Directory.</p>'+
 (p.uncertain?'<p class="pill warm">Delivery uncertain · sending blocked</p>'+btn(p.uncertain,'open',p.uncertain):'')+
 (p.pending.map(m=>letter(m,m.broker+' · '+m.label+' · '+m.reason,btn('Review request','open',m.ref)+' '+btn(data.brokers.find(x=>x.key===m.key)?.excluded?'Include broker':'Exclude broker','exclude',m.key))).join('')||'<p>No emails queued.</p>')+
 '<div class="flex actions">'+(!data.preview&&!s.automatic_mode&&!p.dispatched&&s.remaining_today?btn('Prepare without sending','prepare'):'')+(s.automatic_mode?btn('Run now','reviewRun'):'')+btn('Reload','reload')+'</div></div>'+
 '<div class="card forecast">'+projected(p)+'</div><div class="card"><h2>Failed submissions</h2><p>'+ (p.failed.map(ref=>btn(ref,'open',ref)).join(' ')||'None recorded.')+'</p></div>'
}
async function inspectRun(send){
 const p=sample?sample.plan:await api('/api/action',{op:'plan'});
 show('<h2>'+(send?'Review live dispatch':'Dry run')+'</h2><p>'+ (send?'This uses today’s dispatch. Gmail will be checked first. A changed batch cancels the send.':'Simulation only. No Gmail access or saved drafts.')+'</p>'+
 (p.batch.map(m=>letter(m,m.to+' · '+m.label)).join('')||'<p>No eligible queued messages today.</p>')+
 (send?p.batch.length?btn('Send '+p.batch.length+' now','run',p.day+':'+p.token,'danger'):'':'<br>'+projected(p)))
}

let appearance;try{appearance=localStorage.getItem('appearance')}catch{}
theme(appearance||'system');
refresh().catch(e=>{login();if(e.message!=='Sign in')note(e.message)})
