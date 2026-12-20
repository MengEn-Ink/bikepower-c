/* ESP Web Tools 10.4.0 DOM adapter: presentation and one-click flow only; no private installer state. */
(function (global) {
  'use strict';
  const SUCCESS_DELAY_MS = 2000;
  const COPY = new Map([
    ['Confirm Installation', '确认刷写'], ['Installation failed', '刷写失败'],
    ['Installation complete!', '固件已写入并校验通过'], ['Erase User Data', '清除用户配置'],
    ['Erase device', '清除全部数据（谨慎选择）'], ['Preparing installation', '正在连接开发板…'],
    ['Logs & Console', '串口日志（排障用）'], ['Download Logs', '下载日志'], ['Reset Device', '重启开发板'],
    ['Wrapping up', '正在校验并重启'], ['Connecting', '正在连接开发板…'],
    ['Installing', ''], ['Erasing', '正在清除数据'],
    ['Install', '确认刷写'], ['Next', '下一步'], ['Back', '返回'], ['Close', '关闭'], ['Logs', '串口日志'],
    ['Error', '发生错误'], ['This will take', ''], ['2 minutes', '预计约 2 分钟'], ['a minute', '预计约 1 分钟'],
    ['Keep this page visible to prevent slow down', '请保持页面打开，不要拔线或刷新'],
    ['All data on the device will be erased.', '开发板上的全部数据将被清除，包括配置和蓝牙绑定。'],
    ['All data on the device will be lost.', '开发板上的全部数据将丢失。'],
    ['Do you want to erase the device before installing', '安装前将清除设备数据，即将安装'],
    ['Do you want to install', '即将刷写'], ['Do you want to update to', '即将更新到'],
    ['Failed to initialize. Try resetting your device or holding the BOOT button while clicking INSTALL.', '无法连接芯片。请检查数据线和串口占用；按住 BOOT，再按一下 EN / RST，松开后返回重新刷写。'],
    ['Serial port is not readable/writable. Close any other application using it and try again.', '串口不可读写。请关闭串口监视器和其他占用程序，再关闭弹窗重试。'],
    ['Serial port is not ready. Close any other application using it and try again.', '串口未就绪。请检查数据线并关闭占用串口的软件。'],
    ['Failed to download manifest', '安装清单下载失败，请检查网络后重试'], ['Disconnected', '开发板已断开，请检查连接'],
  ]);
  const DESTRUCTIVE_HINT = '请关闭弹窗，检查 BOOT、数据线、供电或串口占用后重新刷写；不要自动重试。';
  const SUCCESS_LABELS = ['Installation complete!', '刷写完成', '固件已写入并校验通过'];
  function chinese(text) {
    if (typeof text !== 'string') return text;
    const trimmed = text.trim();
    if (COPY.has(trimmed)) return text.replace(trimmed, COPY.get(trimmed));
    if (/^Install (BikePower.*)$/.test(trimmed)) return text.replace(trimmed, '刷写 ' + trimmed.slice(8));
    if (/^Update (BikePower.*)$/.test(trimmed)) return text.replace(trimmed, '更新 ' + trimmed.slice(7));
    return text;
  }
  function attach(host, options = {}) {
    const auto = !!options.autoStart;
    const versionText = typeof options.version === 'string' && options.version.trim() ? options.version.trim().replace(/^v/i, '') + ' ' : '';
    let stopped = false, timer = null, outcome = 'unknown', closing = false, lastStage = '';
    let autoInstall = false, autoErase = false, autoConfirm = false, successNote = false, failureNote = false;
    function report(name, text, progress) {
      const key = name + ':' + text;
      if (key === lastStage) return;
      lastStage = key;
      options.stage?.({ name, text, progress });
    }
    function dialogOf(root) { return root.querySelector('ew-dialog'); }
    function directHeading(dialog) {
      if (!dialog) return null;
      for (const child of dialog.children) {
        if (child.tagName === 'DIV' && child.getAttribute('slot') === 'headline' && !child.classList.contains('bikepower-stage-heading')) return child;
      }
      return null;
    }
    function syntheticHeading(dialog) {
      if (!dialog) return null;
      for (const child of dialog.children) {
        if (child.classList.contains('bikepower-stage-heading')) return child;
      }
      return null;
    }
    function setManagedHeadingText(heading, text) {
      const walker = document.createTreeWalker(heading, NodeFilter.SHOW_TEXT);
      let node, replaced = false;
      while ((node = walker.nextNode())) {
        if (!node.nodeValue.trim()) continue;
        if (!replaced) {
          if (node.nodeValue !== text) node.nodeValue = text;
          replaced = true;
        } else node.nodeValue = '';
      }
      if (!replaced && heading.textContent !== text) heading.appendChild(document.createTextNode(text));
    }
    function setHeading(dialog, text) {
      if (!dialog || !text) return;
      let heading = directHeading(dialog);
      const synthetic = syntheticHeading(dialog);
      if (heading) {
        if (synthetic) synthetic.remove();
        setManagedHeadingText(heading, text);
        return;
      }
      if (!synthetic) {
        heading = document.createElement('div');
        heading.setAttribute('slot', 'headline');
        heading.className = 'bikepower-stage-heading';
        dialog.insertBefore(heading, dialog.firstChild);
      } else heading = synthetic;
      if (heading.textContent !== text) heading.textContent = text;
    }
    function setProgressLabel(progress, text) {
      if (progress && progress.label !== text) progress.label = text;
    }
    function setDialogVisible(dialog, visible) {
      if (!dialog) return;
      const next = visible ? '' : '0';
      if (dialog.style.opacity !== next) dialog.style.opacity = next;
    }
    function hideLogs(root) {
      for (const item of root.querySelectorAll('ew-list-item')) {
        if (item.hasAttribute('data-bp-hidden')) continue;
        if (/Logs & Console|串口日志/.test(item.textContent || '')) {
          item.setAttribute('data-bp-hidden', '1');
          item.hidden = true;
          item.style.display = 'none';
        }
      }
    }
    function clickTextButton(root, pattern) {
      const button = [...root.querySelectorAll('ew-text-button')].find(item => pattern.test((item.textContent || '').trim()));
      if (!button) return false;
      button.click();
      return true;
    }
    const observers = new Map();
    function stop() {
      stopped = true;
      clearTimeout(timer);
      for (const observer of observers.values()) observer.disconnect();
      observers.clear();
    }
    function closeCompleted() {
      if (stopped || closing || outcome !== 'success' || !host.isConnected) return;
      const dialog = host.shadowRoot?.querySelector('ew-dialog');
      const label = host.shadowRoot?.querySelector('ewt-page-message')?.label;
      if (!SUCCESS_LABELS.includes(label)) return;
      if (!dialog || typeof dialog.close !== 'function') return;
      closing = true;
      Promise.resolve(dialog.close()).catch(() => { closing = false; options.message?.('刷写已完成，但弹窗未能关闭，请手动关闭页面。'); });
    }
    function scanRoot(root) {
      if (!observers.has(root)) {
        const observer = new MutationObserver(scan);
        observer.observe(root, { childList: true, subtree: true, characterData: true, attributes: true });
        observers.set(root, observer);
      }
      hideLogs(root);
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      let node;
      while ((node = walker.nextNode())) {
        if (node.parentElement?.closest('style, script, ewt-console, .bikepower-flash-helper, .bikepower-auto-close, .bikepower-stage-heading')) continue;
        const translated = chinese(node.nodeValue);
        if (translated !== node.nodeValue) node.nodeValue = translated;
      }
      for (const element of root.querySelectorAll('*')) {
        if (element.tagName === 'EWT-CONSOLE') continue;
        if (element.tagName === 'EWT-PAGE-MESSAGE' || element.tagName === 'EWT-PAGE-PROGRESS') {
          const label = element.label;
          const translated = chinese(label);
          if (translated !== label) element.label = translated;
        }
        if (element.tagName === 'EW-ICON-BUTTON' && !element.getAttribute('aria-label')) element.setAttribute('aria-label', '关闭安装弹窗');
        if (element.shadowRoot) scanRoot(element.shadowRoot);
      }
    }
    function scan() {
      if (stopped || !host.isConnected || !host.shadowRoot) return;
      for (const [root, observer] of observers) if (root.host && !root.host.isConnected) { observer.disconnect(); observers.delete(root); }
      const root = host.shadowRoot;
      hideLogs(root);
      const dialog = dialogOf(root);
      const state = host.getAttribute('state');
      const headingText = (directHeading(dialog)?.textContent || syntheticHeading(dialog)?.textContent || '').trim();
      const message = root.querySelector('ewt-page-message');
      const messageLabel = typeof message?.label === 'string' ? message.label.trim() : '';
      const success = state === 'INSTALL' && SUCCESS_LABELS.includes(messageLabel);
      const failed = state === 'ERROR' || ['Installation failed', '刷写失败'].includes(headingText) || ['Installation failed', '刷写失败'].includes(messageLabel);
      const progress = root.querySelector('ewt-page-progress');
      const label = typeof progress?.label === 'string' ? progress.label : progress?.shadowRoot?.textContent || '';
      const percent = Number.isFinite(progress?.progress) ? Math.max(0, Math.min(100, Math.round(progress.progress))) : null;
      const text = label + ' ' + headingText;
      let stage = 'dialog';
      if (failed) stage = 'install-failed';
      else if (success) stage = 'installed';
      else if (progress) {
        if (/Wrapping up|完成校验和重启|正在校验并重启|固件写入完成/.test(text)) stage = 'wrapping';
        else if (/Erasing|清除数据|清除旧配置/.test(text)) stage = 'erasing';
        else if (/Preparing installation|连接芯片|Connecting|连接开发板|初始化串口/.test(text)) stage = 'connecting';
        else if (percent !== null || /Installing|正在刷写|预计|保持页面/.test(text)) stage = 'writing';
        else stage = 'writing';
      } else if (/Confirm Installation|确认刷写|Erase User Data|清除用户配置/.test(headingText)) stage = 'confirm';
      else if (/Erase device|清除全部数据/.test(headingText)) stage = 'ask-erase';
      else if (state === 'LOGS') stage = 'logs';
      else if (root.querySelector('ew-list-item')) stage = 'dashboard';

      if (auto && stage === 'ask-erase') {
        const checkbox = root.querySelector('ew-checkbox');
        const nextButton = [...root.querySelectorAll('ew-text-button')].find(item => /^(Next|下一步)$/.test((item.textContent || '').trim()));
        if (!autoErase && nextButton) {
          setDialogVisible(dialog, false);
          if (checkbox && !checkbox.checked) checkbox.click();
          autoErase = true;
          nextButton.click();
          scanRoot(root);
          return;
        }
        setDialogVisible(dialog, true);
      } else if (auto && stage === 'confirm') {
        const installButton = [...root.querySelectorAll('ew-text-button')].find(item => /^(Install|确认刷写)$/.test((item.textContent || '').trim()));
        if (!autoConfirm && installButton) {
          setDialogVisible(dialog, false);
          autoConfirm = true;
          installButton.click();
          scanRoot(root);
          return;
        }
        setDialogVisible(dialog, true);
      } else if (auto && stage === 'dashboard') {
        const installItem = [...root.querySelectorAll('ew-list-item')].find(item => !item.hidden && /(Install |Update |刷写|安装)/.test(item.textContent || ''));
        if (!autoInstall && installItem) {
          setDialogVisible(dialog, false);
          autoInstall = true;
          installItem.click();
          scanRoot(root);
          return;
        }
        setDialogVisible(dialog, true);
      } else {
        setDialogVisible(dialog, true);
      }

      if (failed) {
        setHeading(dialog, '刷写失败');
        report('install-failed', '刷写失败；请关闭安装弹窗并检查接线与串口占用，不能自动重试。');
      } else if (success) {
        setHeading(dialog, '刷写完成');
        report('installed', '固件写入完成；正在关闭弹窗并释放串口。');
      } else if (stage === 'confirm') {
        report('confirm', '正在准备写入固件；请勿拔线。');
      } else if (stage === 'ask-erase') {
        report('dialog', '正在准备清除设备数据；请勿拔线。');
      } else if (stage === 'logs') {
        report('logs', '串口日志会话进行中；关闭安装弹窗并释放串口后才能再次刷写。');
      } else if (stage === 'connecting') {
        setHeading(dialog, '正在连接开发板');
        setProgressLabel(progress, '正在初始化串口并准备写入…，请勿拔线');
        report('connecting', '正在连接开发板并准备写入；请勿拔线。');
      } else if (stage === 'erasing') {
        setHeading(dialog, '正在清除数据');
        setProgressLabel(progress, '正在清除旧配置与蓝牙绑定…，请勿拔线');
        report('erasing', '正在清除旧配置与蓝牙绑定；请勿拔线。');
      } else if (stage === 'wrapping') {
        setHeading(dialog, '正在校验并重启');
        setProgressLabel(progress, '固件写入完成，正在校验并重启设备…');
        report('wrapping', '正在校验并重启设备；请勿拔线或关闭页面。');
      } else if (stage === 'writing') {
        setHeading(dialog, '正在刷写固件');
        report('writing', percent === null ? '正在刷写固件；请勿拔线或关闭页面。' : '正在刷写固件：' + percent + '%；请勿拔线或关闭页面。', percent);
      } else if (stage === 'dashboard') {
        report('dialog', autoInstall ? '正在启动刷写；请勿拔线。' : '请选择刷写固件；尚未开始写入。');
      } else {
        report('dialog', '正在准备刷写；请勿拔线。');
      }

      if (failed) {
        const detail = {
          name: 'InstallError',
          heading: headingText || 'Installation failed',
          message: messageLabel || headingText || '安装组件报告刷写失败',
          stage: 'install-failed',
        };
        outcome = 'failed'; clearTimeout(timer); timer = null;
        options.result?.(outcome, detail);
        try { host.dispatchEvent(new CustomEvent('bikepower-flash-failed', { detail })); } catch (_) {}
        if (dialog) {
          for (const button of root.querySelectorAll('ew-text-button')) button.style.display = 'none';
          if (!failureNote) {
            failureNote = true;
            const note = document.createElement('aside');
            note.className = 'bikepower-flash-helper'; note.slot = 'content';
            note.innerHTML = '<b>排障提示</b><span>' + DESTRUCTIVE_HINT + '</span>';
            dialog.appendChild(note);
            const button = document.createElement('button');
            button.type = 'button'; button.slot = 'actions'; button.className = 'bikepower-auto-close';
            button.dataset.bpFailedClose = '1'; button.textContent = '关闭并排障';
            button.addEventListener('click', () => {
              if (outcome === 'failed') Promise.resolve(dialog.close()).catch(() => options.message?.('弹窗未能关闭，请手动关闭页面后重新刷写。'));
            });
            dialog.appendChild(button);
          }
        }
      } else if (success && outcome !== 'success') {
        outcome = 'success'; options.result?.(outcome);
        if (dialog && !successNote) {
          successNote = true;
          for (const actions of dialog.querySelectorAll(':scope > div[slot="actions"]')) actions.style.display = 'none';
          for (const button of root.querySelectorAll('ew-text-button')) button.style.display = 'none';
          const note = document.createElement('p');
          note.slot = 'content'; note.className = 'bikepower-auto-close';
          note.textContent = versionText ? versionText + '· 2 秒后自动关闭' : '2 秒后自动关闭';
          dialog.appendChild(note);
          timer = setTimeout(closeCompleted, SUCCESS_DELAY_MS);
        }
      }
      scanRoot(root);
    }
    const ready = () => { if (!stopped) scan(); };
    if (host.updateComplete) Promise.resolve(host.updateComplete).then(ready);
    else queueMicrotask(ready);
    return { stop, outcome: () => outcome };
  }
  global.BikePowerFlashDialog = { attach, chinese };
})(window);
