'use strict';
const assert=require('node:assert/strict');
const src=require('fs').readFileSync((process.argv[2]||__dirname)+'/JarvisHUD.py','utf8');
const sampleRate=16000,frames=[];
class AudioWorkletProcessor{constructor(){this.port={postMessage:x=>frames.push(x)}}}
let Gate;
function registerProcessor(name,cl){Gate=cl}
eval(src.split('const gateCode=' + String.fromCharCode(96))[1].split(String.fromCharCode(96)+';')[0]);
const gate=new Gate();
gate.port.onmessage({data:'wake'});
function input(n,v){gate.process([[new Float32Array(n*640).fill(v)]])}
input(8,0);input(2,.1);input(7,0);
assert.equal(frames.length,0);
input(98,.1);input(8,0);
assert.equal(frames.length,0);
input(6,.1);input(6,0);
assert.equal(frames.length,1);
gate.port.onmessage({data:'paused'});
input(6,.1);input(6,0);
assert.equal(frames.length,1);
let hands={phase:'wake'},serial=1,now=0,starts=0;
const micBlocked=false,closed=false,mode='idle',document={hidden:false,querySelector:()=>null};
const performance={now:()=>now},audioCtx={sampleRate},canInterrupt=()=>false;
const pending=[],checks=[],waveClip=c=>c,$=()=>({}),record=()=>starts++;
function api(path,clip){checks.push(clip);return new Promise(resolve=>pending.push(matched=>resolve({json:async()=>({matched})})))}
const send=eval(src.slice(src.indexOf('let wakeChecks='),src.indexOf('async function toggleHands('))+'\n;gateEvent');
const flush=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 const fire=clip=>send(hands,{clip});
 fire(1);fire(2);fire(3);
 assert.deepEqual(checks,[1]);pending.shift()(null);await flush();
 assert.deepEqual(checks,[1,3]);fire(4);pending.shift()('wake');await flush();
 assert.equal(starts,1);assert.equal(checks.length,2);
 fire(5);fire(6);now+=2000;pending.shift()(null);await flush();
 assert.equal(checks.length,3);
 fire(7);fire(8);serial++;pending.shift()('wake');await flush();
 assert.equal(starts,1);assert.equal(checks.length,4);
 document.hidden=true;fire(9);assert.equal(checks.length,4);
 console.log('PASS wake gate, long input, retry, expiry, stale result and hidden tab');
})().catch(e=>{console.error(e);process.exitCode=1});
