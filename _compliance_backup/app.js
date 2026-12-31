/* 贵金属行情站 —— 前端逻辑
 * - 渲染概览卡片 / 行情表 / 图表
 * - 价格提醒（localStorage + 浏览器通知），每 60s 拉取最新 data.json 评估
 * - 暗色模式 + 响应式（手机/平板/桌面）
 * 仅做行情展示，不构成投资建议。
 */
(function () {
  "use strict";

  var DATA = {};
  try {
    DATA = JSON.parse(document.getElementById("app-data").textContent || "{}");
  } catch (e) { DATA = {}; }

  var GRAMS_PER_OZ = 31.1034768;
  var charts = {};

  // ---------- 工具 ----------
  function fmt(v, d) {
    d = d == null ? 2 : d;
    if (v === null || v === undefined || v === "") return "—";
    var n = Number(v);
    if (isNaN(n)) return "—";
    return n.toLocaleString("zh-CN", { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function $(s, r) { return (r || document).querySelector(s); }
  function $all(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function changeOf(it) {
    var o = Number(it.open), l = Number(it.last);
    if (!o || isNaN(o) || isNaN(l)) return null;
    return { d: l - o, pct: (l - o) / o * 100, cls: l > o ? "up" : l < o ? "down" : "flat" };
  }
  // 分时序列迷你走势图（内联 SVG，无依赖）
  function spark(series, cls) {
    var s = (series || []).filter(function (v) { return typeof v === "number" && isFinite(v); });
    if (s.length < 3) return '<span class="flat" style="font-size:11px">—</span>';
    var step = Math.max(1, Math.floor(s.length / 34));
    var pts = [];
    for (var i = 0; i < s.length; i += step) pts.push(s[i]);
    if (pts[pts.length - 1] !== s[s.length - 1]) pts.push(s[s.length - 1]);
    var lo = Math.min.apply(null, pts), hi = Math.max.apply(null, pts), span = hi - lo || 1;
    var w = 76, h = 26, pad = 2;
    var d = pts.map(function (v, i) {
      var x = pad + i * (w - pad * 2) / (pts.length - 1);
      var y = pad + (1 - (v - lo) / span) * (h - pad * 2);
      return (i ? "L" : "M") + x.toFixed(1) + " " + y.toFixed(1);
    }).join(" ");
    var color = cls === "up" ? "#d4380d" : cls === "down" ? "#129b63" : "#8895a8";
    return '<svg class="spark" viewBox="0 0 ' + w + ' ' + h + '" preserveAspectRatio="none" aria-hidden="true">' +
      '<path d="' + d + '" fill="none" stroke="' + color + '" stroke-width="1.6" ' +
      'stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>';
  }

  function isDark() {
    return document.documentElement.classList.contains("dark");
  }
  function themeColors() {
    return isDark()
      ? { ink: "#e5e7eb", sub: "#9aa3af", grid: "rgba(255,255,255,.08)", gold: "#e0b341" }
      : { ink: "#1f2329", sub: "#6b7280", grid: "#eef0f3", gold: "#b8860b" };
  }

  // ---------- 概览卡片 ----------
  function renderOverview(d) {
    var it = (d.items || []).filter(function (x) { return x.symbol === "Au99.99"; })[0];
    var intl = d.intl || {};
    if (it) {
      _sv("ovSge", fmt(it.last));
      _sv("ovSgeUnit", it.unit || "元/克");
      _sv("ovSgeTime", it.update ? "更新 " + it.update : "更新 —");
      // 概览卡：主力日内区间
      _sv("ovOpen", fmt(it.open));
      _sv("ovHigh", fmt(it.max));
      _sv("ovLow", fmt(it.min));
      var amp = (Number(it.max) - Number(it.min)) / Number(it.open) * 100;
      _sv("ovRange", isFinite(amp) ? fmt(amp) + "%" : "—");
      var ch = changeOf(it);
      var hc = $("#heroChg");
      if (hc && ch) {
        hc.className = "hero-chg " + ch.cls;
        var arrow = ch.d > 0 ? "▲ +" : ch.d < 0 ? "▼ " : "— ";
        hc.textContent = arrow + fmt(Math.abs(ch.d)) + "  (" +
          (ch.pct >= 0 ? "+" : "") + fmt(ch.pct) + "%)";
      } else if (hc) { hc.className = "hero-chg"; hc.textContent = "—"; }
    }
    // Hero 右侧：国际维度（每 60s 数据刷新时同步）
    if (intl.xau_usd != null) _sv("hsXau", fmt(intl.xau_usd));
    var mets = intl.metals || {};
    if (mets.silver && mets.silver.intl_usd != null) _sv("hsSilver", fmt(mets.silver.intl_usd));
    if (intl.usd_cny != null) _sv("hsFx", fmt(intl.usd_cny, 4));
    if (intl.premium_pct != null) {
      var el = $("#hsPrem");
      if (el) {
        el.textContent = (intl.premium_pct >= 0 ? "+" : "") + fmt(intl.premium_pct) + "%";
        el.className = "v num " + (intl.premium_pct >= 0 ? "up" : "down");
      }
    }
    var gt = $("#genTime");
    if (gt) {
      var gv = gt.querySelector(".gen-val");
      if (gv) gv.textContent = d.generated_at || "—";
      else gt.textContent = "数据生成：" + (d.generated_at || "—");
    }
  }

  // ---------- 全宽大行情表(分组,金投网式) ----------
  function chgPair(last, base) {
    var l = Number(last), b = Number(base);
    if (!isFinite(l) || !isFinite(b) || !b) return null;
    var dd = l - b, pct = dd / b * 100;
    return { d: dd, pct: pct, cls: dd > 0 ? "up" : dd < 0 ? "down" : "flat" };
  }
  function gRow(name, code, last, base, open_, high, low, unit) {
    var ch = chgPair(last, base);
    var chgCell = ch
      ? '<td class="num strong ' + ch.cls + '">' + (ch.d > 0 ? "+" : "") + fmt(ch.d) + "</td>" +
        '<td><span class="pill ' + ch.cls + '">' + (ch.d > 0 ? "▲ +" : ch.d < 0 ? "▼ " : "— ") + fmt(Math.abs(ch.pct)) + "%</span></td>"
      : '<td class="num">—</td><td><span class="pill flat">—</span></td>';
    var star = '<span class="fav' + (isFav(code) ? " on" : "") + '" data-code="' + esc(code) + '" title="加入/移出自选">' + (isFav(code) ? "★" : "☆") + "</span>";
    var slug = ((window.DATA && window.DATA.symbol_slug) || {})[code];
    var goto = slug ? ' style="cursor:pointer" data-goto="./quote-' + slug + '.html"' : "";
    return "<tr" + goto + ">" +
      '<td class="lbl">' + star + esc(name) + "</td>" +
      '<td class="sym">' + esc(code) + "</td>" +
      '<td class="num strong">' + fmt(last) + "</td>" + chgCell +
      '<td class="num">' + fmt(open_) + "</td>" +
      '<td class="num up">' + fmt(high) + "</td>" +
      '<td class="num down">' + fmt(low) + "</td>" +
      '<td class="unit">' + esc(unit) + "</td></tr>";
  }
  function renderTable(d) {
    var tb = $("#tbody");
    if (!tb) return;
    var h = "";
    var LIM = 4;  // 首页轻量化:每类限 4 行,全量在频道页
    function moreLink(href, label) {
      return '<tr class="grow"><td colspan="9"><a href="' + href + '" style="color:var(--gold);font-weight:600">' + label + ' →</a></td></tr>';
    }
    h += '<tr class="grow"><td colspan="9">◆ 上海黄金交易所 SGE · <a href="./channel-gjs.html" style="color:var(--gold)">贵金属频道全部 9 品种 →</a></td></tr>';
    (d.items || []).slice(0, LIM).forEach(function (it) {
      h += gRow(it.label, it.symbol, it.last, it.open, it.open, it.max, it.min, it.unit);
    });
    var ex = d.extra || {};
    if ((ex.futures || []).length) {
      h += '<tr class="grow"><td colspan="9">◆ 国内期货主力 · <a href="./channel-qh.html" style="color:var(--gold)">期货频道全部 13 品种 →</a></td></tr>';
      ex.futures.slice(0, LIM).forEach(function (x) {
        h += gRow(x.name, x.code, x.last, x.prev, x.open, x.high, x.low, x.unit);
      });
    }
    if ((ex.indices || []).length) {
      h += '<tr class="grow"><td colspan="9">◆ 全球股指 · <a href="./channel-gp.html" style="color:var(--gold)">股指频道 →</a></td></tr>';
      ex.indices.slice(0, LIM).forEach(function (x) {
        h += gRow(x.name, x.code, x.last, x.prev, x.open, x.high, x.low, x.unit || "点");
      });
    }
    if ((ex.intl || []).length || ex.dxy) {
      h += '<tr class="grow"><td colspan="9">◆ 国际现货 · 能源 · <a href="./channel-intl.html" style="color:var(--gold)">国际市场频道 →</a></td></tr>';
      (ex.intl || []).slice(0, LIM).forEach(function (x) {
        h += gRow(x.name, x.code, x.last, x.prev, x.open, x.high, x.low, x.unit);
      });
      if (ex.dxy) {
        var D = ex.dxy;
        h += gRow(D.name, "USD Index", D.last, D.prev, D.open, D.high, D.low, D.unit || "点");
      }
    }
    h += moreLink("./channel-gjs.html", "全部品种列表(贵金属/期货/国际/股指/汇率五大频道)");
    tb.innerHTML = h;
    tb.onclick = function (e) {
      var g = e.target.closest("[data-goto]"); if (g) { location.href = g.getAttribute("data-goto"); return; }
      var f = e.target.closest(".fav"); if (!f) return;
      toggleFav(f.getAttribute("data-code"));
      renderTable(DATA);
    };
  }

  // ---------- 实物金价参考 ----------
  var PHYS_BASE = null;
  function _numVal(sel, def) {
    var el = $(sel); if (!el) return def;
    var v = parseFloat(el.value); return isFinite(v) ? v : def;
  }
  function _setPhys(sel, v) {
    var el = $(sel); if (el) el.innerHTML = fmt(v) + '<span class="pu">元/克</span>';
  }
  function computePhysical() {
    if (PHYS_BASE == null) return;
    var baseEl = $("#physBase"); if (baseEl) baseEl.innerHTML = fmt(PHYS_BASE) + '<span class="pu">元/克</span>';
    var bar = _numVal("#asBar", 12), rec = _numVal("#asRec", 5),
        jew = _numVal("#asJew", 70), d3 = _numVal("#as3d", 120),
        acc = _numVal("#asAcc", 0.5);
    _setPhys("#physBar", PHYS_BASE + bar);
    _setPhys("#physRec", PHYS_BASE - rec);
    _setPhys("#physJew", PHYS_BASE + jew);
    _setPhys("#phys3d", PHYS_BASE + d3);
    _setPhys("#physAcc", PHYS_BASE * (1 + acc / 100));
    // 扩展类别(固定典型假设,格内注明口径):金币 / 回收
    _setPhys("#physCoin", PHYS_BASE + 30);   // 投资金币:基准+30 升水
    _setPhys("#physCoin2", PHYS_BASE + 80);  // 纪念金币:基准+80 收藏溢价
    _setPhys("#physJewRec", PHYS_BASE - 12); // 首饰回收:折价大于金条
    // 贵金属回收:Ag 元/千克;Pt/Pd 元/克,均按 97% 计价
    var mets = (DATA.intl || {}).metals || {};
    var ag = (mets.silver || {}).intl_cny || null;   // 元/千克
    var pt = (mets.platinum || {}).sge || (mets.platinum || {}).intl_cny;
    var pd = (mets.palladium || {}).sge || (mets.palladium || {}).intl_cny;
    var agEl = $("#physAgRec");
    if (agEl) agEl.innerHTML = (ag ? fmt(ag * 0.97) : "—") + '<span class="pu">元/千克</span>';
    var ptEl = $("#physPtRec");
    if (ptEl) ptEl.innerHTML = (pt ? fmt(pt * 0.97) : "—") + '<span class="pu">元/克</span>' +
      (pd ? ' <span class="pu" style="opacity:.7">钯 ' + fmt(pd * 0.97) + "</span>" : "");
  }
  function renderPhysical(d) {
    var it = (d.items || []).filter(function (x) { return x.symbol === "Au99.99"; })[0];
    PHYS_BASE = it ? Number(it.last) : null;
    computePhysical();
  }
  function bindPhysical() {
    ["#asBar", "#asRec", "#asJew", "#as3d", "#asAcc"].forEach(function (s) {
      var el = $(s); if (el) el.addEventListener("input", computePhysical);
    });
    var r = $("#asReset");
    if (r) r.addEventListener("click", function () {
      if ($("#asBar")) $("#asBar").value = 12;
      if ($("#asRec")) $("#asRec").value = 5;
      if ($("#asJew")) $("#asJew").value = 70;
      if ($("#as3d")) $("#as3d").value = 120;
      if ($("#asAcc")) $("#asAcc").value = 0.5;
      computePhysical();
    });
  }

  // ---------- 工具计算器 ----------
  function computeT2() {
    if (!$("#t2usd") || !$("#t2fx")) return;
    var u = parseFloat($("#t2usd").value), f = parseFloat($("#t2fx").value);
    var out = $("#t2out"), src = $("#t2src");
    if (!out) return;
    if (!isFinite(u) || !isFinite(f)) { out.textContent = "请输入金价与汇率"; if (src) src.textContent = ""; return; }
    var cnyg = u * f / GRAMS_PER_OZ;
    out.innerHTML = "人民币金价：<b>" + fmt(cnyg) + "</b> 元/克";
    if (src) src.textContent = u + " × " + f + " ÷ 31.1035 = " + fmt(cnyg) + " 元/克";
  }
  function computeT3() {
    if (!$("#t3g") || !$("#t3b") || !$("#t3s")) return;
    var g = parseFloat($("#t3g").value), b = parseFloat($("#t3b").value), s = parseFloat($("#t3s").value);
    var out = $("#t3out"); if (!out) return;
    if (!isFinite(g) || !isFinite(b) || !isFinite(s)) { out.textContent = "—"; return; }
    var buy = g * b, sell = g * s, diff = sell - buy, pct = buy ? diff / buy * 100 : 0;
    out.innerHTML = "买入总额 <b>" + fmt(buy) + "</b> 元 · 卖出总额 <b>" + fmt(sell) + "</b> 元<br>价差 " +
      fmt(diff) + " 元 (" + (pct >= 0 ? "+" : "") + fmt(pct) + "%)";
  }
  function computeT4() {
    if (!$("#t4g") || !$("#t4b") || !$("#t4n")) return;
    var g = parseFloat($("#t4g").value), b = parseFloat($("#t4b").value), n = parseFloat($("#t4n").value);
    var out = $("#t4out"); if (!out) return;
    if (!isFinite(g) || !isFinite(b) || !isFinite(n)) { out.textContent = "—"; return; }
    var now = g * n, cost = g * b, p = n - b, pct = b ? p / b * 100 : 0;
    out.innerHTML = "现总值 <b>" + fmt(now) + "</b> 元 · 成本 <b>" + fmt(cost) + "</b> 元<br>盈亏 " +
      fmt(p * g) + " 元 (" + (pct >= 0 ? "+" : "") + fmt(pct) + "%)";
  }
  function bindTools() {
    var g = $("#t1g"), o = $("#t1o");
    if (g && o) {
      g.addEventListener("input", function () { var v = parseFloat(g.value); o.value = isFinite(v) ? (v / GRAMS_PER_OZ).toFixed(6) : ""; });
      o.addEventListener("input", function () { var v = parseFloat(o.value); g.value = isFinite(v) ? (v * GRAMS_PER_OZ).toFixed(4) : ""; });
    }
    ["#t2usd", "#t2fx"].forEach(function (s) { var e = $(s); if (e) e.addEventListener("input", computeT2); });
    ["#t3g", "#t3b", "#t3s"].forEach(function (s) { var e = $(s); if (e) e.addEventListener("input", computeT3); });
    ["#t4g", "#t4b", "#t4n"].forEach(function (s) { var e = $(s); if (e) e.addEventListener("input", computeT4); });
    // 用实时数据预填空字段（不覆盖用户已输入的值；用原始数值避免千分位逗号破坏 parseFloat）
    var it = (DATA.items || []).filter(function (x) { return x.symbol === "Au99.99"; })[0];
    var xau = (DATA.intl || {}).xau_usd, fx = (DATA.intl || {}).usd_cny;
    if (it) {
      if ($("#t3b") && !$("#t3b").value) $("#t3b").value = it.last;
      if ($("#t4b") && !$("#t4b").value) $("#t4b").value = it.last;
      if ($("#t4n") && !$("#t4n").value) $("#t4n").value = it.last;
    }
    if (xau && $("#t2usd") && !$("#t2usd").value) $("#t2usd").value = xau;
    if (fx && $("#t2fx") && !$("#t2fx").value) $("#t2fx").value = fx;
    computeT2(); computeT3(); computeT4();
  }

  // ---------- 多品种溢价对照 ----------
  var METAL_DEFS = [["gold", "黄金", "Au99.99"], ["silver", "白银", "Ag99.99"],
                    ["platinum", "铂金", "Pt99.95"], ["palladium", "钯金", "Pd99.95"]];

  function renderMetals(d) {
    var tb = $("#metalsBody");
    if (!tb) return;
    var m = (d.intl || {}).metals || {};
    tb.innerHTML = METAL_DEFS.map(function (def) {
      var x = m[def[0]] || {};
      if (x.sge == null && x.premium_pct == null) return "";  // 境内无报价则隐藏该行
      var prem = x.premium_pct;
      var cls = prem == null ? "flat" : (prem >= 0 ? "up" : "down");
      var premTxt = prem == null ? "—" : (prem >= 0 ? "+" : "") + fmt(prem) + "%";
      var unit = esc(x.unit || "");
      return "<tr>" +
        '<td class="lbl" data-label="品种">' + def[1] + ' <span class="sym">' + def[2] + "</span></td>" +
        '<td class="num" data-label="境内报价">' + fmt(x.sge) + ' <span class="unit">' + unit + "</span></td>" +
        '<td class="num" data-label="国际折算">' + fmt(x.intl_cny) + ' <span class="unit">' + unit + "</span></td>" +
        '<td data-label="国内溢价"><span class="chg ' + cls + '">' + premTxt + "</span></td>" +
        '<td class="unit" data-label="口径">' + esc(x.intl_symbol || "") + " × USD/CNY</td>" +
        "</tr>";
    }).join("");
  }

  // ---------- 油价与汇率 ----------
  function renderEnergy(d) {
    var tb = $("#energyBody");
    if (!tb) return;
    var oil = d.oil || {};
    tb.innerHTML = ["brent", "wti", "sc"].map(function (key) {
      var x = oil[key] || {};
      if (x.last == null) return "";
      var prev = x.prev_close || x.prev_settle;
      var chgHtml = '<span class="pill flat">—</span>';
      if (prev) {
        var pct = (x.last - prev) / prev * 100;
        var cls = pct > 0 ? "up" : pct < 0 ? "down" : "flat";
        chgHtml = '<span class="pill ' + cls + '">' + (pct > 0 ? "▲ +" : pct < 0 ? "▼ " : "— ") +
          fmt(Math.abs(pct)) + "%</span>";
      }
      return "<tr>" +
        '<td class="lbl" data-label="品种">' + esc(x.name) + "</td>" +
        '<td class="sym" data-label="代码">' + esc(x.symbol) + "</td>" +
        '<td class="num strong" data-label="最新价">' + fmt(x.last) + "</td>" +
        '<td data-label="涨跌幅">' + chgHtml + "</td>" +
        '<td class="unit" data-label="单位">' + esc(x.unit || "") + "</td>" +
        '<td class="unit" data-label="日期">' + esc(x.date || "—") + "</td>" +
        "</tr>";
    }).join("");
  }

  function renderFx(d) {
    var tb = $("#fxBody");
    if (!tb) return;
    tb.innerHTML = (d.fx || []).map(function (r) {
      var unitNote = r.unit === 100 ? "100" : "1";
      return "<tr>" +
        '<td class="lbl" data-label="币种">' + esc(r.name) + "</td>" +
        '<td class="sym" data-label="代码">' + esc(r.code) + "</td>" +
        '<td class="num strong" data-label="兑人民币">' + unitNote + " " + esc(r.code) + " = " + fmt(r.cny, 4) + "</td>" +
        '<td class="unit" data-label="计价单位">' + unitNote + " 外币</td>" +
        "</tr>";
    }).join("");
  }

  // ---------- 图表 ----------
  function bucketCandles(series, k) {
    k = k || 12;
    var out = [];
    for (var i = 0; i < series.length; i += k) {
      var slice = series.slice(i, i + k);
      if (!slice.length) continue;
      out.push({
        x: i / k + 1,
        o: slice[0], h: Math.max.apply(null, slice),
        l: Math.min.apply(null, slice), c: slice[slice.length - 1]
      });
    }
    return out;
  }

  function destroyChart(id) { if (charts[id]) { charts[id].destroy(); charts[id] = null; } }

  function renderCharts(d) {
    if (typeof Chart === "undefined") return;
    var c = themeColors();
    var primary = d.primary || {};
    var series = primary.series || [];

    // 分时
    destroyChart("line");
    var lc = $("#lineChart");
    if (lc && series.length) {
      charts.line = new Chart(lc, {
        type: "line",
        data: { labels: (primary.time && primary.time.length ? primary.time : timeLabels(series.length)),
          datasets: [{ label: primary.symbol || "主力", data: series, borderColor: c.gold,
            backgroundColor: "rgba(184,134,11,.10)", borderWidth: 1.6, pointRadius: 0, tension: .25, fill: true }] },
        options: baseOpts(c, false)
      });
    }

    // K线
    destroyChart("k");
    var kc = $("#kChart");
    if (kc && series.length >= 4) {
      try {
        var candles = bucketCandles(series, Math.max(2, Math.ceil(series.length / 24)));
        charts.k = new Chart(kc, {
          type: "candlestick",
          data: { labels: timeLabels(series.length).filter(function (_, i) { return i % Math.max(1, Math.floor(series.length / candles.length)) === 0; }).slice(0, candles.length),
            datasets: [{ label: primary.symbol || "主力", data: candles.map(function (x, i) {
              return { x: i + 1, o: x.o, h: x.h, l: x.l, c: x.c }; }),
            color: { up: "#d4380d", down: "#389e0d", unchanged: "#999" } }] },
          options: baseOpts(c, true)
        });
      } catch (e) {
        // 插件缺失时降级为折线
        charts.k = new Chart(kc, {
          type: "line",
          data: { labels: timeLabels(series.length),
            datasets: [{ label: primary.symbol || "主力", data: series, borderColor: c.gold, borderWidth: 1.6, pointRadius: 0 }] },
          options: baseOpts(c, false)
        });
      }
    }

    // 多品种对比（归一化）
    destroyChart("cmp");
    var cc = $("#cmpChart");
    if (cc) {
      var cb = document.getElementById("cmpBox");
      var cmpSyms = cb ? $all(".sp.on", cb).map(function (x) { return x.getAttribute("data-v"); }) : ["Au99.99", "Ag99.99", "Pt99.95"];
      if (!cmpSyms.length) cmpSyms = ["Au99.99"];
      var PALETTE = ["#b8860b", "#2f6fed", "#7c3aed", "#d4380d", "#129b63", "#f5a623", "#e91e63", "#00bcd4", "#795548", "#607d8b"];
      var ds = cmpSyms.map(function (sym, idx) {
        var item = (d.items || []).filter(function (x) { return x.symbol === sym; })[0];
        var s = item ? item.series : [];
        var base = s[0];
        var norm = base ? s.map(function (v) { return (v / base - 1) * 100; }) : [];
        return { label: sym, data: norm, borderColor: PALETTE[idx % PALETTE.length], borderWidth: 1.6, pointRadius: 0, tension: .2 };
      }).filter(function (x) { return x.data.length; });
      if (ds.length) {
        charts.cmp = new Chart(cc, {
          type: "line",
          data: { labels: timeLabels(ds[0].data.length), datasets: ds },
          options: cmpOpts(c)
        });
      }
    }
  }

  function baseOpts(c, xcat) {
    return {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { mode: "index" } },
      scales: {
        x: { type: xcat ? "category" : "category", ticks: { maxTicksLimit: 8, color: c.sub, font: { size: 10 } }, grid: { display: false } },
        y: { ticks: { color: c.sub, font: { size: 10 } }, grid: { color: c.grid } }
      }
    };
  }
  function cmpOpts(c) {
    return {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      plugins: { legend: { display: true, labels: { color: c.ink, font: { size: 11 } } } },
      scales: {
        x: { ticks: { maxTicksLimit: 8, color: c.sub, font: { size: 10 } }, grid: { display: false } },
        y: { ticks: { color: c.sub, font: { size: 10 }, callback: function (v) { return v + "%"; } }, grid: { color: c.grid } }
      }
    };
  }

  // ---------- 价格提醒 ----------
  var ALERT_KEY = "gold_alerts_v1";
  function bindFuel() {
    var sel = $("#fuelProv");
    if (!sel) return;
    var nr = (DATA && DATA.oil_retail && DATA.oil_retail.national) || {};
    var pv = (DATA && DATA.oil_retail && DATA.oil_retail.provinces) || {};
    function render() {
      var p = sel.value || "全国平均";
      var row = pv[p] || {};
      [["92", "fp92", "fd92"], ["95", "fp95", "fd95"], ["98", "fp98", "fd98"], ["0", "fp0", "fd0"]].forEach(function (t) {
        var k = t[0], pe = $("#" + t[1]), de = $("#" + t[2]);
        var v = row[k];
        if (pe) pe.textContent = v ? fmt(v) + " 元/升" : "—";
        if (de && v && nr[k]) {
          var dd = v - nr[k];
          var cls = dd > 0.005 ? "up" : dd < -0.005 ? "down" : "flat";
          de.innerHTML = '<span class="' + cls + '">' + (dd > 0 ? "+" : "") + fmt(dd) + "</span>";
        } else if (de) de.textContent = "—";
      });
    }
    sel.addEventListener("change", render);
    render();
  }
  function bindAlerts() {
    var box = $("#alertSymBox");
    if (box) box.addEventListener("click", function (e) {
      var p = e.target.closest(".sp"); if (!p) return;
      p.classList.toggle("on");
    });

    // 提醒类型切换(价格触发 / 涨跌幅触发)
    var atype = "price";
    var tbox = $("#alertTypeBox");
    if (tbox) tbox.addEventListener("click", function (e) {
      var a = e.target.closest("a[data-t]"); if (!a) return;
      atype = a.getAttribute("data-t");
      tbox.querySelectorAll("a").forEach(function (t) { t.classList.toggle("on", t === a); });
      var rp = $("#rowPrice"), rc = $("#rowPct");
      if (rp) rp.style.display = atype === "price" ? "" : "none";
      if (rc) rc.style.display = atype === "pct" ? "" : "none";
    });

    // 本地规则列表(localStorage)
    // 纯会员制：规则条数不设上限，由服务端爱发电会员名单鉴权
    var AFDIAN_LINK = "https://afdian.com/order/create?plan_id=b5f89634ff6b11f18db4525400c8052f&product_type=0&remark=&affiliate_code=";
    function myRules() {
      try { return JSON.parse(localStorage.getItem("alertRules") || "[]"); } catch (e) { return []; }
    }
    function saveRules(rs) { localStorage.setItem("alertRules", JSON.stringify(rs)); }
    function renderRules() {
      var lb = $("#ruleListBox"), cnt = $("#ruleCount");
      var rs = myRules();
      if (cnt) cnt.textContent = rs.length + " 条";
      if (!lb) return;
      if (!rs.length) { lb.innerHTML = '<div class="hint">暂无本地规则;提交订阅后此处展示,可随时删除。</div>'; return; }
      lb.innerHTML = rs.map(function (r, i) {
        var txt = r.type === "pct"
          ? (r.syms || []).join("/") + " · " + (r.dir === "up" ? "涨幅" : "跌幅") + " ≥ " + r.pct + "% · " + (r.mail || "")
          : (r.syms || []).join("/") + " · " + (r.dir === "above" ? "≥" : r.dir === "below" ? "≤" : "=") + " " + r.val + " · " + (r.mail || "");
        return '<div class="rule-item"><span style="flex:1">' + txt + '</span><button class="btn ghost" data-ri="' + i + '" style="padding:3px 10px;font-size:12px">删除</button></div>';
      }).join("");
      lb.querySelectorAll("[data-ri]").forEach(function (b) {
        b.addEventListener("click", function () {
          var rs2 = myRules(); rs2.splice(+(b.getAttribute("data-ri") || 0), 1); saveRules(rs2); renderRules();
        });
      });
      var q = $("#quotaChip");
      if (q) q.textContent = "已保存 " + rs.length + " 条 · 会员不限条数";
    }
    renderRules();

    // 爱发电开通：自动把接收邮箱带入订单备注，付款后 CI 自动开通会员
    document.addEventListener("click", function (e) {
      var a = e.target && e.target.closest && e.target.closest("[data-afdian]");
      if (!a) return;
      e.preventDefault();
      var inp = $("#mailAddr");
      if (!inp) { window.open(AFDIAN_LINK, "_blank", "noopener"); return; }
      var addr = (inp.value || "").trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(addr)) {
        alert("请先在「设置提醒规则」里填写接收邮箱，再开通会员（邮箱会自动带入订单）");
        var form = $("#alertForm");
        if (form && form.scrollIntoView) form.scrollIntoView({ behavior: "smooth" });
        setTimeout(function () { inp.focus(); }, 400);
        return;
      }
      var url = AFDIAN_LINK.replace(/([?&]remark=)[^&]*/, "$1" + encodeURIComponent(addr));
      window.open(url, "_blank", "noopener");
    });

    var ms = $("#mailSubmit");
    if (ms) ms.addEventListener("click", function () {
      var addr = ($("#mailAddr") || {}).value || "";
      var dirEl = $("#alertDir"), valEl = $("#alertVal");
      var dir = dirEl ? dirEl.value : "above", val = valEl ? valEl.value : "";
      var note = $("#mailNote");
      var syms = box ? $all(".sp.on", box).map(function (x) { return x.getAttribute("data-v"); }) : [];
      if (!syms.length) { alert("请至少选择一个品种"); return; }
      if (addr.indexOf("@") < 0 || addr.indexOf(".") < 0) { alert("请填写有效的接收邮箱"); return; }

      var rs = myRules();
      var boxMail = DATA && DATA.alert_mail;
      if (!boxMail) {
        if (note) note.innerHTML = '邮件订阅通道即将开放。';
        return;
      }

      var rule = { type: atype, syms: syms, mail: addr, ts: Date.now() };
      var dirTxt, subjectTail, bodyExtra;
      if (atype === "pct") {
        var pv = parseFloat(($("#pctVal") || {}).value || "0");
        if (!(pv > 0)) { alert("请填写涨跌幅阈值(如 2 表示 2%)"); return; }
        var pdir = ($("#pctDir") || {}).value || "up";
        rule.dir = pdir; rule.pct = pv;
        dirTxt = pdir === "up" ? "涨幅超过" : "跌幅超过";
        subjectTail = dirTxt + " " + pv + "%";
        bodyExtra = "触发类型:涨跌幅\n方向:" + dirTxt + "\n阈值:" + pv + "%\n";
        if (note) note.innerHTML = '已保存涨跌幅规则(本地)。请先在下方填写接收邮箱，再<a href="' + AFDIAN_LINK + '" data-afdian="1" target="_blank" rel="noopener" style="color:var(--gold-2)">开通会员</a>，邮箱会自动带入订单，付款后自动生效。';
      } else {
        if (!val) { alert("请先填写目标价格"); return; }
        rule.dir = dir; rule.val = val;
        dirTxt = dir === "above" ? "高于" : dir === "below" ? "低于" : "等于";
        subjectTail = dirTxt + " " + val;
        bodyExtra = "触发类型:价格\n方向:" + dirTxt + "\n目标价:" + val + "\n";
        if (note) note.innerHTML = '已保存规则(本地)。请点击发送完成订阅，并在爱发电开通会员；开通自动生效后触发时 30 分钟内邮件送达。';
      }

      saveRules(rs); renderRules();

      var body = "订阅类型:邮件价格提醒\n品种(" + syms.length + "):" + syms.join("、") +
        "\n" + bodyExtra +
        "接收邮箱:" + addr + "\n提交时间:" + new Date().toLocaleString();
      window.location.href = "mailto:" + boxMail + "?subject=" +
        encodeURIComponent("【金衡网】邮件提醒订阅 - " + syms.length + " 个品种 " + subjectTail) +
        "&body=" + encodeURIComponent(body);
      ms.textContent = "已提交 ✓";
      setTimeout(function () { ms.textContent = "提交订阅"; }, 2500);
    });
  }

  // ---------- CSV 导出(表格→带 BOM 的 CSV,Excel 直接打开) ----------
  function exportTableCsv(tableId, filename) {
    var tb = document.getElementById(tableId);
    if (!tb) return;
    var rows = [];
    tb.querySelectorAll("tr").forEach(function (tr) {
      var cells = [];
      tr.querySelectorAll("th,td").forEach(function (c) {
        var txt = (c.textContent || "").replace(/\s+/g, " ").trim().replace(/"/g, '""');
        cells.push('"' + txt + '"');
      });
      rows.push(cells.join(","));
    });
    var csv = "\ufeff" + rows.join("\r\n");
    var blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    URL.revokeObjectURL(a.href);
  }
  var ch = document.getElementById("csvHist");
  if (ch) ch.addEventListener("click", function () { exportTableCsv("histTable", "金衡网-沪金主力日线.csv"); });
  var cs = document.getElementById("csvSge");
  if (cs) cs.addEventListener("click", function () { exportTableCsv("sgeTable", "金衡网-SGE实时行情.csv"); });

  // ---------- 换算器:油价折算 + 外币⇄人民币 ----------
  function bindConverters() {
    var ocUsd = document.getElementById("ocUsd"), ocFx = document.getElementById("ocFx"), ocOut = document.getElementById("ocOut");
    function oc() {
      if (!ocOut) return;
      var u = parseFloat(ocUsd.value), f = parseFloat(ocFx.value);
      if (isFinite(u) && isFinite(f) && u > 0 && f > 0) {
        ocOut.innerHTML = fmt(u * f / 158.97) + '<span class="pu">元/升</span>';
      } else ocOut.innerHTML = '—<span class="pu">元/升</span>';
    }
    if (ocUsd) ocUsd.addEventListener("input", oc);
    if (ocFx) ocFx.addEventListener("input", oc);
    oc();

    // 交叉汇率:全部以兑人民币价(CNY 锚)交叉计算
    var fx = (window.DATA && window.DATA.fx) || [];
    var RATE = { CNY: 1 };
    fx.forEach(function (r) { RATE[r.code] = r.cny; });  // 1 单位外币 = r.cny 元
    var NAMES = { CNY: "人民币", USD: "美元", EUR: "欧元", JPY: "日元", HKD: "港币", GBP: "英镑", KRW: "韩元", AUD: "澳元", SGD: "新加坡元", CHF: "瑞士法郎", CAD: "加元", THB: "泰铢" };
    var JPY100 = { JPY: true, KRW: true };  // 100 口径币种
    var fcAmt = document.getElementById("fcAmt"), fcCur = document.getElementById("fcCur"), fcCur2 = document.getElementById("fcCur2"), fcOut = document.getElementById("fcOut"), fcRate = document.getElementById("fcRate");
    function fc() {
      if (!fcOut) return;
      var amt = parseFloat(fcAmt.value), from = fcCur.value, to = fcCur2.value;
      var rf = RATE[from], rt = RATE[to];
      if (!isFinite(amt) || !rf || !rt) { fcOut.textContent = "—"; fcRate.textContent = "汇率:—"; return; }
      var cny = (JPY100[from]) ? amt / 100 * rf : amt * rf;   // 先换成人民币
      var result = (JPY100[to]) ? cny * 100 / rt : cny / rt;  // 再换目标币
      fcOut.textContent = fmt(result) + " " + (NAMES[to] || to);
      var cross = (JPY100[to]) ? (rf / rt * 100) : (rf / rt);  // 1 from = ? to
      fcRate.textContent = "汇率:1 " + (NAMES[from] || from) + " = " + fmt(cross) + " " + (NAMES[to] || to) + "(经人民币中间价交叉计算)";
    }
    if (fcAmt) fcAmt.addEventListener("input", fc);
    if (fcCur) fcCur.addEventListener("change", fc);
    if (fcCur2) fcCur2.addEventListener("change", fc);
    fc();
  }

  function bindHeat() {
    var tabs = document.getElementById("heatTabs");
    if (!tabs) return;
    var HM = null;
    try { HM = (window.DATA && window.DATA.heat_multi) || []; } catch (e) { HM = []; }
    function cellHtml(x, pct) {
      var cls, lv, arrow;
      if (pct == null) return '<a class="heat flat"><span class="h-n">' + x.name + '</span><span class="h-v">—</span></a>';
      cls = pct > 0 ? "up" : pct < 0 ? "down" : "flat";
      var a = Math.abs(pct);
      lv = a >= 4 ? "lv4" : a >= 2 ? "lv3" : a >= 1 ? "lv2" : "lv1";
      arrow = pct > 0 ? "▲" : pct < 0 ? "▼" : "—";
      return '<a class="heat ' + cls + ' ' + lv + '"><span class="h-n">' + x.name + '</span><span class="h-v">' + arrow + ' ' + (pct > 0 ? "+" : "") + pct.toFixed(2) + '%</span></a>';
    }
    function renderMulti(p) {
      var box = document.getElementById("heatMultiBox");
      if (!box) return;
      var items = HM.filter(function (x) { return x["p" + p] != null; })
        .sort(function (a, b) { return (b["p" + p] || 0) - (a["p" + p] || 0); });
      box.innerHTML = items.map(function (x) { return cellHtml(x, x["p" + p]); }).join("");
    }
    tabs.addEventListener("click", function (e) {
      var a = e.target.closest("a[data-p]"); if (!a) return;
      var p = a.getAttribute("data-p");
      tabs.querySelectorAll("a").forEach(function (t) { t.classList.toggle("on", t === a); });
      var today = document.getElementById("heatToday"), multi = document.getElementById("heatMultiBox");
      if (p === "today") {
        if (today) today.style.display = "";
        if (multi) multi.style.display = "none";
      } else {
        renderMulti(+p);
        if (today) today.style.display = "none";
        if (multi) multi.style.display = "";
      }
      var note = document.getElementById("heatNote");
      if (note) note.textContent = p === "today"
        ? "口径:今日 = SGE 合约较今开(期货较昨结,现货/指数较昨收);格里数字为百分比。"
        : "口径:" + p + " 日 = 各品种以 " + p + " 个交易日前的收盘价为基准的累计涨跌(基于日线行情),红涨绿跌。";
    });
  }

  // ---------- 三大报价模块（金投网式,tab 切换品种 + 分时/日K 大图） ----------
  var QM_TAB = [0, 0, 0];
  var QM_MODE = [0, 0, 0]; // 0=分时/走势 1=日K 2=周K 3=月K
  var qCharts = {};
  var MA_PRESETS = [[5, 10, 20], [10, 20, 60], [20, 30, 60]];
  var maPresetIdx = +(localStorage.getItem("jc_maPreset") || 0);
  var QMI = {};
  function QM_CFG(m) { if (!QMI[m]) QMI[m] = { ind: "ma", sub: "macd", period: "d" }; return QMI[m]; }
  function maPeriods() { return MA_PRESETS[maPresetIdx]; }
  var FAVS = [];
  try { FAVS = JSON.parse(localStorage.getItem("jc_favs") || "[]"); } catch (e) { FAVS = []; }
  function saveFavs() { localStorage.setItem("jc_favs", JSON.stringify(FAVS)); }
  function isFav(code) { return FAVS.indexOf(code) >= 0; }
  function toggleFav(code) {
    var i = FAVS.indexOf(code);
    if (i >= 0) FAVS.splice(i, 1); else FAVS.push(code);
    saveFavs();
  }
    function _sv(id, txt) { var e = document.getElementById(id); if (e) e.textContent = txt; }
function _set(id, txt) { var el = $("#" + id); if (el) el.textContent = txt; }
  function _pick(items, sym) {
    return (items || []).filter(function (x) { return x.symbol === sym; })[0];
  }
  function _chgHtml(ch) {
    if (!ch) return '<span class="flat">—</span>';
    var arrow = ch.d > 0 ? "▲" : ch.d < 0 ? "▼" : "—";
    return '<span class="' + ch.cls + '">' + arrow + " " + fmt(Math.abs(ch.d)) +
      "  (" + (ch.pct >= 0 ? "+" : "") + fmt(ch.pct) + "%)</span>";
  }
  function qChartOpts(c) {
    return { responsive: true, maintainAspectRatio: false,
      animation: false,
      plugins: { legend: { display: false }, tooltip: { intersect: false, mode: "index" } },
      scales: {
        x: { ticks: { maxTicksLimit: 6, color: c.sub, font: { size: 9 }, maxRotation: 0 }, grid: { display: false } },
        y: { position: "right", ticks: { maxTicksLimit: 4, color: c.sub, font: { size: 9 } }, grid: { color: c.grid } }
      } };
  }
  function timeLabels(n) {
    var out = [], h = 9, m = 0;
    for (var i = 0; i < n; i++) {
      out.push((h < 10 ? "0" : "") + h + ":" + (m < 10 ? "0" : "") + m);
      m++;
      if (m >= 60) { m = 0; h++; }
      if (h === 11 && m >= 30) { h = 13; m = 30; }
      if (h > 15 || (h === 15 && m > 30)) { h = 9; m = 0; }
    }
    return out;
  }
  function drawQChart(id, labels, data, cls, avg) {
    var cv = $("#" + id); if (!cv || !data || data.length < 3) return false;
    if (typeof Chart === "undefined") return false;
    var c = themeColors();
    var line = cls === "up" ? "#d4380d" : cls === "down" ? "#129b63" : c.gold;
    if (qCharts[id]) { qCharts[id].destroy(); qCharts[id] = null; }
    var datasets = [{ data: data, borderColor: line, borderWidth: 1.6,
      pointRadius: 0, tension: .25, fill: true,
      backgroundColor: cls === "up" ? "rgba(212,56,13,.08)" : cls === "down" ? "rgba(18,155,99,.08)" : "rgba(184,134,11,.10)" }];
    if (avg) {
      var s = 0, av = [];
      for (var i = 0; i < data.length; i++) { s += data[i]; av.push(+(s / (i + 1)).toFixed(2)); }
      datasets.push({ data: av, borderColor: c.gold, borderWidth: 1, pointRadius: 0, tension: .2, fill: false, label: "均价" });
    }
    try {
      qCharts[id] = new Chart(cv, {
        type: "line",
        data: { labels: labels, datasets: datasets },
        options: qChartOpts(c) });
      return true;
    } catch (e) { return false; }
  }
  // 日K（candlestick + MA5/10/20 均线;插件缺失降级收盘折线）
  function maArr(closes, n) {
    var out = [];
    for (var i = 0; i < closes.length; i++) {
      if (i < n - 1) { out.push(null); continue; }
      var s = 0;
      for (var j = i - n + 1; j <= i; j++) s += closes[j];
      out.push(+(s / n).toFixed(2));
    }
    return out;
  }
  function ema(arr, n) {
    var k = 2 / (n + 1), out = [], prev;
    for (var i = 0; i < arr.length; i++) {
      prev = i ? prev : arr[0];
      prev = arr[i] * k + prev * (1 - k);
      out.push(+prev.toFixed(4));
    }
    return out;
  }
  function bollArr(closes, n, k) {
    var mid = [], up = [], low = [];
    for (var i = 0; i < closes.length; i++) {
      if (i < n - 1) { mid.push(null); up.push(null); low.push(null); continue; }
      var s = 0;
      for (var j = i - n + 1; j <= i; j++) s += closes[j];
      var m = s / n, v = 0;
      for (var j2 = i - n + 1; j2 <= i; j2++) v += (closes[j2] - m) * (closes[j2] - m);
      var sd = Math.sqrt(v / n);
      mid.push(+m.toFixed(2)); up.push(+(m + k * sd).toFixed(2)); low.push(+(m - k * sd).toFixed(2));
    }
    return { mid: mid, up: up, low: low };
  }
  function drawQK(id, kl, cls, cfg) {
    cfg = cfg || { ind: "ma", period: "d" };
    var periods = maPeriods();
    var cv = $("#" + id); if (!cv || !kl || kl.length < 3) return false;
    if (typeof Chart === "undefined") return false;
    var c = themeColors();
    if (qCharts[id]) { qCharts[id].destroy(); qCharts[id] = null; }
    var labels = kl.map(function (x) { return (x.d || "").slice(5); });
    var closes = kl.map(function (x) { return x.c; });
    var maLine = function (data, color, label) {
      // {x,y} 对象格式:y=null 合法跳过,避免混合 candlestick 时 null.x 崩溃(3.x 解析器行为)
      return { type: "line", label: label, data: data.map(function (v, i) { return { x: i + 1, y: v }; }),
        borderColor: color, borderWidth: 1.2, pointRadius: 0, tension: .3 };
    };
    var datasets = [
      { label: "K线", data: kl.map(function (x, i) {
          return { x: i + 1, o: x.o, h: x.h, l: x.l, c: x.c }; }),
        color: { up: "#d4380d", down: "#129b63", unchanged: "#999" } }
    ];
    var indName = "";
    if (cfg.ind === "boll") {
      var b = bollArr(closes, 20, 2);
      datasets.push(maLine(b.mid, "#f5a623", "BOLL中轨(20,2)"));
      datasets.push(maLine(b.up, "#4a90e2", "BOLL上轨"));
      datasets.push(maLine(b.low, "#4a90e2", "BOLL下轨"));
      indName = "BOLL(20,2)";
    } else if (cfg.ind === "ma") {
      var names = ["MA" + periods[0], "MA" + periods[1], "MA" + periods[2]];
      var cols = ["#f5a623", "#4a90e2", "#b07de8"];
      for (var mi = 0; mi < 3; mi++)
        datasets.push(maLine(maArr(closes, periods[mi]), cols[mi], names[mi]));
      indName = names.join("/");
    }
    try {
      qCharts[id] = new Chart(cv, {
        type: "candlestick",
        data: { labels: labels, datasets: datasets },
        options: { responsive: true, maintainAspectRatio: false, animation: false,
          plugins: { legend: { display: true, position: "top", labels: {
              color: c.sub, font: { size: 10 }, boxWidth: 14, boxHeight: 8 } },
            tooltip: { intersect: false, mode: "index",
              callbacks: { label: function (ctx) {
                if (ctx.dataset.type === "line") return ctx.dataset.label + " " + fmt(ctx.parsed.y);
                var v = (ctx.raw && ctx.raw.o != null) ? ctx.raw : null;
                return v ? ["开 " + fmt(v.o), "高 " + fmt(v.h), "低 " + fmt(v.l), "收 " + fmt(v.c)] : ""; } } } },
          scales: { x: { type: "category", ticks: { maxTicksLimit: 6, color: c.sub, font: { size: 9 }, maxRotation: 0 }, grid: { display: false } },
            y: { position: "right", ticks: { maxTicksLimit: 4, color: c.sub, font: { size: 9 } }, grid: { color: c.grid } } } }
      });
      return true;
    } catch (e) {
      console.error("drawQK FAIL", id, e.message);
      return drawQChart(id, labels, closes, cls);
    }
  }
  function resample(kl, mode) {
    if (mode === "d" || !kl || kl.length < 3) return kl;
    var groups = {}, order = [];
    for (var i = 0; i < kl.length; i++) {
      var d = kl[i].d || "";
      var key;
      if (mode === "m") key = d.slice(0, 7);
      else {
        var dt = new Date(d);
        if (isNaN(dt)) key = d.slice(0, 7);
        else {
          var onejan = new Date(dt.getFullYear(), 0, 1);
          var wk = Math.ceil((((dt - onejan) / 86400000) + onejan.getDay() + 1) / 7);
          key = d.slice(0, 4) + "-W" + (wk < 10 ? "0" + wk : wk);
        }
      }
      if (!groups[key]) { groups[key] = { d: d, o: kl[i].o, h: kl[i].h, l: kl[i].l, c: kl[i].c, v: kl[i].v || 0 }; order.push(key); }
      else {
        var g = groups[key];
        g.h = Math.max(g.h, kl[i].h); g.l = Math.min(g.l, kl[i].l);
        g.c = kl[i].c; g.d = d; g.v = (g.v || 0) + (kl[i].v || 0);
      }
    }
    return order.map(function (k) { return groups[k]; });
  }
  function renderQM(d) {
    var KL = (d.klines || {});
    // 模块1 贵金属:分时=SGE 序列;日K=沪金主力 AU0(白银 AG0,国际板金 XAU,COMEX=GC/SI)
    var INTL = ((d.extra || {}).intl) || [];
    function pickIntl(code) {
      return INTL.filter(function (x) { return x.code === code; })[0] || null;
    }
    var defs1 = [
      { n: "现货黄金 Au99.99", u: "元/克", it: _pick(d.items, "Au99.99"), kl: KL.AU0, src: "沪金主力 AU0" },
      { n: "黄金延期 Au(T+D)", u: "元/克", it: _pick(d.items, "Au(T+D)"), kl: KL.AU0, src: "沪金主力 AU0" },
      { n: "国际板金 iAu99.99", u: "元/克", it: _pick(d.items, "iAu99.99"), kl: KL.XAU, src: "伦敦金 XAU·美元/盎司" },
      { n: "现货白银 Ag99.99", u: "元/千克", it: _pick(d.items, "Ag99.99"), kl: KL.AG0, src: "沪银主力 AG0" },
      { n: "COMEX黄金 GC", u: "美元/盎司", px: pickIntl("hf_GC"), kl: KL.GC, src: "COMEX GC", klOnly: true },
      { n: "COMEX白银 SI", u: "美元/盎司", px: pickIntl("hf_SI"), kl: KL.SI, src: "COMEX SI", klOnly: true }
    ];
    var x = defs1[QM_TAB[0]] || defs1[0];
    _set("qm1Name", x.n); _set("qm1Unit", x.u);
    var px = x.px || null;
    _set("qm1Price", fmt(x.it ? x.it.last : (px ? px.last : x.v)));
    var ch1 = $("#qm1Chg"), sp1 = $("#qm1Spark");
    var ok1 = false, cls1 = "flat";
    if (x.it) {
      var ch = changeOf(x.it);
      cls1 = ch ? ch.cls : "flat";
      if (ch1) ch1.innerHTML = _chgHtml(ch);
    } else if (px) {
      var pch = chgPair(px.last, px.prev);
      cls1 = pch ? pch.cls : "flat";
      if (ch1) ch1.innerHTML = _chgHtml(pch);
    }
    var cfg1 = QM_CFG(0);
    if (QM_MODE[0] >= 1 || x.klOnly) {
      var kl1 = resample(x.kl, QM_MODE[0] === 1 ? "d" : QM_MODE[0] === 2 ? "w" : "m");
      ok1 = drawQK("qm1Chart", kl1, cls1, cfg1);
      if (ok1) _set("qm1Name", x.n + "  ·  " + (QM_MODE[0] === 1 ? "日K·" : QM_MODE[0] === 2 ? "周K·" : "月K·") + x.src);
      drawSub("qm1Sub", cfg1.sub, x.kl, cfg1);
    } else if (x.it) {
      ok1 = drawQChart("qm1Chart", timeLabels(x.it.series.length), x.it.series, cls1, true);
      hideSub("qm1SubBox");
    }
    syncTools("qm1Tools", cfg1, QM_MODE[0]);
    if (sp1) {
      var showSpark = !ok1 && x.it;
      sp1.style.display = showSpark ? "" : "none";
      if (showSpark) sp1.innerHTML = spark(x.it.series, cls1);
    }
    // 模块2 外汇牌价(无K线源,图区显示美元指数块)
    var defs2 = [["USD", "美元兑人民币 USD/CNY"], ["EUR", "欧元兑人民币 EUR/CNY"],
                 ["JPY", "日元兑人民币 JPY/CNY(100)"], ["HKD", "港币兑人民币 HKD/CNY"],
                 ["GBP", "英镑兑人民币 GBP/CNY"]];
    var def2 = defs2[QM_TAB[1]] || defs2[0];
    var fx = (d.fx || []).filter(function (r) { return r.code === def2[0]; })[0];
    _set("qm2Name", def2[1]);
    if (fx) {
      _set("qm2Price", fmt(fx.cny, 4));
      _set("qm2Unit", fx.unit === 100 ? "人民币/100外币" : "人民币");
      var ch2 = $("#qm2Chg");
      if (ch2) ch2.innerHTML = '<span class="flat">1 CNY = ' + fmt(fx.per_cny, 4) + " " + fx.code + "</span>";
    }
    var dxy = ((d.extra || {}).dxy) || null;
    var dE = $("#qm2Dxy"), cE = $("#qm2DxyChg"), hE = $("#qm2DxyH"), lE = $("#qm2DxyL");
    if (dxy && dE) {
      _set("qm2Dxy", fmt(dxy.last));
      var dch = chgPair(dxy.last, dxy.prev);
      if (cE) {
        cE.className = "fxchg " + (dch ? dch.cls : "flat");
        cE.textContent = dch ? (dch.d > 0 ? "▲ +" : "▼ ") + fmt(dch.pct) + "%" : "—";
      }
      _set("qm2DxyH", fmt(dxy.high)); _set("qm2DxyL", fmt(dxy.low));
    }
    var inv = $("#qm2Inv");
    if (inv && fx) inv.textContent = fmt(fx.per_cny, 4);
    // 模块3 能源与商品:走势=收盘折线;日K=真实 OHLC+均线
    var FUT = ((d.extra || {}).futures) || [];
    function pickFut(code) {
      return FUT.filter(function (x) { return x.code === code; })[0] || null;
    }
    var defs3 = [
      { key: "brent", n: "布伦特原油 OIL", kl: "OIL", ksrc: "布伦特连续", oil: true },
      { key: "wti", n: "WTI原油 CL", kl: "CL", ksrc: "WTI连续", oil: true },
      { key: "sc", n: "上海原油 SC", kl: "SC0", ksrc: "沪原油连续", oil: true },
      { key: "cu", n: "沪铜主力 CU", kl: "CU0", ksrc: "沪铜连续", fut: "nf_CU0" },
      { key: "al", n: "沪铝主力 AL", kl: "AL0", ksrc: "沪铝连续", fut: "nf_AL0" },
      { key: "zn", n: "沪锌主力 ZN", kl: "ZN0", ksrc: "沪锌连续", fut: "nf_ZN0" },
      { key: "ni", n: "沪镍主力 NI", kl: "NI0", ksrc: "沪镍连续", fut: "nf_NI0" },
      { key: "sn", n: "沪锡主力 SN", kl: "SN0", ksrc: "沪锡连续", fut: "nf_SN0" },
      { key: "rb", n: "螺纹钢主力 RB", kl: "RB0", ksrc: "螺纹钢连续", fut: "nf_RB0" },
      { key: "m", n: "豆粕主力 M", kl: "M0", ksrc: "豆粕连续", fut: "nf_M0" },
      { key: "i", n: "铁矿石主力 I", kl: "I0", ksrc: "铁矿石连续", fut: "nf_I0" },
      { key: "c", n: "玉米主力 C", kl: "C0", ksrc: "玉米连续", fut: "nf_C0" },
      { key: "cf", n: "棉花主力 CF", kl: "CF0", ksrc: "棉花连续", fut: "nf_CF0" }
    ];
    var def3 = defs3[QM_TAB[2]] || defs3[0];
    var o = def3.oil ? ((d.oil || {})[def3.key] || {}) : (pickFut(def3.fut) || {});
    if (!o.name) o.name = def3.n;
    var prev = o.prev_close || o.prev || o.prev_settle;
    _set("qm3Name", o.name || def3.n);
    _set("qm3Price", fmt(o.last));
    _set("qm3Unit", o.unit || "");
    var ch3 = $("#qm3Chg");
    var ocls = "flat";
    if (prev && o.last != null) {
      var pct = (o.last - prev) / prev * 100;
      ocls = pct > 0 ? "up" : pct < 0 ? "down" : "flat";
      var arrow = pct > 0 ? "▲" : pct < 0 ? "▼" : "—";
      if (ch3) ch3.innerHTML = '<span class="' + ocls + '">' + arrow + " " + fmt(Math.abs(o.last - prev)) +
        "  (" + fmt(Math.abs(pct)) + "%)</span>";
    } else if (ch3) {
      ch3.innerHTML = '<span class="flat">—</span>';
    }
    var kl3 = KL[def3.kl] || null;
    var ok3 = false;
    var cfg3 = QM_CFG(2);
    if (QM_MODE[2] >= 1) {
      var kl3r = resample(kl3, QM_MODE[2] === 1 ? "d" : QM_MODE[2] === 2 ? "w" : "m");
      ok3 = drawQK("qm3Chart", kl3r, ocls, cfg3);
      if (ok3) _set("qm3Name", (o.name || def3.n) + "  ·  " + (QM_MODE[2] === 1 ? "日K·" : QM_MODE[2] === 2 ? "周K·" : "月K·") + def3.ksrc);
      drawSub("qm3Sub", cfg3.sub, kl3, cfg3);
    } else if (kl3 && kl3.length > 3) {
      ok3 = drawQChart("qm3Chart", kl3.map(function (x) { return (x.d || "").slice(5); }), kl3.map(function (x) { return x.c; }), ocls);
      hideSub("qm3SubBox");
    }
    syncTools("qm3Tools", cfg3, QM_MODE[2]);
    var sp3 = $("#qm3Spark");
    if (sp3) {
      sp3.style.display = ok3 ? "none" : "";
      sp3.innerHTML = (!ok3 && o.date) ? '<span class="tq-sub">交易日 ' + esc(o.date) + "</span>" : "";
    }
  }
  function hideSub(id) { var b = $("#" + id); if (b) b.style.display = "none"; }
  function drawSub(boxId, type, kl, cfg) {
    var box = $("#" + boxId); if (!box) return;
    console.log("drawSub", boxId, "type=" + type, "kl=" + (kl ? kl.length : "null"));
    if (type === "none" || !kl || kl.length < 10 || typeof Chart === "undefined") { box.style.display = "none"; return; }
    box.style.display = "";
    var cid = boxId.replace("Box", "");
    var cv = $("#" + cid); if (!cv) return;
    var key = "sub_" + boxId;
    if (qCharts[key]) { qCharts[key].destroy(); qCharts[key] = null; }
    var c = themeColors();
    var closes = kl.map(function (x) { return x.c; });
    var labels = kl.map(function (x) { return (x.d || "").slice(5); });
    var ds = [];
    try {
      if (type === "macd") {
        var e12 = ema(closes, 12), e26 = ema(closes, 26);
        var dif = closes.map(function (_, i) { return +(e12[i] - e26[i]).toFixed(3); });
        var dea = ema(dif, 9);
        var hist = dif.map(function (v, i) { return +((v - dea[i]) * 2).toFixed(3); });
        var xy = function (arr) { return arr.map(function (v, i) { return { x: i + 1, y: v }; }); };
        ds = [
          { type: "bar", label: "MACD", data: xy(hist), backgroundColor: hist.map(function (v) { return v >= 0 ? "rgba(212,56,13,.6)" : "rgba(18,155,99,.6)"; }) },
          { type: "line", label: "DIF", data: xy(dif), borderColor: "#f5a623", borderWidth: 1, pointRadius: 0, tension: .3 },
          { type: "line", label: "DEA", data: xy(dea), borderColor: "#4a90e2", borderWidth: 1, pointRadius: 0, tension: .3 }
        ];
      } else if (type === "rsi") {
        var P = 14, gains = [], losses = [], rsiArr = [];
        for (var i = 1; i < closes.length; i++) {
          var diff = closes[i] - closes[i - 1];
          gains.push(Math.max(diff, 0));
          losses.push(Math.max(-diff, 0));
        }
        for (var i = 0; i < gains.length; i++) {
          if (i < P - 1) { rsiArr.push(null); continue; }
          var ag = 0, al = 0;
          for (var j = i - P + 1; j <= i; j++) { ag += gains[j]; al += losses[j]; }
          ag /= P; al /= P;
          var r = al === 0 ? 100 : 100 - 100 / (1 + ag / al);
          rsiArr.push(+r.toFixed(2));
        }
        rsiArr.unshift(null);  // 对齐 closes[0]
        var xy3 = function (arr) { return arr.map(function (v, i) { return { x: i + 1, y: v }; }); };
        ds = [
          { type: "line", label: "RSI(14)", data: xy3(rsiArr), borderColor: "#b8860b", borderWidth: 1.6, pointRadius: 0, tension: .3 }
        ];
      } else {
        var n = 9, kv = [], hv = [], lv2 = [];
        for (var i = 0; i < closes.length; i++) {
          if (i < n - 1) { kv.push(null); hv.push(null); lv2.push(null); continue; }
          var hh = -Infinity, ll = Infinity;
          for (var j = i - n + 1; j <= i; j++) { hh = Math.max(hh, kl[j].h); ll = Math.min(ll, kl[j].l); }
          var rsv = hh === ll ? 50 : (closes[i] - ll) / (hh - ll) * 100;
          var K = kv[i - 1] == null ? 50 : kv[i - 1];
          var D = hv[i - 1] == null ? 50 : hv[i - 1];
          K = (2 * K + rsv) / 3; D = (2 * D + K) / 3;
          kv.push(+K.toFixed(2)); hv.push(+D.toFixed(2)); lv2.push(+(3 * K - 2 * D).toFixed(2));
        }
        var xy2 = function (arr) { return arr.map(function (v, i) { return { x: i + 1, y: v }; }); };
        ds = [
          { type: "line", label: "K", data: xy2(kv), borderColor: "#f5a623", borderWidth: 1, pointRadius: 0, tension: .3 },
          { type: "line", label: "D", data: xy2(hv), borderColor: "#4a90e2", borderWidth: 1, pointRadius: 0, tension: .3 },
          { type: "line", label: "J", data: xy2(lv2), borderColor: "#b07de8", borderWidth: 1, pointRadius: 0, tension: .3 }
        ];
      }
      qCharts[key] = new Chart(cv, {
        type: "line",
        data: { labels: labels, datasets: ds },
        options: { responsive: true, maintainAspectRatio: false, animation: false,
          plugins: { legend: { display: true, position: "top", labels: { color: c.sub, font: { size: 9 }, boxWidth: 10 } } },
          scales: { x: { display: false }, y: { position: "right", ticks: { maxTicksLimit: 3, color: c.sub, font: { size: 8 } }, grid: { color: c.grid } } } }
      });
    } catch (e) { console.error("drawSub FAIL", boxId, e.message); box.style.display = "none"; }
  }
  function syncTools(boxId, cfg, mode) {
    var box = $("#" + boxId); if (!box) return;
    box.querySelectorAll('.tt-g[data-g="ind"] a').forEach(function (a) {
      a.classList.toggle("on", a.getAttribute("data-ind") === cfg.ind);
    });
    box.querySelectorAll('.tt-g[data-g="sub"] a').forEach(function (a) {
      a.classList.toggle("on", a.getAttribute("data-sub") === cfg.sub);
    });
    box.querySelectorAll('.tt-g[data-g="period"] a').forEach(function (a) {
      a.classList.toggle("on", a.getAttribute("data-p") === (mode === 1 ? "d" : mode === 2 ? "w" : mode === 3 ? "m" : "d"));
    });
  }
  function openFS(modId, chartId, title) {
    var ov = $("#fsOverlay");
    if (!ov) {
      ov = document.createElement("div");
      ov.id = "fsOverlay";
      ov.innerHTML = '<div class="fs-h"><b></b><a>✕ 关闭 (Esc)</a></div><div class="fs-body"><canvas id="fsCanvas"></canvas></div>';
      document.body.appendChild(ov);
      ov.addEventListener("click", function (e) {
        if (e.target === ov || e.target.closest(".fs-h a")) closeFS();
      });
      document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeFS(); });
    }
    ov.querySelector(".fs-h b").textContent = title;
    ov.classList.add("open");
    var inst = qCharts[chartId];
    if (!inst || typeof Chart === "undefined") return;
    var cfgFs = JSON.parse(JSON.stringify(inst.config));
    cfgFs.options = cfgFs.options || {};
    cfgFs.options.responsive = true; cfgFs.options.maintainAspectRatio = false;
    if (qCharts.fs) { qCharts.fs.destroy(); qCharts.fs = null; }
    qCharts.fs = new Chart($("#fsCanvas"), cfgFs);
  }
  function closeFS() {
    var ov = $("#fsOverlay");
    if (ov) { ov.classList.remove("open"); if (qCharts.fs) { qCharts.fs.destroy(); qCharts.fs = null; } }
  }
  function bindQM() {
    [["qm1", 0], ["qm2", 1], ["qm3", 2]].forEach(function (p) {
      var box = $("#" + p[0]); if (!box) return;
      box.addEventListener("click", function (e) {
        var a = e.target.closest(".tq-tabs a"); if (!a) return;
        var mi = a.getAttribute("data-m");
        if (mi != null) {
          QM_MODE[p[1]] = +mi;
          box.querySelectorAll(".tq-mode a").forEach(function (t) {
            t.classList.toggle("on", +t.getAttribute("data-m") === +mi);
          });
        } else {
          var idx = +a.getAttribute("data-i");
          QM_TAB[p[1]] = idx;
          box.querySelectorAll(".tq-tabs a[data-i]").forEach(function (t) {
            t.classList.toggle("on", +t.getAttribute("data-i") === idx);
          });
        }
        renderQM(DATA);
      });
      var tools = $("#" + p[0] + "Tools");
      if (tools) tools.addEventListener("click", function (e) {
        var a = e.target.closest("a"); if (!a) return;
        var cfg = QM_CFG(p[1]);
        var ind = a.getAttribute("data-ind");
        var sub = a.getAttribute("data-sub");
        var pd = a.getAttribute("data-p");
        if (ind) { cfg.ind = ind; }
        else if (sub) { cfg.sub = (cfg.sub === sub ? "none" : sub); }
        else if (pd) { QM_MODE[p[1]] = pd === "d" ? 1 : pd === "w" ? 2 : 3; }
        else if (a.getAttribute("data-act") === "fs") {
          var names = { qm1: "贵金属行情", qm3: "能源与商品行情" };
          openFS(p[0], p[1] === 0 ? "qm1Chart" : "qm3Chart", names[p[0]] || "行情图");
          return;
        }
        syncTools(p[0] + "Tools", cfg, QM_MODE[p[1]]);
        renderQM(DATA);
      });
    });
    ["qm1Tools", "qm3Tools"].forEach(function (tid) {
      var t = $("#" + tid); if (!t) return;
      t.addEventListener("dblclick", function (e) {
        if (!e.target.closest('.tt-g[data-g="ind"] a[data-ind="ma"]')) return;
        maPresetIdx = (maPresetIdx + 1) % MA_PRESETS.length;
        localStorage.setItem("jc_maPreset", maPresetIdx);
        renderQM(DATA);
      });
    });
  }
  // ---------- 主题 ----------
  function bindTheme() {
    // 主题初始化与按钮交互由 common.js 统一处理；这里只负责主题变化时重绘图表配色
    window.addEventListener("themechange", function () {
      if (typeof Chart !== "undefined") renderCharts(DATA);
    });
  }

  // ---------- 数据刷新 ----------
  function renderDeriv(d) {
    var intl = d.intl || {};
    var xau = intl.xau_usd, xag = (intl.metals || {}).silver || {}, xpt = (intl.metals || {}).platinum || {};
    var oil = ((d.oil || {}).brent || {}).last;
    var g1 = $("#drGoldSilver"), g2 = $("#drGoldOil"), g3 = $("#drGoldPlat");
    if (g1 && xau && xag.intl_usd) g1.textContent = fmt(xau / xag.intl_usd, 1);
    if (g2 && xau && oil) g2.textContent = fmt(xau / oil, 1);
    if (g3 && xau && xpt.intl_usd) g3.textContent = fmt(xau / xpt.intl_usd, 1);
  }
  function renderAll(d) {
    DATA = d;
    $all("[data-skel]").forEach(function (s) { s.remove(); });  // 骨架先行移除:渲染异常也不留遮罩
    try {
      renderOverview(d);
      renderQM(d);
      renderDeriv(d);
      renderTable(d);
      renderMetals(d);
      renderEnergy(d);
      renderFx(d);
      renderPhysical(d);
      renderCharts(d);
    } catch (e) { console.error("renderAll 异常(已容错)", e); }
  }

  function loadData() {
    fetch("./data.json", { cache: "no-store" })
      .then(function (r) { return r.json(); })
      .then(function (d) { renderAll(d); })
      .catch(function () { renderAll(DATA); });
  }

  // ---------- 对比图品种多选 ----------
  function bindCmpPicker() {
    var cb = document.getElementById("cmpBox");
    if (!cb) return;
    cb.addEventListener("click", function (e) {
      var p = e.target.closest(".sp"); if (!p) return;
      p.classList.toggle("on");
      if (!cb.querySelector(".sp.on")) p.classList.add("on");  // 至少保留 1 个
      renderAll(window.DATA || DATA);
    });
  }

  // ---------- 全站品种快搜 ----------
  var SEARCH_INDEX = [
    // SGE 合约 → #quotes
    { n: "黄金 Au99.99", mod: "quotes", page: "quote-au9999.html" }, { n: "黄金延期 Au(T+D)", page: "quote-autd.html" },
    { n: "白银 Ag99.99", page: "quote-ag9999.html" }, { n: "白银延期 Ag(T+D)", page: "quote-agtd.html" },
    { n: "铂金 Pt99.95", page: "quote-pt9995.html" }, { n: "钯金 Pd99.95", mod: "quotes" },
    { n: "金 99.95", mod: "quotes" }, { n: "金 100g", mod: "quotes" }, { n: "国际板金 iAu99.99", mod: "quotes" },
    // 期货主力 → 能源与商品模块(切换 tab)
    { n: "沪铜主力", page: "quote-cu0.html" }, { n: "沪铝主力", page: "quote-al0.html" },
    { n: "沪锌主力", page: "quote-zn0.html" }, { n: "沪镍主力", page: "quote-ni0.html" },
    { n: "沪锡主力", page: "quote-sn0.html" }, { n: "螺纹钢主力", page: "quote-rb0.html" },
    { n: "豆粕主力", page: "quote-m0.html" }, { n: "铁矿石主力", page: "quote-i0.html" },
    { n: "玉米主力", page: "quote-c0.html" }, { n: "棉花主力", page: "quote-cf0.html" },
    { n: "布伦特原油", page: "quote-brent.html" }, { n: "WTI 原油", page: "quote-wti.html" },
    { n: "上海原油 SC", page: "quote-sc0.html" },
    // 板块/页面
    { n: "实物金价", mod: "physical" }, { n: "品牌金饰", mod: "brands" },
    { n: "标准金条", mod: "brands" }, { n: "汽柴油", mod: "fuel" },
    { n: "人民币汇率", mod: "fx" }, { n: "价格提醒", mod: "alerts" },
    { n: "模拟交易盘", mod: "sim" }, { n: "工具计算", mod: "tools" },
    { n: "涨跌热力图", mod: "heat" }, { n: "溢价对照", mod: "premium" },
    { n: "数据中心", mod: "data", page: "data.html" }, { n: "财经日历", mod: "fomc", page: "calendar.html" },
    { n: "金融快讯", mod: "live", page: "news.html" }, { n: "投资学院", mod: "articles", page: "academy.html" },
  ];
  function bindSiteSearch() {
    var inp = document.getElementById("siteSearch"), sug = document.getElementById("searchSug");
    if (!inp || !sug) return;
    inp.addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        var first = sug.querySelector("a[data-i]");
        if (first && sug.style.display !== "none") first.click();
      }
    });
    inp.addEventListener("input", function () {
      var q = (inp.value || "").trim().toLowerCase();
      if (!q) { sug.style.display = "none"; return; }
      var hits = SEARCH_INDEX.filter(function (x) {
        return x.n.toLowerCase().indexOf(q) >= 0;
      }).slice(0, 8);
      if (!hits.length) { sug.innerHTML = '<a>无匹配结果</a>'; sug.style.display = ""; return; }
      sug.innerHTML = hits.map(function (h, i) {
        var modName = { quotes: "实时行情", energy: "能源与商品", physical: "实物金价", brands: "标准金条",
          fuel: "汽柴油", fx: "人民币汇率", alerts: "价格提醒", sim: "模拟交易盘", tools: "工具计算",
          heat: "涨跌热力图", premium: "溢价对照", data: "数据中心", fomc: "财经日历", live: "金融快讯", articles: "投资学院" }[h.mod] || "";
        return '<a data-i="' + i + '"><span>' + h.n + '</span><span class="s-mod">' + modName + '</span></a>';
      }).join("");
      sug.style.display = "";
      sug.querySelectorAll("a[data-i]").forEach(function (a) {
        a.addEventListener("click", function () {
          var h = hits[+a.getAttribute("data-i")];
          sug.style.display = "none"; inp.value = "";
          if (h.page) { location.href = "./" + h.page; return; }
          document.getElementById(h.mod).scrollIntoView({ behavior: "smooth" });
          if (h.tab != null) {
            var tab = document.querySelector('#qm3 .tq-tabs a[data-i="' + h.tab + '"]');
            if (tab) tab.click();
          }
        });
      });
    });
    document.addEventListener("click", function (e) {
      if (!e.target.closest(".sh-box")) sug.style.display = "none";
    });
  }

  // ---------- AI 日报渲染 ----------
  function bindDailyReport() {
    var dr = (window.DATA && window.DATA.daily_report) || {};
    var sec = document.getElementById("dailyReport");
    if (!dr.body) { if (sec) sec.style.display = "none"; return; }
    if (sec) sec.style.display = "";
    var b = document.getElementById("drBody");
    if (b) b.textContent = dr.body;
    var dt = document.getElementById("drDate");
    if (dt) dt.textContent = dr.date || "";
    var mt = document.getElementById("drMeta");
    if (mt) mt.textContent = "生成时间 " + (dr.generated_at || "") + " · 每日随数据管道自动更新";
  }

  // ---------- 模拟交易盘(localStorage 虚拟账户) ----------
  var SIM_KEY = "simAccount_v1";
  function simLoad() {
    try { return JSON.parse(localStorage.getItem(SIM_KEY)) || { cash: 1000000, lots: [] }; }
    catch (e) { return { cash: 1000000, lots: [] }; }
  }
  function simSave(a) { localStorage.setItem(SIM_KEY, JSON.stringify(a)); }
  function simPrice() { return (window.DATA && window.DATA.primary && window.DATA.primary.last) || null; }
  function simRender() {
    var a = simLoad();
    var base = simPrice();
    var cashEl = document.getElementById("simCash");
    if (cashEl) cashEl.innerHTML = fmt(a.cash) + '<span style="font-size:12px"> 元</span>';
    var holdVal = 0, cost = 0;
    (a.lots || []).forEach(function (l) { holdVal += l.g * base; cost += l.g * l.price; });
    var hv = document.getElementById("simHoldVal");
    if (hv) hv.innerHTML = fmt(holdVal) + '<span style="font-size:12px"> 元</span>';
    var pnlEl = document.getElementById("simPnl");
    if (pnlEl) {
      var pnl = holdVal - cost;
      pnlEl.innerHTML = '<span class="' + (pnl >= 0 ? "up" : "down") + '">' + (pnl >= 0 ? "+" : "") + fmt(pnl) + ' 元</span>';
    }
    var rows = document.getElementById("simRows");
    if (rows) {
      if (!(a.lots || []).length) {
        rows.innerHTML = '<tr><td colspan="5" style="color:var(--sub)">暂无持仓</td></tr>';
      } else {
        rows.innerHTML = a.lots.map(function (l) {
          var cur = l.g * base, c = l.g * l.price, pl = cur - c;
          return "<tr><td>" + l.time + "</td><td class=\"num\">" + l.g + "g</td><td class=\"num\">" + fmt(l.price) + "</td><td class=\"num\">" + fmt(base) + "</td><td class=\"num " + (pl >= 0 ? "up" : "down") + "\">" + (pl >= 0 ? "+" : "") + fmt(pl) + "</td></tr>";
        }).join("");
      }
    }
  }
  function bindSim() {
    var go = document.getElementById("simGo");
    if (go) go.addEventListener("click", function () {
      var a = simLoad();
      var dir = (document.getElementById("simDir") || {}).value;
      var g = parseFloat((document.getElementById("simG") || {}).value || "0");
      var base = simPrice();
      if (!(g > 0)) { alert("请输入克重"); return; }
      if (base == null) { alert("行情尚未加载"); return; }
      if (dir === "buy") {
        var cost = g * (base + 70);
        if (cost > a.cash) { alert("虚拟现金不足(需 " + fmt(cost) + " 元)"); return; }
        a.cash -= cost;
        a.lots.push({ time: new Date().toLocaleString(), g: g, price: base + 70 });
      } else {
        var totalG = (a.lots || []).reduce(function (s, l) { return s + l.g; }, 0);
        if (g > totalG) { alert("持仓仅 " + totalG + "g"); return; }
        var remain = g;
        a.lots = a.lots.filter(function (l) {
          if (remain <= 0) return true;
          var take = Math.min(l.g, remain);
          l.g -= take; remain -= take;
          return l.g > 0;
        });
        a.cash += g * (base - 15);
      }
      simSave(a); simRender();
    });
    var rs = document.getElementById("simReset");
    if (rs) rs.addEventListener("click", function () {
      if (confirm("重置模拟账户为初始 100 万?")) { localStorage.removeItem(SIM_KEY); simRender(); }
    });
    simRender();
  }
  // ---------- 启动 ----------
  // ---------- 图表 PNG 分享(带品牌水印) ----------
  function shareChart(canvasId) {
    var src = document.getElementById(canvasId);
    if (!src || !src.chart) src = Chart.getChart(document.getElementById(canvasId));
    var inst = (typeof Chart !== "undefined") && Chart.getChart(document.getElementById(canvasId));
    if (!inst) { alert("图表尚未渲染"); return; }
    var tmp = document.createElement("canvas");
    tmp.width = src.width || 900; tmp.height = (src.height || 420) + 44;
    var ctx = tmp.getContext("2d");
    ctx.fillStyle = "#1a1f2b"; ctx.fillRect(0, 0, tmp.width, tmp.height);
    try { ctx.drawImage(src, 0, 44, tmp.width, tmp.height - 44); } catch (e) {}
    ctx.fillStyle = "#b8860b"; ctx.font = "bold 16px sans-serif";
    ctx.fillText("金衡网 · 贵金属行情门户", 16, 26);
    ctx.fillStyle = "#8895a8"; ctx.font = "12px sans-serif";
    var dt = new Date().toLocaleString();
    ctx.fillText(dt, tmp.width - 150, 26);
    var a = document.createElement("a");
    a.download = "金衡网-" + canvasId + "-" + Date.now() + ".png";
    a.href = tmp.toDataURL("image/png");
    a.click();
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-share]");
    if (b) { e.preventDefault(); shareChart(b.getAttribute("data-share")); }
  });

  document.addEventListener("DOMContentLoaded", function () {
    bindTheme();
    bindAlerts();
    bindPhysical();
    bindTools();
    bindQM();
    bindFuel();
    bindHeat();
    bindConverters();
    renderAll(DATA);
    bindSiteSearch();
    bindDailyReport();
    bindSim();
    bindCmpPicker();
    setInterval(simRender, 60000);
    loadData();                 // 拉取最新 baked 数据
    setInterval(loadData, 60000); // 每 60s 检查一次（新构建发布即更新）
  });
})();
