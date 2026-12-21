const assert=require('node:assert/strict');
const src=require('fs').readFileSync((process.argv[2]||__dirname)+'/JarvisHUD.py','utf8');
const card=[];
function briefText(parent,tag,text){const el={tag,text,setAttribute(k,v){this[k]=v}};parent.push(el);return el}
let change;
function loadPlan(data){change=data}
eval(src.slice(src.indexOf('function stepList('),src.indexOf('function plannerEditor(')));
const item={id:8,title:'Draft',revision:3,active:true,steps:[{label:'First',checked:true},{label:'Second',checked:false}]};
stepList(card,item);
assert.equal(card[0].value,1);
assert.equal(card[0].max,2);
assert.ok(card[3].text.startsWith('Next'));
assert.equal(change,undefined);
card[3].onclick();
assert.deepEqual(change,{action:'step',id:8,revision:3,pos:1,checked:true});
card[2].onclick();
assert.equal(change.checked,false);
const future=[];
stepList(future,{...item,active:false});
assert.ok(future[2].disabled);
console.log('PASS planner progress, next step and undo');
