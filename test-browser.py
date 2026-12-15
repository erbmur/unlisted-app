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
  if (document.querySelectorAll('.thread').length !== 5) throw Error('Missing threads');
  await click('.thread');
  if (!document.querySelector('dialog[open] .incoming[open]')) throw Error('Thread closed');
  if (!document.querySelector('dialog[open] .note')) throw Error('Note missing');
  document.querySelector('dialog').close();
  await click('button[data-v="Review"]');
  const filter = document.querySelector('#filter');
  filter.value = 'Verify sender';
  filter.dispatchEvent(new Event('change'));
  if (document.querySelectorAll('.thread').length !== 1) throw Error('Filter failed');
  if (document.documentElement.scrollWidth > innerWidth+1) throw Error('Horizontal overflow');
  await click('nav button[data-v="Settings"]');
  if (document.querySelector('form[data-op="notifications"] select').value !== 'off') throw Error('Notifications must default off');
  const prefs = document.querySelector('form[data-op="notifications"]');
  const url = prefs.elements.namedItem('url');
  url.value = 'http://notify:8080/alerts';
  if (url.type !== 'url' || !url.checkValidity() || prefs.elements.namedItem('secret').type !== 'password') throw Error('Notification fields');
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
