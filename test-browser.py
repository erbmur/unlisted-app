"""Exercise the self-contained demo with real DOM events on GitHub's runner."""
from pathlib import Path
import subprocess
import tempfile

demo = Path('Unlisted-Demo.html').read_text()
checks = """
<script>
window.addEventListener('load', async () => {
  const click = async selector => {
    document.querySelector(selector).click();
    await new Promise(done => setTimeout(done, 25));
  };
  await click('button[data-v="Inbox"]');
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
  await click("#aiPanel summary");
  await click("button[data-c=aiAnalyse]");
  if (!document.querySelector("#aiDraft")?.value.includes("erasure")) throw Error("AI sample missing");
  if(!document.querySelector("#aiResult").textContent.includes("Advertising opt-out"))throw Error("Missing classification");
  if (document.querySelector("#aiPanel button[data-c=aiKeep]")) throw Error("Demo can save");
  document.querySelector('dialog').close();
  await click('button[data-v="Review"]');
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
  await click('nav button[data-v="Settings"]');
  if(document.querySelectorAll("#aiSettings select[name=mode] option").length!==3)throw Error("Missing modes");
  if (document.querySelector('form[data-op="notifications"] select').value !== 'off') throw Error('Notifications must default off');
  const prefs = document.querySelector('form[data-op="notifications"]');
  const url = prefs.elements.namedItem('url');
  url.value = 'http://notify:8080/alerts';
  if (url.type !== 'url' || !url.checkValidity() || prefs.elements.namedItem('secret').type !== 'password') throw Error('Notification fields');
  await click('nav button[data-v="Automation"]');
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
  document.body.setAttribute('data-browser-check','passed');
});
</script>
"""
with tempfile.TemporaryDirectory() as temp:
    page = Path(temp) / 'index.html'
    page.write_text(demo.replace('</body>',checks+'</body>'))
    for width in (390,1440):
        result = subprocess.run(['google-chrome','--headless','--disable-gpu','--no-sandbox',
            '--user-data-dir='+temp+'/profile','--virtual-time-budget=3500',
            '--window-size='+str(width)+',920','--dump-dom',page.as_uri()],
            capture_output=True,timeout=35,check=True)
        if b'data-browser-check="passed"' not in result.stdout:
            raise SystemExit('Browser check failed at width '+str(width))
        print('PASS browser interactions at requested width',width)
