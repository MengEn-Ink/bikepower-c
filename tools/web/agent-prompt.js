/* 复制给 Agent 的 Skill 提示词：只指向公开技能文档，刷写细节全部由 Skill 与脚本承担。 */
(function (global) {
  'use strict';
  const DEFAULT_BASE = 'https://mengen-ink.github.io/bikepower-c/';
  const SKILL_PATH = 'skills/bikepower-flash/SKILL.md';
  function pageBase() {
    if (global.location?.protocol === 'http:' || global.location?.protocol === 'https:') {
      return global.location.origin + global.location.pathname.replace(/index\.html$/, '');
    }
    return DEFAULT_BASE;
  }
  function skillUrl() {
    try { return new URL(SKILL_PATH, pageBase()).href; } catch (_) { return DEFAULT_BASE + SKILL_PATH; }
  }
  function build() {
    const rel = typeof global.selectedFirmwareRelease === 'function' ? global.selectedFirmwareRelease() : null;
    const boardEl = global.document?.getElementById?.('firmware-board');
    const board = boardEl ? boardEl.value : 'generic-c3';
    const item = rel?.boards?.[board] || null;
    let prompt = '请使用 bikepower-flash 技能刷写 BikePower C 固件。技能文档：' + skillUrl();
    const extras = [];
    if (rel && rel.latest === false && rel.tag) extras.push('版本 ' + rel.tag);
    if (board && board !== 'generic-c3' && item?.label) extras.push('板型 ' + item.label);
    if (extras.length) prompt += '（' + extras.join('，') + '）';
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
