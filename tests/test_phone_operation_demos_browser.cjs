/* 手册手机配置演示的对齐、实际操作、生命周期及离线接口边界验收。 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const os = require('node:os');
const { PNG } = require('./web-flash/node_modules/pngjs');
const { chromium } = require('./web-flash/node_modules/playwright');
const root = path.join(__dirname, '..');
const web = path.join(root, 'tools/web');
const sandbox = { window: {} };
vm.runInNewContext(fs.readFileSync(path.join(web, 'phone-portal-source.js'), 'utf8'), sandbox);
const embedded = sandbox.window.BikePowerPhoneSource;
const production = name => fs.readFileSync(path.join(root, 'main/web', name), 'utf8').replace(/\r\n/g, '\n');
assert.ok(embedded.includes(production('app.css')), '屏幕必须使用当前生产 CSS');
assert.ok(embedded.includes(production('app.js')), '屏幕必须使用当前生产 JS');
const adapter = embedded.match(/<script>(window\.PHONE_FIXTURE=[\s\S]*?)<\/script>/)[1];
const reference = production('index.html').replace('<!-- INLINE_CSS -->', '<style>' + production('app.css') + '</style>')
  .replace('<!-- INLINE_JS -->', '<script>' + adapter + '</script><script>' + production('app.js') + '</script>');

(async () => {
  const { default: pixelmatch } = await import('./web-flash/node_modules/pixelmatch/index.js');
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 1800 }, colorScheme: 'light' });
    const errors = [], requests = [], external = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      if (url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com') {
        return route.fulfill({ status: 200, contentType: 'text/css', body: '' });
      }
      if (url.hostname !== 'example.test') { external.push(url.href); return route.abort(); }
      requests.push(url.pathname);
      if (url.pathname.endsWith('.json')) return route.fulfill({ json: { schema_version: 1, available: false } });
      const name = url.pathname === '/' ? 'ble-monitor.html' : path.basename(url.pathname);
      const source = path.join(web, name);
      if (!fs.existsSync(source)) return route.fulfill({ status: 404 });
      const type = name.endsWith('.css') ? 'text/css' : name.endsWith('.js') ? 'text/javascript'
        : name.endsWith('.png') ? 'image/png' : name.endsWith('.svg') ? 'image/svg+xml' : 'text/html';
      return route.fulfill({ path: source, contentType: type });
    });
    await page.goto('https://example.test/');
    await page.locator('.nav-link[data-mode="manual"]').click();
    const scope = page.locator('#mode-manual');
    await scope.locator('.manual-chapter').first().waitFor();
    const ch05 = scope.locator('#ch05');
    await ch05.locator(':scope > summary').click();
    const phone = ch05.locator('.phone-demo');
    await phone.waitFor();
    assert.equal(requests.some(p => p.endsWith('phone-portal-source.js')), false, '手机演示源码按需加载');
    await ch05.locator('[data-phone-reset]').click();
    await ch05.locator('.phone-demo[data-ready="true"]').waitFor();
    assert.equal(requests.some(p => p.endsWith('phone-portal-source.js')), true, '打开手机演示后才加载源码');

    const iframe = ch05.locator('iframe');
    const screen = ch05.frameLocator('iframe');
    assert.equal(await iframe.getAttribute('sandbox'), 'allow-scripts');
    assert.equal(await screen.locator('body').evaluate(() => innerWidth), 390);
    const fitted = await iframe.evaluate(el => { const r = el.getBoundingClientRect(); return { x: r.x, y: r.y }; });
    assert.ok(Math.abs(fitted.x - Math.round(fitted.x)) < .02 && Math.abs(fitted.y - Math.round(fitted.y)) < .02,
      '手机演示 iframe 对齐到整数像素，避免跨平台子像素渲染差异');

    const original = await browser.newPage({ viewport: { width: 390, height: 782 }, colorScheme: 'light' });
    await original.setContent(reference);
    await original.waitForFunction(() => !document.querySelector('.editor-pane').classList.contains('is-busy'));
    await original.waitForFunction(() => document.getAnimations().every(animation => animation.playState !== 'running'));
    await screen.locator('body').evaluate(async () => {
      await Promise.all(document.getAnimations().map(animation => animation.finished));
    });
    await original.emulateMedia({ reducedMotion: 'reduce' });
    await page.emulateMedia({ reducedMotion: 'reduce' });
    const shape = node => [...node.querySelectorAll('button,input,select,.topbar,.actionbar')].filter(n => n.getClientRects().length)
      .map(n => { const r = n.getBoundingClientRect(); return [n.id, n.textContent.trim(), r.x, r.y, r.width, r.height]; });
    assert.deepEqual(await screen.locator('body').evaluate(shape), await original.locator('body').evaluate(shape),
      '同一视口的控件位置、尺寸及标签与原页面一致');
    await iframe.scrollIntoViewIfNeeded();
    await page.evaluate(() => {
      const el = document.querySelector('#ch05 iframe');
      const r = el.getBoundingClientRect();
      window.scrollBy(r.left - Math.round(r.left), r.top - Math.round(r.top));
    });
    await page.evaluate(() => new Promise(requestAnimationFrame));
    const box = await iframe.boundingBox();
    const clip = { x: Math.round(box.x), y: Math.round(box.y), width: Math.round(box.width), height: Math.round(box.height) };
    const actualPixels = await page.screenshot({ clip, animations: 'disabled', caret: 'hide' });
    const actualImage = PNG.sync.read(actualPixels);
    await original.setViewportSize({ width: actualImage.width, height: actualImage.height });
    await original.waitForFunction(() => document.getAnimations().every(animation => animation.playState !== 'running'));
    const referencePixels = await original.screenshot({ animations: 'disabled', caret: 'hide' });
    fs.writeFileSync(path.join(os.tmpdir(), 'bikepower-phone-actual.png'), actualPixels);
    fs.writeFileSync(path.join(os.tmpdir(), 'bikepower-phone-reference.png'), referencePixels);
    const referenceImage = PNG.sync.read(referencePixels);
    assert.equal(actualImage.width, referenceImage.width);
    assert.equal(actualImage.height, referenceImage.height);
    let changed = 0, largest = 0;
    for (let i = 0; i < actualImage.data.length; i++) {
      const difference = Math.abs(actualImage.data[i] - referenceImage.data[i]);
      if (difference) changed++;
      largest = Math.max(largest, difference);
    }
    const differences = pixelmatch(actualImage.data, referenceImage.data, null,
      actualImage.width, actualImage.height, { threshold: .05, includeAA: false });
    // Linux Chromium rasterizes sandboxed iframe text slightly differently from a top-level page;
    // exact geometry is asserted above, so keep a narrow pixel tolerance for cross-platform AA variance.
    assert.ok(differences <= 6500, `内嵌 iframe 允许少量渲染差异，实际${differences}`);
    await original.close();

    await ch05.locator('[data-phone-next]').click();
    await ch05.locator('[data-phone-next]:not(:disabled)').waitFor();
    assert.equal(await ch05.locator('[data-phone-count]').textContent(), '1 / 4');
    assert.equal(await screen.locator('#simPower').inputValue(), '260');
    assert.equal(await screen.locator('#heroMetricValue').textContent(), '200');
    await ch05.locator('[data-phone-next]').click();
    await ch05.locator('[data-phone-next]:not(:disabled)').waitFor();
    assert.equal(await ch05.locator('[data-phone-count]').textContent(), '2 / 4');
    assert.equal(await screen.locator('#heroMetricValue').textContent(), '260');
    await ch05.locator(':scope > summary').click();

    const ch06 = scope.locator('#ch06');
    await ch06.locator(':scope > summary').click();
    await ch06.locator('.phone-demo').waitFor();
    await ch06.locator('[data-phone-reset]').click();
    await ch06.locator('.phone-demo[data-ready="true"]').waitFor();
    assert.equal(await page.locator('iframe').count(), 1, '整个手册只保留一个手机页面');
    await ch06.locator('[data-phone-play]').click();
    await ch06.locator('[data-phone-next]:not(:disabled)').waitFor();
    assert.equal(await ch06.locator('.phone-demo').getAttribute('data-playing'), 'false', '减少动画时逐步执行');
    const ch06Screen = ch06.frameLocator('iframe');
    await ch06Screen.locator('body').evaluate(async () => {
      let blocked = false;
      try { await fetch('https://192.168.4.1/api/config', { method: 'POST' }); } catch (_) { blocked = true; }
      if (!blocked) throw Error('演示未隔离外部请求');
    });
    for (const width of [900, 1280, 1600]) {
      await page.setViewportSize({ width, height: 1300 });
      await page.waitForFunction(() => document.documentElement.scrollWidth <= innerWidth + 1);
      assert.equal(await ch06Screen.locator('body').evaluate(() => innerWidth), 390, '外壳缩放不重新排列内页');
    }
    assert.deepEqual(errors, []);
    assert.deepEqual(external, [], '手机演示不产生任何外部网络请求');

    const touch = await browser.newPage({ viewport: { width: 390, height: 844 },
      deviceScaleFactor: 3, isMobile: true, hasTouch: true });
    await touch.goto('file://' + path.join(root, 'design-demos/bikepower-ui/operation-demos/index.html'));
    const touchSuite = touch.locator('[data-operation-demos]');
    await touchSuite.locator('[data-operation-tab="phone"]').tap();
    await touchSuite.locator('.phone-demo[data-ready="true"]').waitFor();
    const touchScreen = touchSuite.frameLocator('iframe');
    await touchScreen.locator('#simPower').fill('280');
    const touchFrame = touchSuite.locator('iframe');
    await touchFrame.scrollIntoViewIfNeeded();
    const physical = await touchFrame.boundingBox();
    const control = await touchScreen.locator('#saveBtn').evaluate(node => {
      const rect = node.getBoundingClientRect();
      return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
    });
    const scale = physical.width / 390;
    await touch.touchscreen.tap(physical.x + control.x * scale, physical.y + control.y * scale);
    await touchScreen.locator('#toast').filter({ hasText: '配置已保存并应用' }).waitFor();
    await touchScreen.locator('#heroMetricValue').filter({ hasText: '280' }).waitFor();
    assert.equal(await touchScreen.locator('body').evaluate(() => innerWidth), 390);
    await touch.close();
    console.log(`PASS 手机：生产页控件完全对齐，排除抗锯齿后${differences}像素差异（原始${changed}通道/最大${largest}）；手册按需加载、真实步骤、单实例、减少动画、离线边界、触屏模拟`);
    await page.close();
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
