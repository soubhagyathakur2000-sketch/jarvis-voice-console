'use strict';
const assert=require('node:assert/strict');
const src=require('fs').readFileSync((process.argv[2]||__dirname)+'/JarvisHUD.py','utf8');
const noop=()=>{},window={addEventListener:noop},document={...window,hidden:false,querySelectorAll:()=>[]};
const nodes={},$=id=>nodes[id]??={style:{},classList:{toggle:noop,remove:noop},replaceChildren:noop};
const scheduled=new Map(),setTimeout=(fn,ms)=>{scheduled.set(fn,ms);return fn},clearTimeout=fn=>scheduled.delete(fn);
const amber='',neon='',renderUsage=noop,updateBuild=noop,checkNotices=noop,nextReminderCheck=Infinity,
 quietNow=()=>false,dpr=1,renderRatio=()=>1,startHandsOnce=noop,buttons=noop,stopBackground=noop,
 reset=noop,renderConfirm=noop,reminderTimer=0,hideNotice=noop,noticeRequest=null,clearSpeed=noop,
 showPad=noop,sessionStorage={removeItem:noop},show=noop;
let closed=false,hands=true,online=true,mode='idle',turns=['previous'],confirms=[],conserveSpeech,economy=false,
 earReady,ttsStatus,was,calls=0,response=null;
const disableHands=()=>hands=false;
async function api(path,body){
 calls++;assert.equal(path,'state');assert.equal(body,undefined);
 if(response===null)throw Error('offline');
 if(response.status)throw response;
 return {json:async()=>response};
}
const {poll,pollDelay}=eval(src.slice(src.indexOf('let pollTimer,pollBusy'),src.indexOf('function show(next,'))+';({poll,pollDelay})');
(async()=>{
 $('message').textContent='Previous answer';$('ram').textContent='92%';
 await poll();
 assert.equal($('message').textContent,'Previous answer');
 assert.equal($('ram').textContent,'—');assert.equal(hands,false);
 assert.equal($('retryState').hidden,false);assert.equal(scheduled.get(poll),750);
 response={};$('retryState').onclick();$('retryState').onclick();
 await new Promise(setImmediate);
 assert.equal(calls,2);assert.equal(scheduled.get(poll),1500);
 for(let i=0;i<6;i++)await poll();
 assert.equal(pollDelay(false),15000);
 response={chat:'Ready',ram:76,economy:false,ear:'Ready',voice:'Ready'};
 $('retryState').onclick();await new Promise(setImmediate);
 assert.equal(online,true);assert.equal($('retryState').hidden,true);
 assert.equal($('ram').textContent,'76%');assert.equal(scheduled.get(poll),5000);
 assert.equal($('message').textContent,'Previous answer');
 response={status:403};$('retryState').onclick();await new Promise(setImmediate);
 assert(closed);assert(!scheduled.size);assert($('retryState').hidden);
 assert.equal(calls,10);
 console.log('PASS outage, invalid state, single retry, backoff, recovery and expired session');
})().catch(e=>{console.error(e);process.exitCode=1});
