'use strict';
const assert=require('node:assert/strict');
const src=require('fs').readFileSync((process.argv[2]||__dirname)+'/JarvisHUD.py','utf8');
const controls={},$=id=>controls[id]??={focus(){}};
let pixels=new Uint8ClampedArray(64*64*4),fills=0,requests=[];
const shot={width:64,height:64,hidden:false};
const ctx={drawImage(source){assert.equal(source,shot)},getImageData(){return {data:pixels.slice()}},fillRect(){fills++}};
const document={createElement:()=>({getContext:()=>ctx})};
$('compareMap').getContext=()=>ctx;
let reviewJPEG='first',progressPrior=null,screenPrior=null,frameVersion=1,frameRequest;
function clearFrame(){reviewJPEG='';clearComparison()}
function setProgress(p){progressPrior=p}
async function api(path,body){requests.push(body);return {json:async()=>({answer:'Verified'})}}
const code=src.slice(src.indexOf('let baseline=null;'),src.indexOf("$('nextScreen').onclick="))+
 src.slice(src.indexOf('async function askScreen('),src.indexOf('const noticeKey='));
const {compareReview,clearComparison,replaceFrame,askScreen,first}=eval(code+
 '\n;({compareReview,clearComparison,replaceFrame,askScreen,first:()=>baseline})');
(async()=>{
 pixels[0]=100; $('pinReview').onclick();
 const initial=first().pixels;
 replaceFrame();assert.equal(first().pixels,initial);
 reviewJPEG='second';compareReview();
 assert.match($('compareStatus').textContent,/No substantial/);
 pixels.fill(255,64*60*4);compareReview();
 assert.equal($('compareMap').hidden,false);assert.ok(fills>0);
 assert.match($('compareStatus').textContent,/bottom/);
 shot.width=65;compareReview();
 assert.match($('compareStatus').textContent,/Size mismatch/);
 assert.equal($('compareMap').hidden,true);
 assert.equal(requests.length,0);
 shot.width=64;compareReview();
 $('screenTask').value='verify';$('screenQuestion').value='Is it ready?';$('lang').value='en';
 await askScreen(false);
 assert.deepEqual(requests,[{image:'second',question:'Is it ready?',task:'verify',language:'en'}]);
 assert.equal(first(),null);assert.ok(initial.every(x=>x===0));
 assert.equal($('compareMap').hidden,true);
 assert.equal($('pinReview').hidden,true);
 console.log('PASS local comparison, mismatch, clearing and image isolation');
})().catch(e=>{console.error(e);process.exitCode=1});
