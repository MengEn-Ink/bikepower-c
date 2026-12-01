/* 移动售卖面板真实 DOM 回归；所有分享与剪贴板均隔离，不接触设备。 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('./web-flash/node_modules/playwright');
const root = path.resolve(__dirname, '..');
const output = path.join(__dirname, 'reports/pages-listing-share');
const mime = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.svg': 'image/svg+xml' };
async function open(browser, { width = 390, theme = 'light', offline = false, clipboard = 'ok', share = 'ok', canShare = true, legacy = false, blockedStorage = false } = {}) {
  const page = await browser.newPage({ viewport: { width, height: 844 }, colorScheme: theme, reducedMotion: 'reduce', hasTouch: true });
  const errors = [], requests = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', req => requests.push(req.url()));
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.hostname !== 'listing.test') return route.abort();
    if (url.pathname.endsWith('.json')) return route.fulfill({ json: { available: false } });
    const file = path.resolve(root, '.' + url.pathname);
    if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !mime[path.extname(file)]) return route.fulfill({ status: 404 });
    return route.fulfill({ path: file, contentType: mime[path.extname(file)] });
  });
  await page.addInitScript(config => {
    window.__copies = []; window.__shares = []; window.__legacy = []; window.__devices = 0;
    if (window !== window.top) return;
    if (config.blockedStorage) {
      Storage.prototype.setItem = Storage.prototype.getItem = () => { throw Error('存储禁用'); };
    } else {
      localStorage.setItem('bikepower.theme.v1', config.theme);
      sessionStorage.setItem('bikepower.linkgate.skip.v1', '1');
    }
    Object.defineProperty(navigator, 'bluetooth', { value: { getDevices: async () => [], requestDevice: async () => { window.__devices++; throw Error('禁止设备请求'); } } });
    Object.defineProperty(navigator, 'clipboard', { configurable: true, value: config.clipboard === 'missing' ? undefined : { writeText: async text => {
      window.__copies.push(text);
      if (config.clipboard === 'reject') throw new DOMException('denied', 'NotAllowedError');
    } } });
    Object.defineProperty(navigator, 'share', { configurable: true, value: config.share === 'missing' ? undefined : async data => {
      window.__shares.push({ ...data, active: navigator.userActivation.isActive });
      if (config.share === 'abort') throw new DOMException('cancel', 'AbortError');
      if (config.share === 'reject') throw new DOMException('denied', 'NotAllowedError');
    } });
    Object.defineProperty(navigator, 'canShare', { configurable: true, value: () => config.canShare });
    document.execCommand = command => { window.__legacy.push({ command, text: document.activeElement.value }); return config.legacy; };
  }, { theme, clipboard, share, canShare, legacy, blockedStorage });
  await page.goto('https://listing.test/' + (offline ? 'docs/user/pages-mobile-guide.html' : 'tools/web/ble-monitor.html'));
  await page.locator('#mg-listing-share').waitFor();
  return { page, errors, requests };
}
async function fill(page) {
  await page.locator('#listing-condition').fill('使用过，轻微划痕，无已知故障');
  await page.locator('#listing-accessories').fill('设备一台，无线材');
  await page.locator('#listing-version').fill('v4.4.2');
}
(async () => {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ headless: true, executablePath: process.env.BIKEPOWER_CHROMIUM_PATH || undefined });
  let count = 0;
  try {
    for (const offline of [false, true]) for (const theme of ['light', 'dark']) for (const width of [320, 375, 390, 768, 899]) {
      const { page, errors, requests } = await open(browser, { width, theme, offline });
      const before = requests.length;
      const trigger = page.getByRole('button', { name: '生成文案', exact: true });
      const rect = await trigger.boundingBox();
      assert.ok(rect.width >= 44 && rect.height >= 44 && rect.x + rect.width <= width);
      await trigger.tap();
      const dialog = page.getByRole('dialog', { name: '文案生成' });
      await dialog.waitFor();
      assert.equal(await page.locator('#listing-settings').getAttribute('open'), null);
      assert.match(await page.locator('#listing-body').inputValue(), /电脑查看数据/);
      assert.equal(await dialog.locator('#listing-model').count(),0);
      assert.doesNotMatch(await page.locator('#listing-title').inputValue(),/ESP32|已刷|实体设备/);
      assert.doesNotMatch(await page.locator('#listing-body').inputValue(),/固件|CPS|Web Bluetooth|CPU|采样窗口|待填写|闲鱼|售卖|购买|交易/);
      assert.equal(await trigger.getAttribute('aria-expanded'), 'true');
      assert.equal(await page.locator('#listing-close').evaluate(n => n === document.activeElement), true);
      await page.locator('#listing-copy').click();
      assert.match(await page.locator('#listing-status').textContent(), /勾选/);
      assert.equal(await page.evaluate(() => __copies.length), 0);
      await page.locator('#listing-settings').evaluate(n=>n.open=true);
      await fill(page);
      await page.locator('#listing-copy').click();
      assert.match(await page.locator('#listing-status').textContent(), /勾选/);
      assert.equal(await page.evaluate(() => __copies.length), 0);
      await page.locator('input[name="features"][value="bridge"]').check();
      assert.match(await page.locator('#listing-body').inputValue(), /连接真实功率计：/);
      await page.locator('input[name="tested"][value="Zwift"]').check();
      assert.match(await page.locator('#listing-body').inputValue(), /本设备已测试：Zwift/);
      await page.locator('#listing-format').selectOption('brief');
      const brief = await page.locator('#listing-body').inputValue();
      await page.locator('#listing-format').selectOption('detail');
      assert.ok((await page.locator('#listing-body').inputValue()).length > brief.length);
      await page.locator('#listing-notes').fill('<img src=x onerror=alert(1)>实测 Chrome');
      assert.match(await page.locator('#listing-body').inputValue(), /<img src=x/);
      assert.equal(await dialog.locator('img').count(), 0, '输入仅进入文本，不创建 HTML');
      const body = await page.locator('#listing-body').inputValue();
      await page.locator('#listing-reviewed').check();
      await page.locator('#listing-body').fill(body + '\n已按实物核对。');
      assert.equal(await page.locator('#listing-reviewed').isChecked(), false);
      await page.locator('#listing-condition').fill('新补充成色');
      assert.equal(await page.locator('#listing-body').inputValue(), body + '\n已按实物核对。', '资料变化不覆盖手动文案');
      await page.locator('#listing-regenerate').click();
      assert.match(await page.locator('#listing-body').inputValue(), /新补充成色/);
      await page.locator('#listing-notes').fill('Zwift 实测条件：Chrome，功率连接');
      await page.locator('#listing-reviewed').check();
      const expected = await page.locator('#listing-title').inputValue() + '\n\n' + await page.locator('#listing-body').inputValue();
      await page.locator('#listing-copy').click();
      await page.waitForFunction(() => __copies.length === 1);
      assert.equal(await page.evaluate(() => __copies[0]), expected);
      assert.match(await page.locator('#listing-status').textContent(), /已复制标题与正文/);
      const originalBody = await page.locator('#listing-body').inputValue();
      await page.locator('#listing-copy-title').click();
      await page.waitForFunction(() => __copies.length === 2);
      assert.equal(await page.evaluate(() => __copies[1]), await page.locator('#listing-title').inputValue());
      await page.locator('#listing-copy-body').click();
      await page.waitForFunction(() => __copies.length === 3);
      assert.equal(await page.evaluate(() => __copies[2]), originalBody);
      await page.locator('#listing-version').fill('invalid');
      await page.locator('#listing-reviewed').check();
      await page.locator('#listing-copy-body').click();
      assert.match(await page.locator('#listing-status').textContent(), /版本格式/);
      assert.equal(await page.evaluate(() => __copies.length), 3);
      await page.locator('#listing-version').fill('v999.0.0');
      assert.match(await page.locator('#listing-version-note').textContent(), /参考清单/);
      await page.locator('#listing-version').fill('v4.4.2');
      await page.locator('#listing-body').fill('手动介绍，实物已经核对。');
      await page.locator('#listing-reviewed').check();
      await page.locator('#listing-copy-body').click();
      await page.waitForFunction(() => __copies.length === 4);
      assert.match(await page.evaluate(() => __copies[3]), /模拟数据不代表真实运动表现/);
      assert.equal((await page.evaluate(() => __copies[3])).split('【温馨提示】').length, 2);
      await page.locator('#listing-regenerate').click();
      await page.locator('#listing-reviewed').check();
      const savedBody = await page.locator('#listing-body').inputValue();
      await page.locator('#listing-body').fill('');
      await page.locator('#listing-reviewed').check();
      await page.locator('#listing-copy-body').click();
      assert.match(await page.locator('#listing-status').textContent(), /不能为空/);
      assert.equal(await page.evaluate(() => __copies.length), 4);
      await page.locator('#listing-body').fill(savedBody);
      await page.locator('#listing-reviewed').check();
      await page.locator('#listing-native').click();
      await page.waitForFunction(() => __shares.length === 1);
      const shared = await page.evaluate(() => __shares[0]);
      assert.equal(shared.text, expected); assert.equal(shared.url, undefined); assert.equal(shared.active, true);
      assert.match(await page.locator('#listing-status').textContent(), /已交给系统分享/);
      assert.equal(await page.evaluate(() => __devices), 0);
      const geometry = await dialog.evaluate(node => {
        const r = node.getBoundingClientRect();
        return { left: r.left, right: r.right, bottom: r.bottom, font: getComputedStyle(document.getElementById('listing-body')).fontSize,
          overflow: node.scrollWidth > node.clientWidth + 1, viewport: document.documentElement.scrollWidth > innerWidth + 1 };
      });
      assert.ok(geometry.left >= 0 && geometry.right <= width + 1 && geometry.bottom <= 844 + 1);
      assert.equal(geometry.overflow || geometry.viewport, false); assert.ok(parseFloat(geometry.font) >= 16);
      if (!offline && width === 390) {
        await dialog.screenshot({ path: path.join(output, `share-panel-${theme}.png`) });
        await dialog.evaluate(node => { node.scrollTop = 0; });
        await dialog.screenshot({ path: path.join(output, `share-form-${theme}.png`) });
      }
      await page.keyboard.press('Escape');
      assert.equal(await dialog.isVisible(), false);
      assert.equal(await trigger.evaluate(n => n === document.activeElement), true);
      await trigger.click();
      assert.equal(await page.locator('#listing-body').inputValue(), expected.split('\n\n').slice(1).join('\n\n'));
      await page.locator('#listing-close').click();
      assert.equal(await page.locator('.mobile-guide .guide-faq, .mobile-guide [data-operation-guide]').count(), 0);
      const initiated = requests.slice(before);
      assert.equal(initiated.some(url => /\/api\/|\.bin(?:\?|$)|manifest|share\?/.test(url)), false);
      assert.deepEqual(errors, []);
      console.log(`PASS listing UI ${offline ? 'offline' : 'online'} ${theme} ${width}px`); count++;
      await page.close();
    }
    for (const config of [
      { share: 'abort' }, { share: 'reject' }, { canShare: false }, { share: 'missing' },
      { clipboard: 'reject', legacy: true }, { clipboard: 'reject', legacy: false },
      { clipboard: 'missing', legacy: true }, { clipboard: 'missing', legacy: false }, { blockedStorage: true, offline: true }
    ]) {
      const { page, errors } = await open(browser, config);
      await page.locator('#mg-listing-share').click(); await page.locator('#listing-settings').evaluate(n => n.open = true); await fill(page); await page.locator('#listing-reviewed').check();
      if (config.share === 'missing') assert.equal(await page.locator('#listing-native').isDisabled(), true);
      else if (config.share || config.canShare === false) {
        await page.locator('#listing-native').click();
        assert.match(await page.locator('#listing-status').textContent(), config.share === 'abort' ? /取消或没有可用目标/ : /复制文案/);
        assert.equal(await page.evaluate(() => __copies.length), 0, '取消/失败不自动复制');
        assert.equal(await page.evaluate(() => __shares.length), config.canShare === false ? 0 : 1);
      } else {
        await page.locator('#listing-copy').click();
        assert.match(await page.locator('#listing-status').textContent(), config.clipboard && !config.legacy ? /长按复制/ : /已复制/);
        if (config.clipboard) assert.equal(await page.evaluate(() => __legacy.length), 1);
        assert.equal(await page.locator('textarea[aria-label="临时复制文本"]').count(), 0);
      }
      assert.deepEqual(errors, []); console.log('PASS listing fallback ' + JSON.stringify(config)); count++; await page.close();
    }
    console.log(`PASS ${count} listing browser cases; no real device, clipboard or external publish`);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
