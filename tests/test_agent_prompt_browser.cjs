/* 复制刷写提示词按钮回归；不访问真实串口或硬件。 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('./web-flash/node_modules/playwright');
const root = path.join(__dirname, '..');
const web = path.join(root, 'tools/web');
const item = { label: '通用 ESP32-C3', manifest: 'firmware/manifest.json', download: 'firmware/bike.bin', filename: 'bike.bin', size: 123, sha256: 'a'.repeat(64) };
const release = { tag: 'v4.2.1', version: '4.2.1', latest: true, boards: { 'generic-c3': item } };
const mime = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp4': 'video/mp4' };

async function routeSite(page) {
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.hostname !== 'prompt.test') return route.abort();
    if (url.pathname.endsWith('/firmware/latest.json')) return route.fulfill({ json: { schema_version: 1, available: true, ...release } });
    if (url.pathname.endsWith('/firmware/releases.json')) return route.fulfill({ json: { schema_version: 1, releases: [release] } });
    if (url.pathname.endsWith('.json')) return route.fulfill({ json: { schema_version: 1, available: false } });
    const relative = url.pathname === '/' ? 'ble-monitor.html' : url.pathname.replace(/^\//, '');
    const file = path.join(web, relative);
    if (!file.startsWith(web + path.sep) || !fs.existsSync(file)) return route.fulfill({ status: 404 });
    return route.fulfill({ path: file, contentType: mime[path.extname(file)] || 'application/octet-stream' });
  });
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const width of [1280, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      const errors = [];
      page.on('pageerror', error => errors.push(error.message));
      await routeSite(page);
      await page.addInitScript(() => {
        window.__copied = '';
        Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async text => { window.__copied = text; } } });
      });
      await page.goto('https://prompt.test/');
      if (width < 900) {
        assert.equal((await page.locator('#mg-copy-agent-prompt').textContent()).trim(), '复制刷写提示词');
        assert.match(await page.locator('#mg-agent-copied').textContent(), /WorkBuddy、Trae、Codex 系列/);
        await page.locator('#mg-copy-agent-prompt').click();
        await page.waitForFunction(() => window.__copied.length > 0);
        assert.match(await page.locator('#mg-agent-copied').textContent(), /提示词已复制/);
      } else {
        await page.locator('.nav-link[data-mode="flash"]').click();
        await page.waitForFunction(() => document.getElementById('firmware-status').textContent.includes('可刷写'));
        assert.equal((await page.locator('#copy-agent-prompt').textContent()).trim(), '复制刷写提示词');
        assert.match(await page.locator('.agent-prompt-copy span').textContent(), /WorkBuddy、Trae、Codex 系列/);
        await page.locator('#copy-agent-prompt').click();
        await page.waitForFunction(() => window.__copied.length > 0);
        assert.match(await page.locator('#agent-prompt-status').textContent(), /提示词已复制/);
      }
      const prompt = await page.evaluate(() => window.__copied);
      assert.match(prompt, /BikePower C/);
      assert.match(prompt, /bikepower-flash/);
      assert.match(prompt, /https:\/\/prompt\.test\/skills\/bikepower-flash\/SKILL\.md/);
      assert.ok(prompt.length < 160, '提示词只指向技能文档，不内嵌刷写细节');
      for (const detail of ['esptool', 'SHA256', '0x0', 'firmware/bike.bin', 'a'.repeat(64), '#/flash']) {
        assert.ok(!prompt.includes(detail), `提示词不应内嵌 ${detail}`);
      }
      const nonDefault = await page.evaluate(() => {
        const original = window.selectedFirmwareRelease;
        const board = document.getElementById('firmware-board');
        const option = document.createElement('option');
        option.value = 'm5stamp-c3';
        option.textContent = 'M5Stamp C3';
        board.appendChild(option);
        board.value = 'm5stamp-c3';
        window.selectedFirmwareRelease = () => ({ tag: 'v4.2.0', latest: false, boards: { 'm5stamp-c3': { label: 'M5Stamp C3' } } });
        const text = window.BikePowerAgentPrompt.build();
        window.selectedFirmwareRelease = original;
        board.value = 'generic-c3';
        option.remove();
        return text;
      });
      assert.match(nonDefault, /v4\.2\.0/);
      assert.match(nonDefault, /M5Stamp C3/);
      assert.match(nonDefault, /skills\/bikepower-flash\/SKILL\.md/);
      assert.equal(await page.locator('#agent-panel, #mg-agent, #mg-listing-share, #listing-dialog').count(), 0);
      assert.deepEqual(errors, []);
      console.log(`PASS flash prompt ${width}px: 复制刷写提示词 button, WorkBuddy/Trae/Codex wording, skill-only prompt`);
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
