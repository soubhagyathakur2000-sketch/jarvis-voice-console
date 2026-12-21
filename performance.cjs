'use strict';
const assert=require('node:assert/strict');
const src=require('fs').readFileSync((process.argv[2]||__dirname)+'/JarvisHUD.py','utf8');
function part(start,end){
 const i=src.indexOf(start),j=src.indexOf(end,i);
 assert(i>=0&&j>i);
 return src.slice(i,j);
}
const noop=()=>{},tau=Math.PI*2,innerWidth=1110,devicePixelRatio=2;
const cv={clientWidth:1110,clientHeight:656},eq={clientWidth:200,clientHeight:100,set width(x){this.w=Math.floor(x)},get width(){return this.w},set height(x){this.h=Math.floor(x)},get height(){return this.h}};
const ctx=new Proxy({createRadialGradient:()=>({addColorStop:noop})},{get:(obj,k)=>obj[k]??noop});
const document={hidden:false,body:{classList:{contains:()=>false}},createElement:()=>({getContext:()=>ctx}),addEventListener:noop};
let pending,closed=false,economy=false,conserveSpeech=false;
const setTimeout=(fn,ms)=>{assert.equal(ms,30000);pending=fn},clearTimeout=()=>pending=null;
const reduceMotion={addEventListener:noop},wakeDisplay=noop;
eval(part('let W,H,scale,prev=', 'function layer(')+part('function layer(', '\n')+
 part('let releaseTimer=0;', 'const layoutObserver=')+`
 resize();
 const initial=plates;
 assert.equal(plates.length,5);
 const pixels=()=>plates.reduce((sum,p)=>sum+p.canvas.width**2,0);
 const savings=1-pixels()/(5*plates[0].canvas.width**2);
 assert(savings>.39);
 resize();assert.equal(initial,plates);
 document.hidden=true;dashboardVisibility();assert(pending);
 document.hidden=false;dashboardVisibility();assert(!pending);assert.equal(initial,plates);
 document.hidden=true;dashboardVisibility();pending();resize();
 assert.equal(plates.length,0);assert(initial.every(p=>p.canvas.width===1));
 assert.equal(cv.width,1);assert.equal(eq.width,1);
 document.hidden=false;dashboardVisibility();assert.equal(plates.length,5);
 economy=true;resize();assert.equal(dpr,.9);
 conserveSpeech=true;resize();assert.equal(dpr,.75);
 console.log('PASS dashboard buffers, hidden tab recovery and pressure modes. Layer pixel reduction '+(100*savings).toFixed(1)+'%');
`);
