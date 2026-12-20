/* Pages 最简首页、未连接隐藏、Swap 刷写、手册与 BLE 渐进披露回归。 */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('./web-flash/node_modules/playwright');
const web = path.join(__dirname, '../tools/web');
const screenshots = path.join(__dirname, 'reports/pages-layout');
fs.mkdirSync(screenshots, { recursive: true });

async function routeSite(page) {
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.hostname !== 'layout.test') return route.abort();
    if (url.pathname.endsWith('.json')) return route.fulfill({ json: { available: false } });
    const name = url.pathname === '/' ? 'ble-monitor.html' : path.basename(url.pathname);
    const source = path.join(web, name);
    if (!fs.existsSync(source) || !/\.(html|css|js)$/.test(name)) return route.fulfill({ status: 404 });
    return route.fulfill({
      path: source,
      contentType: name.endsWith('.css') ? 'text/css' : name.endsWith('.js') ? 'text/javascript' : 'text/html'
    });
  });
}

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: process.env.BIKEPOWER_CHROMIUM_PATH || undefined });
  try {
    for (const theme of ['light', 'dark']) {
      for (const width of [900, 1280, 1600]) {
        const page = await browser.newPage({ viewport: { width, height: 1000 }, colorScheme: theme });
        const errors = [];
        page.on('pageerror', e => errors.push(e.message));
        await routeSite(page);
        await page.addInitScript(theme => {
          localStorage.setItem('bikepower.theme.v1', theme);
          Object.defineProperty(navigator, 'bluetooth', { value: {
            getDevices: async () => [],
            requestDevice: async () => { throw Error('禁止设备请求'); }
          } });
        }, theme);
        await page.goto('https://layout.test/');
        await page.locator('#mode-home .home-hero h1').waitFor();

        const wrapBox = await page.locator('.wrap').boundingBox();
        assert.ok(wrapBox && Math.abs(wrapBox.x) < 1 && Math.abs(wrapBox.width - width) < 1, '主面板应铺满桌面视口 ' + width);
        const shellStyles = await page.evaluate(() => ({
          wrap: getComputedStyle(document.querySelector('.wrap')),
          body: getComputedStyle(document.body)
        }));
        assert.equal(shellStyles.wrap.borderLeftWidth, '0px', '主面板不保留左侧画框线');
        assert.equal(shellStyles.wrap.borderRightWidth, '0px', '主面板不保留右侧画框线');
        assert.equal(shellStyles.body.backgroundColor, shellStyles.wrap.backgroundColor, '页面背景与主面板同色，不形成两侧空白');

        assert.equal(await page.locator('#mode-home').isVisible(), true, '默认进入最简首页');
        assert.equal(await page.locator('h1:visible').count(), 1, '首页唯一 h1');
        assert.equal(await page.locator('#mode-home .home-hero .hero-brand').textContent(), 'BikePower C');
        assert.equal(await page.locator('#mode-home .home-hero .hero-subtitle').textContent(), '固件刷写与功能介绍');
        assert.equal(await page.locator('#mode-home .hero-watermark').count(), 1, '首页主视觉保留品牌水印');
        assert.equal(await page.locator('#mode-home .hero-spec span').count(), 3, '首页展示三项硬件规格');
        assert.ok(['0px', 'normal'].includes(await page.locator('#mode-home .home-hero h1').evaluate(el => getComputedStyle(el).letterSpacing)), '首页主标题字距为 0');
        assert.equal(await page.locator('#mode-home .home-actions .btn.primary').count(), 1, '首页仅保留一个主操作');
        assert.equal(await page.locator('#mode-home .home-actions .btn.primary').textContent(), '打开固件刷写');
        assert.equal(await page.locator('#mode-home .home-actions a.btn').count(), 1, '首页提供次要的视频演示入口');
        assert.equal(await page.locator('#mode-home .home-actions a.btn').textContent(), '观看演示');
        assert.equal(await page.locator('#mode-home .home-hero').evaluate(el => getComputedStyle(el).textAlign), 'center', '首页主视觉居中');
        assert.equal(await page.locator('#mode-home .home-video').isVisible(), true, '首页显示使用演示视频区');
        assert.equal(await page.locator('#mode-home .usage-video-el').count(), 1);
        assert.equal(await page.locator('#mode-home .usage-video-el').getAttribute('preload'), 'none', '视频首屏不预加载');
        assert.equal(await page.locator('#mode-home .usage-video-el').getAttribute('controls'), null, '初始只显示播放覆盖层');
        const expectedSrc = theme === 'light' ? './usage-demo-light.mp4' : './usage-demo.mp4';
        const expectedPoster = theme === 'light' ? './usage-demo-poster-light.jpg' : './usage-demo-poster.jpg';
        assert.equal(await page.locator('#mode-home .usage-video-el').getAttribute('src'), expectedSrc, '视频按当前主题加载对应版本');
        assert.equal(await page.locator('#mode-home .usage-video-el').getAttribute('poster'), expectedPoster, '视频封面跟随主题');
        assert.equal(await page.locator('#mode-home .usage-video-el').getAttribute('data-theme-ready'), 'true', '主题资源就绪后显示视频');
        assert.equal(await page.locator('#mode-home .usage-video-el source').getAttribute('src'), './usage-demo.mp4');
        assert.equal(await page.locator('#mode-home .video-meta-bar').isVisible(), true, '视频区顶部元信息条可见');
        assert.equal(await page.locator('#mode-home .video-chapters button').count(), 4, '视频提供四个章节入口');
        assert.equal(await page.locator('#mode-home .video-chapters button').first().getAttribute('data-video-time'), '8.75');
        assert.equal(await page.locator('#mode-home .strip-platforms li').count(), 4, '平台条展示四个支持平台');
        assert.equal(await page.locator('#mode-home .strip-capabilities .strip-chips span').count(), 6, '平台条展示协议与接口能力');
        assert.equal(await page.locator('#mode-home .feature-grid article').count(), 4, '功能介绍保留四项能力');
        assert.equal(await page.locator('#mode-home .feature-head svg').count(), 4, '功能卡片提供统一图标');
        const toggledTheme = theme === 'light' ? 'dark' : 'light';
        const toggledSrc = toggledTheme === 'light' ? './usage-demo-light.mp4' : './usage-demo.mp4';
        const toggledPoster = toggledTheme === 'light' ? './usage-demo-poster-light.jpg' : './usage-demo-poster.jpg';
        await page.locator('#theme-btn').click();
        await page.waitForFunction(src => document.querySelector('#mode-home .usage-video-el')?.getAttribute('src') === src, toggledSrc);
        assert.equal(await page.locator('#mode-home .usage-video-el').getAttribute('poster'), toggledPoster, '切换主题后视频封面同步');
        await page.locator('#theme-btn').click();
        await page.waitForFunction(src => document.querySelector('#mode-home .usage-video-el')?.getAttribute('src') === src, expectedSrc);
        const videoBox = await page.locator('#mode-home .home-video').boundingBox();
        const pageBox = await page.locator('#mode-home').boundingBox();
        assert.ok(videoBox && pageBox && Math.abs((videoBox.x + videoBox.width / 2) - (pageBox.x + pageBox.width / 2)) < 2, '首页视频区居中');
        if (width >= 1280) assert.ok(pageBox.width > 1080, '宽屏首页应利用更多横向空间');
        const surfaces = await page.evaluate(() => {
          const strip = getComputedStyle(document.querySelector('#mode-home .home-strip'));
          const feature = getComputedStyle(document.querySelector('#mode-home .feature-grid article'));
          const grid = getComputedStyle(document.querySelector('#mode-home .feature-grid'));
          return {
            stripRadius: parseFloat(strip.borderRadius),
            stripBorderBottom: parseFloat(strip.borderBottomWidth),
            featureShadow: feature.boxShadow,
            featureBorder: parseFloat(feature.borderTopWidth),
            featureRadius: parseFloat(feature.borderRadius),
            gridGap: grid.gap
          };
        });
        assert.equal(surfaces.stripRadius, 0, '平台区使用整幅分段带');
        assert.ok(surfaces.stripBorderBottom >= 1, '平台分段带保留细分隔线');
        assert.notEqual(surfaces.featureShadow, 'none', '功能卡片使用柔和阴影而非 1px 描边');
        assert.equal(surfaces.featureBorder, 0, '功能卡片移除 1px 描边');
        assert.equal(surfaces.featureRadius, 16, '功能卡片圆角统一为 16px');
        assert.notEqual(surfaces.gridGap, '1px', '功能卡片不再依赖 1px 实线网格');
        assert.equal(await page.locator('#mode-home .home-tasks .task-row').count(), 5, '任务导航提供五个入口');
        assert.equal(await page.locator('#mode-home .home-footer .home-footer-col').count(), 4, '页脚提供四栏站点地图');
        assert.equal(await page.locator('#mode-home .home-tasks .task-row').first().getAttribute('data-task'), 'flash');
        assert.equal(await page.locator('#connect-gate').isVisible(), false, '首页不自动弹出连接门');
        assert.equal(await page.evaluate(() => location.hash), '', '首页加载不自动跳转');
        assert.equal(await page.locator('.home-tools').count(), 0, '首页不展示工具卡');
        assert.equal(await page.locator('.home-unlock, .home-quick, #mode-locked').count(), 0, '未连接不展示解锁清单或锁定页');
        assert.equal(await page.locator('.nav-ble:visible').count(), 0, '未连接隐藏 BLE 导航');
        assert.equal(await page.locator('.nav-github').getAttribute('href'), 'https://github.com/MengEn-Ink/bikepower-c');
        assert.equal(await page.locator('.manual-toc:visible').count(), 0, '首页不显示手册目录');
        assert.equal(await page.locator('#mode-faq, .faq-item, .manual-faq-link, a[href="#/faq"]').count(), 0, 'FAQ 已隐藏');
        assert.equal(await page.locator('[data-operation-demos], [data-button-demo]').count(), 0, '首页不加载按钮演示');
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '首页无横向溢出 ' + width);

        await page.locator('#mode-home .home-tasks [data-task="flash"] .task-go').click();
        assert.equal(await page.locator('#mode-flash').isVisible(), true, '任务导航可直接进入固件刷写');
        await page.locator('.nav-link[data-mode="home"]').click();
        assert.equal(await page.locator('#mode-home').isVisible(), true);
        await page.locator('#mode-home .home-tasks [data-task="monitor"] .task-go').click();
        assert.equal(await page.locator('#connect-gate').isVisible(), true, '未连接时 BLE 任务先打开连接门');
        assert.equal(await page.evaluate(() => pendingBleMode), 'connect', '连接后进入实时监控');
        await page.keyboard.press('Escape');
        assert.equal(await page.locator('#connect-gate').isVisible(), false, '连接门可取消');
        await page.evaluate(() => { pendingBleMode = null; });

        await page.locator('.nav-link[data-mode="flash"]').click();
        assert.equal(await page.locator('#mode-flash').isVisible(), true);
        assert.equal(await page.locator('h1:visible').count(), 1, '刷写页唯一 h1');
        assert.equal(await page.locator('#fw-version-select').count(), 1);
        assert.equal(await page.locator('#fw-changes').evaluate(el => el.compareDocumentPosition(document.getElementById('flash-activate')) & Node.DOCUMENT_POSITION_FOLLOWING), 4, '升级说明先于开始刷写');
        const progressStyle = await page.locator('#firmware-preparation progress').evaluate(el => {
          const style = getComputedStyle(el);
          return { appearance: style.appearance, height: parseFloat(style.height), value: el.value };
        });
        assert.equal(progressStyle.appearance, 'none', '刷写进度条使用自定义空轨道，未下载时不显示满格默认样式');
        assert.ok(progressStyle.height <= 10, '刷写进度条保持轻量高度');
        assert.equal(await page.locator('.nav-ble:visible').count(), 0, '未连接仍隐藏 BLE 导航');
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '刷写页无横向溢出');

        await page.locator('.nav-link[data-mode="manual"]').click();
        assert.equal(await page.locator('#mode-manual').isVisible(), true);
        assert.equal(await page.locator('.manual-toc').isVisible(), width >= 1240, '桌面显示左侧目录');
        assert.equal(await page.locator('.home-directory').isVisible(), width < 1240);
        assert.equal(await page.locator('.manual-chapter').count(), 16, '手册共 16 章');
        assert.equal(await page.locator('h1:visible').count(), 1, '手册唯一 h1');
        assert.equal(await page.locator('#ch03 [data-button-demo], #ch03 [data-operation-demos]').count(), 0, '按钮演示已撤出');
        assert.equal(await page.locator('#ch03 .m-tbl').count(), 1, '按钮章节保留文字操作说明');
        assert.equal(await page.locator('#ch03 .link-btn').count(), 1, '按钮章节提供视频演示入口');
        assert.equal(await page.locator('.manual-intro .manual-video-link').isVisible(), true, '手册页头提供视频演示入口');
        assert.equal(await page.locator('#ch14 #ble-troubleshooting').count(), 1, '故障排查保留在手册');
        assert.equal(await page.locator('#mode-manual a[href="#/faq"]').count(), 0, '手册不露出 FAQ 入口');
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '手册无横向溢出');
        await page.locator('.manual-intro .manual-video-link').click();
        assert.equal(await page.locator('#mode-home').isVisible(), true, '手册视频入口返回首页演示');

        await page.goto('https://layout.test/#/monitor');
        await page.locator('#mode-home').waitFor({ state: 'visible' });
        await page.waitForTimeout(100);
        assert.equal(await page.locator('#mode-home').isVisible(), true, '未连接深链回首页');
        assert.equal(await page.locator('#mode-connect').isVisible(), false, '未连接隐藏工具页');
        assert.equal(await page.locator('#mode-locked').count(), 0, '不存在锁定页');
        assert.equal(await page.locator('#connect-gate').isVisible(), false, '深链不自动弹连接门');
        assert.equal(await page.locator('#ide-status').isVisible(), false, '未连接不显示状态栏');
        assert.equal(await page.locator('.nav-ble:visible').count(), 0, '深链仍未显示 BLE 导航');
        assert.equal(await page.evaluate(() => location.hash), '#/home', '未连接深链收敛到首页地址');

        await page.evaluate(() => {
          singleDevice = { device: { name: 'BP_TEST', id: 'x' }, server: { connected: true }, services: [], info: {} };
          refreshBleVisibility();
        });
        await page.waitForTimeout(100);
        assert.equal(await page.locator('#mode-home').isVisible(), true, '连接成功后不自动跳转');
        assert.equal(await page.locator('.home-tools').count(), 0, '连接后首页仍只保留刷写与功能介绍');
        assert.equal(await page.locator('.nav-ble:visible').count() > 0, true, '连接后显示 BLE 导航');
        assert.equal(await page.locator('#ide-status').isVisible(), false, '首页不显示状态栏');
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '连接后首页无横向溢出');

        await page.locator('.nav-ble[data-mode="connect"]').click();
        assert.equal(await page.locator('#mode-connect').isVisible(), true, '连接后打开实时监控');
        assert.equal(await page.locator('#ide-status').isVisible(), width >= 1100, '连接后工具页显示状态栏');
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), '监控页无横向溢出');
        if (width === 1280) await page.screenshot({ path: path.join(screenshots, `pages-layout-monitor-${theme}.png`), animations: 'disabled' });

        await page.evaluate(() => { singleDevice = null; refreshBleVisibility(); });
        await page.waitForTimeout(100);
        assert.equal(await page.locator('#mode-home').isVisible(), true, '断开后回到首页');
        assert.equal(await page.locator('#mode-connect').isVisible(), false, '断开后隐藏工具页');
        assert.equal(await page.locator('.nav-ble:visible').count(), 0, '断开后隐藏 BLE 导航');
        assert.equal(await page.locator('#ide-status').isVisible(), false, '断开后隐藏状态栏');
        assert.equal(await page.evaluate(() => location.hash), '#/home');

        await page.evaluate(() => openGate({ force: true }));
        await page.locator('#connect-gate').waitFor({ state: 'visible' });
        for (let i = 0; i < 8; i++) {
          await page.keyboard.press('Tab');
          assert.equal(await page.evaluate(() => !!document.activeElement.closest('#connect-gate')), true, '连接门焦点不得逃到背景');
        }
        await page.keyboard.press('Escape');
        assert.equal(await page.locator('#connect-gate').isVisible(), false);
        assert.deepEqual(errors, []);
        console.log(`PASS layout: ${theme} ${width}px, 最简首页/未连接隐藏/刷写/16章手册/连接解锁/断开回首页/焦点/无溢出`);
        await page.close();
      }
    }

    const shortPage = await browser.newPage({ viewport: { width: 1366, height: 768 }, colorScheme: 'light' });
    await routeSite(shortPage);
    await shortPage.addInitScript(() => {
      Object.defineProperty(navigator, 'bluetooth', { value: {
        getDevices: async () => [],
        requestDevice: async () => { throw Error('禁止设备请求'); }
      } });
    });
    await shortPage.goto('https://layout.test/#/home');
    await shortPage.locator('#mode-home').waitFor({ state: 'visible' });
    assert.equal(await shortPage.locator('#ide-status').isVisible(), false, '首页不显示状态栏');
    await shortPage.locator('.nav-link[data-mode="flash"]').click();
    assert.ok(await shortPage.evaluate(() => { const el = document.getElementById('flash-precheck'); const rect = el.getBoundingClientRect(); return rect.height > 0 && rect.top < innerHeight; }), '短屏刷写页刷写前检查与准备区在首屏内');
    await shortPage.close();
    console.log('PASS layout: 1366x768 首页无状态栏、刷写主操作首屏可见');
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
