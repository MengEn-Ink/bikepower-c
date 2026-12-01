/* 实际生产健康检查函数的纯状态回归；不启动BLE或修改生产函数。 */
const assert = require('node:assert/strict');
const test = require('node:test');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync(require('node:path').join(__dirname,'../tools/web/ble-monitor.html'),'utf8');
const start = html.indexOf('async function healthFinalize(success){');
const end = html.indexOf('\nfunction exportHealthReport()',start);
const steps = ['env','support','device','dis','gatt','sub','window','config'];
async function run(statuses, complete) {
  const nodes=new Map(), results={};
  steps.forEach((id,i)=>{if(statuses[i])results[id]={status:statuses[i],detail:id,stat:''};});
  const c={healthState:{results,subs:[],device:null,services:[],samples:[],info:{},onDisconnect:null,windowStats:{duration_ms:10030,per_key:{cps:{count:10,hz:1}}}},HEALTH_STEPS:steps.map(id=>({id,title:id})),navigator:{userAgent:'test',language:'zh-CN',platform:'Win32'},location:{protocol:'https:',origin:'https://test.invalid'},window:{isSecureContext:true},sha256Hex:async()=>'',disconnectPageGatt(){},$:id=>{if(!nodes.has(id))nodes.set(id,{style:{},textContent:'',className:''});return nodes.get(id);}};
  vm.runInNewContext(html.slice(start,end),c); await c.healthFinalize(complete);
  return {report:c.healthState.report,badge:nodes.get('health-badge'),running:c.healthState.running};
}
test('流程完整且全部PASS才是ok',async()=>{const r=await run(steps.map(()=> 'pass'),true);assert.equal(r.report.overall,'ok');assert.equal(r.report.completed,true);assert.equal(r.badge.textContent,'检查通过');assert.equal(r.running,false);});
test('任何FAIL即issues，不因完成而变ok',async()=>{for(const complete of [true,false]){const values=steps.map(()=> 'pass');values[6]='fail';const r=await run(values,complete);assert.equal(r.report.overall,'issues');assert.equal(r.badge.className,'badge err');}});
test('WARN不当PASS，缺失/运行/提前终止为incomplete',async()=>{const a=steps.map(()=> 'pass');a[1]='warn';assert.equal((await run(a,true)).report.overall,'warnings');for(const status of [undefined,'running','pending']){const b=steps.map(()=> 'pass');b[4]=status;assert.equal((await run(b,true)).report.overall,'incomplete');}assert.equal((await run(steps.map(()=> 'pass'),false)).report.overall,'incomplete');});
test('可用性返回true/false、缺失和异常不混淆',async()=>{
  const from=html.indexOf('    let avail=null;'),to=html.indexOf('    // Step 3: device + connect',from);
  assert.ok(from>=0&&to>from);
  for(const [value,expected] of [[async()=>true,'pass'],[async()=>false,'warn'],[undefined,'warn'],[async()=>{throw Error('拒绝')},'warn']]){
    let actual;const c={navigator:{bluetooth:{getAvailability:value}},setHealthStep:(id,status,detail)=>actual={status,detail}};
    vm.runInNewContext('(async()=>{'+html.slice(from,to)+'})()',c);await new Promise(r=>setImmediate(r));
    assert.equal(actual.status,expected);if(value!==undefined&&expected==='pass')assert.match(actual.detail,/true/);else assert.doesNotMatch(actual.detail,/getAvailability\(\) = true/);
  }
});
test('报告留实际窗口统计且明确不是无线丢包率',async()=>{const r=await run(steps.map(()=> 'pass'),true);assert.equal(r.report.notifications.window_stats.duration_ms,10030);assert.match(r.report.notifications.measurement_scope,/not radio packet loss/);assert.doesNotMatch(html,/频率与丢帧统计|原始通知样本按最多 5 条/);});
