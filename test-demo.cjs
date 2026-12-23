const fs=require('fs'),assert=require('assert')
class E{constructor(){this.dataset={};this.value=''}close(){}showModal(){this.open=true}}
const nodes={},document={querySelector:q=>document.getElementById(q.slice(1)),getElementById:x=>nodes[x]??=new E,documentElement:new E,addEventListener(){}},matchMedia=()=>({matches:false});
eval(fs.readFileSync('Unlisted-Demo.html','utf8').split('<script>')[1].split('</script>')[0]+`
setTimeout(async()=>{
assert(nodes.content.innerHTML.includes('Orchid Index'));
go('Review');assert.equal((nodes.list.innerHTML.match(/data-c="open"/g)||[]).length,2)
await openRow(data.items[0].ref);assert(nodes.detail.innerHTML.includes('contact@example.org'))
assert(nodes.detail.innerHTML.includes('Check whether their preferences'));
filter='Verify sender';mailRows();assert(nodes.list.innerHTML.includes('Blue Finch'));assert(!nodes.list.innerHTML.includes('Orchid Index'));
go('Inbox');assert.equal((nodes.list.innerHTML.match(/data-c="open"/g)||[]).length,2);
assert(nodes.content.innerHTML.includes('Completed · 3'));
inboxTab='Completed';mailRows();assert.equal((nodes.list.innerHTML.match(/data-c="open"/g)||[]).length,3);
inboxTab='All';mailRows();assert.equal((nodes.list.innerHTML.match(/data-c="open"/g)||[]).length,5);
data.items[3].resolved=true;data.items[3].held=true;mailRows();assert(nodes.list.innerHTML.includes('Acknowledged · Waiting'));assert(nodes.list.innerHTML.includes('Reminder held'));assert(!nodes.list.innerHTML.includes('>Closed<'));
filter='Unread';mailRows();assert.equal((nodes.list.innerHTML.match(/data-c="open"/g)||[]).length,2);
query='contact@example.org';mailRows();assert.equal((nodes.list.innerHTML.match(/data-c="open"/g)||[]).length,1);
data.preview=false;const stepView=stepPanel({steps:{}},data.items[1],false);assert(stepView.includes('Email verified')&&stepView.includes('Form submitted'));assert(!stepPanel({steps:{}},data.items[1],true).includes('recordStep'));data.preview=true;
const fixture=data.details[data.items[0].ref];fixture.incoming[0].body='<img src=x onerror=alert(1)>';await openRow(data.items[0].ref);
assert(nodes.detail.innerHTML.includes('&lt;img'));assert(!nodes.detail.innerHTML.includes('<img'));
const manualFixture={...fixture,queue:[],state:'sent',check:'check-241',opinion:{manual:'no_record',reason:'Check the footer'}};
data.details[data.items[0].ref]=manualFixture;data.preview=false;
showReprocess({rows:[],reviews:[{broker:'Example',ref:data.items[0].ref,blocked:[],reasons:[],opinion:manualFixture.opinion}]});
assert(nodes.detail.innerHTML.includes('data-c="manualLink"'));
await manualLink(data.items[0].ref);
assert(nodes.detail.innerHTML.includes('Manually record · No records held')&&nodes.detail.innerHTML.includes('data-check="check-241"'));
assert(nodes.detail.innerHTML.includes('&lt;img')&&!nodes.detail.innerHTML.includes('<img'));
data.details[data.items[0].ref]=fixture;data.preview=true;
go('Directory'); query="orchid";list();assert(nodes.list.innerHTML.includes('Orchid Index'))
go('Settings');assert(nodes.content.innerHTML.includes('Schedule')||nodes.content.innerHTML.includes('schedule'))
go('Automation');assert(nodes.content.innerHTML.includes('Draft only')&&nodes.content.innerHTML.includes('Dry run'));go('Outbox');await loadPlan();assert(nodes.content.innerHTML.includes('AI reply approvals')&&nodes.content.innerHTML.includes('Redwood Ledger'))
go("Analytics");assert(nodes.content.innerHTML.includes("62.5%"));assert.equal(csvText().split(String.fromCharCode(10)).length,9);assert(!csvText().includes("@example.org"));data.items[0].broker="=1+2";assert(csvText().includes(String.fromCharCode(39)+"=1+2"));
go('Activity');assert(nodes.content.innerHTML.includes('Submitted'))
console.log("PASS dashboard demo simulation")},10)`)
