/* Real 10.4.0 component + Chromium; only the SerialPort is fake. Never uses hardware. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { chromium } = require('./web-flash/node_modules/playwright');
const root = path.join(__dirname, '..');
const bytes = Buffer.from('offline browser fixture, not firmware');
const item = { label: 'ESP32-C3', manifest: 'firmware/manifest.json', download: 'firmware/bike.bin', filename: 'bike.bin', size: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex') };
const manifest = { name: 'BikePower C 通用版', version: '4.2.1', new_install_prompt_erase: false, new_install_improv_wait_time: 0, builds: [{ chipFamily: 'ESP32-C3', parts: [{ offset: 0, path: 'bike.bin' }] }] };
(async () => {
  const browser = await chromium.launch({ headless: true, ...(process.env.BP_BROWSER_CHANNEL ? { channel: process.env.BP_BROWSER_CHANNEL } : {}) });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    let binaryRequests = 0;
    await page.route('**/*', async route => {
      const url = new URL(route.request().url());
      if (url.pathname.includes('/vendor/esp-web-tools-10.4.0/')) {
        const name = path.basename(url.pathname);
        const file = path.join(root, 'tools/web/vendor/esp-web-tools-10.4.0', name);
        return route.fulfill({ path: file, contentType: 'text/javascript', headers: { 'Access-Control-Allow-Origin': '*' } });
      }
      if (url.hostname !== 'example.test') return route.abort();
      if (url.pathname.endsWith('pages-experience.js') || url.pathname.endsWith('pages-experience.css')) {
        return route.fulfill({ path: path.join(root, 'tools/web', path.basename(url.pathname)),
          contentType: url.pathname.endsWith('.css') ? 'text/css' : 'text/javascript' });
      }
      if (url.pathname.endsWith('/ble-connection-help.js')) return route.fulfill({ path: path.join(root, 'tools/web/ble-connection-help.js'), contentType: 'text/javascript' });
      if (url.pathname.endsWith('/flash-dialog.js')) return route.fulfill({ path: path.join(root, 'tools/web/flash-dialog.js'), contentType: 'text/javascript' });
      if (url.pathname.endsWith('/flash-session.js')) return route.fulfill({ path: path.join(root, 'tools/web/flash-session.js'), contentType: 'text/javascript' });
      if (url.pathname.endsWith('/agent-prompt.js')) return route.fulfill({ path: path.join(root, 'tools/web/agent-prompt.js'), contentType: 'text/javascript' });
      if (url.pathname.endsWith('/firmware/latest.json')) return route.fulfill({json:{schema_version:1,available:true,tag:'v4.2.1',version:'4.2.1',boards:{'generic-c3':item}}});
      if (url.pathname.endsWith('/firmware/releases.json')) return route.fulfill({json:{schema_version:1,releases:[{tag:'v4.2.1',version:'4.2.1',latest:true,boards:{'generic-c3':item}}]}});
      if (url.pathname.endsWith('/manifest.json')) return route.fulfill({ json: manifest });
      if (url.pathname.endsWith('/bike.bin')) { binaryRequests++; return route.fulfill({ body: bytes }); }
      if (url.pathname.endsWith('.json')) return route.fulfill({ json: { schema_version: 1, available: false } });
      if (url.pathname === '/bikepower-c/') return route.fulfill({ path: path.join(root, 'tools/web/ble-monitor.html'), contentType: 'text/html' });
      return route.fulfill({ status: 404, body: '' });
    });
    await page.addInitScript(() => {
      window.serialCounts = { picks: 0, opens: 0, closes: 0, writes: 0 };
      const port = {
        readable: null, writable: null,
        getInfo: () => ({ usbVendorId: 0x303a, usbProductId: 0x1001 }),
        async setSignals() {},
        async open() {
          window.serialCounts.opens++;
          if (window.failInitialize && window.serialCounts.opens >= 2) throw new Error('injected initialization failure');
          this.readable = new ReadableStream();
          this.writable = new WritableStream({ write() { window.serialCounts.writes++; } });
        },
        async close() { window.serialCounts.closes++; this.readable = null; this.writable = null; },
      };
      const serial = new EventTarget();
      serial.requestPort = async () => {
        window.serialCounts.picks++;
        if (window.cancelChooser) throw new DOMException('cancelled', 'NotFoundError');
        return port;
      };
      Object.defineProperty(navigator, 'serial', { value: serial });
    });
    await page.goto('https://example.test/bikepower-c/');
    await page.waitForFunction(() => document.getElementById('firmware-status').textContent.includes('可刷写'));
    await page.waitForFunction(() => selectedPreparationStatus().name === 'idle');
    assert.equal(binaryRequests, 0, 'page-open must not download firmware');
    assert.equal(await page.evaluate(() => serialCounts.picks), 0);
    await page.evaluate(async () => { await loadFirmwareCatalog(); });
    assert.equal(binaryRequests, 0, 'catalog reload must not download firmware');
    assert.equal(await page.locator('#install-button [slot="unsupported"]').isVisible(), false);
    assert.equal(await page.locator('#install-button [slot="not-allowed"]').isVisible(), false);
    await page.evaluate(async ({ item }) => {
      firmwareCatalog = { schema_version: 1, available: true };
      firmwareReleases = [{ tag: 'v4.2.1', version: '4.2.1', latest: true, boards: { 'generic-c3': item } }];
      webInstallerReady = true; selectFirmwareRelease(null);
    }, { item });
    await page.setViewportSize({ width: 704, height: 874 });
    assert.equal(await page.locator('.mobile-guide').isVisible(), true, '窄屏进入移动首页');
    assert.equal(await page.locator('#mg-copy-agent-prompt').isVisible(), true, '移动端提供复制刷写提示词按钮');
    assert.equal(await page.locator('#mg-listing-share, #listing-dialog').count(), 0, '移动端文案生成模块已移除');
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true);
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.evaluate(() => {
      const original = window.fetch;
      window.fetch = async function (url, options) {
        const response = await original(url, options);
        if (!String(url).endsWith('/bike.bin') || !window.slowDownload) return response;
        const bytes = new Uint8Array(await response.arrayBuffer());
        return new Response(new ReadableStream({ start(controller) {
          controller.enqueue(bytes.slice(0, Math.floor(bytes.length / 2)));
          window.finishDownload = () => { controller.enqueue(bytes.slice(Math.floor(bytes.length / 2))); controller.close(); };
          options.signal.addEventListener('abort', () => controller.error(new Error('cancelled')), { once: true });
        } }));
      };
      window.slowDownload = true;
    });
    await page.evaluate(() => switchMode('flash'));
    await page.locator('#flash-activate').waitFor();
    await page.waitForFunction(() => selectedPreparationStatus().name === 'download' && selectedPreparationStatus().loaded > 0);
    assert.equal(binaryRequests, 1, 'entering flash page auto-prefetches once');
    const state = await page.evaluate(() => selectedPreparationStatus());
    const expectedProgress = Math.floor(Math.floor(bytes.length / 2) * 100 / bytes.length);
    assert.equal(state.progress, expectedProgress);
    assert.equal(await page.locator('#firmware-preparation progress').evaluate(el => el.value), expectedProgress);
    assert.equal(await page.evaluate(() => serialCounts.picks), 0, 'prefetch never touches serial');
    assert.equal(await page.locator('#flash-precheck').count(), 1, 'precheck is collapsed inline help');
    assert.equal(await page.locator('#flash-activate').textContent(), '一键刷写 v4.2.1');
    await page.locator('#firmware-preparation [data-prep-cancel]').click();
    await page.waitForFunction(() => selectedPreparationStatus().name === 'cancelled');
    assert.equal(await page.locator('#firmware-preparation [data-prep-retry]').textContent(), '重新下载');
    assert.equal(await page.locator('#firmware-preparation').isVisible(), true);
    await page.locator('#firmware-preparation [data-prep-retry]').click();
    await page.waitForFunction(() => selectedPreparationStatus().name === 'download' && selectedPreparationStatus().loaded > 0);
    await page.evaluate(() => { window.slowDownload = false; window.finishDownload(); });
    await page.waitForFunction(() => selectedPreparationStatus().name === 'ready');
    assert.equal(binaryRequests, 2, 'cancelled download retries only after explicit click');
    assert.equal(await page.locator('#firmware-preparation progress').evaluate(el => el.value), 100);
    assert.equal(await page.locator('#firmware-preparation').evaluate(el => el.classList.contains('hidden')), true, 'ready status collapses');
    assert.equal(await page.locator('#flash-activate').isEnabled(), true);
    await page.evaluate(() => { window.cancelChooser = true; document.getElementById('flash-activate').click(); });
    await page.waitForFunction(() => !flashSession.isBusy());
    assert.match(await page.locator('#flash-message').textContent(), /已取消/);
    assert.equal(await page.evaluate(() => serialCounts.opens), 0);
    assert.equal(binaryRequests, 2, 'serial chooser cancellation preserves downloaded firmware');
    await page.reload();
    await page.waitForFunction(() => flashSession !== null && selectedPreparationStatus().name === 'ready');
    assert.equal(binaryRequests, 3, 'flash route reload auto-prepares cached firmware once; never opens serial');
    assert.equal(await page.evaluate(() => serialCounts.picks), 0);
    await page.setViewportSize({ width: 1280, height: 900 });
    const downloadsBeforeInstall = binaryRequests;
    await page.locator('#flash-activate').click();
    const dialog = page.locator('ewt-install-dialog');
    await dialog.waitFor({ state: 'attached' });
    await dialog.locator('div[slot="headline"]').filter({ hasText: /^正在连接开发板$/ }).waitFor();
    // Inject a deterministic initialization failure into the REAL renderer (no hardware).
    await dialog.evaluate(async host => {
      host._installConfirmed = true;
      host._installState = { state: 'error', message: 'Failed to initialize. Try resetting your device or holding the BOOT button while clicking INSTALL.' };
      host._client = null; host.requestUpdate(); await host.updateComplete;
    });
    await dialog.locator('div[slot="headline"]').filter({ hasText: /^刷写失败$/ }).waitFor();
    assert.equal(binaryRequests, downloadsBeforeInstall, 'verified prefetch is reused at install');
    assert.match(await dialog.locator('ewt-page-message').evaluate(el => String(el.label)), /无法连接芯片/);
    assert.equal(await dialog.getAttribute('state'), 'INSTALL');
    assert.equal(await dialog.locator('ew-checkbox').count(), 0, 'erase page skipped; defaults to clear data');
    assert.equal(await dialog.locator('ew-list-item').filter({ hasText: '串口日志' }).count(), 0, 'serial logs entry removed');
    assert.equal(await dialog.locator('ew-text-button').evaluateAll(buttons => buttons.every(button => getComputedStyle(button).display === 'none')), true, 'no confirm/retry buttons on failure');
    assert.match(await dialog.locator('.bikepower-flash-helper').textContent(), /排障提示/);
    assert.match(await dialog.locator('.bikepower-flash-helper').textContent(), /检查 BOOT/);
    assert.equal(await dialog.getByText('安装结果以弹窗上方状态为准', { exact: true }).count(), 0, 'old repeated helper box removed');
    assert.equal(await page.evaluate(() => flashSession.isBusy()), true);
    assert.equal(await page.evaluate(() => serialCounts.writes), 0, 'no hardware writes');
    assert.equal(await page.evaluate(() => serialCounts.picks), 1, 'one picker for the whole failed attempt');
    assert.equal(await page.locator('#flash-activate').isEnabled(), false);
    await page.setViewportSize({ width: 704, height: 874 });
    assert.equal(await dialog.locator('ew-dialog').isVisible(), true, 'active serial dialog cannot be hidden by sidebar resize');
    assert.equal(await page.locator('#mode-flash').isVisible(), true);
    assert.equal(await page.locator('.mobile-guide').isVisible(), false);
    await page.setViewportSize({ width: 1280, height: 900 });
    await dialog.getByText('关闭并排障', { exact: true }).click();
    await page.waitForFunction(() => !flashSession.isBusy());
    assert.equal(await page.locator('#ob-success').count(), 0, 'failed session cannot report success on close');
    assert.equal(await page.locator('#flash-success').evaluate(el => el.classList.contains('hidden')), true, 'inline success card stays hidden after failure');
    assert.match(await page.locator('#flash-message').textContent(), /刷写失败.*串口已释放/);
    assert.equal(await page.locator('#flash-activate').isEnabled(), true, 'failed session restores retry CTA');
    assert.deepEqual(errors, []);
    await page.reload();
    await page.waitForFunction(() => flashSession !== null);
    assert.equal(await page.evaluate(() => flashSession.isBusy()), false);
    assert.equal(await page.evaluate(() => serialCounts.picks), 0);
    console.log('PASS: Chromium + real ESP Web Tools 10.4.0: auto prefetch, inline precheck, one-click flow skips logs/erase/confirm, failure helper only on error, fail-closed retry guard, reload without auto reflash; no hardware');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
