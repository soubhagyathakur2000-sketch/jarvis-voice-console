const assert=require('node:assert/strict');
const src=require('fs').readFileSync((process.argv[2]||__dirname)+'/JarvisHUD.py','utf8');
const performance={now:()=>now},voicePanel={open:false},ctrl={},stats={},$=()=>stats;
let serial=1,now=0,calls=0,conserveSpeech=false,closed=false,size=24000;
const audioCtx={decodeAudioData:async()=>({length:size,numberOfChannels:1})};
const api=async(path)=>{assert.equal(path,'speech');calls++;return {ok:true,arrayBuffer:async()=>new ArrayBuffer(0)}};
const code=src.slice(src.indexOf('const replayClips='),src.indexOf('async function prepareAudio('));
const cache=eval(code+'\n;({synthesizeClip,clearReplay,count:()=>replayClips.size,bytes:()=>replayBytes})');
const payload={text:'Ready, sir.',voice:'jarvis',hindiVoice:'hm_omega',speed:1};
const play=(overrides={})=>cache.synthesizeClip({...payload,...overrides},serial);
(async()=>{
 const first=await play();
 assert.equal(await play(),first);
 assert.equal(calls,1);
 for(const changed of [{voice:'george'},{speed:0.95},{hindiVoice:'hf_beta'},{text:'Okay.'}]){
  assert.notEqual(await play(changed),first)
 }
 assert.equal(calls,5);
 now=90001;assert.notEqual(await play(),first);
 assert.equal(calls,6);
 for(let i=0;i<15;i++)await play({text:String(i)});
 assert.equal(cache.count(),8);
 size=88000;
 for(let i=0;i<6;i++)await play({text:'long '+i});
 assert.ok(cache.bytes()<=1048576);
 cache.clearReplay();
 voicePanel.open=true;await play();voicePanel.open=false;
 conserveSpeech=true;await play();conserveSpeech=false;
 assert.equal(cache.count(),0);
 const waiting=play();cache.clearReplay();await waiting;
 assert.equal(cache.count(),0);
 const stale=play();serial++;
 assert.equal(await stale,undefined);
 assert.equal(cache.count(),0);
 console.log('PASS repeat synthesis, settings, limits, expiry, reset and cancellation');
})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>cache.clearReplay());
