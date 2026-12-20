const { JSDOM } = require('./web-flash/node_modules/jsdom');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const html = fs.readFileSync(path.join(__dirname, '../tools/web/ble-monitor.html'), 'utf8');

(async () => {
  {
    const dom = new JSDOM('<body></body>', { runScripts: 'outside-only' });
    const w = dom.window;
    const code = html.slice(html.indexOf('const ESP_DIALOG_SELECTOR'), html.indexOf('function uuidShort'));
    w.eval(code);
    const host = w.document.createElement('ewt-install-dialog');
    host.setAttribute('state', 'INSTALL');
    const root = host.attachShadow({ mode: 'open' });
    root.innerHTML = '<ew-dialog><div slot="headline">Installation failed</div><ewt-page-message slot="content">Failed to initialize. Try resetting your device or holding the BOOT button while clicking INSTALL.</ewt-page-message></ew-dialog>';
    w.document.body.append(host);
    w.themeEspWebToolsDialog(host);
    assert.doesNotMatch(root.textContent, /正在写入固件/, '初始化失败时不得残留进行中提示');
    assert.doesNotMatch(root.textContent, /安装结果以弹窗上方状态为准/);
    dom.window.close();
  }

  const d = new JSDOM('<body></body>', { runScripts: 'outside-only' });
  const w = d.window;
  w.eval(fs.readFileSync(path.join(__dirname, '../tools/web/flash-dialog.js'), 'utf8'));
  const tick = () => new Promise(resolve => setImmediate(resolve));
  const host = w.document.createElement('ewt-install-dialog');
  host.setAttribute('state', 'INSTALL');
  const root = host.attachShadow({ mode: 'open' });
  w.document.body.append(host);
  const stages = [], results = [];
  const adapter = w.BikePowerFlashDialog.attach(host, { stage: state => stages.push(state), result: value => results.push(value) });
  function show(heading, label, percentage) {
    root.innerHTML = '<ew-dialog><div slot="headline"></div></ew-dialog>';
    if (heading) root.querySelector('div').textContent = heading;
    if (label !== undefined) {
      const el = w.document.createElement(percentage === 'success' ? 'ewt-page-message' : 'ewt-page-progress');
      el.label = label;
      if (typeof percentage === 'number') el.progress = percentage;
      root.querySelector('ew-dialog').append(el);
    }
  }
  show('Confirm Installation'); await tick(); assert.equal(stages.at(-1).name, 'confirm');
  show('Installing', 'Preparing installation'); await tick(); assert.equal(stages.at(-1).name, 'connecting');
  assert.equal(root.querySelector('div[slot="headline"]').textContent, '正在连接开发板');
  show('Installing', 'Erasing'); await tick(); assert.equal(stages.at(-1).name, 'erasing');
  assert.equal(root.querySelector('div[slot="headline"]').textContent, '正在清除数据');
  show('Installing', {}, 42); await tick(); assert.equal(stages.at(-1).name, 'writing'); assert.equal(stages.at(-1).progress, 42);
  assert.equal(root.querySelector('div[slot="headline"]').textContent, '正在刷写固件');
  show('Installing', {}, 100); await tick(); assert.equal(stages.at(-1).name, 'writing'); assert.deepEqual(results, []);
  show('Installing', 'Wrapping up'); await tick(); assert.equal(stages.at(-1).name, 'wrapping');
  assert.equal(root.querySelector('div[slot="headline"]').textContent, '正在校验并重启');
  show('Installation complete!', 'Installation complete!', 'success'); await tick();
  assert.equal(stages.at(-1).name, 'installed'); assert.deepEqual(results, ['success']);
  assert.equal(root.querySelector('div[slot="headline"]').textContent, '刷写完成');
  assert.match(root.querySelector('.bikepower-auto-close')?.textContent || '', /^2 秒后自动关闭$/);
  show('Installation failed'); await tick(); assert.equal(stages.at(-1).name, 'install-failed'); assert.equal(results.at(-1), 'failed');
  assert.equal(root.querySelector('div[slot="headline"]').textContent, '刷写失败');
  assert.match(root.querySelector('.bikepower-flash-helper')?.textContent || '', /检查 BOOT/);
  assert.equal(root.querySelector('[data-bp-failed-close]')?.textContent, '关闭并排障');
  adapter.stop(); d.window.close();

  {
    const autoDom = new JSDOM('<body></body>', { runScripts: 'outside-only' });
    const w2 = autoDom.window;
    w2.eval(fs.readFileSync(path.join(__dirname, '../tools/web/flash-dialog.js'), 'utf8'));
    const host2 = w2.document.createElement('ewt-install-dialog');
    host2.setAttribute('state', 'INSTALL');
    const root2 = host2.attachShadow({ mode: 'open' });
    w2.document.body.append(host2);
    const stages2 = [], results2 = [];
    let installClicked = 0, confirmClicked = 0, checkboxClicked = 0;
    const confirmHtml = () => '<ew-dialog><div slot="headline">Confirm Installation</div><div slot="content">Do you want to install BikePower C 通用版&nbsp;4.4.0?</div><div slot="actions"><ew-text-button>Back</ew-text-button><ew-text-button>Install</ew-text-button></div></ew-dialog>';
    const writingHtml = () => '<ew-dialog><div slot="headline">Installing</div><ewt-page-progress slot="content"></ewt-page-progress></ew-dialog>';
    const bindConfirm = () => {
      root2.querySelectorAll('ew-text-button')[1].addEventListener('click', () => {
        confirmClicked++;
        root2.innerHTML = writingHtml();
        const progress = root2.querySelector('ewt-page-progress');
        progress.label = 'Installing';
        progress.progress = 42;
      });
    };
    const adapter2 = w2.BikePowerFlashDialog.attach(host2, { autoStart: true, version: '4.4.0', stage: state => stages2.push(state), result: value => results2.push(value) });
    root2.innerHTML = '<ew-dialog><div slot="headline">BikePower C 通用版</div><ew-list><ew-list-item type="button"><div slot="headline">Install BikePower C 通用版</div></ew-list-item><ew-list-item type="button"><div slot="headline">Logs & Console</div></ew-list-item></ew-list></ew-dialog>';
    const items = root2.querySelectorAll('ew-list-item');
    items[0].addEventListener('click', () => { installClicked++; root2.innerHTML = confirmHtml(); bindConfirm(); });
    await tick(); await tick();
    assert.equal(installClicked, 1, 'dashboard install item is clicked once');
    assert.equal(confirmClicked, 1, 'confirm page is advanced automatically');
    assert.equal(items[1].hidden, true, 'serial logs entry is hidden');
    assert.equal(stages2.at(-1).name, 'writing');
    assert.equal(root2.querySelector('div[slot="headline"]').textContent, '正在刷写固件');

    root2.innerHTML = '<ew-dialog><div slot="headline">Erase device</div><div slot="content"><label class="formfield"><ew-checkbox></ew-checkbox>Erase device</label></div><div slot="actions"><ew-text-button>Back</ew-text-button><ew-text-button>Next</ew-text-button></div></ew-dialog>';
    const box = root2.querySelector('ew-checkbox');
    box.checked = false;
    box.addEventListener('click', () => { if (!box.checked) { checkboxClicked++; box.checked = true; } });
    root2.querySelectorAll('ew-text-button')[1].addEventListener('click', () => { root2.innerHTML = confirmHtml(); bindConfirm(); });
    await tick(); await tick(); await tick();
    assert.equal(checkboxClicked, 1, 'erase checkbox defaults to checked');
    assert.match(root2.textContent, /确认刷写|Confirm Installation/, 'erase page continues to confirm step');

    root2.innerHTML = '<ew-dialog><div slot="headline">Installation complete!</div><ewt-page-message slot="content"></ewt-page-message><div slot="actions"><ew-text-button>Next</ew-text-button></div></ew-dialog>';
    root2.querySelector('ewt-page-message').label = 'Installation complete!';
    root2.querySelector('ew-dialog').close = () => { root2.querySelector('ew-dialog').remove(); };
    await tick();
    assert.equal(stages2.at(-1).name, 'installed');
    assert.equal(results2.at(-1), 'success');
    assert.equal(root2.querySelector('div[slot="headline"]').textContent, '刷写完成');
    assert.match(root2.querySelector('.bikepower-auto-close')?.textContent || '', /^4\.4\.0 · 2 秒后自动关闭$/);
    assert.equal(root2.querySelector('ew-text-button').style.display, 'none');
    adapter2.stop(); autoDom.window.close();
  }
  console.log('PASS: one-click dialog adapter skips dashboard/confirm/logs, defaults erase, drives stage titles/progress, failure help only on error, success auto-closes');
})().catch(error => { console.error(error); process.exitCode = 1; });
