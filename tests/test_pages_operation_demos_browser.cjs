/* 手册章节教学与手机演示回归；无线接口作为拒绝副作用的边界。 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('./web-flash/node_modules/playwright');
const root = path.join(__dirname, '..');
const web = path.join(root, 'tools/web');
const screenshots = path.join(__dirname, 'reports/pages-operation');
fs.mkdirSync(screenshots, { recursive: true });
(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const theme of ['light', 'dark']) {
      for (const width of [320, 390, 900, 1280]) {
        const page = await browser.newPage({ viewport: { width, height: 960 }, colorScheme: theme });
        const errors = [];
        const requested = [];
        page.on('request', request => requested.push(new URL(request.url()).pathname));
        page.on('pageerror', error => errors.push(error.message));
        await page.route('**/*', route => {
          const url = new URL(route.request().url());
          if (url.hostname !== 'example.test') return route.abort();
          if (url.pathname.endsWith('.json')) return route.fulfill({ json: { available: false } });
          const file = url.pathname === '/' ? 'ble-monitor.html' : path.basename(url.pathname);
          const source = path.join(web, file);
          if (!fs.existsSync(source) || !/\.(?:html|css|js)$/.test(file)) return route.fulfill({ status: 404 });
          return route.fulfill({ path: source, contentType: file.endsWith('.js') ? 'text/javascript' : file.endsWith('.css') ? 'text/css' : 'text/html' });
        });
        await page.addInitScript(theme => {
          if (window !== window.top) return;
          localStorage.setItem('bikepower.theme.v1', theme);
          window.demoDeviceRequests = 0;
          Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: {
            getDevices: async () => [], requestDevice: async () => { window.demoDeviceRequests++; throw Error('教学禁止请求设备'); }
          } });
          Object.defineProperty(navigator, 'serial', { configurable: true, value: {
            requestPort: async () => { window.demoDeviceRequests++; throw Error('教学禁止请求串口'); }
          } });
        }, theme);
        await page.goto('https://example.test/');
        assert.equal(requested.some(p => p.endsWith('phone-portal-source.js')), false, '手机演示源码首屏按需加载');
        assert.equal(await page.locator('#connect-gate').isVisible(), false, '不自动弹出连接门');
        if (width < 900) {
          const guide = page.locator('.mobile-guide');
          assert.equal(await guide.isVisible(), true);
          assert.equal(await guide.locator('[data-operation-demos], [data-button-demo]').count(), 0, '移动端不再包含按钮演示');
          assert.equal(await guide.locator('#mg-copy-agent-prompt').isVisible(), true, '移动端提供复制 Agent 提示词按钮');
          assert.equal(await guide.locator('#mg-agent').count(), 0, '不再展示复杂 Agent 工作区');
          assert.equal(await guide.locator('#mg-listing-share, #listing-dialog').count(), 0, '移动端文案生成模块已移除');
          assert.equal(await guide.locator('.mg-scene-list article').count(), 4);
          assert.equal(await guide.locator('.mg-howto .mg-steps li').count(), 4, '移动端提供四步操作说明');
          assert.equal(await page.evaluate(() => window.demoDeviceRequests), 0);
          assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '移动端横向溢出');
        } else {
          await page.locator('.nav-link[data-mode="manual"]').click();
          const scope = page.locator('#mode-manual');
          await scope.locator('.manual-chapter').first().waitFor();
          assert.equal(await scope.locator('.manual-chapter').count(), 16, '手册共 16 章');
          // 章节 03：按钮交互演示已撤出，保留文字、状态图与视频演示入口
          const ch03 = scope.locator('#ch03');
          await ch03.locator('summary').click();
          assert.equal(await ch03.locator('[data-button-demo], [data-operation-demos]').count(), 0, '按钮交互演示已撤出');
          assert.equal(await ch03.locator('.m-tbl').count(), 1, '保留按钮操作表');
          assert.equal(await ch03.locator('img[src*="button-led-state"]').count(), 1, '保留按钮/LED 状态图');
          assert.equal(await ch03.locator('.link-btn').count(), 1, '按钮章节提供视频演示入口');
          assert.match(await ch03.locator('.link-btn').textContent(), /观看演示/, '视频演示入口已接入');
          await ch03.locator('summary').click();
          // 章节 05：手机配置演示（按需加载源码）
          const ch05 = scope.locator('#ch05');
          await ch05.locator('summary').click();
          const phone = ch05.locator('.phone-demo');
          await phone.waitFor();
          await ch05.locator('[data-phone-next]').click();
          await ch05.locator('.phone-demo[data-ready="true"]').waitFor();
          assert.equal(requested.some(p => p.endsWith('phone-portal-source.js')), true, '打开手机演示后才加载源码');
          const screen = ch05.frameLocator('iframe');
          await screen.locator('#simPower').waitFor();
          assert.equal(await screen.locator('#simPower').inputValue(), '260');
          await page.waitForFunction(() => document.querySelector('#ch05 [data-phone-count]').textContent === '1 / 4');
          await ch05.locator('summary').click();
          // 章节 04：分步动画
          const ch04 = scope.locator('#ch04');
          await ch04.locator('summary').click();
          const guide = ch04.locator('.guide-animation');
          await guide.locator('[data-guide-next]').click();
          assert.match(await guide.locator('[data-guide-caption]').textContent(), /12345678/);
          await guide.locator('[data-guide-next]').click();
          assert.match(await guide.locator('[data-guide-stage]').textContent(), /192\.168\.4\.1/);
          await page.emulateMedia({ reducedMotion: 'no-preference' });
          await guide.locator('[data-guide-play]').click();
          assert.equal(await guide.getAttribute('data-playing'), 'true');
          await ch04.locator('summary').click();
          await page.waitForFunction(() => document.querySelector('#ch04 .guide-animation').dataset.playing === 'false');
          // 章节 14：故障排查保留在手册，不恢复 FAQ 模块
          const ch14 = scope.locator('#ch14');
          await ch14.locator(':scope > summary').click();
          assert.equal(await ch14.locator('#ble-troubleshooting').count(), 1);
          assert.equal(await ch14.locator('#ble-troubleshooting-categories > details').count(), 16);
          assert.equal(await scope.locator('#mode-faq, .faq-item').count(), 0, 'FAQ 页面保持隐藏');
          await ch14.locator(':scope > summary').click();
          assert.equal(await page.evaluate(() => window.demoDeviceRequests), 0, '教学无无线或串口请求');
          assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '手册横向溢出');
          if (width === 1280) await scope.screenshot({ path: path.join(screenshots, 'manual-' + theme + '.png') });
        }
        assert.deepEqual(errors, []);
        console.log(`PASS 教学：${theme} ${width}px，文字按钮说明/手机/分步演示/故障排查/按需加载/无设备请求`);
        await page.close();
      }
    }
    const offline = await browser.newPage({ viewport: { width: 390, height: 900 } });
    const offlineErrors = [];
    offline.on('pageerror', error => offlineErrors.push(error.message));
    await offline.route('**/*', route => route.request().url().startsWith('file:') ? route.continue() : route.abort());
    await offline.goto('file://' + path.join(root, 'docs/user/pages-mobile-guide.html'));
    assert.equal(await offline.locator('.mobile-guide').isVisible(), true);
    assert.equal(await offline.locator('[data-operation-demos], .link-capsule, #mg-listing-share, #listing-dialog').count(), 0);
    assert.equal(await offline.locator('#mg-copy-agent-prompt').isVisible(), true, '离线手册保留复制 Agent 提示词按钮');
    assert.equal(await offline.locator('.mobile-guide .usage-video-el').getAttribute('data-src-light'), '../../tools/web/usage-demo-light.mp4');
    assert.equal(await offline.locator('.mobile-guide .usage-video-el').getAttribute('data-poster-light'), '../../tools/web/usage-demo-poster-light.jpg');
    assert.equal(await offline.locator('.mg-scene-list article').count(), 4);
    assert.equal(await offline.locator('.mg-howto .mg-steps li').count(), 4);
    assert.deepEqual(offlineErrors, []);
    console.log('PASS 离线手机手册 file:// 无网络、无连接入口、保留 Agent 提示词');
    await offline.close();
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
