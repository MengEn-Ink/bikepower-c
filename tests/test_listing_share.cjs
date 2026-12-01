/* 客户文案与固定提示回归，不访问设备。 */
const assert = require('node:assert/strict');
const test = require('node:test');
const api = require('../tools/web/listing-share');
const { generate, normalize, review, withBoundary, versionStatus, BOUNDARY } = api;
const base = { model: 'ESP32-C3', condition: '使用过，有轻微划痕', accessories: '仅设备', platforms: ['Zwift', 'MyWhoosh', '顽鹿', '骑鬥'], features: ['cycling', 'buttons', 'wifi', 'analysis'] };
test('客户标题不含芯片或安装术语，介绍功能、平台与使用', () => {
  const d = generate({ ...base, version: 'v4.4.2', tested: ['Zwift'] });
  assert.equal(d.title, 'BikePower 蓝牙运动助手'); assert.match(d.body, /轻微划痕/);
  assert.match(d.body, /本设备已测试：Zwift/); assert.match(d.body, /骑鬥如需同屏显示心率/);
  assert.match(d.body, /至少 2 秒后松开，3 秒内再按一次/);
  assert.match(d.body, /电脑查看数据/); assert.match(d.body, /Chrome \/ Edge/);
  assert.match(d.body, /【功能特点】/); assert.match(d.body, /【支持平台】/); assert.match(d.body, /【怎么使用】/);
  assert.doesNotMatch(d.text, /ESP32|已刷|固件|DIY|CPS|GATT|Web Bluetooth|W\/kg|CPU|遥测|采样窗口|v4\.4\.2|闲鱼|售卖|购买|交易/);
  assert.doesNotMatch(d.body, /https?:\/\/|12345678|刷等级|全平台通用|精准传输|一经售出/);
  assert.deepEqual(review(d.title, d.body), []);
});
test('版本核对保持但不写入客户文案', () => {
  assert.equal(versionStatus('v4.4.2').kind, 'known'); assert.equal(versionStatus('v999.0.0').kind, 'unknown');
  assert.equal(versionStatus('latest').kind, 'invalid'); assert.equal(versionStatus('').kind, 'empty');
  assert.doesNotMatch(generate({ ...base, version: 'v999.0.0' }).body, /v999|未填写|参考清单/);
  assert.match(generate(base).body, /使用前请确认/);
});
test('全部功能与精简版用通俗说明并保留操作和固定提示', () => {
  const d = generate({ ...base, features: Object.keys(api.FEATURES) });
  assert.match(d.body, /连接真实功率计/); assert.match(d.body, /连接功率计：先唤醒功率计/); assert.match(d.body, /跑步：在手机里切换/);
  assert.match(d.body, /不会自动改变骑行台阻力/); assert.match(d.body, /排查问题/);
  const brief = generate({ ...base, format: 'brief' });
  assert.ok(brief.body.length < generate(base).body.length);
  assert.ok(brief.body.endsWith(BOUNDARY)); assert.match(brief.body, /按住至少 2 秒/);
});
test('资料选填不造待填项，功能全取消不暗示桥接或骑行平台', () => {
  const off = generate({ ...base, features: [] });
  assert.doesNotMatch(off.body, /【功能特点】|【怎么使用】|【支持平台】|连接真实功率计/);
  const running = generate({ ...base, features: ['running'] });
  assert.match(running.body, /跑步模式/); assert.doesNotMatch(running.body, /【支持平台】/);
  const bare=generate({features:['cycling'],platforms:['Zwift']});
  assert.doesNotMatch(bare.body,/待填写|未填写|型号|已装|固件|【补充说明】/);
  assert.deepEqual(review(bare.title,bare.body),[]);
});
test('手动删除提示时导出仍附简短固定须知且不重复', () => {
  assert.equal(withBoundary('手动介绍').split(BOUNDARY).length - 1, 1);
  assert.equal(withBoundary(withBoundary('手动介绍')), withBoundary('手动介绍'));
  assert.ok(withBoundary('介绍').includes('模拟数据不代表真实运动表现'));
});
test('输入限制与控制字符、非法功能隔离保持', () => {
  const v = normalize({ model: 'a'.repeat(100), condition: '\u202e实物\u0001', features: ['cycling', 'unknown'], platforms: ['Zwift', 'Zwift'], tested: ['bad', 'Zwift'], version: '<script>' });
  assert.equal(v.model.length, 60); assert.equal(v.condition, '实物'); assert.deepEqual(v.features, ['cycling']); assert.deepEqual(v.platforms, ['Zwift']); assert.deepEqual(v.tested, ['Zwift']); assert.equal(v.version, '');
  assert.equal(api.clean('🙂'.repeat(501)).length, 1000);
});
test('明显违规用途与夸大检查保留，不保证审核通过', () => {
  assert.match(review('', '').join(), /不能为空/); assert.match(review('标题','【待填写成色】').join(),/填写/);
  for (const s of ['100%兼容', '官方认证', '永久质保', '不退不换', '全平台通用', '精准传输']) assert.match(review('标题', s).join(), /承诺/);
  for (const s of ['加微信', 'https://example.test/', '站外付款']) assert.match(review('标题', s).join(), /站外/);
  for (const s of ['代刷成绩', '刷等级']) assert.match(review('标题', s).join(), /违规/);
  assert.deepEqual(review('标题', withBoundary('介绍')), []);
});
