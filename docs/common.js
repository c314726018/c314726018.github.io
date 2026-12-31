/* 全站公共交互：主题 / 移动端菜单 / 返回顶部 / 复制行情摘要
 * 三个页面共用。主题切换会派发 themechange，app.js 监听后重绘图表。
 */
(function () {
  "use strict";
  var root = document.documentElement;

  // HIG:主题跟随系统(prefers-color-scheme)，用户手动选择后以本地存储为准。
  // 尽早执行，避免首屏闪白；matchMedia 监听系统切换，未手动覆盖时实时跟随。
  var mq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  function systemDark() { return !!(mq && mq.matches); }
  function applyTheme(dark) {
    root.classList.toggle("dark", dark);
    root.style.colorScheme = dark ? "dark" : "light";
    var btn = document.getElementById("themeBtn");
    if (btn) {
      btn.setAttribute("aria-pressed", dark ? "true" : "false");
      var svg = btn.querySelector(".ico");
      if (svg) {
        svg.innerHTML = dark
          ? '<circle cx="10" cy="10" r="3.6"/><path d="M10 2v2M10 16v2M2 10h2M16 10h2M4.3 4.3l1.4 1.4M14.3 14.3l1.4 1.4M15.7 4.3l-1.4 1.4M5.7 14.3l-1.4 1.4"/>'
          : '<path d="M16.5 12.3A6.8 6.8 0 0 1 7.7 3.5a6.8 6.8 0 1 0 8.8 8.8Z"/>';
      }
    }
  }
  function hasStored() {
    try { return !!localStorage.getItem("gold_theme"); } catch (e) { return false; }
  }
  (function initTheme() {
    var stored = null;
    try { stored = localStorage.getItem("gold_theme"); } catch (e) {}
    applyTheme(stored ? stored === "dark" : systemDark());
  })();
  // 系统主题变化时，仅在用户未手动覆盖的情况下跟随
  if (mq && mq.addEventListener) {
    mq.addEventListener("change", function () { if (!hasStored()) { applyTheme(systemDark()); fireTheme(); } });
  }

  function fireTheme() {
    try { window.dispatchEvent(new Event("themechange")); } catch (e) {
      var ev = document.createEvent("Event"); ev.initEvent("themechange", false, false); window.dispatchEvent(ev);
    }
  }

  function quoteText() {
    var lines = [];
    var gen = document.getElementById("genTime");
    var gv = gen && gen.querySelector(".gen-val");
    lines.push("金衡网 · 行情摘要");
    if (gv) lines.push("生成时间：" + gv.textContent);
    else if (gen) lines.push(gen.textContent.replace(/^数据生成：/, "生成时间："));
    var sge = document.getElementById("ovSge"), unit = document.getElementById("ovSgeUnit");
    if (sge) lines.push("Au99.99：" + sge.textContent + " " + (unit ? unit.textContent : "元/克"));
    var xau = document.getElementById("hsXau"), fx = document.getElementById("hsFx"),
        prem = document.getElementById("hsPrem");
    if (xau) lines.push("国际现货 XAU/USD：" + xau.textContent);
    if (fx) lines.push("美元兑人民币：" + fx.textContent);
    if (prem) lines.push("国内溢价：" + prem.textContent);
    var rows = document.querySelectorAll("#tbody tr");
    if (rows.length) {
      lines.push("— 上海黄金交易所 —");
      Array.prototype.forEach.call(rows, function (tr) {
        var td = tr.querySelectorAll("td");
        if (td.length >= 3) lines.push(td[0].textContent + " " + td[1].textContent + "  " + td[2].textContent);
      });
    }
    lines.push("来源：" + location.href + "（仅供参考，不构成投资建议）");
    return lines.join("\n");
  }

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var ta = document.createElement("textarea");
      ta.value = text; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy") ? resolve() : reject(); }
      catch (e) { reject(e); }
      document.body.removeChild(ta);
    });
  }

  // 同页锚点平滑滚动：左侧频道导航点击 data-anchor 时拦截，
  // 只滚动不整页刷新，避免跳转后视觉断层。跨页链接不拦截，保持正常跳转。
  // HIG: 动效有明确目的(位置转场)、低延迟；reduced-motion 下浏览器会降级为瞬时。
  // 顶部两行导航常驻：主导航 + 二级导航。锚点落点需减去两行总高，
  // 否则目标板块被导航遮住。用实际渲染高度计算，适配不同屏宽/字号。
  function stickyNavHeight() {
    var h = 0;
    var nav = document.querySelector("header.nav");
    var sub = document.querySelector(".subnav");
    if (nav && getComputedStyle(nav).position === "sticky") h += nav.offsetHeight;
    if (sub && getComputedStyle(sub).position === "sticky") h += sub.offsetHeight;
    return h + 12; // 12pt 呼吸留白(HIG 间距刻度)
  }

  function smoothScrollTo(el) {
    if (!el) return;
    var top = el.getBoundingClientRect().top + window.pageYOffset - stickyNavHeight();
    try { window.scrollTo({ top: top, behavior: "smooth" }); }
    catch (e) { window.scrollTo(0, top); }
    // 更新地址栏 hash 但不触发跳转(history API),便于刷新后仍定位到该板块
    try { history.replaceState(null, "", "#" + el.id); } catch (e) {}
  }

  // 二级导航高亮：点哪个哪个亮。HIG: 当前位置必须可感知，状态变更立即反馈。
  function markSubnavActive(a) {
    if (!a) return;
    var links = document.querySelectorAll(".subnav-links a[data-nav]");
    Array.prototype.forEach.call(links, function (link) {
      link.classList.remove("on");
      link.removeAttribute("aria-current");
    });
    a.classList.add("on");
    a.setAttribute("aria-current", "location");
  }
  function markSubnavByHash() {
    var id = (location.hash || "").replace(/^#/, "");
    if (!id) return;
    var link = document.querySelector('.subnav-links a[data-nav="' + id + '"]') ||
               document.querySelector('.subnav-links a[data-anchor="' + id + '"]');
    if (link) markSubnavActive(link);
  }

  document.addEventListener("click", function (e) {
    var nav = e.target && e.target.closest ? e.target.closest("a[data-nav]") : null;
    if (nav) markSubnavActive(nav);
    var a = e.target && e.target.closest ? e.target.closest("a[data-anchor]") : null;
    if (!a) return;
    var id = a.getAttribute("data-anchor");
    if (!id) return;
    var target = document.getElementById(id);
    if (!target) return;  // 目标不在本页(如非首页) → 交给默认跳转
    e.preventDefault();
    smoothScrollTo(target);
    markSubnavActive(a);
  });

  window.addEventListener("hashchange", markSubnavByHash);

  // 带 hash 直接打开(外部链接/刷新)时也做一次平滑定位，等布局稳定后执行
  window.addEventListener("load", function () {
    var id = (location.hash || "").replace(/^#/, "");
    if (!id) return;
    var target = document.getElementById(id);
    if (target) smoothScrollTo(target);
  });

  document.addEventListener("DOMContentLoaded", function () {
    markSubnavByHash();  // 刷新/外部锚点进入时同步高亮

    var btn = document.getElementById("themeBtn");
    if (btn) {
      btn.addEventListener("click", function () {
        var dark = !root.classList.contains("dark");
        applyTheme(dark);
        try { localStorage.setItem("gold_theme", dark ? "dark" : "light"); } catch (e) {}
        fireTheme();
      });
    }

    var toggle = document.getElementById("navToggle"), menu = document.getElementById("navMenu");
    if (toggle && menu) {
      toggle.addEventListener("click", function () {
        var open = menu.classList.toggle("open");
        toggle.setAttribute("aria-expanded", open ? "true" : "false");
      });
      menu.addEventListener("click", function (e) {
        if (e.target && e.target.tagName === "A") menu.classList.remove("open");
      });
    }

    var back = document.getElementById("backTop");
    if (back) {
      window.addEventListener("scroll", function () {
        back.classList.toggle("show", window.scrollY > 480);
      }, { passive: true });
      back.addEventListener("click", function () {
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    }

    var clock = document.getElementById("tbClock");
    if (clock) {
      var fmtClock = function () {
        try {
          clock.textContent = "东八区 " + new Intl.DateTimeFormat("zh-CN", {
            timeZone: "Asia/Shanghai", hour12: false,
            hour: "2-digit", minute: "2-digit", second: "2-digit"
          }).format(new Date());
        } catch (e) {
          clock.textContent = "东八区 " + new Date(Date.now() + 8 * 3600000).toISOString().slice(11, 19);
        }
      };
      fmtClock();
      setInterval(fmtClock, 1000);
    }

    var copy = document.getElementById("copyQuote"), note = document.getElementById("copyNote");
    if (copy && note) {
      var original = note.textContent;
      copy.addEventListener("click", function () {
        copyText(quoteText()).then(function () {
          note.textContent = "✓ 行情摘要已复制到剪贴板";
        }).catch(function () {
          note.textContent = "复制失败，请手动选取页面数据";
        });
        setTimeout(function () { note.textContent = original; }, 3200);
      });
    }
  });
})();
