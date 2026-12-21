const assert=require('node:assert/strict');
const src=require('fs').readFileSync((process.argv[2]||__dirname)+'/JarvisHUD.py','utf8');
const controls={},$=key=>controls[key]??={setAttribute(k,v){this[k]=v}};
let resets=0;
function clearReplay(){resets++}
let mode='idle',closed=false,memoryBusy=false,confirms=[];
const turns=[{content:'prior topic'}],showPad=()=>{},show=()=>{},entries=()=>{};
eval(src.slice(src.indexOf('let pauseNotes=false'),src.indexOf("$('newTopic').onclick")));
$('pauseNotes').onclick();
assert.deepEqual(topicTurns(),[]);
assert.equal($('pauseNotes')['aria-pressed'],'true');
turns.push({content:'paused chat'});
mode='thinking';$('pauseNotes').onclick();
assert.equal(topicTurns().length,1);
mode='idle';$('pauseNotes').onclick();
assert.deepEqual(topicTurns(),[]);
assert.equal($('pauseNotes')['aria-pressed'],'false');
assert.equal(turns[0].content,'prior topic');
console.log('PASS pause and resume isolate topic history');

assert.equal(resets,2);
