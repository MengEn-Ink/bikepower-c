/* 本地文案生成与分享；不读取设备配置、不上传文案、不自动发送。 */
(function () {
  "use strict";
  const FEATURES = Object.freeze({
    cycling: { label: "功率踏频可调", text: "功率踏频可调：自行设置功率、踏频和模拟心率，可保持固定数值，也可设置小幅变化。", brief: "功率、踏频和模拟心率可自行设置。" },
    buttons: { label: "按键调节", text: "按键调节：使用固定功率时，轻按一下降低功率，按住逐步增加，不用每次都打开手机。", brief: "轻按降功率，按住逐步增加。" },
    wifi: { label: "手机设置", text: "手机设置：连接设备 Wi-Fi，在浏览器里修改参数并保存，不用另装设置软件。", brief: "连上设备 Wi-Fi，用手机浏览器修改参数。" },
    bridge: { label: "连接真实功率计", text: "连接真实功率计：可转发兼容蓝牙功率计的功率和踏频，并调整输出数值。功率计需另备；断开后可能切回模拟数据，请留意页面提示。", brief: "可连接兼容的蓝牙功率计，转发功率和踏频；功率计需另备。" },
    pacer: { label: "模拟强度选择", text: "模拟强度选择：按体重和所选强度生成不同的模拟功率，方便体验不同数据变化；不会自动改变骑行台阻力。", brief: "按体重选择模拟强度，不改变骑行台阻力。" },
    running: { label: "跑步模式", text: "跑步模式：可设置模拟配速、步频和心率，用于支持跑步设备连接的应用。", brief: "可设置模拟配速、步频和心率，应用需支持跑步设备。" },
    analysis: { label: "电脑查看数据", text: "电脑查看数据：可查看实时读数和变化曲线，对比设备数据、检查连接情况并保存报告，方便排查问题。部分设备版本还支持查看运行状态。", brief: "电脑可看实时数据、对比设备、检查连接并保存报告。" }
  });
  const KNOWN_VERSIONS = Object.freeze(["4.5.1", "4.5.0", "4.4.2", "4.4.1", "4.4.0", "4.3.3", "4.3.0", "4.2.1", "4.2.0", "4.1.3"]);
  const BOUNDARY = "【温馨提示】\n模拟数据不代表真实运动表现，不能代替真实功率计或心率带，不用于比赛排名、成绩认证或奖励获取。\n能用哪些功能，以你的应用、手机或电脑及设备设置为准；不是官方认证或合作，不含平台会员。";
  const clean = (value, max = 500) => Array.from(String(value ?? "").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2060-\u206f]/g, "").trim()).slice(0, max).join("");
  function versionStatus(value) {
    const text = clean(value, 40);
    if (!text) return { kind: "empty", text: "可留空；请确认设备能使用勾选的功能。" };
    if (!/^v?\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?$/.test(text)) return { kind: "invalid", text: "版本格式不正确，请填写如 v4.4.2，或未核对时留空。" };
    if (!KNOWN_VERSIONS.includes(text.replace(/^v/, ""))) return { kind: "unknown", text: "此版本不在当前参考清单中，请自行确认可用功能。" };
    return { kind: "known", text: "版本只供核对，不会自动写进文案。" };
  }
  function normalize(input = {}) {
    const platforms = [...new Set((Array.isArray(input.platforms) ? input.platforms : []).map(x => clean(x, 32)).filter(Boolean))].slice(0, 8);
    return { model: clean(input.model, 60), condition: clean(input.condition, 200), accessories: clean(input.accessories, 200), notes: clean(input.notes, 500),
      version: versionStatus(input.version).kind === "invalid" ? "" : clean(input.version, 40), versionKind: versionStatus(input.version).kind,
      platforms, tested: platforms.filter(x => Array.isArray(input.tested) && input.tested.includes(x)),
      features: Object.keys(FEATURES).filter(x => Array.isArray(input.features) && input.features.includes(x)), format: input.format === "brief" ? "brief" : "detail" };
  }
  function withBoundary(body) {
    const draft = clean(body, 12000).split(BOUNDARY).join("").trim();
    return (draft ? draft + "\n\n" : "") + BOUNDARY;
  }
  function generate(input) {
    const v = normalize(input), detail = v.format === "detail";
    const title = "BikePower 蓝牙运动助手";
    const paragraphs = ["BikePower 是一款蓝牙运动助手，可按需要选择以下功能。"];
    if (v.features.some(x => ["cycling", "bridge", "pacer", "running"].includes(x))) paragraphs[0] = "连接运动应用，轻松设置你需要的运动数据。USB 通电后，在应用里搜索并连接即可开始使用。";
    if (v.features.length) paragraphs.push("【功能特点】\n" + v.features.map(x => detail ? FEATURES[x].text : FEATURES[x].brief).join("\n"));
    if (v.platforms.length && v.features.some(x => ["cycling", "bridge", "pacer"].includes(x))) {
      paragraphs.push("【支持平台】\n适配平台包括 " + v.platforms.join("、") + "，可用功能以实际连接为准。" + (v.tested.length ? "\n本设备已测试：" + v.tested.join("、") + "。" : "\n使用前请确认你的应用和手机或电脑是否适用。") + (v.platforms.includes("骑鬥") ? "\n骑鬥如需同屏显示心率，请另配独立心率带。" : ""));
    }
    const steps = [];
    if (v.features.some(x => ["cycling", "bridge", "pacer", "running"].includes(x))) steps.push("接通 USB 电源，在应用的添加设备页面搜索并连接 BP_XXXX；改过名称就选你的设备名，旧款名称以实际显示为准。");
    if (v.features.includes("cycling")) steps.push("骑行时优先选择“功率计”；开启“踏频随功率”后，一次连接可同时获取功率和踏频。");
    if (v.features.includes("buttons")) steps.push("调节功率：固定功率模式下，轻按降低，按住逐步增加；每次调整多少可在手机里设置。");
    if (v.features.includes("wifi")) steps.push("手机设置：按钮按住至少 2 秒后松开，3 秒内再按一次；手机连上设备 Wi-Fi（通常为 BPW_XXXX），在弹出的页面或浏览器打开 192.168.4.1，修改后保存。提示“无互联网”正常；Wi-Fi 密码见随附说明。");
    if (v.features.includes("bridge")) steps.push("连接功率计：先唤醒功率计，再在设置页搜索、测试并保存；使用时确认页面显示的是功率计数据。");
    if (v.features.includes("running")) steps.push("跑步：在手机里切换跑步模式并保存，再到应用内按跑步设备重新连接。");
    if (v.features.includes("analysis")) steps.push("电脑看数据：用支持蓝牙连接的 Chrome / Edge 打开工具页，连接后查看；去运动应用或码表使用前，先断开网页连接。");
    if (steps.length) paragraphs.push("【怎么使用】\n" + steps.map((x, i) => (i + 1) + ". " + x).join("\n"));
    const extras = [v.condition ? "成色与瑕疵：" + v.condition : "", v.accessories ? "随附物品：" + v.accessories : "", v.notes ? "补充说明：" + v.notes : ""].filter(Boolean);
    if (extras.length) paragraphs.push("【补充说明】\n" + extras.join("\n"));
    const body = withBoundary(paragraphs.join("\n\n"));
    return { title, body, text: title + "\n\n" + body };
  }
  function review(title, body) {
    const text = (clean(title, 400) + "\n" + clean(body, 12000)).normalize("NFKC"), issues = [];
    if (!clean(title) || !clean(body)) issues.push("标题和正文不能为空。");
    if (/【待填写/.test(text)) issues.push("请先填写实物成色、瑕疵和随附物品。");
    if (/(https?:\/\/|www\.|微信|加微|加v\b|\bQQ\b|二维码|私下转账|站外付款)/i.test(text)) issues.push("请移除站外联系方式、链接或付款引导。");
    const positive = text.replace(/不是官方认证或合作|不承诺全平台兼容/g, "");
    if (/(百分之百兼容|100\s*%\s*兼容|全平台通用|全部兼容|绝对准确|零误差|精准传输|连接最稳|最强|全网最低|官方认证|官方合作|永久质保|终身质保|概不退换|不退不换)/.test(positive)) issues.push("请删除无依据的绝对化、认证或售后承诺。");
    if (/(代刷成绩|刷等级|刷里程|刷Zwift等级|自动刷分|解锁会员|绕过检测|防封号|代挂|作弊神器)/i.test(text)) issues.push("不能加入违规用途或绕过平台规则的宣传。");
    return issues;
  }
  const api = { FEATURES, KNOWN_VERSIONS, BOUNDARY, clean, versionStatus, normalize, generate, withBoundary, review };
  if (typeof module !== "undefined") module.exports = api;
  if (typeof window !== "undefined") window.BikePowerListing = api;
  if (typeof document === "undefined") return;
  function init() {
    const trigger = document.getElementById("mg-listing-share"), dialog = document.getElementById("listing-dialog");
    if (!trigger || !dialog) return;
    const el = id => document.getElementById("listing-" + id), form = el("form"), title = el("title"), body = el("body"), checked = el("reviewed"), status = el("status");
    let manual = false, busy = false, opened = false, revision = 0;
    const platforms = [...new Set([...document.querySelectorAll(".mg-hero .platform-list a")].map(a => a.lastElementChild?.textContent.trim()).filter(Boolean))];
    const makeChoice = (host, value, label, name, selected) => {
      const item = document.createElement("label"), box = document.createElement("input"), text = document.createElement("span");
      box.type = "checkbox"; box.value = value; box.name = name; box.checked = selected;
      text.textContent = label; item.append(box, text); host.append(item);
    };
    Object.entries(FEATURES).forEach(([key, feature]) => makeChoice(el("features"), key, feature.label, "features", ["cycling", "buttons", "wifi", "analysis"].includes(key)));
    platforms.forEach(name => makeChoice(el("platforms"), name, name, "tested", false));
    el("platform-reference").textContent = platforms.join("、") || "平台名单未提供";
    el("boundary").textContent = BOUNDARY;
    const selected = name => [...form.querySelectorAll('input[name="' + name + '"]:checked')].map(x => x.value);
    function input() { return { condition: el("condition").value, accessories: el("accessories").value, version: el("version").value, notes: el("notes").value, format: el("format").value, features: selected("features"), tested: selected("tested"), platforms }; }
    function invalidate() { revision++; checked.checked = false; }
    function validateVersion() {
      const result = versionStatus(el("version").value);
      el("version-note").textContent = result.text; el("version").setAttribute("aria-invalid", String(result.kind === "invalid"));
      return result;
    }
    function render() {
      const data = generate(input()); title.value = data.title; body.value = data.body; manual = false;
      el("regenerate").textContent = "重新生成文案"; validateVersion(); invalidate();
      status.textContent = "文案已生成，可直接修改。请只保留实际可用的功能，确认后复制；刷新不会保留草稿。";
    }
    function manualEdit() { manual = true; invalidate(); el("regenerate").textContent = "按资料重生成（覆盖手动编辑）"; status.textContent = "手动编辑已保留；使用提示在复制/分享时始终附加。"; }
    title.addEventListener("input", manualEdit); body.addEventListener("input", manualEdit);
    form.addEventListener("input", () => { validateVersion(); if (manual) { invalidate(); status.textContent = "资料已变化，手动文案未覆盖；可重生成或自行同步后核对。"; } else render(); });
    form.addEventListener("submit", event => event.preventDefault()); el("regenerate").addEventListener("click", render);
    trigger.addEventListener("click", () => {
      if (dialog.open) return;
      if (!opened) { render(); opened = true; }
      if (typeof dialog.showModal !== "function") { trigger.title = "浏览器不支持此面板，请使用新版浏览器。"; trigger.setAttribute("aria-label", trigger.title); return; }
      dialog.showModal(); dialog.scrollTop = 0; trigger.setAttribute("aria-expanded", "true"); el("close").focus({ preventScroll: true });
    });
    el("close").addEventListener("click", () => dialog.close());
    dialog.addEventListener("close", () => { trigger.setAttribute("aria-expanded", "false"); trigger.focus({ preventScroll: true }); });
    function ready() {
      if (!clean(title.value,400) || !clean(body.value,12000)) { status.textContent = "标题和正文不能为空。"; return false; }
      if (validateVersion().kind === "invalid") { el("settings").open = true; status.textContent = "版本格式不正确，请修正或留空。"; el("version").focus(); return false; }
      const issues = review(title.value, withBoundary(body.value));
      if (issues.length) { if (/【待填写/.test(body.value)) el("settings").open = true; status.textContent = issues.join(" "); return false; }
      if (!checked.checked) { status.textContent = "请核对功能、设备设置与测试平台，并勾选下方确认。"; checked.focus(); return false; }
      return true;
    }
    const payload = () => ({ title: clean(title.value, 400), text: clean(title.value, 400) + "\n\n" + withBoundary(body.value) });
    function setBusy(value) {
      busy = value; ["copy", "copy-title", "copy-body"].forEach(id => el(id).disabled = value);
      el("native").disabled = value || typeof navigator.share !== "function" || !window.isSecureContext;
    }
    function legacyCopy(text) {
      const helper = document.createElement("textarea"); helper.value = text; helper.setAttribute("aria-label", "临时复制文本"); helper.style.cssText = "position:fixed;left:0;top:0;width:1px;height:1px;opacity:0;font-size:16px";
      dialog.append(helper); helper.focus(); helper.select(); helper.setSelectionRange(0, text.length);
      let success = false;
      try { success = typeof document.execCommand === "function" && document.execCommand("copy"); } catch (_) {} finally { helper.remove(); }
      return success;
    }
    async function copy(kind) {
      if (busy || !ready()) return;
      const data = payload(), initial = revision, text = kind === "title" ? data.title : kind === "body" ? withBoundary(body.value) : data.text;
      const button = el(kind === "all" ? "copy" : "copy-" + kind); setBusy(true);
      try {
        if (window.isSecureContext && typeof navigator.clipboard?.writeText === "function") {
          try { await navigator.clipboard.writeText(text); } catch (_) { if (!legacyCopy(text)) throw Error("复制被拒绝"); }
        } else if (!legacyCopy(text)) throw Error("复制不可用");
        status.textContent = initial === revision ? "已复制" + (kind === "title" ? "标题" : kind === "body" ? "正文及使用提示" : "标题与正文") + "，可粘贴到需要的应用。" : "已复制点击时的文案；之后的修改尚未复制，请重新核对。";
        button.focus({ preventScroll: true });
      } catch (_) {
        const target = kind === "title" ? title : body;
        if (kind !== "title") body.value = withBoundary(body.value);
        target.focus(); target.select(); target.setSelectionRange(0, target.value.length);
        status.textContent = "自动复制不可用，已选中" + (kind === "title" ? "标题" : "正文及使用提示") + "，请长按复制；标题与正文可分开复制。";
      } finally { setBusy(false); }
    }
    el("copy").addEventListener("click", () => copy("all")); el("copy-title").addEventListener("click", () => copy("title")); el("copy-body").addEventListener("click", () => copy("body"));
    el("native").addEventListener("click", async () => {
      if (busy || !ready()) return;
      const data = payload();
      try { if (typeof navigator.canShare === "function" && !navigator.canShare(data)) { status.textContent = "此浏览器无法分享该文本，请点击复制文案。"; return; } } catch (_) { status.textContent = "无法检查系统分享，请点击复制文案。"; return; }
      setBusy(true);
      try { await navigator.share(data); status.textContent = "已交给系统分享；是否发送，请在目标应用确认。"; }
      catch (error) { status.textContent = error?.name === "AbortError" ? "分享已取消或没有可用目标，文案仍保留；没有自动复制或发送。" : "系统分享不可用，请点击复制文案；没有自动发送。"; }
      finally { setBusy(false); }
    });
    setBusy(false); if (el("native").disabled) el("native-note").textContent = "当前浏览器不支持系统分享，可复制后粘贴到需要的应用。";
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
