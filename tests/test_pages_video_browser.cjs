/* Pages 使用演示视频：首屏不下载、按需预热、缓冲反馈、主题换源保进度与章节跳转。 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('./web-flash/node_modules/playwright');

const web = path.join(__dirname, '../tools/web');
const types = {
  '.html': 'text/html',
  '.css': 'text/css',
  '.js': 'text/javascript',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.mp4': 'video/mp4'
};

function rangeResponse(source, header) {
  const data = fs.readFileSync(source);
  const match = /^bytes=(\d*)-(\d*)$/.exec(header || '');
  if (!match || (!match[1] && !match[2])) {
    return { status: 200, headers: { 'Accept-Ranges': 'bytes', 'Content-Length': String(data.length) }, body: data };
  }
  let start;
  let end;
  if (match[1]) {
    start = Number(match[1]);
    end = match[2] ? Number(match[2]) : data.length - 1;
  } else {
    start = Math.max(0, data.length - Number(match[2]));
    end = data.length - 1;
  }
  end = Math.min(end, data.length - 1);
  return {
    status: 206,
    headers: {
      'Accept-Ranges': 'bytes',
      'Content-Range': `bytes ${start}-${end}/${data.length}`,
      'Content-Length': String(end - start + 1)
    },
    body: data.subarray(start, end + 1)
  };
}

async function routeSite(page, requests) {
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.hostname !== 'video.test') return route.abort();
    if (url.pathname.endsWith('.json')) return route.fulfill({ json: { available: false } });
    const name = url.pathname === '/' ? 'ble-monitor.html' : path.basename(url.pathname);
    const source = path.join(web, name);
    if (!fs.existsSync(source)) return route.fulfill({ status: 404 });
    const type = types[path.extname(name)] || 'application/octet-stream';
    if (name.endsWith('.mp4')) {
      requests.push(name);
      const response = rangeResponse(source, route.request().headers().range);
      return route.fulfill({ ...response, contentType: type });
    }
    return route.fulfill({ path: source, contentType: type });
  });
}

async function openPage(browser, width, theme) {
  const page = await browser.newPage({ viewport: { width, height: 900 }, colorScheme: theme });
  const requests = [];
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await routeSite(page, requests);
  await page.addInitScript(theme => {
    localStorage.setItem('bikepower.theme.v1', theme);
    Object.defineProperty(navigator, 'bluetooth', { value: {
      getDevices: async () => [],
      requestDevice: async () => { throw Error('禁止设备请求'); }
    } });
  }, theme);
  await page.goto('https://video.test/', { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => document.querySelector('#mode-home') && document.querySelector('.mobile-guide'));
  await page.waitForTimeout(120);
  return { page, requests, errors };
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const desktop = await openPage(browser, 1280, 'dark');
    const { page, requests, errors } = desktop;
    const playable = await page.evaluate(() => document.createElement('video').canPlayType('video/mp4; codecs="avc1.64001f"'));
    if (!playable) {
      console.log('SKIP video playback: current Chromium cannot decode H.264');
      await page.close();
      return;
    }
    const video = page.locator('#mode-home .usage-video-el');
    const frame = page.locator('#mode-home .usage-video-frame');
    const status = page.locator('#mode-home [data-video-status]');
    assert.equal(await video.getAttribute('preload'), 'none', '首屏保持 preload=none');
    assert.equal(await video.getAttribute('data-theme-ready'), 'true');
    assert.equal(await status.count(), 1, '视频区提供缓冲状态节点');
    assert.equal(await status.textContent(), '');
    assert.equal(requests.length, 0, '首屏不请求视频文件');
    await page.locator('#theme-btn').click();
    await page.waitForFunction(() => document.querySelector('#mode-home .usage-video-el').getAttribute('src') === './usage-demo-light.mp4');
    assert.equal(requests.length, 0, '未交互时切换主题也不提前下载视频');
    await page.locator('#theme-btn').click();
    await page.waitForFunction(() => document.querySelector('#mode-home .usage-video-el').getAttribute('src') === './usage-demo.mp4');
    assert.equal(requests.length, 0, '未交互时来回切换主题仍保持零视频请求');

    await frame.hover();
    await page.waitForFunction(() => document.querySelector('#mode-home .usage-video-el').preload !== 'none');
    assert.ok(['metadata', 'auto'].includes(await video.evaluate(node => node.preload)), '悬停后才开始预热');
    await page.waitForFunction(() => document.querySelector('#mode-home .usage-video-el').readyState >= 1, null, { timeout: 8000 });
    assert.ok(requests.length > 0, '预热触发视频分段请求');

    await page.locator('#mode-home [data-video-play]').click();
    await page.waitForFunction(() => {
      const node = document.querySelector('#mode-home .usage-video-el');
      return !node.paused && node.readyState >= 2 && node.controls;
    }, null, { timeout: 10000 });
    assert.equal(await frame.evaluate(node => node.classList.contains('is-playing')), true);
    assert.equal(await page.locator('#mode-home [data-video-play]').isVisible(), false);
    assert.equal(await status.textContent(), '');

    await video.evaluate(node => node.dispatchEvent(new Event('waiting')));
    assert.equal(await status.textContent(), '正在缓冲…');
    assert.equal(await frame.evaluate(node => node.classList.contains('is-buffering')), true);
    await video.evaluate(node => node.dispatchEvent(new Event('playing')));
    assert.equal(await status.textContent(), '');
    assert.equal(await frame.evaluate(node => node.classList.contains('is-buffering')), false);

    await page.waitForFunction(() => document.querySelector('#mode-home .usage-video-el').currentTime > 0.8);
    const beforeSwitch = await video.evaluate(node => node.currentTime);
    await page.locator('#theme-btn').click();
    await page.waitForFunction(() => document.querySelector('#mode-home .usage-video-el').getAttribute('src') === './usage-demo-light.mp4');
    await page.waitForFunction(() => {
      const node = document.querySelector('#mode-home .usage-video-el');
      return node.dataset.themeReady === 'true' && !node.paused && node.readyState >= 2;
    }, null, { timeout: 10000 });
    const afterSwitch = await video.evaluate(node => ({ time: node.currentTime, controls: node.controls, poster: node.getAttribute('poster') }));
    assert.equal(afterSwitch.controls, true, '换源后保留控制条');
    assert.equal(afterSwitch.poster, './usage-demo-poster-light.jpg');
    assert.ok(afterSwitch.time >= beforeSwitch - 0.5 && afterSwitch.time < beforeSwitch + 6,
      `换源后保留播放进度：${beforeSwitch} -> ${afterSwitch.time}`);

    await page.locator('#mode-home .video-chapters button').first().click();
    await page.waitForFunction(() => document.querySelector('#mode-home .usage-video-el').currentTime >= 8.8, null, { timeout: 8000 });
    await page.waitForFunction(() => !document.querySelector('#mode-home .usage-video-el').paused);
    await page.waitForFunction(() => document.querySelector('#mode-home .video-chapters button').classList.contains('is-active'));
    assert.deepEqual(errors, []);
    console.log('PASS video desktop: prewarm / play / buffering / theme switch / chapter seek');
    await page.close();

    const mobile = await openPage(browser, 390, 'light');
    const mobileVideo = mobile.page.locator('.mobile-guide .usage-video-el');
    assert.equal(await mobileVideo.getAttribute('preload'), 'none');
    assert.equal(mobile.requests.length, 0);
    await mobile.page.locator('.mobile-guide .usage-video-frame').dispatchEvent('touchstart');
    await mobile.page.waitForFunction(() => document.querySelector('.mobile-guide .usage-video-el').preload === 'auto');
    await mobile.page.locator('.mobile-guide [data-video-play]').click();
    await mobile.page.waitForFunction(() => {
      const node = document.querySelector('.mobile-guide .usage-video-el');
      return !node.paused && node.readyState >= 2;
    }, null, { timeout: 10000 });
    assert.ok(mobile.requests.includes('usage-demo-light.mp4'));
    assert.deepEqual(mobile.errors, []);
    console.log('PASS video mobile: touch prewarm / playback');
    await mobile.page.close();
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
