/* 页面教学独立于设备会话，不写入 BLE、串口或配置。 */
(function () {
  "use strict";
  const scenes = {
    short: { title: "短按 BOOT 按钮减功率", duration: 1200, steps: [0, 300, 1000] },
    adjust: { title: "按住 BOOT 按钮持续增加功率", duration: 2000, steps: [0, 500, 900, 1300, 1700] },
    wifi: { title: "长按 BOOT 按钮 + 二次确认 · 开启 WiFi 热点", duration: 4300, steps: [0, 500, 2100, 2300, 3300, 4000] },
    cancel: { title: "不确认，自动取消", duration: 6000, steps: [0, 2100, 2300, 3800, 5400] }
  };
  function buttonFrame(scene, elapsed) {
    const config = scenes[scene];
    if (!config) throw new Error("未知按钮演示");
    const t = Math.max(0, Math.min(Number(elapsed) || 0, config.duration));
    const release = scene === "short" ? 300 : scene === "adjust" ? 1500 : 2300;
    const pressed = t < release || scene === "wifi" && t >= 3300 && t < 3500;
    let power = 200, state = "ble", text = scene === "wifi" ? "长按 BOOT 按钮满 2 秒再松开，3 秒内再按一次，才会开启设备 WiFi 热点。" : "按下 BOOT 按钮，开始计时。";
    if (scene === "short") {
      if (t >= release) { power = 180; text = "轻按松开，目标减少 20 W。"; }
    } else {
      const hold = Math.min(t, release, 1999);
      if (hold >= 500) power += (Math.floor((hold - 500) / 200) + 1) * 20;
      if (t >= 500) text = scene === "wifi" ? "继续按住；满 2 秒后松开，随后二次确认开启 WiFi 热点。期间临时调整的功率会恢复原值。" : "继续按住，目标逐步增加。";
      if (scene === "adjust" && t >= release) text = "不到 2 秒松开，保留调节结果。";
      if (scene !== "adjust" && t >= 2000) text = "满 2 秒了，现在松开。";
      if (scene !== "adjust" && t >= release) {
        power = 200;
        state = "confirm";
        text = scene === "wifi" ? "已松开，3 秒内再按一次即可开启 WiFi 热点；尚未确认时热点不会开启。目标已恢复原值。" : "灯快闪了，3 秒内再按一次。目标恢复原值。";
      }
      if (scene === "wifi" && t >= 3300) {
        state = "wifi";
        text = "WiFi 热点已开启。手机连接 BPW_XXXX，密码 12345678；保持无互联网连接，配置页会自动弹出；没有弹出时再手动输入 http://192.168.4.1。";
      }
      if (scene === "cancel" && t >= 5300) {
        state = "ble";
        text = "没有再次确认，自动取消；目标保持原值。";
      }
    }
    const countdown = state === "confirm" ? Math.max(0, (5300 - t) / 1000) : null;
    const phase = t < release ? "hold" : state === "confirm" ? "release" : "confirm";
    const ledOn = state === "confirm" ? Math.floor(t / 200) % 2 === 0 : Math.floor(t / 1000) % 2 === 0;
    return { power, state, pressed, text, elapsed: t, progress: t / config.duration, countdown, phase, ledOn };
  }
  function releaseLabel(info) {
    if (!info) return "本地预览 · 未发布";
    if (!info.built_at || !/^[0-9a-f]{40}$/i.test(info.commit || "") || !Number.isFinite(Date.parse(info.built_at))) return "更新信息暂不可用";
    const date = new Intl.DateTimeFormat("zh-CN", {
      timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", hourCycle: "h23"
    }).format(new Date(info.built_at));
    return "页面更新发布时间 " + date + "（北京时间 · 页面构建） · " +
      info.commit.slice(0, 7) + (info.dirty ? " · 本地未提交预览" : "");
  }
  const api = { buttonFrame, releaseLabel, scenes };
  if (typeof module !== "undefined") module.exports = api;
  if (typeof window !== "undefined") window.BikePowerExperience = api;
  if (typeof document === "undefined") return;

  function initDemo(host) {
    let scene = "wifi", elapsed = 0, running = false, started = 0, request = 0;
    const play = host.querySelector("[data-demo-play]");
    const step = host.querySelector("[data-demo-step]");
    const caption = host.querySelector("[data-demo-caption]");
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    function paint(announce) {
      const frame = buttonFrame(scene, elapsed);
      host.dataset.state = frame.state;
      host.dataset.pressed = String(frame.pressed);
      host.dataset.playing = String(running);
      host.dataset.ledOn = String(frame.ledOn);
      host.querySelector("[data-demo-power]").textContent = frame.power;
      host.querySelector("[data-demo-time]").textContent = (frame.elapsed / 1000).toFixed(1) + " s";
      host.querySelector("[data-demo-fill]").style.transform = "scaleX(" + frame.progress + ")";
      host.querySelector("[data-demo-state]").textContent = {
        ble: "蓝牙工作", confirm: "等待二次确认", wifi: "WiFi 热点已开启"
      }[frame.state];
      host.querySelector("[data-demo-text]").textContent = frame.text;
      const wifiGuide = host.querySelector("[data-demo-wifi-guide]");
      if (wifiGuide) wifiGuide.classList.toggle("hidden", scene !== "wifi");
      const ledLabel = host.querySelector("[data-demo-led-label]");
      if (ledLabel) ledLabel.textContent = frame.state === "confirm" ? "指示灯 · 快闪确认" : frame.state === "wifi" ? "指示灯 · 配网节奏" : "指示灯 · 慢闪";
      host.querySelector("[data-demo-key]").textContent = frame.pressed ? "按住" : "松开";
      const countdown = host.querySelector("[data-demo-countdown]");
      if (countdown) countdown.textContent = frame.countdown !== null ? "确认剩余 " + frame.countdown.toFixed(1) + " s" :
        frame.state === "wifi" ? "到手机 WiFi 设置连接热点" :
        scene === "short" || scene === "adjust" ? "0.5 秒起每 0.2 秒加一步" :
        frame.elapsed >= 5300 ? "确认超时，热点未开启" : "满 2 秒后松开";
      host.querySelectorAll("[data-demo-phase]").forEach(item => {
        item.dataset.active = String(item.dataset.demoPhase === frame.phase);
        item.parentElement.classList.toggle("hidden", scene === "short" || scene === "adjust");
      });
      play.textContent = motion.matches ? "逐步演示" : running ? "暂停" : elapsed >= scenes[scene].duration ? "重播" : "播放演示";
      play.setAttribute("aria-pressed", String(running));
      if (announce) caption.textContent = frame.text;
    }
    function pause(announce = true) {
      if (running) elapsed = Math.min(performance.now() - started, scenes[scene].duration);
      running = false;
      cancelAnimationFrame(request);
      paint(announce);
    }
    function tick(now) {
      elapsed = Math.min(now - started, scenes[scene].duration);
      if (elapsed >= scenes[scene].duration) { running = false; paint(true); return; }
      paint(false);
      request = requestAnimationFrame(tick);
    }
    function next() {
      pause(false);
      elapsed = scenes[scene].steps.find(time => time > elapsed + 1) ?? scenes[scene].duration;
      paint(true);
    }
    play.addEventListener("click", () => {
      if (motion.matches) {
        if (elapsed >= scenes[scene].duration) elapsed = 0;
        else { next(); return; }
        paint(true);
        return;
      }
      if (running) { pause(); return; }
      if (elapsed >= scenes[scene].duration) elapsed = 0;
      running = true;
      started = performance.now() - elapsed;
      paint(true);
      request = requestAnimationFrame(tick);
    });
    step.addEventListener("click", next);
    host.querySelector("[data-demo-reset]").addEventListener("click", () => { pause(false); elapsed = 0; paint(true); });
    host.querySelectorAll("[data-demo-scene]").forEach(button => {
      button.addEventListener("click", () => {
        pause(false);
        scene = button.dataset.demoScene;
        elapsed = 0;
        host.querySelectorAll("[data-demo-scene]").forEach(item => item.setAttribute("aria-pressed", String(item === button)));
        host.querySelector("[data-demo-title]").textContent = scenes[scene].title;
        paint(true);
      });
    });
    document.addEventListener("visibilitychange", () => { if (document.hidden) pause(false); });
    host.closest("[data-operation-demos]")?.addEventListener("demo:pause", () => pause(false));
    window.addEventListener("blur", () => pause(false));
    motion.addEventListener("change", () => pause(false));
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(entries => { if (!entries[0].isIntersecting) pause(false); }).observe(host);
    }
    paint(false);
  }
  function initUsageVideo(container) {
    const video = container.querySelector(".usage-video-el");
    const play = container.querySelector("[data-video-play]");
    const frame = container.querySelector(".usage-video-frame");
    const status = container.querySelector("[data-video-status]");
    const section = container.closest(".home-video, .mg-video");
    const chapters = section ? [...section.querySelectorAll("[data-video-time]")] : [];
    if (!video || !frame) return;
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    let switchingTheme = false;
    let switchCleanup = null;
    let switchToken = 0;
    let savedPlayback = null;
    let pendingPlay = false;
    let playBlocked = false;
    let playAttempt = 0;
    let seekCleanup = null;
    let hoverTimer = 0;
    let warmIntent = false;
    let loadFailed = false;
    let statusText = "";
    const themeName = () => document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
    const themeSource = theme => video.dataset[theme === "light" ? "srcLight" : "srcDark"] || "";
    const themePoster = theme => video.dataset[theme === "light" ? "posterLight" : "posterDark"] || "";
    const saveData = () => Boolean(navigator.connection && navigator.connection.saveData);
    const setStatus = (text = "", state = "") => {
      if (statusText === text && (status ? status.dataset.state || "" : "") === state) return;
      statusText = text;
      if (status) {
        status.textContent = text;
        if (state) status.dataset.state = state;
        else delete status.dataset.state;
      }
      const busy = Boolean(text) && state !== "error";
      frame.classList.toggle("is-buffering", busy);
      frame.setAttribute("aria-busy", String(busy));
    };
    // 覆盖层只由真实播放状态推导：换源、等待起播或正在播放时一律隐藏，
    // 避免异常的事件顺序把黄色播放按钮留在画面上遮挡视频。
    const overlayVisible = () => {
      if (switchingTheme || pendingPlay) return false;
      if (loadFailed || playBlocked) return true;
      if (!video.paused && !video.ended) return false;
      return video.ended || video.currentTime < 0.1;
    };
    const syncOverlay = () => {
      const visible = overlayVisible();
      if (play) {
        play.hidden = !visible;
        play.setAttribute("aria-hidden", String(!visible));
      }
      frame.classList.toggle("is-playing", !visible);
      frame.classList.toggle("is-switching", switchingTheme);
    };
    // 首屏保持 preload=none，只在悬停、触摸、聚焦或播放意图出现后预热。
    const warm = (mode = "auto") => {
      warmIntent = true;
      if (switchingTheme || loadFailed) return;
      const target = mode === "metadata" ? "metadata" : "auto";
      if (video.preload === "auto" || (video.preload === "metadata" && target === "metadata")) return;
      video.preload = target;
      if (video.readyState === 0 && video.networkState === 0) {
        try { video.load(); } catch (_) {}
      }
    };
    const cancelSwitch = () => {
      if (switchCleanup) {
        switchCleanup();
        switchCleanup = null;
      }
    };
    const cancelSeek = () => {
      if (seekCleanup) {
        seekCleanup();
        seekCleanup = null;
      }
    };
    const capturePlayback = () => {
      if (savedPlayback) return savedPlayback;
      const ended = video.ended;
      return {
        time: ended ? 0 : Number.isFinite(video.currentTime) ? video.currentTime : 0,
        playing: !video.paused && !ended,
        rate: video.playbackRate,
        controls: video.controls
      };
    };
    const handlePlayError = (error, token) => {
      if (token !== playAttempt) return;
      pendingPlay = false;
      if (error && error.name === "AbortError") {
        syncOverlay();
        return;
      }
      if (error && error.name === "NotAllowedError") {
        playBlocked = true;
        setStatus("");
        syncOverlay();
        return;
      }
      loadFailed = true;
      video.dataset.themeReady = "false";
      setStatus("视频加载失败，点击重试", "error");
      syncOverlay();
    };
    const requestPlay = () => {
      if (switchingTheme) return;
      pendingPlay = true;
      playBlocked = false;
      syncOverlay();
      const token = ++playAttempt;
      if (video.readyState < 3) setStatus("正在加载视频…");
      let request;
      try {
        request = video.play();
      } catch (error) {
        handlePlayError(error, token);
        return;
      }
      if (!request || typeof request.then !== "function") return;
      request.then(() => {
        if (token !== playAttempt) return;
        if (!video.paused) {
          pendingPlay = false;
          setStatus("");
          syncOverlay();
        }
      }).catch(error => handlePlayError(error, token));
    };
    // 播放中换主题时保留进度与控制条，等待新资源 seek 完成后再恢复播放。
    const syncTheme = preservePlayback => {
      const theme = themeName();
      const nextSrc = themeSource(theme);
      const nextPoster = themePoster(theme);
      if (!nextSrc || !nextPoster) {
        video.dataset.themeReady = "true";
        return;
      }
      const unchanged = video.getAttribute("src") === nextSrc;
      if (unchanged) {
        video.poster = nextPoster;
        if (!switchingTheme) video.dataset.themeReady = "true";
        return;
      }
      const idle = !switchingTheme && !pendingPlay && video.paused && video.currentTime < 0.1 && !video.controls;
      if (!preservePlayback || idle) {
        cancelSwitch();
        cancelSeek();
        switchToken++;
        switchingTheme = false;
        savedPlayback = null;
        loadFailed = false;
        playBlocked = false;
        video.src = nextSrc;
        if (warmIntent) {
          video.preload = "auto";
          try { video.load(); } catch (_) {}
        }
        video.poster = nextPoster;
        video.dataset.themeReady = "true";
        syncOverlay();
        return;
      }
      const state = capturePlayback();
      cancelSwitch();
      cancelSeek();
      const token = ++switchToken;
      switchingTheme = true;
      savedPlayback = state;
      pendingPlay = false;
      playAttempt++;
      loadFailed = false;
      video.dataset.themeReady = "false";
      video.poster = nextPoster;
      video.src = nextSrc;
      video.preload = "auto";
      video.load();
      setStatus("正在切换主题…");
      syncOverlay();
      let settled = false;
      let timer = 0;
      const cleanup = () => {
        clearTimeout(timer);
        video.removeEventListener("error", onError);
        video.removeEventListener("loadedmetadata", onMetadata);
        video.removeEventListener("loadeddata", onReady);
        video.removeEventListener("canplay", onReady);
        video.removeEventListener("seeked", onSeeked);
        switchCleanup = null;
      };
      const finish = ok => {
        if (settled || token !== switchToken) return;
        settled = true;
        cleanup();
        const restore = savedPlayback || state;
        switchingTheme = false;
        savedPlayback = null;
        video.playbackRate = restore.rate;
        video.controls = restore.controls || restore.playing;
        if (!ok) {
          pendingPlay = false;
          loadFailed = true;
          video.dataset.themeReady = "false";
          setStatus("视频加载失败，点击重试", "error");
          syncOverlay();
          return;
        }
        video.dataset.themeReady = "true";
        if (restore.playing) {
          setStatus("正在恢复播放…");
          requestPlay();
        } else {
          pendingPlay = false;
          setStatus("");
          syncOverlay();
        }
      };
      const onError = () => finish(false);
      const onReady = () => finish(true);
      const onSeeked = () => finish(true);
      const onMetadata = () => {
        if (token !== switchToken) return;
        if (state.time > 0.01) {
          video.removeEventListener("loadeddata", onReady);
          video.removeEventListener("canplay", onReady);
          video.addEventListener("seeked", onSeeked, { once: true });
          try { video.currentTime = Math.min(state.time, video.duration || state.time); } catch (_) { finish(true); }
        } else {
          video.removeEventListener("loadedmetadata", onMetadata);
        }
      };
      switchCleanup = cleanup;
      timer = setTimeout(() => finish(false), 20000);
      video.addEventListener("error", onError, { once: true });
      video.addEventListener("loadedmetadata", onMetadata, { once: true });
      video.addEventListener("loadeddata", onReady, { once: true });
      video.addEventListener("canplay", onReady, { once: true });
    };
    const playVideo = () => {
      if (switchingTheme) return;
      cancelSeek();
      if (video.ended) {
        try { video.currentTime = 0; } catch (_) {}
      }
      const retry = loadFailed || Boolean(video.error);
      loadFailed = false;
      if (retry) {
        try { video.load(); } catch (_) {}
      }
      warm("auto");
      requestPlay();
    };
    // 章节跳转先等 metadata 与 seeked，避免从旧位置短暂起播。
    const seekAndPlay = time => {
      if (switchingTheme) return;
      cancelSeek();
      const retry = loadFailed || Boolean(video.error);
      loadFailed = false;
      if (retry) {
        try { video.load(); } catch (_) {}
      }
      warm("auto");
      pendingPlay = true;
      playBlocked = false;
      setStatus("正在定位章节…");
      syncOverlay();
      let finished = false;
      let timer = 0;
      const cleanup = () => {
        clearTimeout(timer);
        video.removeEventListener("loadedmetadata", onMetadata);
        video.removeEventListener("seeked", onSeeked);
        seekCleanup = null;
      };
      const start = () => {
        if (finished) return;
        finished = true;
        cleanup();
        if (video.readyState < 3) setStatus("正在加载视频…");
        else setStatus("");
        requestPlay();
      };
      const onSeeked = () => start();
      const seek = () => {
        if (finished) return;
        const target = Math.min(time, video.duration || time);
        if (Math.abs(video.currentTime - target) < 0.05 && video.readyState >= 3) {
          start();
          return;
        }
        video.addEventListener("seeked", onSeeked, { once: true });
        try { video.currentTime = target; } catch (_) { start(); return; }
        timer = setTimeout(start, 800);
      };
      const onMetadata = () => {
        if (!finished) seek();
      };
      seekCleanup = cleanup;
      if (video.readyState >= 1) seek();
      else {
        video.addEventListener("loadedmetadata", onMetadata, { once: true });
        timer = setTimeout(() => {
          if (finished) return;
          finished = true;
          cleanup();
          pendingPlay = false;
          loadFailed = true;
          video.dataset.themeReady = "false";
          setStatus("视频加载失败，点击重试", "error");
          syncOverlay();
        }, 20000);
      }
    };
    const clearHover = () => {
      clearTimeout(hoverTimer);
      hoverTimer = 0;
    };
    if (play) play.addEventListener("click", playVideo);
    frame.addEventListener("pointerenter", event => {
      if (event.pointerType === "touch" || saveData()) return;
      warm("metadata");
      clearHover();
      hoverTimer = setTimeout(() => {
        hoverTimer = 0;
        if (frame.matches(":hover")) warm("auto");
      }, 140);
    });
    frame.addEventListener("pointerleave", clearHover);
    frame.addEventListener("pointerdown", () => warm("auto"));
    frame.addEventListener("touchstart", () => warm("auto"), { passive: true });
    frame.addEventListener("focusin", () => warm("auto"));
    frame.addEventListener("click", event => {
      if (event.target.closest("button") || video.controls || frame.classList.contains("is-buffering") || frame.classList.contains("is-switching")) return;
      playVideo();
    });
    video.addEventListener("play", () => {
      video.dataset.themeReady = "true";
      video.controls = true;
      syncOverlay();
    });
    video.addEventListener("playing", () => {
      pendingPlay = false;
      setStatus("");
      syncOverlay();
    });
    video.addEventListener("waiting", () => {
      if (!video.paused && !switchingTheme) setStatus("正在缓冲…");
    });
    video.addEventListener("stalled", () => {
      if (!video.paused && !switchingTheme) setStatus("正在缓冲…");
    });
    video.addEventListener("canplay", () => {
      if (!video.paused && !switchingTheme && statusText === "正在缓冲…") setStatus("");
    });
    video.addEventListener("loadstart", () => { loadFailed = false; });
    video.addEventListener("error", () => {
      if (switchingTheme) return;
      loadFailed = true;
      pendingPlay = false;
      video.dataset.themeReady = "false";
      setStatus("视频加载失败，点击重试", "error");
      syncOverlay();
    });
    video.addEventListener("ended", () => {
      pendingPlay = false;
      setStatus("");
      syncOverlay();
    });
    video.addEventListener("pause", () => {
      pendingPlay = false;
      if (statusText === "正在缓冲…") setStatus("");
      syncOverlay();
    });
    video.addEventListener("seeked", () => {
      syncOverlay();
    });
    chapters.forEach(button => {
      button.addEventListener("click", () => {
        const time = Number(button.dataset.videoTime) || 0;
        seekAndPlay(time);
        if (!motion.matches) video.scrollIntoView({ behavior: "smooth", block: "center" });
      });
    });
    video.addEventListener("timeupdate", () => {
      let active = null;
      for (const button of chapters) {
        if (video.currentTime >= Number(button.dataset.videoTime) - 0.05) active = button;
      }
      for (const button of chapters) {
        const on = button === active;
        button.classList.toggle("is-active", on);
        if (on) button.setAttribute("aria-current", "true");
        else button.removeAttribute("aria-current");
      }
    });
    syncTheme(false);
    new MutationObserver(() => syncTheme(true)).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    syncOverlay();
  }
  function initNavigation() {
    const groups = [...document.querySelectorAll("[data-nav-cluster]")];
    const close = () => groups.forEach(group => { group.open = false; });
    groups.forEach(group => group.addEventListener("toggle", () => {
      if (group.open) groups.forEach(other => { if (other !== group) other.open = false; });
    }));
    document.addEventListener("click", event => {
      if (!event.target.closest(".mode-select")) close();
    });
    document.addEventListener("keydown", event => {
      if (event.key !== "Escape") return;
      const active = groups.find(group => group.open);
      if (active) { close(); active.querySelector("summary").focus(); }
    });
  }
  async function init() {
    initNavigation();
    document.querySelectorAll("[data-button-demo]").forEach(initDemo);
    document.querySelectorAll("[data-video-demo]").forEach(initUsageVideo);
    if (location.protocol === "file:") {
      document.querySelectorAll("[data-page-release]").forEach(el => el.textContent = "本地预览 · 未发布");
      return;
    }
    try {
      const response = await fetch("./site-info.json", { cache: "no-cache" });
      const info = response.ok ? await response.json() : null;
      const local = ["localhost", "127.0.0.1", ""].includes(location.hostname);
      const label = !info && !local ? "更新信息暂不可用" : releaseLabel(info);
      document.querySelectorAll("[data-page-release]").forEach(el => el.textContent = label);
    } catch (_) {
      document.querySelectorAll("[data-page-release]").forEach(el => {
        el.textContent = location.protocol === "file:" ? "本地预览 · 未发布" : "更新信息暂不可用";
      });
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
