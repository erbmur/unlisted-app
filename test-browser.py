"""Exercise the self-contained demo with real DOM events on GitHub's runner."""
from pathlib import Path
import subprocess
import tempfile

demo = Path('Unlisted-Demo.html').read_text()
checks = """
<script>
window.addEventListener('load', async () => {
  window.addEventListener('unhandledrejection',e=>document.body.dataset.failure=String(e.reason));
  const click = async selector => {
    document.querySelector(selector).click();
    await new Promise(done => setTimeout(done, 25));
  };
  const fits=()=>{if(document.documentElement.scrollWidth>innerWidth+1)throw Error('Width '+section)};
  fits();
  if(!document.querySelector('.ring')||document.querySelectorAll('.queueRow').length!==2)throw Error('Overview totals');
  await click('[data-c=follow][data-v="External steps"]');
  if(document.querySelectorAll('#list [data-c=open]').length!==1)throw Error('Step filter');
  await click('#list [data-c=open]');
  if(!document.querySelector('.audit')||!document.querySelector('.decision'))throw Error('Missing decision');
  await click('[data-c=steps]');
  if(!document.querySelector('[data-pane=Request-outcome]').offsetWidth)throw Error('Step navigation');
  id('modal').close();
  await click('nav [data-v=Overview]');
  if(innerWidth<=900){
    await click('#menu');
    if(!id('nav').offsetWidth)throw Error('Navigation unavailable');
  }
  await click('nav button[data-v="Inbox"]');
  if(innerWidth<=900&&id('nav').offsetWidth)throw Error('Mobile menu stayed open');
  if (document.querySelectorAll('.thread').length !== 2) throw Error('Active');
  await click('button[data-c=bucket][data-v=Completed]');
  if (document.querySelectorAll('.thread').length !== 3) throw Error('Completed');
  await click('button[data-c=bucket][data-v=All]');
  if (document.querySelectorAll('.thread').length !== 5) throw Error('Missing threads');
  await click('.thread');
  if (!document.querySelector('dialog[open] .incoming[open]')) throw Error('Thread closed');
  if (!document.querySelector('dialog[open] .note')) throw Error('Note missing');
  if(!document.querySelector('#detail').textContent.includes('Sender and outcome'))throw Error('Missing sender check');
  if(document.querySelector('button[data-c=outcome]'))throw Error('Writable demo');
  await click('[data-panel=notes]');
  const memo=document.querySelector('[name=text]');
  if(!memo.offsetWidth)throw Error('Missing note field');
  memo.value='Unsubmitted';
  await click('[data-panel=outcome]');
  if(!id('stepPanel').offsetWidth)throw Error('Actions unavailable');
  await click('[data-panel=conversation]');
  if(memo.value!=='Unsubmitted'||memo.offsetWidth)throw Error('Note lost');
  await click("#aiPanel summary");
  await click("button[data-c=aiAnalyse]");
  if (!document.querySelector("#aiDraft")?.value.includes("erasure")) throw Error("AI sample missing");
  if(!document.querySelector("#aiResult").textContent.includes("Advertising opt-out"))throw Error("Missing classification");
  if (document.querySelector("#aiPanel button[data-c=aiKeep]")) throw Error("Demo can save");
  document.querySelector('dialog').close();
  await click('button[data-v="Review"]');
  const realReviewApi=api,oldConfirm=window.confirm;
  data.preview=false;
  mailbox();
  let applied=null;
  api=async(path,d)=>{
    if(d?.op==='reprocessPreview')return {reviews:[{ref:'req-22222222',broker:'<Fictional>',python:'unclear',label:'no_record',origin:'edited',reasons:['Original subject changed'],blocked:[]}],rows:[{ref:'req-12345678',broker:'<Example>',kind:'no_record',token:'sample'}]};
    if(d?.op==='reviewExcerpt')return {ref:d.ref,broker:'Sample',token:'preview',models:['first','second'],excerpt:'<Private>'};
    if(d?.op==='reviewRun')return {votes:[],reason:'Kept for review',kind:''};
    if(d?.op==='reprocessApply'){applied=d.tokens;return {message:'Updated'}}
    return realReviewApi(path,d)
  };
  await click('[data-c=reprocessPreview]');
  if(!id('detail').textContent.includes('Original subject changed')||id('detail').querySelector('fictional'))throw Error('Skipped review missing');
  const reviewCheck=id('detail').querySelector('[name=opine]');
  if(!reviewCheck||reviewCheck.checked)throw Error('Review preselected');
  reviewCheck.checked=true;
  await click('[data-c=opinionPreview]');
  if(!id('detail').textContent.includes('<Private>')||id('detail').querySelector('private'))throw Error('Missing redacted preview');
  await click('[data-c=opinionRun]');
  if(!id('detail').textContent.includes('Kept for review'))throw Error('Missing opinion');
  await click('#detail [data-c=reprocessPreview]');
  const match=id('detail').querySelector('[name=settle]');
  if(!match||match.checked||id('detail').querySelector('example'))throw Error('Unsafe preview');
  match.checked=true;
  window.confirm=()=>false;
  await click('[data-c=reprocessApply]');
  if(applied)throw Error('Cancelled review applied');
  window.confirm=()=>true;
  await click('[data-c=reprocessApply]');
  if(applied?.length!==1||applied[0]!=='sample')throw Error('Review selection lost');
  api=realReviewApi;window.confirm=oldConfirm;data.preview=true;render();
  const filter = document.querySelector('#filter');
  filter.value = 'Verify sender';
  filter.dispatchEvent(new Event('change'));
  if (document.querySelectorAll('.thread').length !== 1) throw Error('Filter failed');
  if (document.documentElement.scrollWidth > innerWidth+1) throw Error('Horizontal overflow');
  await click('.thread');
  if (!document.querySelector('#stepPanel')?.textContent.includes('Steps you completed')||document.querySelector('[data-c=recordStep]')) throw Error('External step preview');
  if (!document.querySelector('#aiPanel[open]') || !document.querySelector('#aiReview').hidden) throw Error('Missing legacy panel');
  const pasted=document.querySelector('#aiPaste');
  pasted.value='This is a test';
  await click('button[data-c=aiPreview]');
  if(document.querySelector('#aiReview').hidden)throw Error('No preview');
  await click('button[data-c=aiAnalyse]');
  if(!document.querySelector('#aiDraft'))throw Error('No draft');
  pasted.dispatchEvent(new Event('input',{bubbles:true}));
  if(!document.querySelector('#aiReview').hidden||document.querySelector('#aiDraft'))throw Error('Stale text');
  document.querySelector('dialog').close();
  await click('nav button[data-v="Outbox"]');
  await click('[data-panel=forecast]');
  if(!document.querySelector('.forecast').offsetWidth)throw Error('Forecast hidden');
  fits();
  await click('[data-panel=approvals]');
  await click('[data-c=permissions]');
  if(!document.querySelector('[data-op=replySettings]').offsetWidth)throw Error('Reply permission link');
  await click('nav button[data-v="Settings"]');
  await click('[data-panel=models]');
  if(!id('aiSettings').offsetWidth)throw Error('Hidden provider');
  fits();
  if(document.querySelectorAll("#aiSettings select[name=mode] option").length!==3)throw Error("Missing modes");
  const form=id('aiSettings').elements;
  form.provider.value='openai';
  form.provider.dispatchEvent(new Event('change',{bubbles:true}));
  if(id('compatibleFields').hidden||form.mode.value!=='manual'||form.apiKey.type!=='password')throw Error('Provider selection');
  form.endpoint.value='https://example.org/api';
  form.apiKey.value='fictional';
  const liveApi=api;
  api=async(path,d)=>{
    if(d.provider!=='openai'||d.apiKey!=='fictional')throw Error('Lost provider settings');
    if(d.op==='aiModels')return {models:['test/gpt']};
    if(d.op==='aiTest'&&d.model==='test/gpt')return {message:'Connection verified'};
    throw Error('Unexpected operation')
  };
  await click('[data-c=aiModels]');
  id('modelPick').value='test/gpt';
  id('modelPick').dispatchEvent(new Event('change',{bubbles:true}));
  await click('[data-c=aiTest]');
  if(id('modelStatus').textContent!=='Connection verified')throw Error('Model test failed');
  api=liveApi;
  form.endpoint.value='https://other.example/api';
  form.endpoint.dispatchEvent(new Event('input',{bubbles:true}));
  if(form.apiKey.value||!id('modelPick').hidden)throw Error('Endpoint isolation failed');
  form.provider.value='ollama';
  form.provider.dispatchEvent(new Event('change',{bubbles:true}));
  if(!id('compatibleFields').hidden)throw Error('Ollama switch');
  const previousAI=data.ai;
  data.ai={endpoint:'http://spark:11434',model:'local',pool:{second:{provider:'openai',model:'gpt-example',name:'Gateway',endpoint:'https://example.org/api'}}};
  data.routingTasks={inbox:'Inbox classification',receipt:'Routine acknowledgements',refusal:'Complex refusals',legal:'Legal interpretation',draft:'Drafting responses',rewrite:'Rewriting emails'};
  render();
  await click('[data-panel=routes]');
  if(!id('routing').offsetWidth)throw Error('Routing unavailable');
  if(document.querySelectorAll('[data-route]').length!==6)throw Error('Task routing');
  const routingRow=document.querySelector('[data-route=rewrite]');
  routingRow.querySelector('.primaryModel').value='second';
  routingRow.querySelector('.backupModel').value='default';
  document.querySelector('[data-route=inbox] .localOnly').checked=true;
  if(document.documentElement.scrollWidth>innerWidth+1)throw Error('Routing overflow');
  const savedConfirm=window.confirm;
  window.confirm=()=>true;
  if(id('finalVerifier').value)throw Error('Verifier should be off');
  id('finalVerifier').value='second';
  let chosen=null;
  api=async(path,d)=>{
    if(d?.op==='routeSave'){chosen=d.routes;if(d.finalVerifier!=='second')throw Error('Lost verifier');return {message:'Verified'};}
    return liveApi(path,d)
  };
  await click('[data-c=routeSave]');
  api=liveApi;
  window.confirm=savedConfirm;
  if(!chosen?.inbox.local||chosen.rewrite.primary!=='second'||chosen.rewrite.fallback!=='default')throw Error('Routing selections lost');
  data.ai=previousAI;
  delete data.routingTasks;
  if (document.querySelector('form[data-op="notifications"] select').value !== 'off') throw Error('Notifications must default off');
  const prefs = document.querySelector('form[data-op="notifications"]');
  const url = prefs.elements.namedItem('url');
  url.value = 'http://notify:8080/alerts';
  if (url.type !== 'url' || !url.checkValidity() || prefs.elements.namedItem('secret').type !== 'password') throw Error('Notification fields');
  await click('nav button[data-v="Automation"]');
  for(const key of ['processing','permissions','cleanup','history','schedule']){
    await click('[data-panel='+key+']');
    if(!document.querySelector('[data-pane=Automation-'+key+']').offsetWidth)throw Error('Automation pane '+key);
    fits();
  }
  if (document.querySelectorAll('form[data-op=processing] option').length!==3) throw Error('Missing processing modes');
  if(document.querySelector('form[data-op=replySettings] select').value!=='draft')throw Error('Reply permissions must default off');
  await click('nav button[data-v="Analytics"]');
  if (document.querySelectorAll('.stat').length!==4 || !document.querySelector('.measure').textContent.includes('3 days')) throw Error('Analytics');
  await click('button[data-c="period"][data-v="7"]');
  if (document.querySelectorAll('.bucket').length!==7) throw Error('History');
  await click('button[data-c="deadline"][data-v="2027-01-01"]');
  if (document.querySelectorAll('.agenda button').length!==4) throw Error('Calendar');
  await click('.agenda button');
  if (!document.querySelector('dialog[open]')) throw Error('Request link');
  document.querySelector('dialog').close();
  await click('button[data-c="month"][data-v="-1"]');
  if (!document.querySelector('.calendar') || document.documentElement.scrollWidth>innerWidth+1) throw Error('Calendar overflow');
  const realApi=api;
  const oldText='Original text',subject='Re: Test [req-12345678]';
  let saved=null;
  data.ai={endpoint:'http://localhost:11434',model:'test'};
  api=async(path,d)=>{
    if(d?.op==='editRead')return {ref:d.ref,label:d.label,subject,body:oldText,original:{subject,body:oldText},
      to:'privacy@example.org',kind:'Location restriction',suggested:'Please check your records.',revision:'test'};
    if(d?.op==='editPreview')return {excerpt:'Recent reply'};
    if(d?.op==='editRewrite')return {body:'Edited wording'};
    if(d?.op==='editSave'){saved=d;return {message:'Saved'};}
    return realApi(path,d)
  };
  await editReply(data.items[0].ref+':answer-refused');
  await click('[data-c=editSuggested]');
  if(id('editBody').value!=='Please check your records.')throw Error('Location wording');
  await click('[data-c=editOriginal]');
  if(id('editBody').value!==oldText)throw Error('Restore wording');
  await click('[data-c=editPreview]');
  await click('[data-c=editGenerate]');
  if(id('editBody').value!==oldText||id('rewriteResult').hidden)throw Error('Rewrite preview');
  await click('[data-c=editUse]');
  if(id('editBody').value!=='Edited wording')throw Error('Apply rewrite');
  if(id('modal').scrollWidth>id('modal').clientWidth+1)throw Error('Editor overflow');
  await click('[data-c=editSave]');
  if(saved?.body!=='Edited wording'||saved?.revision!=='test')throw Error('Draft was not saved');
  document.body.setAttribute('data-browser-check','passed');
});
</script>
"""
with tempfile.TemporaryDirectory() as temp:
    page = Path(temp) / 'index.html'
    page.write_text(demo.replace('</body>',checks+'</body>'))
    for width in (390,768,1024,1440):
        result = subprocess.run(['google-chrome','--headless','--disable-gpu','--no-sandbox',
            '--user-data-dir='+temp+'/profile','--virtual-time-budget=3500',
            '--window-size='+str(width)+',920','--dump-dom',page.as_uri()],
            capture_output=True,timeout=35,check=True)
        if b'data-browser-check="passed"' not in result.stdout:
            import re
            print(re.findall(rb'data-failure="[^"]*"',result.stdout)[:1])
            raise SystemExit('Browser check failed at width '+str(width))
        print('PASS browser interactions at requested width',width)
