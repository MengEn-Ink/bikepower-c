/* 真实页面验收手机只读引导、操作说明、时间信息、主题、最简首页与未连接隐藏。 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('./web-flash/node_modules/playwright');
const root = path.join(__dirname, '../tools/web');
const screenshots = path.join(__dirname, 'reports/pages-experience');
fs.mkdirSync(screenshots, { recursive: true });
(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    for (const theme of ['light', 'dark']) {
      for (const width of [360, 390, 768, 900, 1280, 1600]) {
        const page = await browser.newPage({ viewport: { width, height: 900 }, colorScheme: theme });
        const errors = [];
        page.on('pageerror', error => errors.push(error.message));
        await page.route('**/*', route => {
          const url = new URL(route.request().url());
          if (url.hostname !== 'example.test') return route.abort();
          if (url.pathname.endsWith('site-info.json')) return route.fulfill({
            json: { built_at: '2026-11-04T10:56:24Z', commit: 'a'.repeat(40), dirty: false }
          });
          if (url.pathname.endsWith('.json')) return route.fulfill({ json: { available: false } });
          const file = url.pathname === '/' ? 'ble-monitor.html' : path.basename(url.pathname);
          if (!['ble-monitor.html', 'operation-demos.js', 'operation-demos.css', 'phone-operation-demos.js', 'phone-operation-demos.css', 'phone-portal-source.js', 'pages-experience.js', 'pages-experience.css', 'flash-session.js', 'flash-dialog.js', 'agent-prompt.js', 'ble-connection-help.js', 'usage-demo.mp4', 'usage-demo-light.mp4', 'usage-demo-poster.jpg', 'usage-demo-poster-light.jpg'].includes(file)) return route.fulfill({ status: 404 });
          const contentType = file.endsWith('.css') ? 'text/css' : file.endsWith('.js') ? 'text/javascript' : file.endsWith('.mp4') ? 'video/mp4' : file.endsWith('.jpg') ? 'image/jpeg' : 'text/html';
          return route.fulfill({ path: path.join(root, file), contentType });
        });
        await page.addInitScript(theme => {
          if (window !== window.top) return;
          localStorage.setItem('bikepower.theme.v1', theme);
        }, theme);
        await page.goto('https://example.test/');
        const release = page.locator(width < 900 ? '.mg-foot [data-page-release]' : '.page-release [data-page-release]');
        await release.getByText(/18:56/).waitFor();
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '页面不得横向溢出 ' + width);
        if (width < 900) {
          assert.equal(await page.locator('.mobile-guide').isVisible(), true);
          assert.equal(await page.locator('.mg-hero h1').isVisible(), true);
          assert.equal(await page.locator('.mobile-guide [data-operation-demos], .mobile-guide [data-button-demo]').count(), 0, '移动端不再包含按钮演示');
          assert.equal(await page.locator('#mg-copy-agent-prompt').isVisible(), true, '移动端提供复制 Agent 提示词按钮');
          assert.equal(await page.locator('#mg-agent').count(), 0, '不再展示复杂 Agent 工作区');
          assert.equal(await page.locator('#mg-listing-share, #listing-dialog').count(), 0, '移动端文案生成模块已移除');
          assert.equal(await page.locator('.mobile-guide #cap-btn, .mobile-guide .link-capsule').count(), 0, '移动端不提供蓝牙连接操作');
          assert.equal(await page.locator('.mobile-guide .mg-github').getAttribute('href'), 'https://github.com/MengEn-Ink/bikepower-c');
          assert.equal(await page.locator('.mobile-guide .mg-video').isVisible(), true, '移动端显示使用演示视频区');
          assert.equal(await page.locator('.mobile-guide .usage-video-el').getAttribute('preload'), 'none');
          const mobileSrc = theme === 'light' ? './usage-demo-light.mp4' : './usage-demo.mp4';
          const mobilePoster = theme === 'light' ? './usage-demo-poster-light.jpg' : './usage-demo-poster.jpg';
          assert.equal(await page.locator('.mobile-guide .usage-video-el').getAttribute('src'), mobileSrc, '移动端视频跟随主题');
          assert.equal(await page.locator('.mobile-guide .usage-video-el').getAttribute('poster'), mobilePoster, '移动端封面跟随主题');
          assert.equal(await page.locator('.mobile-guide .video-chapters button').count(), 4);
          await page.getByRole('link', { name: '视频演示', exact: true }).click();
          assert.ok(await page.locator('#mg-video').isVisible());
          await page.getByRole('link', { name: '项目介绍', exact: true }).click();
          assert.ok(await page.locator('#mg-about-title').isVisible());
          await page.getByRole('link', { name: '使用场景', exact: true }).click();
          assert.equal(await page.locator('.mg-scene-list article').count(), 4);
          await page.getByRole('link', { name: '操作说明', exact: true }).click();
          assert.ok(await page.locator('#mg-howto-title').isVisible());
          assert.equal(await page.locator('.mg-howto .mg-steps li').count(), 4, '移动端保留四步操作说明');
          assert.equal(await page.locator('.mobile-guide [data-operation-demos], .mobile-guide [data-button-demo]').count(), 0);
          assert.equal(await page.locator('.mobile-guide a[href*="faq"], .mobile-guide #mode-faq').count(), 0, '移动端不露出 FAQ');
          assert.ok(await page.locator('.mg-about').getByText(/不是实际运动测量/).count());
          await page.locator('#mg-theme-btn').click();
          assert.equal(await page.locator('html').getAttribute('data-theme'), theme === 'light' ? 'dark' : 'light');
          const toggledSrc = theme === 'light' ? './usage-demo.mp4' : './usage-demo-light.mp4';
          await page.waitForFunction(src => document.querySelector('.mobile-guide .usage-video-el')?.getAttribute('src') === src, toggledSrc);
          await page.locator('#mg-theme-btn').click();
          await page.waitForFunction(src => document.querySelector('.mobile-guide .usage-video-el')?.getAttribute('src') === src, mobileSrc);
          if (width === 390) await page.screenshot({ path: path.join(screenshots, 'mobile-' + theme + '.png'), animations: 'disabled' });
        } else {
          assert.equal(await page.locator('#mode-home').isVisible(), true, '默认最简首页');
          assert.equal(await page.locator('#mode-home .home-video').isVisible(), true, '桌面首页显示使用演示视频区');
          assert.equal(await page.locator('#mode-home .usage-video-el').count(), 1);
          assert.equal(await page.locator('h1:visible').count(), 1);
          assert.equal(await page.locator('.nav-ble:visible').count(), 0, '未连接隐藏 BLE 工具');
          assert.equal(await page.locator('.home-tools').count(), 0);
          assert.equal(await page.locator('#mode-faq, .faq-item, .manual-faq-link, a[href="#/faq"]').count(), 0, 'FAQ 已隐藏');
          assert.equal(await page.locator('.home-unlock, .home-quick, #mode-locked').count(), 0);
          await page.locator('.nav-link[data-mode="flash"]').click();
          assert.equal(await page.locator('#mode-flash').isVisible(), true);
          assert.equal(await page.locator('.nav-link[data-mode="flash"]').getAttribute('aria-current'), 'page');
          await page.locator('.nav-link[data-mode="manual"]').click();
          assert.equal(await page.locator('#mode-manual').isVisible(), true);
          assert.equal(await page.locator('.manual-chapter').count(), 16, '手册共 16 章');
          assert.equal(await page.locator('#ch14 #ble-troubleshooting').count(), 1, '故障排查保留在手册');
          assert.equal(await page.locator('.tool-cluster').count(), 1, '仅保留诊断下拉');
          if (width === 1280) await page.screenshot({ path: path.join(screenshots, 'desktop-' + theme + '.png'), animations: 'disabled' });
        }
        assert.deepEqual(errors, []);
        console.log('PASS: ' + theme + ' ' + width + 'px, 更新时间、最简首页/手册/操作说明、主题、未连接隐藏');
        await page.close();
      }
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
