/* 复制给 Agent 的一键刷写提示词；在线页读取当前固件版本，离线手册使用通用提示。 */
(function (global) {
  'use strict';
  function pageBase() {
    if (global.location?.protocol === 'http:' || global.location?.protocol === 'https:') {
      return global.location.origin + global.location.pathname.replace(/index\.html$/, '');
    }
    return 'https://mengen-ink.github.io/bikepower-c/';
  }
  function build() {
    const rel = typeof global.selectedFirmwareRelease === 'function' ? global.selectedFirmwareRelease() : null;
    const boardEl = global.document?.getElementById?.('firmware-board');
    const board = boardEl ? boardEl.value : 'generic-c3';
    const item = rel?.boards?.[board] || null;
    const version = rel?.tag || '最新版';
    const label = item?.label || 'ESP32-C3';
    const base = pageBase();
    let prompt = '请帮我给 BikePower C（' + label + '）刷写 ' + version + ' 固件：打开 ' + base + '#/flash 自动完成串口选择、固件下载校验和 0x0 全量刷写；';
    if (item?.download && item?.sha256) {
      let download = '';
      try { download = new URL(item.download, base).href; } catch (_) {}
      if (download) prompt += '如果浏览器无法自动操作串口窗口，请下载 ' + download + ' 并核对 SHA256 ' + item.sha256 + '，用本机 esptool 写入 0x0；';
    }
    prompt += '遇到串口占用、驱动、BOOT/RST 或校验失败时自动排查，完成后告诉我结果。';
    return prompt;
  }
  async function copy() {
    const prompt = build();
    const statusEls = [global.document?.getElementById?.('agent-prompt-status'), global.document?.getElementById?.('mg-agent-copied')].filter(Boolean);
    try {
      if (global.navigator?.clipboard?.writeText) await global.navigator.clipboard.writeText(prompt);
      else {
        const area = document.createElement('textarea');
        area.value = prompt; area.setAttribute('readonly', ''); area.style.position = 'fixed'; area.style.opacity = '0';
        document.body.appendChild(area); area.select(); document.execCommand('copy'); area.remove();
      }
      statusEls.forEach(el => { el.textContent = '提示词已复制，粘贴到 Agent 即可。'; });
      const button = global.document?.getElementById?.('mg-copy-agent-prompt');
      if (button) { button.textContent = '已复制'; setTimeout(() => { button.textContent = '复制 Agent 提示词'; }, 1800); }
    } catch (_) {
      statusEls.forEach(el => { el.textContent = '无法自动复制，请刷新页面后重试。'; });
    }
  }
  global.copyAgentPrompt = copy;
  global.BikePowerAgentPrompt = { build, copy };
})(window);
