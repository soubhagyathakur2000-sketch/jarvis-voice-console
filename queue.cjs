const assert=require('assert'),src=require('fs').readFileSync(__dirname+'/JarvisHUD.py','utf8');
const box={children:[],replaceChildren(){this.children=[]}},$=()=>box;
function briefText(parent,tag,value){const node={children:[],value};parent.children.push(node);return node}
let edited=null;function clientEdit(r){edited=r}
eval(src.slice(src.indexOf('function salesQueue('),src.indexOf('function clientList(')));
const row={id:4,nextstep:'Review quote',company:'Sample',stage:'Lead'};
salesQueue({items:[row],priorities:[{id:4,reason:'Due now'}]});
assert.equal(edited,null);assert.equal(box.children[1].children[2].value,row.nextstep);
box.children[1].children[3].onclick();assert.strictEqual(edited,row);
salesQueue(null);assert.equal(box.children.length,0);console.log('PASS review and clear');
