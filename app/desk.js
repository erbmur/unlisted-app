'use strict';
const $=s=>document.querySelector(s),id=k=>$('#'+k),sample=null;
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let data,section='Overview',filter='All',page=0,query='',busy=false,timer;
const paths={'Overview':'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','Inbox':'M3 13l4-9h10l4 9v7H3z M3 13h5l2 3h4l2-3h5','Requests':'M3 5h18v14H3z M3 6l9 7 9-7','Review':'M12 3L2 21h20z M12 10v4 M12 17v.2','Outbox':'M3 11l18-8-7 18-3-8z M11 13L21 3','Automation':'M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0 M12 6v6l4 3','Directory':'M3 21V4h12v17M15 9h6v12H3M7 8h4M7 12h4M7 16h4','Analytics':'M4 20V9h3v11z M10 20V4h3v16z M16 20V12h3v8z','Activity':'M2 12h5l3-9 4 18 3-9h5','Settings':'M4 7h7m4 0h5M4 17h3m4 0h9M11 4h4v6h-4zM7 14h4v6H7z'};
const group=r=>r.review.length?'Needs review':({done:'Deletion reported',no_record:'No record',sent:'Waiting',acknowledged:'Waiting',draft:'Draft'}[r.state]||'Other');
const btn=(label,cmd,val='',cls='')=>`<button type="button" class="${cls}" data-c="${cmd}" data-v="${esc(val)}">${esc(label)}</button>`;
const note=s=>{id('notice').textContent=s;id('notice').hidden=false;clearTimeout(timer);timer=setTimeout(()=>id('notice').hidden=true,6500)};
function login(){id('modal').close();document.title='Sign in · Unlisted';id('shell').hidden=true;id('login').hidden=false;id('content').innerHTML='';id('detail').innerHTML='';data=null}
async function api(path,body){
 if(sample){if(path==='/api/dashboard')return sample;if(body?.op==='detail')return sample.details[body.ref];throw Error('This demo uses fictional records. Changes are disabled.')}
 let r=await fetch(path,body?{method:'POST',headers:{'Content-Type':'application/json','X-Desk':'1'},body:JSON.stringify(body)}:{});
 if(r.status===401)login();
 let d=await r.json();if(!r.ok)throw Error(d.error||'Request failed');return d
}
async function guard(fn){if(busy)return;busy=true;try{await fn()}catch(e){if(id('modal').open)alert(e.message);else note(e.message)}finally{busy=false}}
async function refresh(){data=await api('/api/dashboard');id('login').hidden=true;id('shell').hidden=false;render()}
function go(name,f='All'){if(name==='Inbox')inboxTab='Active';section=name;filter=f;page=0;query='';render();id('menu').setAttribute?.('aria-expanded','false');id('title').focus?.({preventScroll:true});globalThis.scrollTo?.(0,0)}
const time=x=>String(Math.floor(x/60)).padStart(2,'0')+':'+String(x%60).padStart(2,'0');
const stamp=x=>String(x||'').replace('T',' ').slice(0,19);
function activity(){
 const list=[...data.events,...data.jobs.map(j=>({date:j.started,text:(j.source||'Mailbox')+' • '+j.stage+' • '+(j.error||((j.processed||0)+' processed, '+(j.accepted||0)+' sent'))}))];
 for(let r of data.items)for(let line of r.history)list.push({date:line.slice(0,10),text:r.broker+' · '+line.slice(10).trim(),ref:r.ref});
 return list.reverse().sort((a,b)=>b.date.localeCompare(a.date))
}
function events(max){return activity().slice(0,max).map(x=>`<div class="event"><time>${esc(stamp(x.date))}</time>${esc(x.text)} ${x.ref?btn(x.ref,'open',x.ref,'link'):''}</div>`).join('')||'<p>No activity recorded yet.</p>'}
const glyph=(name)=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]||name}"/></svg>`;
const menus=[['Workspace',['Overview','Inbox','Review','Outbox']],['Campaign',['Requests','Directory','Analytics','Activity']],['Manage',['Automation','Settings']]];
const monogram=name=>`<span class="avatar" aria-hidden="true">${esc(name.trim().split(/\s+/).slice(0,2).map(x=>x.charAt(0)).join('').toUpperCase())}</span>`;
const checkPath='M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M8 12l3 3 5-6';
function overview(){
 const s=data.stats, reviews=data.items.filter(r=>r.review.length), a=data.automation;
 const metrics=[
 ['Requests sent',s.original_requests_sent,s.brokers_known+' brokers in directory','Sent','Outbox'],
 ['Needs review',s.manual_reviews,'Open review queue','Review','Review'],
 ['Deletion reported',data.items.filter(r=>r.state==='done').length,'Reported by brokers','Deletion reported',checkPath],
 ['Daily allowance',s.remaining_today+' / '+s.daily_cap,'Attempts remaining','Automation','Automation']];
 let offset=0;
 const groups=['Waiting','Needs review','Deletion reported','No record','Draft','Other'].map((g,i)=>{
  const n=data.items.filter(r=>group(r)===g).length, start=offset;
  offset+=n*100/(data.items.length||1);
  return {g,n,start,end:offset,color:['#608bec','#edaa45','#24b496','#a18cea','#9eb1bf','#cf7282'][i]}
 }).filter(x=>x.n);
 const ring=groups.length?'conic-gradient('+groups.map(x=>x.color+' '+x.start+'% '+x.end+'%').join(',')+')':'var(--rule)';
 return `<div class="stats">${metrics.map(([label,val,hint,cmd,icon])=>`<button class="stat" data-c="${['Review','Automation'].includes(cmd)?'nav':'metric'}" data-v="${cmd}"><span><i>${glyph(icon)}</i>${label}</span><strong>${val}</strong><small>${hint}</small></button>`).join('')}</div>
 ${attention()}<div class="board">
 <section class="card"><div class="spread"><h2>Campaign progress</h2>${btn('Analytics →','nav','Analytics','link')}</div>
 <div class="distribution"><div class="ring" style="background:${ring}"><div><strong>${data.items.length}</strong>Requests</div></div>
 <div class="legend">${groups.map(x=>`<button data-c="metric" data-v="${x.g}"><i class="dot" style="background:${x.color}"></i>${x.g}<b>${x.n}</b></button>`).join('')||'<p>No requests yet.</p>'}</div></div></section>
 <section class="card"><div class="spread"><h2>Needs review</h2>${btn('View all →','nav','Review','link')}</div>
 ${reviews.slice(0,4).map(r=>`<button class="queueRow" data-c="open" data-v="${esc(r.ref)}">${monogram(r.broker)}<span>${esc(r.broker)}<small>${esc(r.ref)}</small></span><span class="pill warm">${esc(advice(r)[0])}</span>›</button>`).join('')||'<div class="empty">'+glyph(checkPath)+' No requests need review.</div>'}</section>
 <section class="card"><div class="spread"><h2>Latest activity</h2>${btn('View all →','nav','Activity','link')}</div>${events(4)}</section>
 <section class="card"><div class="spread"><h2>Mail delivery</h2>${btn('Automation →','nav','Automation','link')}</div>
 ${monitor(a)}
 <div class="event spread">Daily dispatch · London<b>${time(data.config.start+15)}</b></div>
 <div class="event spread">Queued emails${btn(s.pending_emails+' in Outbox →','nav','Outbox','link')}</div>
 <div class="event spread">Overdue requests<b>${s.overdue}</b></div></section></div>`
}
const panels={};
function panelSet(scope,entries){
 const selected=entries.some(([k])=>k===panels[scope])?panels[scope]:entries[0][0];
 return `<div class="subnav" role="group" aria-label="${scope} sections">${entries.map(([key,label])=>`<button type="button" data-scope="${scope}" data-panel="${key}" aria-pressed="${key===selected}">${label}</button>`).join('')}</div>`+
 entries.map(([key,label,html])=>`<section aria-label="${label}" data-pane="${scope}-${key}" ${key===selected?'':'hidden'}>${html}</section>`).join('')
}
function switchPane(scope,key){
 panels[scope]=key;
 document.querySelectorAll('[data-scope="'+scope+'"]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.panel===key)));
 document.querySelectorAll('[data-pane^="'+scope+'-"]').forEach(p=>p.hidden=p.dataset.pane!==scope+'-'+key)
}
function followup(r,name){
 const today=data.analytics.today;
 if(name==='External steps')return !!r.externalStep&&!r.stepRecorded;
 if(!r.sent||!['sent','acknowledged'].includes(r.state))return false;
 if(name==='No reply recorded')return r.state==='sent'&&!r.first&&!r.thread.count&&!r.review.length&&!r.held;
 if(!r.due)return false;
 if(name==='Overdue')return r.due<today;
 return name==='Due within 7 days'&&r.due>=today&&dayAt(r.due)-dayAt(today)<=604800000
}
const followNames=['External steps','Overdue','Due within 7 days','No reply recorded'];
function attention(){
 return `<section class="card attention"><div class="spread"><h2>Follow-up</h2>${btn('Calendar →','nav','Analytics','link')}</div>
 <div class="followGrid">${followNames.map(name=>btn('<b>'+data.items.filter(r=>followup(r,name)).length+'</b> '+name,'follow',name)).join('')}</div>
 <small>Lists can overlap. Deadlines use London dates. No reply recorded excludes requests on hold.</small></section>`
}
function audit(m){
 const x=m.decision;
 if(!x)return '';
 return `<details class="audit"><summary>Why Unlisted took this action</summary>
 <p>${esc(x.reason)}</p>
 <dl><dt>Processing at arrival</dt><dd>${esc(x.mode)}</dd>
 <dt>Python result</dt><dd>${esc(x.original)} → ${esc(x.result)}</dd>
 <dt>Request at arrival</dt><dd>${esc(x.before)} → ${esc(x.after)}</dd>
 <dt>Sender authentication</dt><dd>${x.trust?esc(x.trust):x.sender?'Passed':'Not confirmed'}</dd>
 <dt>Original thread</dt><dd>${x.thread?'Matched':'Not matched'}</dd>
 <dt>Request reference</dt><dd>${esc(x.reference)}</dd></dl></details>`
}
function currentDecision(d,r){
 const latest=d.incoming.at(-1);
 const why=latest?.decision;
 const step=r.externalStep;
 const detected=d.senderCheck?.classification;
 if(!latest&&!d.holds?.length&&!step&&!d.analysis)return '';
 return `<section class="decision">
 ${['done','no_record'].includes(detected)&&!['done','no_record'].includes(r.state)?'<b>Python detected · '+esc(outcomeNames[detected])+'</b><p>Still open. Check the sender and outcome under Actions.</p>':''}
 ${step?`<div class="spread"><b>${step==='verified'?'Check verification':'Check form'} · ${r.stepRecorded?'Recorded':'Needs checking'}</b>${btn('View actions →','steps','','link')}</div>
 <p>Verify the sender and destination independently. Unlisted never follows confirmation links or submits forms.</p>`:''}
 ${r.linkContext&&!why?.reason?.startsWith(r.linkContext.reason)?'<p>'+esc(r.linkContext.reason)+'</p>':''}
 ${why?'<b>At arrival · '+esc(why.mode)+(why.trust?' · '+esc(why.trust):'')+'</b><p>'+esc(why.reason)+'</p>':latest?'<p>No saved decision for this message. Check the original and history.</p>':''}
 ${d.aiFinal?'<p>'+esc(d.aiFinal)+'</p>':d.aiReceipt?'<p>Python accepted an authenticated high-confidence AI receipt label. The deadline was kept.</p>':d.analysis?'<p>AI analysis is shown below. Its label alone does not settle this request.</p>':''}
 ${d.holds?.length?'<p>Current flags · '+esc(d.holds.join(', ').replaceAll('_',' '))+'</p>':''}
 </section>`
}
const refusalInstructions={
 'Location restriction':'Ask whether they searched for matching records despite the location restriction. If they hold none, ask them to confirm. Do not assert jurisdiction.',
 'Legal retention':'Ask which categories they must retain, the stated basis and retention period, and whether they can erase the rest.',
 'Other refusal':'Ask for the specific reason for declining and the available alternative for removal or suppression. Keep it brief and neutral.'
};

function table(rows,dir){
 let headers=dir?['Broker','Contact','Campaign','']:['Broker','Status','Sent','Due',''];
 return `<div class="line labels ${dir?'dir':''}">${headers.map(h=>'<span>'+h+'</span>').join('')}</div>`+(rows.map(r=>dir?
 `<button class="line dir" data-c="broker" data-v="${esc(r.key)}"><span class="identity">${monogram(r.name)}<b>${esc(r.name)}</b></span><span>${r.email?'Email listed':'No email'}</span><span class="pill ${r.excluded?'warm':''}">${r.excluded?'Excluded':'Listed'}</span><span>›</span></button>`:
 `<button class="line" data-c="open" data-v="${esc(r.ref)}"><span class="identity">${monogram(r.broker)}<span><b>${esc(r.broker)}</b><small>${esc(r.ref)}</small></span></span><span><span class="pill ${r.review.length?'warm':''}">${group(r)}</span>${r.review.length?'<small>'+esc(r.review.join(', ').replaceAll('_',' '))+'</small>':''}</span><small>${esc(r.sent||'—')}</small><small>${esc(r.due||'—')}</small><span>›</span></button>`).join('')||'<div class="empty">No matching records.</div>')
}
function list(){
 const dir=section==='Directory',items=(dir?data.brokers:data.items).filter(r=>{
 if(!(r.name||r.broker).toLowerCase().includes(query.toLowerCase())&&!(r.ref||'').includes(query.toLowerCase()))return false;
 if(!dir&&followNames.includes(filter))return followup(r,filter);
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
 document.title=section+' · Unlisted';
 const counts={Inbox:data.items.filter(r=>r.thread.unread&&inTab(r,'Active')).length,Review:s.manual_reviews,Outbox:s.pending_emails};
 id('nav').innerHTML=menus.map(([label,items])=>'<div class="navLabel">'+label+'</div>'+items.map(n=>
  `<button data-c="nav" data-v="${n}" ${section===n?'aria-current="page" class="active"':''}>${glyph(n)}${n}${counts[n]?'<i>'+counts[n]+'</i>':''}</button>`).join('')).join('');
 id('banner').innerHTML=`<button data-c="nav" data-v="Automation" class="state ${s.delivery_paused?'warm':s.automatic_mode?'live':''}">${s.delivery_paused?'Delivery blocked':s.automatic_mode?'Sending enabled':'Sending off'}</button><span>${sample?'Fictional examples · No live data':data.preview?'Setup mode · Sending locked':j?esc('Last job '+stamp(j.started)+' · '+j.stage):'No worker activity recorded'}</span>`;
 if(data.updates?.available)id("banner").innerHTML+=" "+btn("Update available · v"+esc(data.updates.latest),"updates");
 id('foot').textContent=s.pending_emails+' outgoing emails queued · '+s.overdue+' overdue · Europe/London';
 if(section==='Overview')id('content').innerHTML=(data.preview&&!sample&&!data.items.length?'<div class="card actions"><h2>Set up your campaign</h2><p>Save your personal details, verify a dedicated Gmail account and refresh the directory in Settings. Run the activation command in the installation guide to start inbox monitoring. Sending stays off.</p>'+btn('Open settings','nav','Settings','primary')+'</div>':'')+overview();
 else if(section==='Inbox'||section==='Review')mailbox();
 else if(section==='Analytics')id('content').innerHTML=analytics();
 else if(section==='Activity')id('content').innerHTML='<div class="card"><h2>Recent events</h2>'+events(200)+'</div>';
 else if(section==='Automation'){id('content').innerHTML=automation();countdown()}
 else if(section==='Outbox'&&!data.profile.email)id('content').innerHTML=btn('Set up your profile first','nav','Settings');
 else if(section==='Outbox'){id('content').innerHTML='<p>Checking queue…</p>';loadPlan().catch(e=>note(e.message))}
 else if(section==='Settings')id('content').innerHTML=settings();
 else{
 const choices=section==='Directory'?['All','Listed','Excluded']:['All','Sent','Waiting','Needs review','Deletion reported','No record','Draft','Other',...followNames];
 id('content').innerHTML=`<div class="card table"><div class="spread"><input id="search" type="search" aria-label="Search" placeholder="Search name or reference" value="${esc(query)}">${section==='Review'?'Check replies before acting':`<select id="filter" aria-label="Filter">${choices.map(x=>`<option ${x===filter?'selected':''}>${x}</option>`).join('')}</select>`}</div><div id="list"></div></div>`;
 id('search').oninput=e=>{query=e.target.value;page=0;list()};if(id('filter'))id('filter').onchange=e=>{filter=e.target.value;page=0;list()};list()
 }
}
function field(key,label,val='',type='text',extra=''){return `<label>${label}<input type="${type}" name="${key}" value="${esc(val)}" ${extra}></label>`}
function savedModels(){
 return {default:{...data.ai,name:'Default'},...data.ai?.pool}
}
function routeText(task){
 const models=savedModels(),row=data.ai?.routes?.[task]||{primary:'default'};
 const describe=k=>models[k].model+' at '+models[k].endpoint;
 return describe(row.primary)+(row.fallback?' → fallback '+describe(row.fallback):'')+(row.local?' · local only':'')
}
function destinations(task){
 const rules=data.ai?.routes;
 let text=routeText(task);
 if(rules&&task!=='draft'){
  if(rules[task].local&&!rules.draft.local)text+=' · separate drafting disabled for this local task';
  else if(['primary','fallback','local'].some(k=>rules[task][k]!==rules.draft[k]))text+=' · if a reply is needed, draft with '+routeText('draft')
 }
 return text
}
function routeChoice(task){
 if(!data.ai?.routes)return '<small>'+esc(data.ai?.endpoint)+'</small>';
 return `<label>Task<select id="taskChoice">${Object.entries(data.routingTasks).filter(([k])=>k!=='rewrite').map(([k,name])=>`<option value="${esc(k)}" ${task===k?'selected':''}>${esc(name)}</option>`).join('')}</select></label><p id="taskDestination">${esc(destinations(task))}</p>`
}
function routeBadge(x){
 return x?x.profile+' · '+x.model+(x.fallback?' (fallback)':''):''
}
function routingPanel(){
 const c=data.ai;
 if(!c?.model||!data.routingTasks)return '';
 const models=Object.entries(savedModels());
 const pick=(val,none)=> (none?'<option value="">None</option>':'')+models.map(([k,p])=>`<option value="${esc(k)}" ${val===k?'selected':''}>${esc(p.name+' · '+p.model)}</option>`).join('');
 return `<div class="card" id="routing"><div class="spread"><h2>AI routing</h2><span class="pill">${models.length} saved</span></div>
 <p>Use the AI provider tab to save more models. Each test uses fictional text for compatible gateways or checks local availability for Ollama.</p>
 ${models.map(([k,p])=>`<div class="event"><div class="spread"><b>${esc(p.name)} · ${esc(p.model)}</b><div class="flex">${btn('Test','aiCheckSaved',k)}${k==='default'?'':btn('Remove','aiRemove',k)}</div></div><small>${p.provider==='openai'?'OpenAI compatible':'Ollama'} · ${esc(p.endpoint)}</small></div>`).join('')}
 <p id="routeStatus" role="status"></p>
 <p>Local only requires native Ollama for both choices. A temporary outage or rate limit permits one fallback. Without a fallback, the task stops. Use trusted servers.</p>
 <p>Background analysis picks one task from the message wording. Each task has its own privacy settings. A separate drafting model may also receive the excerpt when a reply is useful. Local-only tasks skip that step unless drafting is also local only.</p>
 ${Object.entries(data.routingTasks).map(([task,title])=>{
 const r=c.routes?.[task]||{primary:'default'};
 return `<div class="event" data-route="${esc(task)}"><div class="spread"><b>${esc(title)}</b><label><input type="checkbox" class="localOnly" ${r.local?'checked':''}> Local only</label></div>
 <div class="pair"><label>Primary<select class="primaryModel">${pick(r.primary,false)}</select></label><label>Fallback<select class="backupModel">${pick(r.fallback,true)}</select></label></div></div>`
 }).join('')}
 <div class="event"><h3>Final outcome verification</h3>
 <label>Independent verifier<select id="finalVerifier">${pick(c.finalVerifier,true)}</select></label>
 <p>None keeps AI-assisted closure off. Choosing a verifier enables it for new, authenticated first replies with Automatic inbox analysis and Autonomous processing.</p>
 <p>Python checks exact quotes. A high-confidence no-record statement can close after one model. Medium-confidence no-record and all deletion claims need a second model to agree with high confidence. Choose a different model ID from the classifier.</p>
 <p>The verifier can receive the same redacted excerpt, including ambiguous links in final replies. With Automatic AI and Autonomous processing, two high-confidence matching opinions can close a request after Python verifies the outcome and optional or informational link. Local-only tasks block external verification. No fallback or mail is sent by this check.</p></div>
 <div class="actions">${btn('Save routing','routeSave','','primary')}</div>
 <details><summary>Model usage</summary><p>Counts of campaign calls, excluding connection tests. Fallback calls also count towards success or failure. Refresh for new activity.</p>
 ${(data.aiUsage||[]).slice().reverse().map(x=>`<div class="event"><b>${esc(x.task)} · ${esc(x.name)} · ${esc(x.model)}</b><p>${x.success} succeeded · ${x.failed} failed · ${x.fallback} fallback</p><small>Last call · ${esc(stamp(x.last))}</small></div>`).join('')||'<p>No calls recorded yet.</p>'}</details></div>`
}
async function routeAction(c,v){
 const destination=data.ai;
 if(c==='aiCheckSaved'){
  const el=id('routeStatus');el.textContent='Checking connection…';
  try{el.textContent=(await api('/api/action',{op:c,id:v,destination})).message}catch(e){el.textContent=e.message}
  return
 }
 if(c==='aiAdd'){
  const form=id('aiSettings'),vals=connectionValues(Object.fromEntries(new FormData(form)));
  if(!form.reportValidity())return;
  if(!vals.name.trim())throw Error('Give this model a name first.');
  await change(c,{...vals,destination});
 }else if(c==='aiRemove'){
  if(!confirm('Remove this model and its saved connection?'))return;
  await change(c,{id:v,destination})
 }else{
  const routes={};
  for(const el of document.querySelectorAll('[data-route]')){
   const primary=el.querySelector('.primaryModel').value,fallback=el.querySelector('.backupModel').value,local=el.querySelector('.localOnly').checked;
   if(local&&[primary,fallback].some(k=>k&&savedModels()[k].provider==='openai'))throw Error('Choose native Ollama for local-only tasks.');
   if(primary===fallback)throw Error('Choose a different fallback or None.');
   routes[el.dataset.route]={primary,fallback,local}
  }
  if(!confirm('Use these models for future tasks? Selected fallback providers can receive the same excerpts. Background analysis uses these routes without preview when enabled. Saving resets pending analyses.'))return;
  await change(c,{routes,destination,finalVerifier:id('finalVerifier').value})
 }
 if(c==='aiAdd'&&id('routing'))switchPane('Settings','routes');
 id('routing')?.scrollIntoView({block:'start'})
}
document.addEventListener('change',e=>{
 if(e.target.id==='taskChoice')id('taskDestination').textContent=destinations(e.target.value)
});
function aiSettings(){
 const c=data.ai||{},compatible=c.provider==='openai';
 return `<form class="card" data-op="aiSave" id="aiSettings" autocomplete="off">
 <div class="spread"><h2>AI provider</h2><span class="pill">${c.model?esc(c.mode||'manual'):'Off'}</span></div>
 <p>${c.model?'Active · '+esc(c.model)+' at '+esc(c.endpoint):'Choose a provider for inbox analysis and Outbox rewrites.'} The default handles unassigned tasks. Save additional models below, then assign tasks in AI routing.</p>
 <div class="pair"><label>Provider<select name="provider"><option value="ollama">Ollama · local</option><option value="openai" ${compatible?'selected':''}>OpenAI compatible · Open WebUI and others</option></select></label>
 ${field('endpoint','API base URL',c.endpoint||'','url','required placeholder="'+(compatible?'https://your-webui/api':'http://spark:11434')+'"')}</div>
 <div id="compatibleFields" ${compatible?'':'hidden'}>
 <p>Use <code>https://your-webui/api</code> for Open WebUI, or a gateway URL ending in <code>/v1</code>. Unlisted appends <code>/models</code> and <code>/chat/completions</code>.</p>
 <label>API key (optional)<input name="apiKey" type="password" autocomplete="new-password" maxlength="4096" placeholder="API key only, without Bearer"></label>
 <small id="savedKey">${c.hasKey?'Key saved for this address. Leave blank to reuse.':'Use an API key issued by the selected service.'}</small>
 <label ${c.hasKey?'':'hidden'}><input type="checkbox" name="clearKey"> Remove saved key and connect without authentication</label>
 <p class="guidance">Use a trusted model without tools. A local gateway can forward excerpts to cloud services. Providers may retain prompts and charge for usage. HTTP exposes keys and text on the network. Use HTTPS for the dashboard and provider.</p>
 <p>Testing and saving each run one fictional chat. No campaign text is used.</p>
 </div>
 <div class="pair"><div>${field('model','Model ID',c.model||'','text','required list="localModels" placeholder="Choose or type the exact model ID"')}
 <datalist id="localModels"></datalist><select id="modelPick" aria-label="Available models" hidden></select></div>
 <div class="flex actions">${btn('Find models','aiModels')}${btn('Test connection','aiTest')}</div></div>
 <p id="modelStatus" role="status">Use the address reachable from both containers.</p>
 ${c.model?`<div class="event"><b>Additional model</b><p>Enter the provider and model above. Give the connection a name to save it without replacing your default. Saving reloads Settings.</p>${field('name','Model nickname','','text','maxlength="60" placeholder="e.g. Spark Qwen"')}<div class="actions">${btn('Save as additional model','aiAdd')}</div></div>`:''}
 <label>Inbox analysis<select name="mode">${['manual','assisted','automatic'].map((k,i)=>`<option value="${k}" ${c.mode===k?'selected':''}>${['Manual · analyse on demand','Assisted · suggest labels','Automatic · apply routine labels'][i]}</option>`).join('')}</select></label>
 <p>Manual lets you review each excerpt. Assisted and Automatic send ambiguous new replies after sync. Redaction can miss personal details. Automatic can apply high-confidence receipt and progress labels. Campaign decisions and outgoing permissions are separate. Saving cancels pending analyses.</p>
 <label>Style instructions (optional)<textarea name="instructions" maxlength="600" rows="2" placeholder="Use two short sentences.">${esc(c.instructions)}</textarea></label>
 <label><input type="checkbox" name="notify" ${c.notify?'checked':''}> Notify me after background analysis (counts only, via Notifications)</label>
 <div class="flex"><button class="primary">${c.model?'Update default':'Verify and enable'}</button>${c.model?btn('Disable AI','aiOff'):''}</div></form>`
}
function connectionValues(vals){
 vals.routingId=data.ai?.routingId;
 if(vals.provider==='openai'){
  vals.connection=data.ai?.connection;
  if(vals.clearKey&&vals.apiKey)throw Error('Enter a replacement key or choose to remove it.');
 }else{delete vals.apiKey;delete vals.clearKey}
 return vals
}
async function findModels(op){
 const status=id('modelStatus'),form=id('aiSettings');
 const fields=()=>connectionValues(Object.fromEntries(new FormData(form)));
 const vals=fields();
 if(!form.elements.endpoint.reportValidity()||(op==='aiTest'&&!form.elements.model.reportValidity()))return;
 status.textContent=op==='aiTest'?'Testing connection…':'Finding models…';
 try{
  const result=await api('/api/action',{op,provider:vals.provider,endpoint:vals.endpoint,apiKey:vals.apiKey,clearKey:vals.clearKey,connection:vals.connection,model:vals.model});
  if(!form.isConnected||JSON.stringify(fields())!==JSON.stringify(vals))return;
  if(op==='aiTest'){status.textContent=result.message;return}
  const models=result.models;
  id('localModels').innerHTML=models.map(m=>'<option value="'+esc(m)+'"></option>').join('');
  status.textContent=models.length?models.length+' models found. Select one or type an ID.':'No models found.';
  const pick=id('modelPick');
  pick.innerHTML='<option value="">Choose a model…</option>'+models.map(m=>'<option value="'+esc(m)+'">'+esc(m)+'</option>').join('');
  pick.hidden=!models.length;
  pick.onchange=()=>{if(pick.value)form.elements.model.value=pick.value};
  if(models.length)pick.focus()
 }catch(e){status.textContent=e.message}
}
document.addEventListener('change',e=>{
 if(e.target.form?.id!=='aiSettings'||e.target.name!=='provider')return;
 const f=e.target.form.elements,compat=e.target.value==='openai';
 id('compatibleFields').hidden=!compat;
 f.endpoint.placeholder=compat?'https://your-webui/api':'http://spark:11434';
 f.endpoint.value=f.model.value=f.apiKey.value='';f.clearKey.checked=false;f.mode.value='manual';
 f.endpoint.dispatchEvent(new Event('input',{bubbles:true}))
});
const aiName=k=>({location_refusal:'Location restriction',legal_retention:'Legal retention',redirect:'Address change',acknowledgement:'Receipt acknowledged',processing:'Processing',form:'Form requested',identity_check:'Identity check',advertising_opt_out:'Advertising opt-out',deletion_claim:'Erasure claimed',no_record:'No record claimed',refusal:'Refusal',suspicious:'Suspicious',unclear:'Unclear'}[k]||'Unclear');
const aiFormat=t=>esc(t).replace(/\*\*([^*\n]+)\*\*/g,'<strong>$1</strong>').replace(/^[-*] /gm,'• ').replace(/\n/g,'<br>');
function interpretation(a,ref){
 if(!a)return '';
 if(a.status==='failed')return '<p>Background analysis failed. Check the AI connection and retry manually.</p>';
 const receipt=['acknowledgement','processing'].includes(a.category)&&data.items.find(row=>row.ref===ref)?.state==='sent'&&!data.preview;
 const row=data.items.find(x=>x.ref===ref);
 const finalKind=({no_record:'no_record',deletion_claim:'done'})[a.category];
 const available=!data.preview&&!sample&&!a.settled&&row?.review?.length===1&&row.review[0]==='unclear'&&['sent','acknowledged'].includes(row.state);
 const finalActions=available&&finalKind&&a.status!=='dismissed'?closeChoice('closeLabel',a.id,finalKind,ref):'';
 const actions=a.settled?'':(receipt?btn('Verify and acknowledge','aiReceipt',ref,'primary'):'')+(a.status==='dismissed'?btn('Accept label only','aiAccept',ref):
   (a.status==='suggested'?btn('Accept label only','aiAccept',ref,'primary'):'')+btn('Dismiss','aiDismiss',ref));
 return `<div class="guidance" data-analysis="${esc(a.id)}">
 <b>${sample?'Fictional example':'AI'} · ${esc(aiName(a.category))}</b>
 <small>${esc(a.confidence)} confidence (model estimate) · ${esc(a.status)} · ${esc(a.origin)} · ${esc(routeBadge(a.route)||a.model)} ${esc(stamp(a.date))}</small>
 ${a.check?'<p><b>Outcome check</b> · '+esc(a.check)+'</p>':''}
 ${a.evidence?'<p>Model quote · '+esc(a.evidence)+'</p>':''}
 ${a.confirmation?'<p>Independent check · '+esc(a.confirmation.model)+' · '+esc(a.confirmation.evidence)+'</p>':''}
 ${a.route?.draftRoute?'<small>Draft · '+esc(routeBadge(a.route.draftRoute))+'</small>':''}
 ${a.route?.draftSkipped?'<p>Draft skipped due to routing restrictions or an unavailable drafting model.</p>':''}
 <details ${a.status==='dismissed'?'':'open'}><summary>Model interpretation</summary>
 <p>${aiFormat(a.summary)}</p><b>Suggested next step</b><p>${aiFormat(a.next_step)}</p>
 <p>Verify the original and sender. A label alone does not confirm deletion. Check the request status above.</p>
 ${a.status==='accepted'?'<p>Inbox label accepted. This did not change the request outcome.</p>':''}
 ${finalActions?'<p>Check the full original first. Accepting a label alone keeps this request open.</p>':''}
 ${sample?'':'<div class="flex">'+finalActions+(available?btn('Request second opinion','opinionPreview',ref):'')+actions+'</div>'}
 ${a.reply.trim()?`<label>Suggested reply<textarea id="aiDraft" maxlength="3000" rows="5">${esc(a.reply)}</textarea></label>
 <p>Check the Outbox for duplicates. Saving keeps your edit in local backups. Outbox has separate sending approvals.</p>
 ${sample||!data.ai?.model?'':btn('Save local draft','aiKeep',ref)}`:'<p>No reply suggested.</p>'}
 </details></div>`
}
function aiPanel(d,ref){
 const saved=d.suggestion,c=data.ai;
 let panel=opinionPanel(d.opinion,ref,!data.preview&&d.review?.includes('unclear')&&['sent','acknowledged'].includes(d.state));
 if(!data.preview&&d.opinion?.manual)panel+=btn('Review original and decide','manualLink',ref);
 if(!data.preview&&c?.finalVerifier&&d.senderCheck?.link?.purpose==='conflict'&&!d.analysis&&['sent','acknowledged'].includes(d.state))panel+=btn('Request second opinion','opinionPreview',ref);
 panel+=saved?`<div class="guidance"><b>Saved local draft · ${esc(stamp(saved.date))}</b>
 <p>${d.stale?'New mail arrived. Review this older draft before using it.':'Check Outbox for eligibility and approval status.'}</p>
 <textarea id="approvedText" readonly rows="6" aria-label="Saved reply">${esc(saved.text)}</textarea>
 <div class="flex actions">${btn('Select text','aiSelect')}${btn('Discard draft','aiDiscard',ref)}</div></div>`:'';
 panel+=`<div id="savedAnalysis" data-last="${esc(d.analysis?.id)}">${interpretation(d.analysis,ref)}</div>`;
 if(!c?.model)return panel+'<div class="guidance"><b>AI is off</b><p>Connect an AI provider to review a saved or pasted reply.</p>'+btn('Open AI settings','aiSettings')+'</div>';
 const paste=!d.excerpt?.trim();
 return panel+`<details class="guidance" id="aiPanel" ${paste?'open':''}><summary>${d.analysis?'Reanalyse':'Review with AI'} · ${c.routes?'Task routing':esc(c.model)}</summary>
 ${paste?`<p>Search Gmail for <code>${esc(ref)}</code>. Paste only the broker’s reply below. Pasted text stays out of your campaign history.</p>
 <label>Reply from Gmail<textarea id="aiPaste" rows="5" maxlength="4000" placeholder="Paste the reply body without headers, signatures or quoted messages"></textarea></label>
 <div class="flex actions">${btn('Preview redacted text','aiPreview',ref)}<small>Up to 4,000 characters · No AI call yet</small></div>`:''}
 <div id="aiReview" ${paste?'hidden':''}>
 <p>Check the excerpt for personal information and remove quoted text. Redaction is approximate. This service may forward text to other providers or retain prompts. Results replace the previous analysis in local storage, including for pasted replies.</p>
 ${routeChoice(d.aiTask||"inbox")}<label>Text to send<textarea rows="6" id="aiExcerpt" maxlength="4000">${esc(d.excerpt||'')}</textarea></label>
 <div class="flex actions">${btn(sample?'Show example':'Analyse excerpt','aiAnalyse',ref,'primary')}<small>Up to 4,000 characters</small></div>
 <div id="aiResult" aria-live="polite"></div></div></details>`
}
async function analyseReply(ref){
 const result=id('aiResult'), input=id('aiExcerpt'), excerpt=input.value.trim();
 if(!excerpt)throw Error('Enter the text to analyse.');
 result.textContent='Waiting for the model…';
 input.readOnly=true;
 try{
  const a=sample?{category:'advertising_opt_out',confidence:'high',status:'suggested',origin:'demo',model:'Example',summary:'The sender points to advertising preferences without confirming erasure.',next_step:'Check the official privacy page and ask for a separate erasure response.',reply:'Thank you for your response. Could you confirm whether my erasure request has been processed separately from the advertising opt-out?'}:
    await api('/api/action',{op:'aiAnalyse',ref,task:id('taskChoice')?.value,previous:id('savedAnalysis').dataset.last||null,revision:openedRevision,excerpt,destination:data.ai});
  if(!result.isConnected||!id('modal').open||input.value.trim()!==excerpt||id('aiReview').hidden)return;
  id('savedAnalysis').textContent='';
  id('savedAnalysis').dataset.last=a.id||'';
  result.innerHTML=interpretation(a,ref);
  const row=data.items.find(r=>r.ref===ref);
  if(row&&!sample){row.aiLabel=a;if(['Inbox','Review'].includes(section))mailRows()}
 }catch(e){result.textContent=e.message}finally{input.readOnly=false}
}
document.addEventListener('input',e=>{
 if(e.target.id==='aiPaste'){
  id('aiReview').hidden=true;id('aiExcerpt').value='';id('aiResult').textContent='';
 }
 if(e.target.id==='aiExcerpt')id('aiResult').textContent='';
 if(e.target.form?.id==='aiSettings'&&['endpoint','apiKey','clearKey'].includes(e.target.name)){
  if(e.target.name==='endpoint'){
   const f=e.target.form.elements;
   const same=f.endpoint.value.trim().replace(/\/+$/,'')===data.ai?.endpoint;
   f.apiKey.value='';f.clearKey.checked=false;
   id('savedKey').textContent=same&&data.ai?.hasKey?'Key saved for this address. Leave blank to reuse.':'A saved key cannot be reused at a different address.';
   if(!same)f.mode.value='manual';
  }
  id('localModels').innerHTML='';id('modelPick').hidden=true;id('modelStatus').textContent='Find models at the new address.'
 }
});
let calMonth='', calDate='', windowDays=30;
const isoDay=d=>d.toISOString().slice(0,10);
const dayAt=s=>new Date(s+'T00:00:00Z');
function trend(a){
 const series=[['sent','Requests sent','#33998a'],['first','First replies','#659ae0'],['reported','Deletions reported','#df9b36']];
 const end=dayAt(a.today), oldest=data.items.reduce((d,r)=>r.sent&&r.sent<d?r.sent:d,a.today);
 const days=windowDays||Math.round((end-dayAt(oldest))/86400000)+1;
 const width=Math.max(1,Math.ceil(days/14)), start=+end-(days-1)*86400000;
 const bins=Array.from({length:Math.ceil(days/width)},(_,i)=>({from:isoDay(new Date(start+i*width*86400000)),to:isoDay(new Date(Math.min(+end,start+((i+1)*width-1)*86400000))),counts:[0,0,0]}));
 for(const r of data.items)series.forEach(([key],i)=>{
   if(r[key]){const bin=bins[Math.floor((dayAt(r[key])-start)/86400000/width)];if(bin&&r[key]<=a.today)bin.counts[i]++}
 });
 const peak=Math.max(1,...bins.flatMap(b=>b.counts));
 const legend=series.map(([,name,color],i)=>`<span><i class="dot" style="background:${color}"></i> ${name} <b>${bins.reduce((sum,b)=>sum+b.counts[i],0)}</b></span>`).join('');
 return `<div class="card"><div class="spread"><h2>Campaign history</h2><div class="flex">${[7,30,90,0].map(n=>btn(n?n+'d':'All','period',String(n),windowDays===n?'primary':'')).join('')}</div></div>
 <div class="flex actions">${legend}</div><div class="plotScroll"><div class="plot" style="min-width:${bins.length*53}px">${bins.map(b=>{
 const desc=b.from+' – '+b.to+' · '+series.map(([,name],i)=>name+' '+b.counts[i]).join(' · ');
 return `<div class="bucket" tabindex="0" aria-label="${desc}" title="${desc}"><div>${series.map(([,name,color],i)=>`<i style="height:${100*b.counts[i]/peak}%;background:${color}"><b>${b.counts[i]||''}</b></i>`).join('')}</div><small>${b.from.slice(5)}</small></div>`
 }).join('')}</div></div><small>${bins[0].from} – ${a.today} · ${width===1?'Daily':width+'-day groups'} · UTC tracker dates. Counts each request once per series.</small></div>`
}
function calendar(a){
 const pending=data.items.filter(r=>r.due).sort((x,y)=>x.due.localeCompare(y.due));
 if(!calMonth)calMonth=(pending[0]?.due||a.today).slice(0,7);
 const first=dayAt(calMonth+'-01'), start=(first.getUTCDay()+6)%7;
 const month=first.toLocaleDateString('en-GB',{month:'long',year:'numeric',timeZone:'UTC'});
 const list=pending.filter(r=>r.due.startsWith(calDate||calMonth));
 let cells=['Mo','Tu','We','Th','Fr','Sa','Su'].map(d=>'<small>'+d+'</small>').join('')+'<span></span>'.repeat(start);
 for(let d=new Date(first);isoDay(d).startsWith(calMonth);d.setUTCDate(d.getUTCDate()+1)){
  const k=isoDay(d), n=pending.filter(r=>r.due===k).length;
  cells+=`<button type="button" data-c="deadline" data-v="${k}" aria-label="${k}, ${n} due" aria-pressed="${k===calDate}" class="${n?(k<a.today?'late':'due'):''}" ${n?'':'disabled'}>${d.getUTCDate()}${n?'<b>'+n+'</b>':''}</button>`
 }
 return `<div class="pair"><div class="card"><div class="spread"><h2>Deadlines</h2>${btn('Today','month','0')}</div><div class="spread actions">${btn('←','month','-1')}<b>${month}</b>${btn('→','month','1')}</div><div class="calendar">${cells}</div><p>Choose a highlighted day to see its requests. Amber marks overdue dates.</p></div>
 <div class="card"><div class="spread"><h2>${calDate||month} · ${list.length} due</h2>${calDate?btn('Show month','deadline',''):''}</div><div class="agenda">${list.map(r=>`<button class="spread" data-c="open" data-v="${esc(r.ref)}"><b>${esc(r.broker)}</b><small>${r.due<a.today?'Overdue · ':''}${esc(r.due)}</small></button>`).join('')||'<p>No outstanding deadlines in this period.</p>'}</div></div></div>`
}
function analytics(){
 const a=data.analytics, rate=n=>a.contacted?+(100*n/a.contacted).toFixed(1)+'%':'—';
 const metrics=[['Brokers contacted',a.contacted,'Distinct broker records'],['Response rate',rate(a.responded),a.responded+' with a matched reply'],['Deletion rate',rate(a.deleted),a.deleted+' reported deletion'],['No record',rate(a.missing),a.missing+' reported no match']];
 return `<div class="spread"><span>Outcomes across contacted brokers</span>${btn('Export CSV','csv','','primary')}</div>
 <div class="stats">${metrics.map(([label,value,detail])=>`<div class="stat"><span>${label}</span><strong>${value}</strong><small>${detail}</small></div>`).join('')}</div>
 ${trend(a)}
 <div class="pair"><div class="card"><h2>Time to first reply</h2><p class="measure">${a.samples?a.average+' days average · '+a.median+' median':'No dated replies yet'}</p><small>${a.samples} requests · Includes acknowledgements. Excludes unverified matches, delays and bounces.</small></div>
 <div class="card"><h2>First contact forecast</h2><p class="measure">${!data.profile.email?'Set up a profile first':a.runs?a.runs+' sending days · '+a.finish:'No eligible brokers left'}</p><small>${a.remaining} estimated email contacts left at ${data.config.limit} per day. Assumes daily sending with no holds or follow-ups. ${data.stats.automatic_mode?'':'Sending is off.'}</small></div></div>
 ${calendar(a)}<small>Rates use distinct brokers. Repeat requests can produce overlapping outcomes. Deletions are broker reports. Missing reply dates are omitted from timing and history.</small>`
}
function csvText(){
 const quote=v=>{let s=String(v??'').replace(/[\r\n\t]/g,' ');if(/^\s*[=+@-]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'};
 return [['Broker','Reference','Status','Sent','First reply','Days to reply','Deletion reported','Due','Review'],...data.items.map(r=>[r.broker,r.ref,r.state,r.sent,r.first,r.days,r.reported,r.due,r.review.join(' | ')])].map(row=>row.map(quote).join(',')).join('\r\n')
}
function downloadCSV(){
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob(['\ufeff',csvText()],{type:'text/csv;charset=utf-8'}));
 link.download='unlisted-'+data.analytics.today+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000)
}
function releases(){
 const u=data.updates||{current:'0.24.1'};
 return `<div class="card"><div class="spread"><h2>Software updates</h2><span class="pill">Installed v${esc(u.current)}</span></div>
 <p>${u.failed?'Check failed. Try again later. ':''}${u.available?'Update available · v'+esc(u.latest):u.latest&&!u.failed?'Up to date':!u.checked?'No checks yet':''} ${u.checked?' · '+esc(stamp(u.checked)):''}</p>
 <div class="flex">${btn('Check now','checkRelease')}${btn(u.automatic?'Disable daily checks':'Enable daily checks','watchRelease',u.automatic?'off':'on')}<a style="color:var(--accent)" href="https://github.com/erbmur/unlisted-app/releases/latest" target="_blank" rel="noreferrer">View release ↗</a></div>
 <p>Checks contact GitHub without campaign data. Daily checks need the worker. Available updates appear on the dashboard. Installation stays manual.</p></div>`
}
function notifications(){
 const n=data.notifications||{provider:'off',at:'08:00',daily:true,review:true,failure:true};
 const check=(key,label)=>`<label><input style="width:auto" type="checkbox" name="${key}" ${n[key]?'checked':''}> ${label}</label>`;
 return `<form class="card" data-op="notifications" autocomplete="off">
 <div class="spread"><h2>Notifications</h2><span class="pill">${n.provider==='off'?'Off':esc(n.provider)}</span></div>
 <p>Send counts and alerts through the mail worker. Names, addresses and message text stay here. Pausing all automation stops notifications.</p>
 <div class="pair"><div>
 <label>Destination<select name="provider">${Object.entries({off:'Off · remove destination',gotify:'Gotify',ntfy:'ntfy',webhook:'JSON webhook'}).map(([k,v])=>`<option value="${k}" ${n.provider===k?'selected':''}>${v}</option>`).join('')}</select></label>
 ${field('url','Notification URL',n.url||'','url','autocomplete="off" spellcheck="false" placeholder="http:// or https://"')}
 ${field('secret','App or bearer token','','password','autocomplete="new-password"')}
 <p>Use a Gotify base URL and app token, an ntfy topic URL or a webhook URL. Tokens are optional for ntfy and webhooks. Leave the token blank to keep it for the same URL and provider. Re-enter it if either changes.</p><p>HTTP sends alerts and tokens unencrypted. Use HTTPS on untrusted networks.</p>
 </div><div>
 ${check('review','New manual reviews')}${check('failure','Delivery and Gmail failures')}${check('daily','Previous day’s summary')}
 ${field('at','Summary time · London',n.at,'time','required')}
 <p>Last attempt · ${esc(n.status||'None recorded')}</p>
 <div class="flex"><button class="primary">Save notifications</button>${n.provider!=='off'?btn('Test saved destination','testAlert'):''}</div>
 </div></div></form>`
}
function settings(){
 let p=data.profile,c=data.config;
 const account=`<details class="card"><summary>Account · Change password</summary>
 <form data-op="password" style="max-width:530px">
 <input type="hidden" name="username" autocomplete="username" value="admin">
 <p>Change the admin dashboard login. All devices will need to sign in again. Gmail and MCP credentials stay the same.</p>
 ${field('current','Current password','','password','autocomplete="current-password" required')}
 ${field('new','New password · 15–256 characters','','password','autocomplete="new-password" required')}
 ${field('confirm','Confirm new password','','password','autocomplete="new-password" required')}
 <div class="flex"><button class="primary" ${sample?'disabled':''}>Change password</button><button type="button" id="showPasswords">Show passwords</button></div>
 </form></details>`;
 const profile=`<div class="pair"><form data-op="profile" class="card"><h2>Personal details</h2><p>Only unsent letters are rewritten. Changing details creates a snapshot.</p>
 ${field('name','Full name',p.name)}${field('email','Reply-only Gmail account',p.email,'email')}${field('email2','Lookup email addresses, comma-separated',p.email2)}
 ${field('city','City',p.city)}${field('region','Region',p.region)}${field('country','Country',p.country)}
 <label>Jurisdiction<select name="place" required><option value="">Select a jurisdiction</option>${Object.entries(data.places).map(([k,v])=>`<option value="${esc(k)}" ${p.place===k?'selected':''}>${esc(v)}</option>`).join('')}</select></label>
 <button ${data.preview?'':'disabled'}>Save profile</button></form>
 <div><div class="card"><h2>Daily schedule</h2><p>Prepare at ${time(c.start)} · Limit ${c.limit}</p>${btn('Manage automation','schedule')}</div>
 <form data-op="gmail" class="card" style="margin-top:16px"><h2>Gmail</h2><p>${data.connection?'Last verified '+esc(stamp(data.connection.date)):data.gmail?'Key stored • Test needed':'No key configured'}</p>
 ${data.preview?field('password','App password (leave blank to retest)','','password','autocomplete="new-password"')+'<p>Uses SMTP and IMAP login only. Stores the key on this host after success. Use HTTPS or an SSH tunnel.</p><button>Test and save</button>':btn('Check inbox','sync')}</form></div></div>
 `;
 const system=`<div class="pair"><div class="card"><h2>Snapshots</h2><p>Local records, including correspondence. Credentials are separate.</p>${btn('Create snapshot','backup')}${data.backups.map(x=>`<div class="event spread"><small>${esc(x)}</small>${data.preview?btn('Restore','restore',x):''}</div>`).join('')}</div>
 <div class="card"><h2>System</h2><p>Unlisted 0.24.1 · Read-only MCP and report key</p><code>SHA-256 · ${esc(data.fingerprint)}</code><div class="flex actions">${btn('Rotate key','rotate')}${btn('Refresh directory','refresh')}</div><p>Refreshing the registry may change brokers and draft recipients.</p></div></div>
 <div class="card"><h2>Mailbox jobs</h2>${data.jobs.length?data.jobs.map(x=>'<details><summary>'+esc(stamp(x.started)+' • '+x.stage)+'</summary><pre>'+esc(JSON.stringify(x,null,2))+'</pre></details>').join(''):'No jobs recorded in this instance.'}</div>`;
 return panelSet('Settings',[
  ['profile','Profile & Gmail',profile+account],
  ['models','AI provider',aiSettings()],
  ['routes','AI routing',routingPanel()||'<div class="card"><h2>AI routing</h2><p>Save a default connection before assigning models to tasks.</p>'+btn('Set up AI provider','aiSettings')+'</div>'],
  ['alerts','Notifications',notifications()],
  ['system','System & backups',releases()+system]
 ])
}
function show(html){id('detail').innerHTML=html;if(!id('modal').open)id('modal').showModal();id('modal').scrollTop=0}
function contactPanel(key,info,d=null,ref=''){
 if(!info||sample)return '';
 const suggested=d?.suggestedContact||'',target=suggested||info.active;
 const canQueue=d&&['draft','sent','acknowledged'].includes(d.state)&&d.sent.some(m=>m.label==='request'&&!m.bounced);
 return `<details class="event" id="contacts" data-key="${esc(key)}" data-stamp="${esc(info.stamp)}" data-ref="${esc(ref)}" ${suggested||d?.review?.includes('redirect')?'open':''}>
 <summary>Contact management${info.custom?' · Custom address':''}</summary>
 <p>Registry email · ${esc(info.registry||'None listed')}<br>Active email · ${esc(info.active||'None listed')}</p>
 ${suggested?'<p>Suggested from the latest reply · <b>'+esc(suggested)+'</b></p>':''}
 <p>Verify the address on the broker’s website. A saved address applies to pending and future mail and survives directory refreshes.</p>
 <label>Custom email<input type="email" id="contactEmail" autocomplete="off" maxlength="254" value="${esc(target||'')}"></label>
 ${data.preview?'Contact changes are locked in preview.':'<div class="flex actions">'+btn('Save address','contact','save')+
 (canQueue?btn('Save and requeue','contact','requeue'):'')+
 (info.custom?btn('Restore registry address','contact','restore'):'')+'</div>'}
 ${canQueue?'<p>Requeue keeps the original letter and reference for the next eligible dispatch. Check Outbox after saving.</p>':''}
 </details>`
}
function broker(key){
 const r=data.brokers.find(x=>x.key===key);
 show(`<small>Directory</small><h2>${esc(r.name)}</h2><p>${r.excluded?'Excluded from automatic sending':'Listed in the directory'}</p>${btn(r.excluded?'Include broker':'Exclude broker','exclude',key)}${contactPanel(key,r.contact)}<h3 style="margin-top:22px">Linked requests</h3>${data.items.filter(x=>x.key===key).map(x=>btn(x.ref,'open',x.ref)).join(' ')||'None'}`)
}
function editButton(m){
 return !sample&&!data.preview&&/^(answer-.+|final-notice|ai-reply)$/.test(m.label)?btn('Edit reply','editReply',m.ref+':'+m.label)+' ':''
}
let editing=null;
async function editReply(value){
 const [ref,label]=value.split(':');
 let draft=await api('/api/action',{op:'editRead',ref,label});
 if(draft.approved){
  if(!confirm('Revoke approval now so the old reply cannot be dispatched while you edit? Closing the editor will leave it unapproved.'))return;
  draft=await api('/api/action',{op:'editRevoke',ref,label,revision:draft.revision});
  await refresh()
 }
 editing=draft;
 const ai=data.ai?.endpoint;
 show(`<small>OUTBOX · ${esc(ref)}</small><h2>Edit reply</h2>
 <p>To <strong>${esc(draft.to)}</strong></p>
 ${draft.kind?`<div class="guidance"><b>${esc(draft.kind)}</b><p>${draft.body===draft.suggested?'This draft already uses the suggested wording.':'Compare the suggested wording before replacing the body.'}</p>
 <details><summary>Suggested response</summary><pre>${esc(draft.suggested)}</pre>${btn('Use suggested response','editSuggested')}</details></div>`:''}
 <label>Subject<input id="editSubject" maxlength="300" value="${esc(draft.subject)}"></label>
 <small>Keep ${esc(ref)} in the subject so replies can be matched.</small>
 <label>Message<textarea id="editBody" rows="12" maxlength="${label==='ai-reply'?3000:6000}">${esc(draft.body)}</textarea></label>
 <div class="flex actions">${btn('Restore original','editOriginal')}${ai?btn('Rewrite with AI','editPreview'):''}</div>
 ${ai?`<section id="rewriteReview" hidden><h3>Review before sharing</h3>
 <p>Only the text below and your instructions go to ${esc(routeText("rewrite"))}. This service may forward text to a cloud provider. Redaction can miss details. Remove anything private.</p>
 <label>Recent correspondence and draft<textarea id="editExcerpt" rows="8" maxlength="8500"></textarea></label>
 <label>Instructions (optional)<textarea id="editInstructions" rows="2" maxlength="600" placeholder="Keep it polite and ask whether they hold any records."></textarea></label>
 ${btn('Generate suggestion','editGenerate')}<p id="editStatus" role="status"></p>
 <div id="rewriteResult" hidden><pre id="rewriteText"></pre>${btn('Use this wording','editUse')}</div></section>`:'<p>Connect an AI provider in Settings to enable rewriting.</p>'}
 <p>Saving retains earlier wording in private history. You must approve the saved reply separately.</p>
 <div class="flex actions">${btn('Save draft','editSave','','primary')}${btn('Cancel','editCancel')}</div>`)
 id('modal').scrollTop=0
}
async function editAction(c){
 const x=editing;
 if(!x)return;
 const body=id('editBody'),subject=id('editSubject'),base={ref:x.ref,label:x.label,revision:x.revision};
 if(c==='editCancel'){id('modal').close();return}
 if(c==='editSave'){
  await change('editSave',{...base,subject:subject.value,body:body.value});
  if(x.label!=='ai-reply'){await openRow(x.ref);const link=id('detail').querySelector('[data-c=approve]');if(link){link.closest('details').open=true;link.scrollIntoView({block:'nearest'})}}
  return
 }
 if(c==='editPreview'){
  const text=body.value;
  const result=await api('/api/action',{op:'editPreview',...base,body:text});
  if(!body.isConnected||body.value!==text)return;
  id('editExcerpt').value=result.excerpt;
  if(!id('editInstructions').value&&refusalInstructions[x.kind])id('editInstructions').value=refusalInstructions[x.kind];
  id('rewriteReview').hidden=false;id('rewriteResult').hidden=true;
  id('editExcerpt').focus();return
 }
 if(c==='editGenerate'){
  id('editStatus').textContent='Rewriting…';id('rewriteResult').hidden=true;
  try{
   const result=await api('/api/action',{op:'editRewrite',...base,destination:data.ai,excerpt:id('editExcerpt').value,instructions:id('editInstructions').value});
   if(!body.isConnected||!id('modal').open)return;
   id('rewriteText').textContent=result.body;id('rewriteResult').hidden=false;
   id('editStatus').textContent=routeBadge(result.route)+' · Check the wording and add your signature if needed. Your draft is unchanged.';
   id('rewriteResult').scrollIntoView({block:'nearest'})
  }finally{if(body.isConnected&&id('rewriteResult').hidden)id('editStatus').textContent='Draft unchanged.'}
  return
 }
 if(c==='editOriginal'){subject.value=x.original.subject;body.value=x.original.body}
 else if(c==='editSuggested')body.value=x.suggested;
 else if(c==='editUse')body.value=id('rewriteText').textContent;
 if(id('rewriteReview'))id('rewriteReview').hidden=true;
 body.focus()
}

function letter(m,tag,extra=''){
 return `<details><summary>${esc(tag)}</summary><p>${esc(m.date||'')} ${esc(m.to||m.sender||'')}</p><b>${esc(m.subject)}</b><pre>${esc(m.body||'No body available')}</pre>${extra}</details>`
}
let openedRevision='';
function advice(r){
 if(r.review.includes('new_reply_after_completion'))return ['Review','New reply after completion. Housekeeping is blocked until you check it. Closing the review keeps the previous outcome.'];
 const flags=r.review;
 if(flags.includes('uncertain_delivery'))return ['Delivery uncertain','Check the exact reference in Gmail Sent before retrying. Delivery is blocked.'];
 if(r.linkContext&&r.linkContext.purpose!=='required')return ['Review',r.linkContext.reason];
 if(r.externalStep==='verified'&&!r.stepRecorded)return ['Check verification','Check the original message and verify the sender independently. Record completed steps under Actions.'];
 if(flags.includes('unconfirmed')||flags.includes('stranger'))return ['Verify sender','The match could not be confirmed. Compare the sender and reference in Gmail before acting.'];
 if(flags.includes('bounced')||r.state==='bounced')return ['Delivery failed','Check the original delivery report and the broker’s current contact details.'];
 if(flags.includes('id_wall')||r.state==='id_wall')return ['Identity check','Review the identification request independently before providing documents.'];
 if(r.state==='form'||flags.includes('use_form'))return ['Check form','Check what the form actually covers. An advertising opt-out alone does not confirm erasure. Only record a form you submitted.'];
 if(flags.some(x=>/^(answer-|final-notice)/.test(x)))return ['Review draft','Check the recipient and exact text in the outbox before approving a reply.'];
 if(flags.includes('redirected')||flags.includes('redirect'))return ['Check address','Verify the new contact independently. Redirected requests are held for review.'];
 return ['Review','Check the original message and request history. Closing a review does not confirm deletion.'];
}
let inboxTab='Active';
const inTab=(r,t)=>r.thread.count&&(t==='All'||(t==='Action required'?r.review.length:t==='Completed'?(!r.review.length&&['done','no_record'].includes(r.state)):(r.review.length||!['done','no_record'].includes(r.state))));
function opinionPanel(x,ref,canClose){
 if(!x)return '';
 return `<div class="guidance"><b>Independent review · original reply</b>
 ${x.votes.map(v=>`<p>${esc(v.model)} · ${esc(aiName(v.category))} · ${esc(v.confidence)}${v.action?' · Link '+esc(v.action):''}</p><small>${v.matched?esc(v.evidence):'No matching quote'}</small>`).join('')}
 <p>${esc(x.reason)}</p>${x.kind&&canClose?closeChoice('closeOpinion',x.id,x.kind,ref):''}</div>`
}
function closeChoice(op,key,kind,ref){
 return `<span data-kind="${esc(kind)}" data-key="${esc(key)}">${btn('Accept and close — '+outcomeNames[kind],op,ref,'primary')}</span>`
}
async function manualLink(ref){
 const d=await api('/api/action',{op:'detail',ref});
 const kind=d.opinion?.manual,m=d.incoming.at(-1);
 if(!kind||!m||data.preview||d.queue.length||!['sent','acknowledged'].includes(d.state))return openRow(ref);
 openedRevision=d.revision;
 const broker=data.items.find(x=>x.ref===ref)?.broker||ref;
 show(`<small>${esc(ref)}</small><h2>${esc(broker)}</h2>
 <p>${esc(d.opinion.reason)}</p>
 <div class="conversation"><details class="incoming" open><summary>Original reply</summary>
 <p>${esc(m.sender)}</p><b>${esc(m.subject)}</b><pre>${esc(m.body)}</pre></details></div>
 <p>Only record this outcome if the sender and full message confirm it and no action is required. This stops reminders and normal mailbox housekeeping applies.</p>
 <div class="flex"><button type="button" data-c="outcome" data-v="${esc(kind)}" data-ref="${esc(ref)}" data-check="${esc(d.check)}" data-domain="">Manually record · ${esc(outcomeNames[kind])}</button>
 ${btn('Keep open','open',ref)}</div>`)
}
function showReprocess({rows,reviews=[]},focusAI=false){
 const list=reviews.filter(x=>!x.blocked.length);
 const manual=reviews.filter(x=>x.opinion?.manual);
 show(`<h2>${focusAI?'Reanalyse outstanding reviews':'Reprocess existing conversations'}</h2>
 <p>${reviews.length} outstanding · ${rows.length} eligible for confirmation · ${list.length} eligible for independent review</p>
 <p>Python uses saved evidence locally. Select outcomes to close or choose replies for a separate AI check. Nothing is selected by default.</p>
 ${rows.length?'<h3>Ready for your confirmation</h3>':''}
 ${rows.map(x=>`<div class="event spread"><label><input type="checkbox" name="settle" value="${esc(x.token)}"> ${esc(x.broker)} · ${esc(outcomeNames[x.kind])} · ${['consensus','link'].includes(x.basis)?esc(x.reason):x.basis==='explicit'?'Explicit no-record statement':x.basis==='corroborated'?'DKIM and thread matched':'Follow-up after refusal'}</label>${btn(x.ref,'open',x.ref,'link')}</div>`).join('')}
 ${rows.length?'<p>Existing mailbox housekeeping applies to closed requests. No mail will be sent.</p>'+btn('Apply selected outcomes','reprocessApply','','primary'):'<p>No outcomes ready to apply.</p>'}
 ${manual.length?'<h3>Manual decisions</h3><p>Check the original before recording an outcome. A new AI review is optional.</p>'+manual.map(x=>'<div class="event spread"><b>'+esc(x.broker)+'</b>'+btn('Review original and decide','manualLink',x.ref)+'</div>').join(''):''}
 <h3>Outstanding reviews</h3>
 ${list.length?'<p>Tick up to 20 replies below. Preview the redacted text and both destinations before sending it to your models.</p>':''}
 ${reviews.map(x=>`<div class="event"><div class="spread"><b>${esc(x.broker)}</b>${btn(x.ref,'open',x.ref,'link')}</div>
 <p>Python · ${esc(outcomeNames[x.python]||x.python)}${x.label?' · AI · '+esc(aiName(x.label))+' ('+esc(x.origin)+')':''}</p>
 <p>${x.reasons.length?esc(x.reasons.join(' · ')):'Eligible for local confirmation above.'}</p>
 ${x.opinion?'<p>Independent review · '+esc(x.opinion.reason)+'</p>':''}
 ${x.blocked.length?'<small>AI check unavailable · '+esc(x.blocked.filter(t=>!x.reasons.includes(t)).join(' · ')||'See reasons above')+'</small>':'<label><input type="checkbox" name="opine" value="'+esc(x.ref)+'"> Include in independent review</label>'}</div>`).join('')||'<p>No outstanding reviews.</p>'}
 ${list.length?btn('Preview selected replies','opinionPreview','','primary'):''}`)
}
async function previewOpinions(refs){
 if(!refs.length||refs.length>20)throw Error('Select between 1 and 20 replies.');
 const rows=[];
 for(const ref of refs)rows.push(await api('/api/action',{op:'reviewExcerpt',ref}));
 show(`<h2>Independent review</h2><p>Both models receive the same excerpt from the saved original. Edits and pasted text are excluded. Redaction can miss private information. Check each excerpt before continuing.</p>
 ${rows.map(x=>`<div class="event" data-review="${esc(x.ref)}" data-token="${esc(x.token)}"><b>${esc(x.broker)}</b><p>${x.models.map(esc).join('<br>')}</p><pre>${esc(x.excerpt)}</pre><div role="status"></div></div>`).join('')}
 <p>Replaces prior independent opinions. Existing labels stay unchanged. No closure or email.</p>
 ${btn('Run independent review','opinionRun','','primary')} ${btn('Cancel','reprocessPreview')}`)
}
async function runOpinions(button){
 button.disabled=true;
 const modal=id('modal');
 for(const row of id('detail').querySelectorAll('[data-review]')){
  if(!modal.open||!row.isConnected)break;
  const ref=row.dataset.review,output=row.querySelector('[role=status]');
  output.textContent='Checking the original reply…';
  try{
   const result=await api('/api/action',{op:'reviewRun',ref,token:row.dataset.token});
   output.innerHTML=opinionPanel(result,ref,false)+btn('Open request','open',ref)
  }catch(e){output.textContent=e.message}
 }
 if(button.isConnected){button.textContent='Review finished';button.nextElementSibling.textContent='Back to reviews'}
}
function mailbox(){
 const inbox=section==='Inbox';
 const choices=inbox?['All','Unread','Needs review','AI suggestions','AI labelled','AI failed']:['All','Check verification','Check form','Verify sender','Delivery failed','Delivery uncertain','Review draft','Identity check','Check address','Review','Review cleared'];
 const label=inbox?'Matched conversations':'Manual reviews';
 const help=inbox?'Up to ten incoming messages per request. Read status is local to Unlisted. Dates show when messages were saved.':'Open a request to check the evidence and add a private note. Clearing a review does not close a request.';
 id('content').innerHTML='<div class="card table mail"><div class="spread"><div><h2>'+label+'</h2><p>'+help+'</p></div>'+
 (!data.preview?'<div class="flex">'+btn('Reprocess existing conversations','reprocessPreview')+btn('Reanalyse outstanding reviews','reviewAI')+(inbox?btn('Sync inbox','sync','','primary'):'')+'</div>':'')+'</div>'+
 (inbox?'<div class="flex buckets">'+['Active','Action required','Completed','All'].map(t=>btn(t+' · '+data.items.filter(r=>inTab(r,t)).length,'bucket',t,t===inboxTab?'primary':'')).join('')+'</div>':'')+'<div class="spread"><input type="search" id="search" aria-label="Search conversations" placeholder="Broker, reference, sender or subject" value="'+esc(query)+'"><select id="filter" aria-label="Filter conversations">'+choices.map(x=>'<option '+(x===filter?'selected':'')+'>'+esc(x)+'</option>').join('')+'</select></div><div id="list"></div></div>';
 id('search').oninput=e=>{query=e.target.value;page=0;mailRows()};
 id('filter').onchange=e=>{filter=e.target.value;page=0;mailRows()};
 mailRows()
}
function mailRows(){
 const inbox=section==='Inbox';
 const rows=data.items.filter(r=>{
  const t=r.thread;
  if(![r.broker,r.ref,t.sender,t.subject].join(' ').toLowerCase().includes(query.toLowerCase().trim()))return false;
  if(inbox&&!inTab(r,inboxTab))return false;
  if(inbox&&filter.startsWith('AI '))return t.count&&({'AI suggestions':['suggested'],'AI labelled':['automatic','accepted'],'AI failed':['failed']}[filter]||[]).includes(r.aiLabel?.status);
  if(inbox)return t.count&&(filter==='All'||(filter==='Unread'?t.unread:r.review.length));
  return filter==='Review cleared'?r.resolved:r.review.length&&(filter==='All'||filter===advice(r)[0])
 }).sort((a,b)=>b.thread.last.localeCompare(a.thread.last)||a.broker.localeCompare(b.broker));
 page=Math.max(0,Math.min(page,Math.ceil(rows.length/12)-1));
 id('list').innerHTML=(rows.slice(page*12,page*12+12).map(r=>{
  const t=r.thread,action=r.review.length?advice(r)[0]:r.state==='acknowledged'?'Acknowledged · Waiting':group(r);
  return '<button type="button" class="thread" data-c="open" data-v="'+esc(r.ref)+'"><span class="identity">'+monogram(r.broker)+'<span><b>'+esc(r.broker)+'</b><small>'+esc(r.ref)+(t.notes?' · '+t.notes+(t.notes===1?' note':' notes'):'')+'</small></span></span>'+
   '<span><span class="subject">'+esc(t.count?t.subject||'No subject':'No saved message')+'</span><small>'+esc(t.count?t.sender:'Check Gmail using the reference')+'</small></span>'+
   '<span><span class="pill '+(r.review.length?'warm':'')+'">'+esc(action)+'</span>'+(r.held&&['sent','acknowledged'].includes(r.state)?'<small>Reminder held</small>':'')+'<small>'+esc(stamp(t.last))+'</small>'+(r.aiLabel&&r.aiLabel.status!=='dismissed'?'<small>AI · '+(r.aiLabel.status==='failed'?'Analysis failed':esc(aiName(r.aiLabel.category))+' · '+esc(r.aiLabel.status))+'</small>':'')+'</span>'+
   '<span>'+(t.unread?'<span class="pill">'+t.unread+' unread</span>':'›')+'</span></button>'
 }).join('')||'<div class="empty">'+(query||filter!=='All'?'No matching conversations.':inbox?'No stored replies yet. Older requests may have history only.':'No outstanding reviews.')+'</div>')+
 '<div class="spread"><small>'+rows.length+' conversations · Page '+(page+1)+'</small><div class="flex">'+(page?btn('← Previous','page','-1'):'')+(rows.length>(page+1)*12?btn('Next →','page','1'):'')+'</div></div>'
}
function timeline(d,r){
 const all=[...d.sent.map(m=>({...m,fromBroker:false})),...d.incoming.map(m=>({...m,fromBroker:true}))];
 const when=m=>m.recorded_at||m.date||r.sent||'';
 all.sort((a,b)=>when(b).localeCompare(when(a))||Number(b.fromBroker)-Number(a.fromBroker));
 const newest=all.find(m=>m.fromBroker);
 return '<div class="conversation">'+all.map(m=>{
  const label=m.fromBroker?'Incoming'+(m.kind?' · '+m.kind.replaceAll('_',' '):''):m.bounced?'Failed submission':m.imported?'Saved draft copy':'Submitted to Gmail';
  return '<details class="'+(m.fromBroker?'incoming':'outgoing')+'" '+(m===newest?'open':'')+'><summary>'+esc(label)+'<small>'+esc(stamp(when(m)))+'</small></summary><p>'+esc(m.fromBroker?m.sender:m.to)+'</p><b>'+esc(m.subject)+'</b><pre>'+esc(m.body||'No text available')+'</pre>'+audit(m)+(m.truncated?'<p>Excerpt only. Read the full message in Gmail.</p>':'')+'</details>'
 }).join('')+'</div>'+(!d.sent.length?letter(d,'Stored request text · original email unavailable'):'')+(!newest?'<p>No incoming message text stored. Check Gmail using the request reference.</p>':'')
}
const outcomeNames={done:'Deletion reported',no_record:'No records held',received:'Acknowledgement received',waiting:'Awaiting further response',ignore:'Ignore response',replay:'Trust this reply and reprocess',remember:'Trust domain and reprocess',forget:'Forget domain'};
const stepNames={verified:'Email verified',submitted:'Form submitted'};
function stepPanel(d,r,blocked){
 if(r.state==='form'&&!blocked)return '<div class="card"><h3>Form requested</h3><p>Check that the form covers removal. Only record it after submission. This updates the tracking deadline.</p>'+btn('Record form submission','form',r.ref,'primary')+'</div>';
 const steps=d.steps||{}, active=r.sent&&['sent','acknowledged'].includes(r.state);
 if(!active&&!Object.keys(steps).length)return '';
 const editable=!data.preview&&!blocked;
 const missing=Object.keys(stepNames).filter(k=>!steps[k]);
 return `<div class="card"><h3>Steps you completed</h3>
 <p>Record a successful email confirmation or a submitted removal form, even from another inbox. These private records leave the request status, deadline and reminders unchanged.</p>
 ${Object.entries(stepNames).filter(([k])=>steps[k]).map(([k,name])=>`<div class="event"><b>${name}</b><small>Recorded ${esc(stamp(steps[k].date))} · London</small>
 ${steps[k].ticket?'Broker ID · <code>'+esc(steps[k].ticket)+'</code>':''}
 ${editable?btn('Undo record','undoStep',k):''}</div>`).join('')}
 ${active&&missing.length&&editable?`<label>Broker request ID (optional)<input id="stepTicket" maxlength="64" autocomplete="off" placeholder="ID only, never a link or verification code"></label>
 <div class="flex actions">${missing.map(k=>btn(stepNames[k],'recordStep',k)).join('')}</div>`:''}
 </div>`
}
function outcomePanel(d,r,blocked){
 const x=d.senderCheck;
 if(!x)return '';
 const latest=d.incoming.at(-1), e=x.evidence||{}, a=e.authentication;
 const closed=['done','no_record','draft','bounced'].includes(r.state);
 const waiting=['sent','acknowledged'].includes(r.state);
 const action=(choice,domain='')=>`<button type="button" data-c="outcome" data-v="${choice}" data-ref="${esc(r.ref)}" data-check="${esc(d.check)}" data-domain="${esc(domain)}">${esc(outcomeNames[choice])}${choice==='forget'?' · '+esc(domain):''}</button>`;
 const label=outcomeNames[x.classification]||x.classification.replaceAll('_',' ');
 return `<div class="guidance"><b>Sender and outcome</b>
 ${latest?`<p>Python reads the latest saved reply as <strong>${esc(label)}</strong>${latest.ignored?' · Ignored':''}.</p>
 <small>Sender · ${esc(x.domain||'Unknown')} · Registered email · ${esc(x.registered||'Unknown')}</small>
 <p>Request reference · ${x.reference?'Matches':'Missing or conflicting'}<br>Original subject · ${x.subject?'Matches':'Different or unavailable'}<br>Website or policy domain · ${x.website?'Matches':'No match'}${x.approved?' · Previously approved':''}</p>
 ${a?`<small>In-Reply-To · ${e.thread?'Matches':'No match'}<br>SPF · ${esc(a.spf)} · DKIM · ${esc(a.dkim)} · DMARC · ${e.dmarc_absent?'Not reported':esc(a.dmarc)}<br>DKIM domain · ${e.dkim_domain?esc(e.dkim_domain)+' (matches)':e.dkim_domain===undefined?'Not saved':'Match unconfirmed'}<br>DMARC alignment · ${e.aligned?'Passed':'Unverified'}${latest.corroborated?'<br>Accepted using DKIM and original thread':''}</small>`:'<p>Authentication and thread headers were not saved. Verify the sender in Gmail.</p>'}
 ${latest.verified_alternate?'<p>Alternate sender checks passed. Python applied the outcome.</p>':''}`:'<p>No saved reply. Check Gmail before recording an outcome.</p>'}
 ${!data.preview&&!blocked&&!closed&&r.sent?`
 ${x.canReplay&&(waiting||x.classification!=='received')?`<p>Check the sender and full reply first. Reprocessing applies the Python result above.</p><div class="flex">${action('replay')}${x.remember?action('remember',x.domain):''}</div>`:''}
 <details><summary>Record outcome manually</summary><p>Record what the broker reported. Closing a request sets aside its queued mail. Acknowledgement keeps the deadline and can release a single receipt hold. Verify the sender and request first.</p>
 <div class="flex">${action('done')}${action('no_record')}${waiting?action('received')+action('waiting'):''}${latest&&!latest.ignored?action('ignore'):''}</div></details>`:''}
 ${data.preview?'':x.domains.map(k=>action('forget',k)).join('')}</div>`
}
async function openRow(ref){
 const row=data.items.find(x=>x.ref===ref),d=await api('/api/action',{op:'detail',ref});
 const r={...row,...d,sent:row.sent};
 openedRevision=d.revision||'';
 const [title,tip]=advice(r),unread=d.incoming.some(m=>!m.read_local);
 const blocked=r.review.includes('uncertain_delivery');
 const queued=d.queue.map(m=>{
  const actions=m.approved?btn('Revoke approval','revoke',ref):/^(answer-|final-notice)/.test(m.label)?data.preview?'<p>Approvals are locked in preview.</p>':btn('Approve for next dispatch','approve',ref+':'+m.hash)+' '+btn('Reject reply','reject',ref+':'+m.hash,'danger'):'';
  return letter(m,'Queued · '+m.label+(m.approved?' · Approved':''),blocked?'':editButton(m)+actions)
 }).join('');
 panels.Request='conversation';
 show('<small>'+esc(ref)+'</small><h2>'+esc(r.broker)+'</h2><p>'+esc(({done:'Deletion reported',no_record:'No record',acknowledged:'Acknowledged',form:'Form requested',sent:'Sent'})[r.state]||r.state.replaceAll('_',' '))+' · Sent '+esc(r.sent||'—')+' · Due '+esc(r.due||'—')+'</p>'+
 (d.ticket?'<p>Broker reference · <code>'+esc(d.ticket)+'</code></p>':'')+
 (['sent','acknowledged'].includes(r.state)?'<p>'+(r.state==='acknowledged'?'Acknowledged · Waiting for the broker. ':'')+(d.held?'Reminder held. '+(data.recover?.includes(ref)?'Restore eligibility under Automation → Reply processing.':'Check the review and delivery settings.'):'No review hold on reminders. Daily limits and sending settings apply.')+'</p>':'')+
 (r.review.length?'<div class="guidance"><b>'+esc(title)+'</b><p>'+esc(tip)+'</p><small>'+esc(r.review.join(' · ').replaceAll('_',' '))+'</small></div>':'')+
 '<div class="flex actions">'+(d.incoming.length?btn(unread?'Mark read':'Mark unread',unread?'read':'unread',ref):'')+
 (blocked?'':(r.review.length?btn('Close review','resolve',ref):r.resolved?btn('Reopen review','reopen',ref):''))+btn('Broker details','broker',r.key)+'</div>'+
 panelSet('Request',[['conversation','Conversation',

 currentDecision(d,r)+'<p>Newest first · London time</p>'+timeline(d,r)+aiPanel(d,ref)+(queued?'<h3>Outbox</h3>'+queued:'')],
 ['outcome','Actions',
 '<div id="stepPanel" data-ref="'+esc(ref)+'">'+stepPanel(d,r,blocked)+'</div>'+
 outcomePanel(d,r,blocked)+contactPanel(r.key,d.contact,d,ref)+
 (d.url?'<p>Directory website or policy page</p><code>'+esc(d.url)+'</code>':'')],
 ['notes','Notes & history',
 '<h3>Private notes</h3><p>Stored with this campaign and its backups. Never included in outgoing letters or MCP.</p>'+
 (d.notes||[]).slice().reverse().map(n=>'<div class="event"><small>'+esc(stamp(n.date))+'</small><div class="note">'+esc(n.text)+'</div></div>').join('')+
 '<form data-op="note"><input type="hidden" name="ref" value="'+esc(ref)+'"><label>Review note<textarea name="text" maxlength="1000" required rows="3" placeholder="What did you check? What still needs doing?"></textarea></label><button '+(sample?'disabled':'')+'>Save note</button></form>'+
 ((d.versions||[]).length?'<h3>Earlier reply drafts</h3>'+d.versions.slice().reverse().map(x=>letter(x,x.action+' · '+stamp(x.date))).join(''):'')+
 '<h3>History</h3>'+r.history.slice().reverse().map(h=>'<div class="event">'+esc(h)+'</div>').join('')]]))
}
const prompts={reject:'Set this reply aside without sending it?',run:'Send these emails through Gmail now?',prepare:'Create real drafts for review? Sending stays paused.',form:'Record a form you already submitted? This updates the tracking deadline. No form is submitted here.',resolve:'Close this review? This does not confirm deletion or release a sending hold.',approve:'Queue this exact reply for the next enabled dispatch?',rotate:'Replace the key? Existing MCP and report clients will stop working.',enable:'Permit real Gmail submissions at the scheduled time?',restore:'Replace local records with this snapshot? Your current records will be backed up.',refresh:'Refresh from public registries? This can change contact addresses.',profile:'Save these details and regenerate pending letters?',exclude:'Change this broker’s inclusion in future automatic sends?'};
async function change(op,vals={}){
 if(op==='replySettings'){
   let question='Save permissions and cancel all queued AI replies?';
   if(vals.mode==='automatic'){
     vals.consent=data.replyPolicy.wording;
     question+=' New eligible brokers may receive this exact clarification without further approval once sending is on.\n\n'+vals.consent;
   }
   if(!confirm(question))return
 }
 if(op==='housekeeping'&&vals.enabled&&!confirm('Allow automatic archiving after the grace period?'+(vals.trash?' Older archived messages will also move to Gmail Bin and can be permanently deleted by Gmail.':'')))return;
 if(op==='processing'&&vals.recover&&!confirm('Restore reminder eligibility for the listed acknowledgements? This does not enable sending.'))return;
 if(op==='aiSave'){connectionValues(vals);if(data.ai?.routes&&!confirm('Update the default connection for all tasks assigned to Default?'))return}
 if(op==='aiSave'&&vals.mode!=='manual'&&!confirm('Allow the worker to send redacted excerpts of new matched replies to '+vals.endpoint+' without preview? Personal details may remain.'))return;
 if(prompts[op]&&!confirm(prompts[op]))return;
 if(['note','read','unread','resolve','reopen','form','approve','revoke','reject'].includes(op))vals.revision=openedRevision;
 let result=await api('/api/action',{op,...vals});
 id('modal').close();
 await refresh();
 if(['note','read','unread'].includes(op)){await openRow(vals.ref);if(op==='note')switchPane('Request','notes');return}
 if(result.token)show('<h2>New read-only key</h2><p>Copy it now. Update your MCP clients.</p><pre>'+esc(result.token)+'</pre>');
 else note(result.message||'Updated')
}
document.addEventListener('click',e=>{
 const tab=e.target.closest('[data-scope]');
 if(tab){
  switchPane(tab.dataset.scope,tab.dataset.panel);
  if(tab.dataset.scope==='Request'&&tab.parentElement.offsetTop<id('modal').scrollTop+30)tab.parentElement.scrollIntoView({block:'start'});
  return
 }
 if(e.target.id==='showPasswords'){
   const fields=e.target.form.elements,show=fields.namedItem('current').type==='password';
   for(const field of ['current','new','confirm'])fields.namedItem(field).type=show?'text':'password';
   e.target.textContent=show?'Hide passwords':'Show passwords';return
 }
 let a=e.target.closest('[data-c]');if(!a)return;
 let {c,v}=a.dataset;
 if(c==='aiAnalyse'){
  if(!busy&&!a.disabled&&!id('aiReview').hidden){
   a.disabled=true;
   analyseReply(v).catch(err=>note(err.message)).finally(()=>{a.disabled=false})
  }
  return
 }
 guard(async()=>{
 if(['aiAdd','aiRemove','aiCheckSaved','routeSave'].includes(c))return routeAction(c,v);
 if(c==='aiOff'&&!confirm('Disable AI and remove all saved model connections and routes?'))return;
 if(c==='editReply')return editReply(v);
 if(c.startsWith('edit'))return editAction(c);
 if(c==='replyApprove'||c==='replyCancel'){
   const tokens=v?[v]:Array.from(document.querySelectorAll('input[name=grant]:checked'),n=>n.value);
   if(!tokens.length||tokens.length>20)throw Error('Select between 1 and 20 drafts.');
   if(!confirm(c==='replyCancel'?'Cancel this queued reply?':'Approve '+tokens.length+' exact replies to the displayed recipients for dispatch after the delay?'))return;
   return change(c,{tokens})
 }
 if(c==='reprocessPreview'||c==='reviewAI')return showReprocess(await api('/api/action',{op:'reprocessPreview'}),c==='reviewAI');
 if(c==='opinionPreview')return previewOpinions(v?[v]:Array.from(id('detail').querySelectorAll('[name=opine]:checked'),x=>x.value));
 if(c==='opinionRun')return runOpinions(a);
 if(c==='closeLabel'||c==='closeOpinion'){
  const {kind,key}=a.closest('[data-kind]').dataset;
  if(!confirm('Have you checked the sender and original reply for '+v+'? This is a manual decision, including when the AI used edited text. Close as “'+outcomeNames[kind]+'”? Reminders stop and existing mailbox housekeeping applies. No email will be sent.'))return;
  return change(c,{ref:v,id:key,kind,confirmed:true,revision:openedRevision})
 }
 if(c==='manualLink')return manualLink(v);
 if(c==='reprocessApply'){
  const tokens=Array.from(id('detail').querySelectorAll('[name=settle]:checked'),x=>x.value);
  if(!tokens.length||tokens.length>100)throw Error('Select between 1 and 100 outcomes.');
  if(!confirm('Close '+tokens.length+' selected requests? Existing mailbox housekeeping will apply. No mail will be sent.'))return;
  return change(c,{tokens})
 }
 if(c==='recordStep'||c==='undoStep'){
  const ref=id('stepPanel').dataset.ref;
  const ticket=c==='recordStep'?id('stepTicket').value.trim():'';
  if(ticket&&!/^[A-Za-z0-9_-]{1,64}$/.test(ticket))throw Error('Use only the broker request ID. Leave out links and codes.');
  const prompt=c==='undoStep'?'Remove this local record? This cannot undo the action on the broker website.':
   (v==='verified'?'Did the broker confirm your email verification succeeded?':'Did you submit the removal form?')+' This only records the step. Nothing will be sent.';
  if(!confirm(prompt))return;
  await api('/api/action',{op:c,ref,kind:v,ticket,revision:openedRevision});
  await refresh();await openRow(ref);switchPane('Request','outcome');return
 }
 if(c==='outcome'){
  const {ref,check,domain}=a.dataset;
  const warning=v==='received'?'Confirm that this is a genuine receipt for this request? This can restore scheduled reminders to the original contact.':v==='forget'?'Remove this domain approval for this broker?':v==='ignore'?'Hide this review and keep existing sending holds?':
    (v==='remember'?'Remember '+domain+' for this broker. Future replies still require thread and authentication checks. ':'')+
    'Have you verified the sender and outcome? A final outcome closes this request and sets aside its queued mail. Nothing will be sent.';
  if(!confirm(outcomeNames[v]+' — '+warning))return;
  await change('outcome',{ref,choice:v,check,domain,revision:openedRevision});return
 }
 if(c==='dry'||c==='reviewRun')return inspectRun(c==='reviewRun');
 if(c==='run'){let [day,hash]=v.split(':');return change(c,{day,hash})}
 if(c==='reload')return refresh();
 if(c==='csv')return downloadCSV();
 if(c==='approvals'){panels.Outbox='approvals';return go('Outbox')}
 if(c==='updates'){panels.Settings='system';return go('Settings')}
 if(c==='permissions'||c==='schedule'){panels.Automation=c;return go('Automation')}
 if(c==='aiSettings'){
  if(section==='Settings'&&!id('modal').open)return switchPane('Settings','models');
  panels.Settings='models';
  id('modal').close();go('Settings');id('aiSettings').scrollIntoView({block:'center'});return
 }
 if(c==='aiPreview'){
  const input=id('aiPaste'),text=input.value;
  if(!text.trim())throw Error('Paste a reply first.');
  const {excerpt}=sample?{excerpt:'Fictional advertising preferences reply.'}:
    await api('/api/action',{op:c,ref:v,text,revision:openedRevision,destination:data.ai});
  if(!input.isConnected||text!==input.value||!id('modal').open)return;
  id('aiExcerpt').value=excerpt;id('aiResult').textContent='';id('aiReview').hidden=false;
  id('aiExcerpt').focus();return
 }
 if(c==='aiModels'||c==='aiTest')return findModels(c);

 if(c==='aiReceipt'){
  const button=id('detail').querySelector('button[data-c=outcome][data-v=received]');
  if(!button)throw Error('Open the request and check delivery first.');
  if(!confirm('Have you verified this receipt against the original request? This preserves the deadline and can release a receipt hold.'))return;
  return change('outcome',{choice:'received',check:button.dataset.check,revision:openedRevision,ref:v})
 }
 if(c==='aiAccept'||c==='aiDismiss'){
  await api('/api/action',{op:c,ref:v,id:a.closest('[data-analysis]').dataset.analysis});
  await refresh();await openRow(v);note(c==='aiAccept'?'Label accepted. Request unchanged.':'Label dismissed. Request unchanged.');return
 }
 if(c==='aiSelect'){id('approvedText').select();return}
 if(c==='aiKeep'||c==='aiDiscard'){
  if(!confirm(c==='aiKeep'?'Save this exact text locally, replacing any previous draft? Nothing will be queued or sent.':'Remove this local draft?'))return;
  await api('/api/action',{op:c,ref:v,revision:openedRevision,destination:data.ai,analysis:a.closest('[data-analysis]')?.dataset.analysis,text:id('aiDraft')?.value});
  return openRow(v)
 }
 if(c==='period'){windowDays=Number(v);return render()}
 if(c==='deadline'){calDate=calDate===v?'':v;return render()}
 if(c==='month'){
  const d=dayAt(calMonth+'-01');d.setUTCMonth(d.getUTCMonth()+Number(v));
  calMonth=v==='0'?data.analytics.today.slice(0,7):isoDay(d).slice(0,7);calDate='';return render()
 }
 if(c==='bucket'){inboxTab=v;filter='All';page=0;query='';return mailbox()}
 if(c==='nav'){if(v==='Outbox')panels.Outbox='queue';if(v==='Automation'&&a.closest('#banner,.stats'))panels.Automation='schedule';return go(v)}
 if(c==='follow')return go('Requests',v);
 if(c==='steps'){switchPane('Request','outcome');id('stepPanel').scrollIntoView({block:'nearest'});return}
 if(c==='metric')return go('Requests',v);
 if(c==='page'){page+=Number(v);return section==='Inbox'||section==='Review'?mailRows():list()}
 if(c==='open')return openRow(v);
 if(c==='contact'){
   const {key,stamp,ref}=id('contacts').dataset,field=id('contactEmail'),address=field.value.trim();
   if(v!=='restore'&&(!address||!field.checkValidity()))throw Error('Enter one valid email address.');
   const target=v==='restore'?data.brokers.find(x=>x.key===key).contact.registry:address;
   const warning=v==='requeue'?'Queue the original letter '+ref+' for the next eligible dispatch?':'This changes the destination for pending and future mail. It does not queue a resend.';
   if(!confirm('Have you independently verified the destination?\n\n'+(target||'No email listed')+'\n\n'+warning))return;
   return change('contact',{key,stamp,ref,address,revision:openedRevision,action:v})
 }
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
id('modal').onclose=()=>{
 if(!id('modal').open){editing=null;if(id('editBody'))id('detail').textContent=''}
 if(!id('modal').open&&id('aiPaste'))id('detail').textContent='';
};
id('menu').onclick=()=>id('menu').setAttribute('aria-expanded',String(id('menu').getAttribute('aria-expanded')!=='true'));
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&id('menu').getAttribute('aria-expanded')==='true'){id('menu').setAttribute('aria-expanded','false');id('menu').focus()}
});
id('refresh').onclick=()=>guard(refresh);
id('logout').onclick=()=>guard(async()=>{if(sample){note('Offline demo');return}await api('/logout',{});login()});
function theme(t){document.documentElement.dataset.theme=t==='system'?(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'):t;id('theme').textContent={dark:'☾ Dark',light:'☀ Light',system:'◐ System'}[t];id('theme').dataset.choice=t}
id('theme').onclick=()=>{let t={dark:'light',light:'system',system:'dark'}[id('theme').dataset.choice];theme(t);try{localStorage.setItem('appearance',t)}catch{}};
function monitor(a){
 return '<div class="flex"><span class="pill '+(a.worker?'':'warm')+'">Worker '+(a.worker?'online':'offline')+'</span><span class="pill">Gmail '+(a.listener?'listening':!a.master||!a.receive?'listener off':'disconnected')+'</span></div><p>'+esc(a.queued.join(', ')||'No jobs queued')+'</p>'
}
function processingPanel(){
 const mode=data.processing||'assisted', refs=data.recover||[];
 return `<form class="card" data-op="processing"><h2>Reply processing</h2>
 <label>Campaign decisions<select name="level">${['manual','assisted','autonomous'].map((v,i)=>`<option value="${v}" ${v===mode?'selected':''}>${['Manual · review incoming replies','Assisted · handle routine receipts','Autonomous · also settle verified outcomes'][i]}</option>`).join('')}</select></label>
 <p>Assisted keeps the original deadline for authenticated receipts, progress reports and out-of-office replies. Autonomous also closes clear, verified deletion and no-record reports. Bounces remain delivery events.</p>
 <p>In Autonomous mode an exact, plain-text final reply can qualify after a subject change when sender authentication, a unique broker domain and the original message ID match. Check the saved decision inside each new message.</p><p>AI is optional. Automatic AI labels can acknowledge a verified, ambiguous reply in Autonomous mode. Optional final outcome verification is configured under Settings → AI routing. Outgoing AI replies have separate permissions under AI replies.</p>
 ${refs.length?`<h3>Previously acknowledged</h3><p>These requests still have an old receipt hold. Restore scheduled reminders only for requests you verified. Overdue reminders may be sent at the next enabled dispatch.</p>
 ${refs.map(ref=>btn(data.items.find(x=>x.ref===ref)?.broker||ref,'open',ref)).join(' ')}
 <label><input type="checkbox" name="recover" value="${esc(data.recoverKey)}"> Restore reminder eligibility for these ${refs.length} requests</label>`:''}
 <button ${data.preview?'disabled':''}>Save reply processing</button></form>
 <div class="card"><h2>Automation activity</h2>${(data.actions||[]).slice(0,30).map(item=>`<div class="event"><time>${esc(stamp(item.date))}</time>${esc(item.action)} ${btn(data.items.find(x=>x.ref===item.ref)?.broker||item.ref,'open',item.ref,'link')}</div>`).join('')||'<p>No reply decisions recorded yet.</p>'}</div>`
}
function permissionsPanel(){
 const p=data.replyPolicy||{mode:'draft',delay:60};
 return `<form class="card" data-op="replySettings">
 <div class="spread"><h2>AI replies</h2>${btn('View approvals','approvals')}</div>
 <p>Saving permissions cancels all queued AI replies. Existing sending limits and dispatch times apply.</p>
 <div class="pair"><label>Reply permissions<select name="mode">
 ${[['draft','Draft only'],['approval','Approval required'],['automatic','Automatic · opt-out clarification only']].map(([k,n])=>'<option value="'+k+'" '+(p.mode===k?'selected':'')+'>'+n+'</option>').join('')}</select></label>
 ${field('delay','Minimum delay in minutes',p.delay,'number','min="1" max="10080" required')}</div>
 <p>Approval required lets you approve exact drafts in Outbox. Automatic also allows this one sentence for new, authenticated advertising opt-out replies when Automatic inbox analysis and Autonomous processing are both on.</p>
 <blockquote>${esc(p.wording||'Preview only')}</blockquote>
 <p>One reply per broker and address in this campaign. Check Outbox to cancel before dispatch. New matched mail invalidates approval.</p>
 <button ${data.preview?'disabled':''}>Save reply permissions</button></form>`
}
function approvalPanel(rows=[]){
 const on=data.replyPolicy?.mode&&data.replyPolicy.mode!=='draft';
 const list=rows.map(x=>{
   const when=x.after?new Date(x.after*1000).toLocaleString('en-GB',{timeZone:'Europe/London'}):'';
   const state=x.queued?(x.stale?'Held · approval changed':(x.auto?'Automatic':'Approved')+' · eligible from '+when+' London'):'Check before approving';
   return `<div class="event"><div class="spread"><b>${esc(x.broker)} · ${esc(x.ref)}</b><span class="pill">${esc(state)}</span></div>
   <p>To <strong>${esc(x.to)}</strong></p><p>${esc(x.subject)}</p><pre>${esc(x.body)}</pre>
   <div class="flex actions">${btn('Open conversation','open',x.ref)}${x.stale?'':editButton(x)}
   ${x.queued?btn('Cancel reply','replyCancel',x.token,'danger'):
   '<label class="flex"><input type="checkbox" name="grant" style="width:auto" value="'+esc(x.token)+'"> Select for approval</label>'+btn('Approve reply','replyApprove',x.token,'primary')}</div></div>`
 }).join('');
 return `<div class="card"><div class="spread"><h2>AI reply approvals</h2>${btn('Reply permissions','permissions')}</div>
 <p>${on?'Check each recipient, subject and body. Editing an approved reply revokes its approval. Only authenticated replies to the original address qualify.':'Draft only. Enable approvals in Automation to review eligible replies here.'}</p>
 ${list||'<small>No eligible replies.</small>'}
 ${rows.some(x=>!x.queued)?btn('Approve selected','replyApprove','','primary'):''}</div>`
}

function housePanel(){
 const h=data.housekeeping||{done:true,no_record:true,hours:24,days:90,candidates:[]};
 const option=(k,label)=>'<label class="flex"><input type="checkbox" style="width:auto" name="'+k+'" '+(h[k]?'checked':'')+'> '+label+'</label>';
 const rows=h.candidates.map(x=>{
   const r=data.items.find(r=>r.ref===x.ref);
   const due=new Date(x.due*1000);
   const when=!h.enabled?'Paused':due<=new Date()?'Next sync':due.toLocaleString('en-GB',{timeZone:'Europe/London'});
   return '<div class="event spread"><span>'+esc(r?.broker)+' · '+esc(x.ref)+'</span><b>'+esc(x.action)+' · '+esc(when)+'</b></div>'
 });
 return '<form class="card" data-op="housekeeping"><div class="spread"><h2>Mailbox housekeeping</h2><span class="pill">'+(h.enabled?'Enabled':'Off')+'</span></div>'+
 '<p>After inbox sync, save a verified original in data/originals and archive matching incoming messages. Works with sending off. Stop automation or turn off the inbox listener to suspend.</p>'+
 option('enabled','Enable automatic housekeeping')+'<div class="pair">'+option('done','Archive deletion reported')+option('no_record','Archive no record')+'</div>'+
 field('hours','Grace period in hours · restarts when settings are saved',h.hours,'number','required min="1" max="720"')+
 option('trash','Move archived messages to Gmail Bin after retention')+
 field('days','Days after archiving before moving to Bin',h.days,'number','required min="1" max="3650"')+
 '<p>Gmail can permanently delete mail in the Bin. Local copies include attachments and remain until removed separately.</p>'+
 '<details><summary>Preview saved rules · '+rows.length+' candidate messages</summary><p>London time. Gmail checks can skip starred, missing or ambiguous matches. Only messages archived by Unlisted qualify for the Bin.</p>'+rows.join('')+'</details>'+
 '<p>'+esc(h.status||'No checks yet')+'</p><button '+(data.preview?'disabled':'')+'>Save housekeeping</button></form>'
}

function automation(){
 const a=data.automation,c=data.config,s=data.stats;
 const schedule='<div class="pair"><div class="card"><h2>Mail controls</h2><p>Background services · Europe/London</p><div id="signals">'+monitor(a)+'</div>'+
 (data.preview?'<p>Finish setup to activate the worker. You can still save a schedule and run a simulation.</p>':
 '<div class="event spread">Master '+btn(a.master?'Stop automation':'Resume automation',a.master?'stop':'resume')+'</div>'+
 '<div class="event spread">Inbox listener '+btn(a.receive?'Turn off':'Turn on',a.receive?'mute':'receive')+'</div>'+
 '<div class="event spread">Sending '+(s.automatic_mode?btn('Pause sending','pause','','danger'):a.master?btn('Enable sending','enable'):'Paused')+'</div>'+
 '<p>Stopping automation also disarms sending. Manual checks remain available. Every dispatch checks Gmail first.</p>')+
 '<div class="flex">'+btn('Dry run','dry')+(data.preview?'':btn('Sync inbox','sync')+(s.automatic_mode?btn('Run now','reviewRun','','primary'):''))+'</div></div>'+
 '<form class="card" data-op="schedule"><h2>Daily schedule</h2><p id="countdown"></p>'+field('limit','Daily attempt limit',c.limit,'number','min="1" max="20" required')+field('time','Prepare at · London time',time(c.start),'time','max="23:00" required')+
 '<p>Dispatch '+time(c.start+15)+' · Fallback '+time(c.start+30)+'<br>One dispatch per London day, including Run now.</p><button>Save schedule</button></form></div>';
 const history=
 '<div class="card"><div class="spread"><h2>Execution history</h2>'+btn('Reload','reload')+'</div>'+ (data.jobs.map(j=>'<details><summary>'+esc(stamp(j.started)+' · '+j.source+' · '+j.stage+' · '+(j.error||j.paused||((j.processed||0)+' processed, '+(j.accepted||0)+' sent')))+'</summary><pre>'+esc(JSON.stringify(j,null,2))+'</pre></details>').join('')||'<p>No jobs recorded yet.</p>')+'</div>';
 return panelSet('Automation',[
  ['schedule','Schedule',schedule],
  ['processing','Reply processing',processingPanel()],
  ['permissions','AI replies',permissionsPanel()],
  ['cleanup','Housekeeping',housePanel()],
  ['history','History',history]
 ])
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
 const queue='<div class="card"><div class="spread"><h2>Current queue</h2><b>'+s.remaining_today+' / '+s.daily_cap+' attempts left</b></div><p>'+(p.dispatched?'Today’s dispatch has already run. ':'')+'Open a request to approve or reject a reply. Exclusions persist until restored in Directory.</p>'+

 (p.pending.map(m=>letter(m,m.broker+' · '+m.label+' · '+m.reason,editButton(m)+btn('Review request','open',m.ref)+' '+btn(data.brokers.find(x=>x.key===m.key)?.excluded?'Include broker':'Exclude broker','exclude',m.key))).join('')||'<p>No emails queued.</p>')+
 '<div class="flex actions">'+(!data.preview&&!s.automatic_mode&&!p.dispatched&&s.remaining_today?btn('Prepare without sending','prepare'):'')+(s.automatic_mode?btn('Run now','reviewRun'):'')+btn('Reload','reload')+'</div></div>';
 const blocked=p.uncertain?'<div class="guidance">Delivery uncertain · sending blocked '+btn(p.uncertain,'open',p.uncertain)+'</div>':'';
 const failed=p.failed.length?'<div class="guidance">Failed submissions · '+p.failed.map(ref=>btn(ref,'open',ref)).join(' ')+'</div>':'';
 id('content').innerHTML=blocked+failed+panelSet('Outbox',[
  ['queue','Queue · '+p.pending.length,queue],
  ['approvals','AI replies · '+(p.approvals||[]).length,approvalPanel(p.approvals)],
  ['forecast','Tomorrow','<div class="card forecast">'+projected(p)+'</div>']
 ])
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
