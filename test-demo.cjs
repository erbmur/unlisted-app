const fs=require('fs'),assert=require('assert')
class E{constructor(){this.dataset={};this.value=''}close(){}showModal(){this.open=true}}
const nodes={},document={querySelector:q=>document.getElementById(q.slice(1)),getElementById:x=>nodes[x]??=new E,documentElement:new E,addEventListener(){}},matchMedia=()=>({matches:false});
eval(fs.readFileSync('Unlisted-Demo.html','utf8').split('<script>')[1].split('</script>')[0]+`
setTimeout(async()=>{
assert(nodes.content.innerHTML.includes('Orchid Index'));
go('Review');assert.equal((nodes.list.innerHTML.match(/data-c="open"/g)||[]).length,2)
await openRow(data.items[0].ref);assert(nodes.detail.innerHTML.includes('contact@example.org'))
go('Directory'); query="orchid";list();assert(nodes.list.innerHTML.includes('Orchid Index'))
go('Settings');assert(nodes.content.innerHTML.includes('Schedule')||nodes.content.innerHTML.includes('schedule'))
go('Automation');assert(nodes.content.innerHTML.includes('Dry run'));go('Outbox');await loadPlan();assert(nodes.content.innerHTML.includes('Redwood Ledger'))
go('Activity');assert(nodes.content.innerHTML.includes('Submitted'))
console.log("PASS dashboard demo simulation")},10)`)
