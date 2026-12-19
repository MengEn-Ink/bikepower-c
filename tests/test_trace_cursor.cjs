/* 从生产页面加载光标查询逻辑；可用 --compare <git版号> 比较同口径旧实现。 */
const fs = require('node:fs'), path = require('node:path');
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {performance} = require('node:perf_hooks');
const root = path.join(__dirname, '..'), file = 'tools/web/ble-monitor.html';
function load(html) {
  const functions = ['lowerBoundSample', 'traceWindowFor', 'nearestTraceSample', 'inspectTraceAtPointer', 'handleTraceKey'].map(name => {
    const start = html.indexOf('function '+name+'(');
    assert.notEqual(start, -1);
    return html.slice(start, html.indexOf('\n}', start)+2);
  }).join('\n');
  return new Function(`let tracePaused=false,tracePauseAt=0,traceRangeMs=0,traceSelectedTime=null,singleDevice;
    let selected=null;const TRACE_PLOT={left:0,right:900};const $=()=>({getBoundingClientRect:()=>({width:900,left:0})});
    function renderTraceCursor(rec,sample){selected=sample.t} function hideTraceInspector(){selected=null}
    ${functions}
    return {setup(rec,ms,paused,at){singleDevice=rec;traceRangeMs=ms;tracePaused=paused;tracePauseAt=at;selected=traceSelectedTime=null},
      pointer(x){inspectTraceAtPointer({clientX:x});return selected},key(key){handleTraceKey({key,preventDefault(){}});return selected}}`)();
}
const makeRec = n => ({history:Array.from({length:n},(_,i)=>({t:1000+200*i})),sessionStartedAt:1000,sessionEndedAt:1000+200*(n-1)});
const current=load(fs.readFileSync(path.join(root,file),'utf8'));
function check(api) {
  let rec=makeRec(10);api.setup(rec,600,true,2200);
  assert.equal(api.pointer(-1),1600);assert.equal(api.pointer(901),2200);assert.equal(api.pointer(150),1600);
  assert.equal(api.key('Home'),1600);assert.equal(api.key('ArrowLeft'),1600);assert.equal(api.key('End'),2200);
  assert.equal(api.key('ArrowRight'),2200);assert.equal(api.key('ArrowLeft'),2000);
  api.setup(makeRec(1),0,false,0);assert.equal(api.pointer(450),1000);
  api.setup(makeRec(0),0,false,0);assert.equal(api.pointer(450),null);
  api.setup(rec,100,true,1150);assert.equal(api.pointer(10),null);
}
check(current);
console.log('PASS: 截止时间、窗口首尾、等距样本、键盘、空窗与单样本');
if(process.argv[2]==='--compare'){
  const rev=process.argv[3];assert.match(rev,/^[a-zA-Z0-9_.-]+$/);
  const prior=load(execFileSync('git',['show',rev+':'+file],{cwd:root,encoding:'utf8',maxBuffer:4e6}));check(prior);
  for(const n of [150,5000,50000]){
    const rec=makeRec(n);const loops=1000;
    function time(api){api.setup(rec,0,false,0);let sum=0;const start=performance.now();
      for(let i=0;i<loops;i++)sum+=api.pointer((i*71)%901);return [1000*(performance.now()-start)/loops,sum];}
    const before=[],after=[];time(prior);time(current);
    for(let t=0;t<7;t++){let a,b;if(t%2){b=time(current);a=time(prior);}else{a=time(prior);b=time(current);}assert.equal(a[1],b[1]);before.push(a[0]);after.push(b[0]);}
    const med=a=>a.sort((x,y)=>x-y)[3];const a=med(before),b=med(after);
    console.log(`${n} samples: ${a.toFixed(3)} -> ${b.toFixed(3)} us/op, ${(a/b).toFixed(1)}x (7 paired runs, DOM stub)`);
  }
}
