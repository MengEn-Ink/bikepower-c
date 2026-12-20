/* Pages 新手导览：未连接只走 4 步，连接后追加监控 3 步；每步取景都命中可见目标。 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('./web-flash/node_modules/playwright');
const root = path.join(__dirname, '..');

function near(a, b, tol = 2) { return Math.abs(a - b) <= tol; }

async function routeSite(page) {
  await page.route('**/*', route => {
    const u = new URL(route.request().url());
    if (u.hostname === 'fonts.googleapis.com' || u.hostname === 'fonts.gstatic.com') {
      return route.fulfill({ status: 200, contentType: 'text/css', body: '' });
    }
    if (u.hostname !== 'tour.test') return route.abort();
    if (u.pathname.endsWith('.json')) return route.fulfill({ json: { available: false } });
    const rel = u.pathname === '/' ? 'ble-monitor.html' : u.pathname.replace(/^\/+/, '');
    const file = path.join(root, 'tools/web', rel);
    if (!fs.existsSync(file)) return route.fulfill({ status: 404 });
    const type = rel.endsWith('.js') ? 'text/javascript' : rel.endsWith('.css') ? 'text/css' :
      rel.endsWith('.svg') ? 'image/svg+xml' : rel.endsWith('.png') ? 'image/png' :
      rel.endsWith('.jpg') ? 'image/jpeg' : rel.endsWith('.mp4') ? 'video/mp4' : 'text/html';
    return route.fulfill({ path: file, contentType: type });
  });
}

async function openPage(browser, theme = 'light') {
  const context = await browser.newContext({ viewport: { width: 1440, height: 950 }, colorScheme: theme });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await routeSite(page);
  await page.addInitScript(theme => {
    localStorage.setItem('bikepower.theme.v1', theme);
    localStorage.setItem('bikepower.onboarding.v1', JSON.stringify({ version: '1', status: 'completed', tour: 'completed', flash: 'new', neverShow: true }));
    sessionStorage.setItem('bikepower.linkgate.skip.v1', '1');
  }, theme);
  await page.goto('https://tour.test/');
  await page.waitForSelector('#mode-home .home-hero h1');
  return { context, page, errors };
}

async function startFromHelp(page) {
  await page.locator('#help-btn').click();
  await page.locator('#help-menu .help-item').filter({ hasText: '重新开始新手引导' }).click();
  await page.waitForSelector('#ob-pop:not(.hidden) .tour-title');
  await page.waitForTimeout(450);
}

async function snapshot(page) {
  return page.evaluate(() => {
    const pop = document.getElementById('ob-pop');
    const hole = document.getElementById('ob-hole');
    const step = tourSteps[tourIndex];
    const target = obFindTarget(step.target);
    const tr = target ? target.getBoundingClientRect() : null;
    const hr = hole.getBoundingClientRect();
    const pr = pop.getBoundingClientRect();
    const buttons = [...pop.querySelectorAll('.tour-nav .btn')].map(b => ({ text: b.textContent, h: Math.round(b.getBoundingClientRect().height), w: Math.round(b.getBoundingClientRect().width), scrollH: b.scrollHeight, clientH: b.clientHeight, white: getComputedStyle(b).whiteSpace }));
    return {
      total: tourSteps.length, index: tourIndex, target: step.target, mode: currentMode,
      kicker: pop.querySelector('.tour-kicker')?.textContent || '',
      title: pop.querySelector('.tour-title')?.textContent || '',
      body: pop.querySelector('.tour-body')?.textContent || '',
      popHidden: pop.classList.contains('hidden'), holeHidden: hole.classList.contains('hidden'),
      targetRect: tr ? { x: tr.x, y: tr.y, w: tr.width, h: tr.height } : null,
      holeRect: { x: hr.x, y: hr.y, w: hr.width, h: hr.height },
      popRect: { x: pr.x, y: pr.y, w: pr.width, h: pr.height },
      viewport: { w: innerWidth, h: innerHeight }, buttons,
    };
  });
}

function assertStepReady(s, label) {
  assert.equal(s.popHidden, false, `${label}: 导览卡可见`);
  assert.ok(s.targetRect && s.targetRect.w > 0 && s.targetRect.h > 0, `${label}: 目标锚点可见 (${s.target})`);
  assert.equal(s.holeHidden, false, `${label}: 聚光灯取景框可见 (${s.target})`);
  assert.ok(s.targetRect.y >= 0 && s.targetRect.y + s.targetRect.h <= s.viewport.h + 2, `${label}: 目标在视口内 (${s.target}) ${s.targetRect.y}+${s.targetRect.h}/${s.viewport.h}`);
  // 取景框 = 目标框外扩 6px 并夹在视口内 3px 边缘内
  const pad = 6, clampLo = 3;
  const expL = Math.max(clampLo, s.targetRect.x - pad);
  const expT = Math.max(clampLo, s.targetRect.y - pad);
  assert.ok(near(s.holeRect.x, expL, 2), `${label}: 取景框左边对齐 (${s.holeRect.x} vs ${expL})`);
  assert.ok(near(s.holeRect.y, expT, 2), `${label}: 取景框上边对齐 (${s.holeRect.y} vs ${expT})`);
  assert.ok(s.holeRect.w >= Math.min(s.targetRect.w, s.viewport.w - 6) - 2, `${label}: 取景框宽度覆盖目标 (${s.holeRect.w} vs ${s.targetRect.w})`);
  assert.ok(s.holeRect.h >= Math.min(s.targetRect.h, s.viewport.h - 6) - 2, `${label}: 取景框高度覆盖目标 (${s.holeRect.h} vs ${s.targetRect.h})`);
  assert.ok(s.popRect.x >= 0 && s.popRect.y >= 0 && s.popRect.x + s.popRect.w <= s.viewport.w + 1 && s.popRect.y + s.popRect.h <= s.viewport.h + 1, `${label}: 导览卡在视口内`);
  for (const b of s.buttons) assert.ok(b.h <= 40 && b.h >= 30, `${label}: 导航按钮保持单行高度 (${b.text} ${b.h}px)`);
}

async function advance(page) {
  const last = await page.evaluate(() => tourIndex >= tourSteps.length - 1);
  await page.locator('#ob-pop .tour-nav .btn.primary').click();
  if (last) {
    await page.waitForFunction(() => document.getElementById('ob-pop').classList.contains('hidden'));
  } else {
    await page.waitForTimeout(520);
  }
}

async function runTheme(browser, theme) {
  const { context, page, errors } = await openPage(browser, theme);
  try {
    // 1) 未连接：4 步，覆盖胶囊 / 导航 / 一键刷写 / 帮助
    await startFromHelp(page);
    const first = await snapshot(page);
    assert.equal(first.total, 4, '未连接引导只包含 4 步');
    const expectedDisconnected = ['pill', 'nav', 'flash-target', 'help'];
    for (let i = 0; i < 4; i++) {
      const s = await snapshot(page);
      assert.equal(s.index, i);
      assert.equal(s.target, expectedDisconnected[i]);
      assert.equal(s.kicker, String(i + 1).padStart(2, '0') + ' · ' + ['主连接', '工具导航', '一键刷写', '随时回来'][i]);
      if (i === 2) assert.equal(s.mode, 'flash', '一键刷写步骤切到固件刷写页');
      assertStepReady(s, `${theme} disconnected step ${i + 1}`);
      if (i === 1) assert.match(s.title, /刷写、监控、诊断与手册/, '导航标题覆盖当前任务分组');
      if (i === 2) assert.match(s.body, /目标固件面板/, '刷写步骤说明目标固件面板');
      if (i === 3) assert.match(s.body, /重新开始本导览.*打开连接门.*切换主题/, '帮助步骤描述当前菜单入口');
      await advance(page);
    }
    assert.equal(await page.evaluate(() => localStorage.getItem('bikepower.onboarding.v1') && JSON.parse(localStorage.getItem('bikepower.onboarding.v1')).status), 'completed', '未连接导览可正常完成');

    // 2) 连接蓝牙后：7 步，追加设备栏 / 实时数据 / 底部面板
    await page.evaluate(() => {
      const t0 = Date.now() - 60000, history = [];
      for (let i = 0; i <= 60; i++) history.push({ t: t0 + i * 1000, power: Math.round(218 + 20 * Math.sin(i / 6)), cadence: 86, hr: 142, speed: 31 });
      const rec = {
        device: { name: 'BP_3AEE', id: '10:20:BA:CC:3A:EE' }, server: { connected: true },
        latest: { ...history[history.length - 1], ftmsPower: null }, history,
        sessionStartedAt: t0, sessionEndedAt: history[history.length - 1].t,
        notifyTimes: { cps: Date.now(), hr: Date.now(), ftms: Date.now(), lastNotifyAt: Date.now() },
        subscriptions: { cps: true, hr: true, ftms: true }, services: [], info: { manufacturer: 'BikePower', model: 'ESP32-C3', firmware: 'generic-c3-v4.5.3' },
      };
      singleDevice = rec;
      refreshBleVisibility();
    });
    await startFromHelp(page);
    const connected = await snapshot(page);
    assert.equal(connected.total, 7, '连接后引导包含 7 步');
    const expectedConnected = ['pill', 'nav', 'flash-target', 'rail', 'stage', 'panel', 'help'];
    for (let i = 0; i < 7; i++) {
      const s = await snapshot(page);
      assert.equal(s.index, i);
      assert.equal(s.target, expectedConnected[i]);
      assert.equal(s.kicker, String(i + 1).padStart(2, '0') + ' · ' + ['主连接', '工具导航', '一键刷写', '左侧设备栏', '实时数据', '底部工具窗', '随时回来'][i]);
      if (i >= 3 && i <= 5) assert.equal(s.mode, 'connect', '监控步骤切到实时监控页');
      assertStepReady(s, `${theme} connected step ${i + 1}`);
      if (i === 5) assert.equal(await page.locator('#ide-dock').getAttribute('data-open'), '1', '底部面板步骤自动展开 GATT 窗口');
      await advance(page);
    }
    assert.equal(await page.evaluate(() => JSON.parse(localStorage.getItem('bikepower.onboarding.v1')).status), 'completed', '连接状态导览可正常完成');
    assert.deepEqual(errors, [], '无页面脚本错误');
  } finally {
    await context.close();
  }
  console.log(`PASS onboarding tour ${theme}: disconnected 4 steps + connected 7 steps, anchors/holes/popups aligned`);
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    await runTheme(browser, 'light');
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
