/* Pages 三分区导航和统一版式回归，不触发真实设备请求。 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('./web-flash/node_modules/playwright');
const web = path.join(__dirname, '../tools/web');
const screenshots = path.join(__dirname, 'reports/pages-layout');
fs.mkdirSync(screenshots, { recursive: true });
const routes = [['manual', 'guide'], ['flash', 'device'], ['connect', 'device'],
  ['compare', 'device'], ['device-status', 'diagnostics'], ['inspector', 'diagnostics'], ['health', 'diagnostics']];
(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.BIKEPOWER_CHROMIUM_PATH || undefined });
  try {
    for (const theme of ['light', 'dark']) {
      for (const width of [900, 1280, 1600]) {
        const page = await browser.newPage({ viewport: { width, height: 1000 }, colorScheme: theme });
        const errors = [];
        page.on('pageerror', e => errors.push(e.message));
        await page.route('**/*', route => {
          const url = new URL(route.request().url());
          if (url.hostname !== 'layout.test') return route.abort();
          if (url.pathname.endsWith('.json')) return route.fulfill({ json: { available: false } });
          const name = url.pathname === '/' ? 'ble-monitor.html' : path.basename(url.pathname);
          const source = path.join(web, name);
          if (!fs.existsSync(source) || !/\.(html|css|js)$/.test(name)) return route.fulfill({ status: 404 });
          return route.fulfill({ path: source, contentType: name.endsWith('.css') ? 'text/css' : name.endsWith('.js') ? 'text/javascript' : 'text/html' });
        });
        await page.addInitScript(theme => {
          localStorage.setItem('bikepower.theme.v1', theme);
          Object.defineProperty(navigator, 'bluetooth', { value: { getDevices: async () => [], requestDevice: async () => { throw Error('禁止设备请求'); } } });
        }, theme);
        await page.goto('https://layout.test/');
        await page.locator('#operations [data-button-demo]').waitFor();
        assert.equal(await page.locator('.manual-toc').isVisible(), width >= 1240, '桌面显示左侧目录，窄屏折叠为详细目录');
        assert.equal(await page.locator('.home-directory').isVisible(), width < 1240);
        const order = await page.evaluate(() => {
          const nodes = ['.manual-hero', '#operations', '.home-tasks', '.home-directory'].map(s => document.querySelector(s));
          return nodes.every((n, i) => i === 0 || (nodes[i - 1].compareDocumentPosition(n) & Node.DOCUMENT_POSITION_FOLLOWING));
        });
        assert.equal(order, true, '首页先介绍和演示，后任务与目录');
        assert.equal(await page.locator('.home-directory').getAttribute('open'), null);
        const overlap = await page.evaluate(() => {
          const a = document.querySelector('.mode-select').getBoundingClientRect();
          const b = document.querySelector('.masthead-right').getBoundingClientRect();
          return a.right > b.left + 1 && a.top < b.bottom && b.top < a.bottom;
        });
        assert.equal(overlap, false, '导航不遮挡常驻指标与连接入口');
        assert.ok(await page.locator('.help-label').evaluate(n => n.getBoundingClientRect().height < 30), '帮助文字不可挤成两行');
        for (const [mode, cluster] of routes) {
          await page.locator(`[data-nav-cluster="${cluster}"] > summary`).click();
          await page.locator(`.mode-btn[data-mode="${mode}"]`).click();
          assert.equal(await page.locator(`#mode-${mode}`).isVisible(), true);
          assert.equal(await page.locator(`.mode-btn[data-mode="${mode}"]`).getAttribute('aria-current'), 'page');
          assert.equal(await page.locator(`[data-nav-cluster="${cluster}"]`).evaluate(n => n.classList.contains('is-active')), true);
          assert.equal(await page.locator('.tool-cluster[open]').count(), 0, '选中后菜单关闭');
          assert.equal(await page.locator('h1:visible').count(), 1, '每个工具页只有一个可见 h1 ' + mode);
          assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '全站无横向溢出 ' + width + ' ' + mode);
          if (width === 1280) await page.screenshot({ path: path.join(screenshots, `pages-layout-${mode}-${theme}.png`), animations: 'disabled' });
        }
        await page.locator('[data-nav-cluster="device"] > summary').click();
        await page.keyboard.press('Escape');
        assert.equal(await page.locator('.tool-cluster[open]').count(), 0);
        assert.equal(await page.locator('[data-nav-cluster="device"] > summary').evaluate(n => n === document.activeElement), true);
        await page.locator('[data-nav-cluster="diagnostics"] > summary').click();
        await page.locator('#mode-health h1').click();
        assert.equal(await page.locator('.tool-cluster[open]').count(), 0);
        if (width === 1280 && theme === 'light') {
          await page.emulateMedia({ reducedMotion: 'reduce' });
          await page.locator('[data-nav-cluster="guide"] > summary').click();
          await page.locator('.mode-btn[data-mode="manual"]').click();
          await page.locator('#cap-btn').click();
          await page.locator('#connect-gate').waitFor({ state: 'visible' });
          for (let i = 0; i < 8; i++) {
            await page.keyboard.press('Tab');
            assert.equal(await page.evaluate(() => !!document.activeElement.closest('#connect-gate')), true, '连接门焦点不得逃到背景');
          }
          await page.evaluate(() => gateSuccess({ device: { name: 'BP_TEST', id: 'fake' }, server: { connected: true }, services: [], info: {} }));
          await page.waitForFunction(() => document.getElementById('gate-connect').textContent.includes('立即进入'));
          await page.locator('#gate-connect').click();
          await page.waitForTimeout(150);
          assert.equal(await page.evaluate(() => currentMode), 'manual', '手册页连接后进入使用手册');
          assert.equal(await page.locator('#ob-pop').isVisible(), true, '勾选导览后连接成功启动新手引导');
          await page.evaluate(() => endOnboardingTour(false));
        }
        assert.deepEqual(errors, []);
        console.log(`PASS layout: ${theme} ${width}px, 七路由、菜单、首屏顺序、无溢出`);
        await page.close();
      }
    }
    const shortPage = await browser.newPage({ viewport: { width: 1366, height: 768 }, colorScheme: 'light' });
    await shortPage.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.hostname !== 'layout.test') return route.abort();
      if (url.pathname.endsWith('.json')) return route.fulfill({ json: { available: false } });
      const name = url.pathname === '/' ? 'ble-monitor.html' : path.basename(url.pathname);
      const source = path.join(web, name);
      if (!fs.existsSync(source) || !/\.(html|css|js)$/.test(name)) return route.fulfill({ status: 404 });
      return route.fulfill({ path: source, contentType: name.endsWith('.css') ? 'text/css' : name.endsWith('.js') ? 'text/javascript' : 'text/html' });
    });
    await shortPage.addInitScript(() => {
      try { sessionStorage.setItem('bikepower.linkgate.skip.v1', '1'); } catch (_) {}
      Object.defineProperty(navigator, 'bluetooth', { value: { getDevices: async () => [], requestDevice: async () => { throw Error('禁止设备请求'); } } });
    });
    await shortPage.goto('https://layout.test/#/monitor');
    await shortPage.waitForTimeout(500);
    if (await shortPage.locator('#connect-gate').isVisible()) await shortPage.locator('.gate-x').click();
    assert.equal(await shortPage.locator('#ide-dock').getAttribute('data-open'), '0', '短屏默认收起底部面板');
    assert.equal(await shortPage.evaluate(() => document.getElementById('telemetry-bar').classList.contains('hidden')), true, '未连接不显示破折号指标');
    assert.ok(await shortPage.evaluate(() => {
      const grid = document.querySelector('#mode-connect .monitor-grid').getBoundingClientRect();
      const dock = document.getElementById('ide-dock').getBoundingClientRect();
      return grid.bottom <= dock.top + 1;
    }), '短屏监控主区不被底部面板遮挡');
    await shortPage.locator('[data-nav-cluster="device"] > summary').click();
    await shortPage.locator('.mode-btn[data-mode="flash"]').click();
    assert.ok(await shortPage.evaluate(() => document.getElementById('firmware-preparation').getBoundingClientRect().top < innerHeight), '短屏刷写页主操作在首屏内');
    await shortPage.close();
    console.log('PASS layout: 1366x768 短屏折叠面板、监控不遮挡、刷写主操作首屏可见');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
