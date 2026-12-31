#!/usr/bin/env python3
"""
SGE (上海黄金交易所) + 国际贵金属 + 汇率 抓取器 —— 零依赖（仅 Python 标准库）。

数据源：
  - 上海黄金交易所官方行情：GET https://www.sge.com.cn/graph/quotations?instid=<合约>
  - 国际现货报价（gold-api.com）：XAU 黄金 / XAG 白银 / XPT 铂金
  - 美元兑人民币 USD/CNY：GET https://open.er-api.com/v6/latest/USD

产出 data.json，包含：
  - items[]      SGE 各合约（现货 + 延期 + 100g，最新/今开/最高/最低/单位/分时序列）
  - primary      主力合约（Au99.99）分时
  - intl{}       汇率 + 黄金/白银/铂金各自的国际报价、人民币折算价与国内溢价
                 （顶层 xau_usd / usd_cny / intl_cny_per_g / premium_pct 为黄金兼容字段）

特性：
  - 请求间退避，避免触发反爬 403
  - 各上游独立容错：任一失败回退到种子/上次缓存，保证整站不空白
  - 对返回 -2.0（无报价/非交易日）的合约自动跳过

仅做「行情展示」，不提供任何投资建议。
"""
import urllib.request
import urllib.parse
import urllib.error
import json
import re
import time
import os
import sys
import datetime

SGE_BASE = "https://www.sge.com.cn/graph/quotations"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Referer": "https://www.sge.com.cn/sjzx/mrhq",
    "Accept": "application/json, text/plain, */*",
}

# (中文品种, 合约代码, 计价单位) —— 现货 → 100g/延期 → 白银 → 铂钯
SYMBOLS = [
    ("黄金",       "Au99.99",  "元/克"),
    ("黄金",       "Au99.95",  "元/克"),
    ("黄金100g",   "Au100g",   "元/克"),
    ("国际板金",   "iAu99.99", "元/克"),
    ("黄金延期",   "Au(T+D)",  "元/克"),
    ("迷你金延期", "mAu(T+D)", "元/克"),
    ("白银",       "Ag99.99",  "元/千克"),
    ("白银延期",   "Ag(T+D)",  "元/千克"),
    ("铂金",       "Pt99.95",  "元/克"),
    ("钯金",       "Pd99.95",  "元/克"),
]
PRIMARY = "Au99.99"

# 国际贵金属上游（gold-api.com）
METAL_API = "https://api.gold-api.com/price/{sym}"
FX_URL = "https://open.er-api.com/v6/latest/USD"

# 能源上游（新浪财经，国内可达）
SINA_DAILY = ("https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_S="
              "/GlobalFuturesService.getGlobalFuturesDailyKLine?symbol={sym}")
SINA_HQ = "https://hq.sinajs.cn/list=nf_{code}"
SINA_HEADERS = {
    "User-Agent": HEADERS["User-Agent"],
    "Referer": "https://finance.sina.com.cn/",
    "Accept": "*/*",
}

# 汇率表币种（code, 名称, 展示单位倍数）
FX_SYMBOLS = [
    ("USD", "美元", 1), ("EUR", "欧元", 1), ("JPY", "日元", 100), ("GBP", "英镑", 1),
    ("HKD", "港币", 1), ("KRW", "韩元", 100), ("AUD", "澳元", 1), ("SGD", "新加坡元", 1),
    ("CHF", "瑞士法郎", 1), ("CAD", "加元", 1), ("THB", "泰铢", 100),
]

# 能源种子兜底（2026-11-11 实测）
OIL_SEED = {
    "brent": {"close": 92.47, "prev": 91.96},
    "wti": {"close": 86.66, "prev": 86.43},
    "sc": {"last": 594.3, "prev_settle": 599.3},
}

# 种子兜底（真实采集参考值，仅展示占位；2026-11-11 实测）
SEED = {
    "xau_usd": 4048.0, "xag_usd": 51.67, "xpt_usd": 1559.0, "xpd_usd": 1056.0, "usd_cny": 6.6878,
    "items": {
        "Au99.99": 883.0, "Au99.95": 881.0, "iAu99.99": 884.01,
        "Ag99.99": 12760.0, "Pt99.95": 389.59, "Pd99.95": 280.0,
    },
}

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "data.json")
GRAMS_PER_OZ = 31.1034768  # 1 金衡盎司 = 31.1034768 克


def _get_json(url, timeout=15, headers=None):
    req = urllib.request.Request(url, headers=headers or HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        if r.status != 200:
            raise RuntimeError(f"HTTP {r.status}")
        return json.loads(r.read().decode("utf-8"))


def _fetch_sge(symbol, timeout=15):
    url = f"{SGE_BASE}?instid={urllib.parse.quote(symbol)}"
    return _get_json(url, timeout=timeout)


def _clean_floats(seq):
    out = []
    for x in seq or []:
        if x in (None, "", "-2.0", -2.0):
            continue
        try:
            out.append(float(x))
        except (TypeError, ValueError):
            continue
    return out


def _items_to_pool(prev):
    """把一份 data.json 的 items 转成 {symbol: item} 兜底池,只收有有效 last 的合约。"""
    pool = {}
    for x in (prev.get("items") or []):
        if x.get("symbol") and isinstance(x.get("last"), (int, float)) and x.get("last") > 0:
            pool[x["symbol"]] = x
    return pool


def _load_prev_items():
    """读兜底池:本地 CACHE 优先,服务器线上 data.json 补充(双源,取并集)。
    理由:本地缓存可能陈旧不全(如只剩 7 个合约),而服务器线上是完整权威数据;
    任一来源不可用不影响另一来源,读不到就返回已收集到的,绝不编造数据。
    """
    pool = {}
    # 来源1:本地上一轮 data.json
    try:
        with open(CACHE, encoding="utf-8") as f:
            pool = _items_to_pool(json.load(f))
    except Exception:
        pass
    # 来源2:服务器线上 data.json(补本地缺失的合约)
    try:
        url = "http://82.156.213.143:8080/data.json?t=" + str(int(time.time()))
        online = _get_json(url, timeout=8)
        for sym, item in _items_to_pool(online).items():
            pool.setdefault(sym, item)   # 本地已有则优先,线上补缺
    except Exception as e:
        print(f"[warn] 线上兜底池读取失败(不影响本地缓存兜底): {str(e)[:80]}", file=sys.stderr)
    return pool


def _stale_entry(label, sym, unit, prev):
    """上一轮合约值升级为本轮占位条目:保留全部历史字段,打 stale 标记。
    页面照常渲染,但前端/巡检可识别这是沿用值而非本轮实时报价。
    """
    e = dict(prev)  # 浅拷贝,避免改动缓存原对象
    e["label"] = label
    e["symbol"] = sym
    e["unit"] = unit
    e["stale"] = True
    e["stale_from"] = prev.get("update") or prev.get("time") or prev.get("generated_at") or "上次缓存"
    e["update"] = (prev.get("update") or "上次缓存") + "（沿用，非本轮）"
    return e


def fetch_sge_all():
    results = []
    by_symbol = {}
    primary = None
    prev_pool = _load_prev_items()   # 缓存兜底池
    stale_used = []
    for label, sym, unit in SYMBOLS:
        try:
            d = _fetch_sge(sym)
            series = _clean_floats(d.get("data"))
            if not series:
                # 上游返回空(非交易时段/无成交):沿用上轮有效值,不再丢弃合约
                if sym in prev_pool:
                    entry = _stale_entry(label, sym, unit, prev_pool[sym])
                    results.append(entry)
                    by_symbol[sym] = entry
                    stale_used.append(sym)
                    print(f"[warn] SGE {sym} 本轮无报价，沿用上次值（{entry['last']}）", file=sys.stderr)
                else:
                    print(f"[warn] SGE {sym} 本轮无报价且无历史缓存，跳过", file=sys.stderr)
                time.sleep(1.2)
                continue
            entry = {
                "label": label, "symbol": sym, "unit": unit,
                "last": series[-1], "open": series[0],
                "min": float(d["min"]) if d.get("min") not in (None, "") else min(series),
                "max": float(d["max"]) if d.get("max") not in (None, "") else max(series),
                "update": d.get("delaystr") or d.get("now") or "",
                "time": d.get("times") or [],
                "series": series,
            }
            results.append(entry)
            by_symbol[sym] = entry
            if sym == PRIMARY:
                primary = {"times": d.get("times") or [], "series": series,
                           "update": entry["update"], "symbol": sym}
        except Exception as e:
            # 网络/解析异常:同样沿用上轮有效值
            if sym in prev_pool:
                entry = _stale_entry(label, sym, unit, prev_pool[sym])
                results.append(entry)
                by_symbol[sym] = entry
                stale_used.append(sym)
                print(f"[warn] SGE {sym} 抓取失败({e})，沿用上次值（{entry['last']}）", file=sys.stderr)
            else:
                print(f"[warn] SGE {sym} 抓取失败且无历史缓存: {e}", file=sys.stderr)
        time.sleep(1.2)
    if stale_used:
        print(f"[info] 沿用缓存合约: {', '.join(stale_used)}（{len(stale_used)} 个）", file=sys.stderr)
    return results, primary, by_symbol


def _fetch_metal(sym):
    """gold-api.com 单金属报价（美元/金衡盎司）。失败返回 None。"""
    try:
        j = _get_json(METAL_API.format(sym=sym), timeout=15,
                      headers={"User-Agent": HEADERS["User-Agent"]})
        if isinstance(j, dict) and j.get("price"):
            return float(j["price"])
    except Exception as e:
        print(f"[warn] 国际 {sym} 抓取失败: {e}", file=sys.stderr)
    return None


def _fetch_fx():
    """返回 (usd_cny, 全币种 rates)；失败回退种子。"""
    try:
        j = _get_json(FX_URL, timeout=15)
        if isinstance(j, dict) and j.get("result") == "success":
            return float(j["rates"]["CNY"]), j.get("rates") or {}
    except Exception as e:
        print(f"[warn] USD/CNY 抓取失败: {e}", file=sys.stderr)
    return SEED["usd_cny"], {}


def _get_text(url, timeout=15, headers=None, encoding="utf-8"):
    req = urllib.request.Request(url, headers=headers or HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode(encoding, errors="replace")


def _sina_daily(sym):
    raw = _get_text(SINA_DAILY.format(sym=sym), headers=SINA_HEADERS)
    i, j = raw.find("("), raw.rfind(")")
    arr = json.loads(raw[i + 1:j])
    if not isinstance(arr, list) or not arr:
        raise RuntimeError("空K线")
    return arr


def fetch_brands_real():
    """抓取各品牌今日实价(金价查询网聚合,来源为各品牌官网挂牌价)。失败返回 None,降级用估算。"""
    def _parse(url):
        try:
            h = _get_text(url)
        except Exception:
            return None
        rows = re.findall(r"<tr[^>]*>([\s\S]*?)</tr>", h)
        brands, date, gold_price = [], "", None
        for r in rows:
            cells = [c.strip() for c in re.findall(r"<t[dh][^>]*>([^<]*)</t[dh]>", r) if c.strip()]
            if not cells:
                continue
            # 新版表(2026-12-25 起): 品牌 | 品种(黄金饰品) | 今日价格 | 较昨日涨跌 | 更新日期
            if len(cells) >= 5 and ("饰品" in cells[1] or "黄金" in cells[1]) and "元/克" in cells[2]:
                m = re.search(r"(\d+(?:\.\d+)?)", cells[2])
                if cells[0] and m:
                    brands.append({"name": cells[0], "price": float(m.group(1)),
                                   "platinum": None, "date": cells[4]})
                    if not date:
                        date = cells[4]
            # 旧版表: 品牌 | 黄金价格 | 今日价格 | 较昨日 | 铂金 | 日期
            elif len(cells) >= 6 and cells[1] == "黄金价格":
                name = cells[0]
                m = re.search(r"(\d+(?:\.\d+)?)", cells[2])
                pt = re.search(r"(\d+(?:\.\d+)?)", cells[4]) if len(cells) > 4 else None
                if name and m:
                    brands.append({"name": name, "price": float(m.group(1)),
                                   "platinum": float(pt.group(1)) if pt else None,
                                   "date": cells[5] if len(cells) > 5 else ""})
                    if not date:
                        date = brands[-1]["date"]
            # 基准金价行: 例如 757.0元/克
            elif cells[0].endswith("元/克") and gold_price is None:
                try:
                    gold_price = float(re.search(r"(\d+(?:\.\d+)?)", cells[0]).group(1))
                except Exception:
                    pass
        return {"brands": brands, "date": date, "gold_price": gold_price} if brands else None
    # 1) 固定文章 URL(该站每日更新同 URL)
    try:
        r = _parse("https://www.huangjinjiage.cn/golden/88643.html")
        if r and r.get("brands"):
            today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y年%m月%d日")
            if today in str(r["date"]):
                r["source"] = "https://www.huangjinjiage.cn/golden/88643.html"
                return r
            # 2) 日期过期:从文章内相关链接找新的
            h = _get_text("https://www.huangjinjiage.cn/golden/88643.html")
            links = list(dict.fromkeys(re.findall(r'href="(/golden/\d+\.html)"', h)))[:6]
            for link in links:
                r2 = _parse("https://www.huangjinjiage.cn" + link)
                if r2 and r2.get("brands") and today in str(r2.get("date")):
                    r2["source"] = "https://www.huangjinjiage.cn" + link
                    return r2
            return r  # 有数据但日期旧,仍返回(标注日期)
    except Exception as e:
        print("[warn] 品牌实价抓取失败:", str(e)[:60])
    return None


def fetch_oil():
    """布伦特 / WTI（新浪全球期货日线收盘）+ 上海原油 SC（INE 主力连续实时）。"""
    out = {}
    for key, sym, name in (("brent", "OIL", "布伦特原油"), ("wti", "CL", "WTI原油")):
        try:
            arr = _sina_daily(sym)
            last = arr[-1]
            prev = float(arr[-2]["close"]) if len(arr) > 1 else None
            out[key] = {"name": name, "symbol": sym, "unit": "美元/桶",
                        "last": float(last["close"]), "open": float(last["open"]),
                        "high": float(last["high"]), "low": float(last["low"]),
                        "date": last.get("date", ""), "prev_close": prev,
                        # 近 30 日收盘线(供前端画走势图)
                        "hist": [float(x["close"]) for x in arr[-30:]]}
        except Exception as e:
            print(f"[warn] 油价 {key} 抓取失败: {e}", file=sys.stderr)
            s = OIL_SEED.get(key, {})
            out[key] = {"name": name, "symbol": sym, "unit": "美元/桶",
                        "last": s.get("close"), "prev_close": s.get("prev")}
    try:
        raw = _get_text(SINA_HQ.format(code="SC0"), headers=SINA_HEADERS, encoding="gbk")
        f = raw[raw.index('"') + 1:raw.rindex('"')].split(",")
        out["sc"] = {"name": "上海原油", "symbol": "SC", "unit": "元/桶",
                     "last": float(f[8]), "open": float(f[2]), "high": float(f[3]),
                     "low": float(f[4]), "prev_settle": float(f[10]), "date": f[17]}
    except Exception as e:
        print(f"[warn] 油价 sc 抓取失败: {e}", file=sys.stderr)
        s = OIL_SEED["sc"]
        out["sc"] = {"name": "上海原油", "symbol": "SC", "unit": "元/桶",
                     "last": s["last"], "prev_settle": s["prev_settle"]}
    return out


def build_fx_table(usd_cny, rates):
    """主流币种兑人民币（rates 为 1 美元兑各币种）。"""
    out = []
    for code, name, mult in FX_SYMBOLS:
        r = rates.get(code)
        if not r:
            continue
        r = float(r)
        out.append({
            "code": code, "name": name, "unit": mult,
            "cny": round(usd_cny / r * mult, 4),          # 1（或 100）外币 = X 人民币
            "per_cny": round(r / usd_cny, 6 if mult == 1 else 4),  # 1 人民币 = Y 外币
        })
    return out


def _premium(sge, intl_cny):
    if sge and intl_cny:
        return round((float(sge) - float(intl_cny)) / float(intl_cny) * 100, 2)
    return None


def fetch_intl(by_symbol):
    """国际贵金属（金/银/铂）+ 汇率 + 各品种国内溢价。各上游独立回退到种子。"""
    xau = _fetch_metal("XAU")
    xag = _fetch_metal("XAG")
    xpt = _fetch_metal("XPT")
    xpd = _fetch_metal("XPD")
    fx, fx_rates = _fetch_fx()

    if xau is None: xau = SEED["xau_usd"]
    if xag is None: xag = SEED["xag_usd"]
    if xpt is None: xpt = SEED["xpt_usd"]
    if xpd is None: xpd = SEED["xpd_usd"]
    if fx is None: fx = SEED["usd_cny"]

    g = GRAMS_PER_OZ
    gold_sge = by_symbol.get("Au99.99", {}).get("last")
    silver_sge = by_symbol.get("Ag99.99", {}).get("last")   # 元/千克
    plat_sge = by_symbol.get("Pt99.95", {}).get("last")
    pall_sge = by_symbol.get("Pd99.95", {}).get("last")

    gold_cny = round(xau * fx / g, 2)                 # 元/克
    silver_cny_kg = round(xag * fx / g * 1000, 2)     # 元/千克
    plat_cny = round(xpt * fx / g, 2)                 # 元/克
    pall_cny = round(xpd * fx / g, 2)                 # 元/克

    metals = {
        "gold": {
            "name": "黄金", "sge_symbol": "Au99.99", "intl_symbol": "XAU/USD",
            "unit": "元/克", "intl_usd": round(xau, 2), "intl_cny": gold_cny,
            "sge": round(float(gold_sge), 2) if gold_sge else None,
            "premium_pct": _premium(gold_sge, gold_cny),
        },
        "silver": {
            "name": "白银", "sge_symbol": "Ag99.99", "intl_symbol": "XAG/USD",
            "unit": "元/千克", "intl_usd": round(xag, 2), "intl_cny": silver_cny_kg,
            "sge": round(float(silver_sge), 2) if silver_sge else None,
            "premium_pct": _premium(silver_sge, silver_cny_kg),
        },
        "platinum": {
            "name": "铂金", "sge_symbol": "Pt99.95", "intl_symbol": "XPT/USD",
            "unit": "元/克", "intl_usd": round(xpt, 2), "intl_cny": plat_cny,
            "sge": round(float(plat_sge), 2) if plat_sge else None,
            "premium_pct": _premium(plat_sge, plat_cny),
        },
        "palladium": {
            "name": "钯金", "sge_symbol": "Pd99.95", "intl_symbol": "XPD/USD",
            "unit": "元/克", "intl_usd": round(xpd, 2), "intl_cny": pall_cny,
            "sge": round(float(pall_sge), 2) if pall_sge else None,
            "premium_pct": _premium(pall_sge, pall_cny),
        },
    }

    return {
        # 黄金兼容字段（首页 Hero / 概览直接使用）
        "xau_usd": round(xau, 2),
        "usd_cny": round(fx, 4),
        "intl_cny_per_g": gold_cny,
        "sge_cny_per_g": round(float(gold_sge), 2) if gold_sge else None,
        "premium_pct": metals["gold"]["premium_pct"],
        # 多品种明细
        "metals": metals,
    }, fx_rates


# ---------------- 新浪批量行情(股指/国内期货/国际贵金属/美元指数) ----------------
# 实测格式(2026-11-11):
#   sh000001:  f0名称 f1开 f2昨收 f3最新 f4高 f5低 f30日期 f31时间
#   int_*:     f0名称 f1最新 f2涨跌额 f3涨跌幅%
#   nf_AU0:    f0名称 f2开 f3高 f4低 f8最新 f10昨结 f16品种 f17日期
#   hf_XAU:    f0现价 f4高 f5低 f6时间 f7昨收 f8开 f13名称
#   DINIW:     f1现价 f3昨收 f5开 f6高 f7低 f9名称 f10日期
#   fx_susdcny: f3昨收 f8现价 f9名称 f10涨跌额
SINA_BATCH = ("https://hq.sinajs.cn/list="
              "sh000001,sz399001,sz399006,int_hangseng,int_dji,int_nasdaq,int_sp500,"
              "nf_AU0,nf_AG0,nf_CU0,nf_RB0,nf_SC0,nf_AL0,nf_ZN0,nf_NI0,nf_SN0,"
              "nf_M0,nf_I0,nf_C0,nf_CF0,"
              "hf_XAU,hf_XAG,hf_GC,hf_SI,hf_OIL,hf_CL,DINIW")


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def fetch_extra():
    """新浪批量接口 → {indices, futures, intl, dxy}。失败返回空 dict(页面降级)。"""
    out = {"indices": [], "futures": [], "intl": [], "dxy": None}
    try:
        raw = _get_text(SINA_BATCH, headers=SINA_HEADERS, encoding="gbk")
    except Exception as e:
        print(f"[warn] 新浪批量行情失败: {e}", file=sys.stderr)
        return out
    data = {}
    for m in re.finditer(r'hq_str_(\w+)="([^"]*)"', raw):
        data[m.group(1)] = m.group(2).split(",")

    # 股指(A股:完整字段)
    for code in ("sh000001", "sz399001", "sz399006"):
        f = data.get(code) or []
        if len(f) < 6 or not f[0]:
            continue
        out["indices"].append({
            "code": code, "name": f[0], "last": _f(f[3]), "prev": _f(f[2]),
            "open": _f(f[1]), "high": _f(f[4]), "low": _f(f[5]),
            "date": (f[30] if len(f) > 30 else ""), "unit": "点"})
    # 全球指数(int_ 极简:名称,最新,涨跌额,涨跌幅)
    for code, unit in (("int_hangseng", "点"), ("int_dji", "点"),
                       ("int_nasdaq", "点"), ("int_sp500", "点")):
        f = data.get(code) or []
        if len(f) < 4 or not f[0]:
            continue
        out["indices"].append({
            "code": code, "name": f[0], "last": _f(f[1]), "chg": _f(f[2]),
            "pct": _f(f[3]), "unit": unit})

    # 国内期货主力(nf_ 大写+0)
    for code, name, unit in (("nf_AU0", "沪金主力", "元/克"), ("nf_AG0", "沪银主力", "元/千克"),
                             ("nf_CU0", "沪铜主力", "元/吨"), ("nf_AL0", "沪铝主力", "元/吨"),
                             ("nf_ZN0", "沪锌主力", "元/吨"), ("nf_NI0", "沪镍主力", "元/吨"),
                             ("nf_SN0", "沪锡主力", "元/吨"), ("nf_RB0", "螺纹钢主力", "元/吨"),
                             ("nf_SC0", "上海原油", "元/桶"), ("nf_M0", "豆粕主力", "元/吨"),
                             ("nf_I0", "铁矿石主力", "元/吨"), ("nf_C0", "玉米主力", "元/吨"),
                             ("nf_CF0", "棉花主力", "元/吨")):
        f = data.get(code) or []
        if len(f) < 11 or not f[0]:
            continue
        out["futures"].append({
            "code": code, "name": name, "last": _f(f[8]), "prev": _f(f[10]),
            "open": _f(f[2]), "high": _f(f[3]), "low": _f(f[4]),
            "unit": unit, "date": (f[17] if len(f) > 17 else "")})

    # 国际现货/期货(hf_ 格式)
    for code, name, unit in (("hf_XAU", "伦敦金", "美元/盎司"), ("hf_XAG", "伦敦银", "美元/盎司"),
                             ("hf_GC", "COMEX黄金", "美元/盎司"), ("hf_SI", "COMEX白银", "美元/盎司"),
                             ("hf_OIL", "布伦特原油", "美元/桶"), ("hf_CL", "WTI原油", "美元/桶")):
        f = data.get(code) or []
        if len(f) < 9 or not f[0]:
            continue
        out["intl"].append({
            "code": code, "name": name, "last": _f(f[0]), "prev": _f(f[7]),
            "open": _f(f[8]), "high": _f(f[4]), "low": _f(f[5]),
            "unit": unit, "date": (f[13] if len(f) > 13 and not f[13].isdigit() else (f[12] if len(f) > 12 else ""))})

    # 美元指数
    f = data.get("DINIW") or []
    if len(f) > 9 and f[9]:
        out["dxy"] = {"code": "DINIW", "name": "美元指数", "last": _f(f[1]), "prev": _f(f[3]),
                      "open": _f(f[5]), "high": _f(f[6]), "low": _f(f[7]),
                      "unit": "点", "date": (f[10] if len(f) > 10 else "")}
    return out


SINA_INNER = ("https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_I="
              "/InnerFuturesNewService.getDailyKLine?symbol={sym}")


def fetch_klines():
    """日 K OHLC(最近 60 根,真实历史):
    AU0 沪金主力 / AG0 沪银主力 / SC0 上海原油(InnerFutures,d/o/h/l/c)
    XAU 伦敦金 / GC COMEX金 / SI COMEX银 / OIL 布伦特 / CL WTI(GlobalFutures)各 120 根"""
    out = {}

    def norm(x):
        if "o" in x:
            r = {"d": x.get("d"), "o": float(x["o"]), "h": float(x["h"]),
                 "l": float(x["l"]), "c": float(x["c"])}
        else:
            r = {"d": x.get("date"), "o": float(x["open"]), "h": float(x["high"]),
                 "l": float(x["low"]), "c": float(x["close"])}
        try:
            if x.get("v"):
                r["v"] = float(x["v"])
        except (TypeError, ValueError):
            pass
        return r

    for key, sym, tpl in (("AU0", "AU0", SINA_INNER), ("AG0", "AG0", SINA_INNER),
                          ("SC0", "SC0", SINA_INNER), ("CU0", "CU0", SINA_INNER),
                          ("AL0", "AL0", SINA_INNER), ("ZN0", "ZN0", SINA_INNER),
                          ("NI0", "NI0", SINA_INNER), ("SN0", "SN0", SINA_INNER),
                          ("RB0", "RB0", SINA_INNER), ("M0", "M0", SINA_INNER),
                          ("I0", "I0", SINA_INNER), ("C0", "C0", SINA_INNER),
                          ("CF0", "CF0", SINA_INNER), ("XAU", "XAU", SINA_DAILY),
                          ("GC", "GC", SINA_DAILY), ("SI", "SI", SINA_DAILY),
                          ("OIL", "OIL", SINA_DAILY), ("CL", "CL", SINA_DAILY)):
        try:
            raw = _get_text(tpl.format(sym=sym), headers=SINA_HEADERS)
            i, j = raw.find("("), raw.rfind(")")
            arr = json.loads(raw[i + 1:j])
            if not isinstance(arr, list) or not arr:
                raise RuntimeError("空K线")
            out[key] = [norm(x) for x in arr[-250:]]
        except Exception as e:
            print(f"[warn] 日K {sym} 抓取失败: {e}", file=sys.stderr)
    return out


# ---------------- 实时财经快讯（华尔街见闻 lives） ----------------
SYMBOL_SLUG = {
    "Au99.99": "au9999", "Au99.95": "au9995", "Au100g": "au100g", "iAu99.99": "iau9999",
    "Au(T+D)": "autd", "mAu(T+D)": "mautd", "Ag99.99": "ag9999", "Ag(T+D)": "agtd", "Pt99.95": "pt9995",
    "nf_AU0": "au0", "nf_AG0": "ag0", "nf_CU0": "cu0", "nf_AL0": "al0", "nf_ZN0": "zn0",
    "nf_NI0": "ni0", "nf_SN0": "sn0", "nf_RB0": "rb0", "nf_SC0": "sc0", "nf_M0": "m0",
    "nf_I0": "i0", "nf_C0": "c0", "nf_CF0": "cf0",
    "XAU": "xau", "GC": "gc", "SI": "si", "Brent": "brent", "WTI": "wti",
}
NEWS_API = "https://api-one.wallstcn.com/apiv1/content/lives?channel=global-channel&limit=30"


def _strip_html(s):
    """去掉 HTML 标签，保留纯文本。"""
    if not s:
        return ""
    import re
    s = re.sub(r"<[^>]+>", "", s)
    return s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"').strip()


def fetch_news():
    """华尔街见闻 7×24 快讯流,分页回拉近 7 天历史 → [{title, text, time, source}]。失败返回 [](站内降级)。"""
    import time as _t
    base = "https://api-one-wscn.awtmt.com/apiv1/content/lives?channel=global-channel&client=pc&limit=100"
    headers = {"User-Agent": HEADERS["User-Agent"], "Accept": "application/json, text/plain, */*"}
    cutoff = _t.time() - 7 * 86400
    raw = []
    cursor = None
    try:
        for _page in range(35):
            url = base + (f"&cursor={cursor}" if cursor else "")
            j = _get_json(url, timeout=15, headers=headers)
            data = (j.get("data") or {})
            items = data.get("items") or []
            if not items:
                break
            raw.extend(items)
            nc = data.get("next_cursor")
            if not nc or nc == cursor or (items[-1].get("display_time") or 0) < cutoff:
                break
            cursor = nc
            _t.sleep(0.25)
    except Exception as e:
        print(f"[warn] 快讯分页抓取中断: {e}", file=sys.stderr)
    out, seen = [], set()
    for it in raw:
        ts = it.get("display_time")
        tstr = ""
        if ts:
            tstr = datetime.datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d %H:%M")
        text = _strip_html(it.get("content_text") or it.get("content") or "")
        title = _strip_html(it.get("title") or "")
        if not title:
            title = (text.split("。")[0] if text else "快讯")[:40]
        k = (title or text[:40]) + "|" + tstr
        if k in seen:
            continue
        seen.add(k)
        out.append({"title": title, "text": text[:500], "time": tstr,
                    "source": "华尔街见闻", "uri": it.get("uri") or ""})
    out.sort(key=lambda x: x.get("time") or "", reverse=True)
    return out


def main():
    items, primary, by_symbol = fetch_sge_all()
    intl, fx_rates = fetch_intl(by_symbol)
    oil = fetch_oil()
    fx_table = build_fx_table(float(intl["usd_cny"]), fx_rates)
    news = fetch_news()
    # 快讯累积:合并历史归档(去重,保留 300 条),避免每日只有当天快讯
    _ARCH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "news_archive.json")
    try:
        with open(_ARCH, encoding="utf-8") as _f:
            _arch = json.load(_f)
    except Exception:
        _arch = []
    _seen = set()
    _merged = []
    for _n in (news + _arch):
        _k = (_n.get("title") or "") + "|" + (_n.get("time") or "")
        if _k in _seen or not _n.get("title"):
            continue
        _seen.add(_k)
        _merged.append(_n)
    _merged.sort(key=lambda x: x.get("time") or "", reverse=True)
    news_merged = _merged[:300]
    try:
        with open(_ARCH, "w", encoding="utf-8") as _f:
            json.dump(news_merged, _f, ensure_ascii=False, indent=1)
    except Exception:
        pass
    extra = fetch_extra()
    klines = fetch_klines()
    # 热力图多周期数据(5/20/60 交易日累计涨跌)
    HEAT_KL_MAP = [
        ("沪金主力", "AU0"), ("沪银主力", "AG0"), ("沪铜主力", "CU0"), ("沪铝主力", "AL0"),
        ("沪锌主力", "ZN0"), ("沪镍主力", "NI0"), ("沪锡主力", "SN0"), ("螺纹钢主力", "RB0"),
        ("上海原油", "SC0"), ("豆粕主力", "M0"), ("铁矿石主力", "I0"), ("玉米主力", "C0"),
        ("棉花主力", "CF0"), ("伦敦金 XAU", "XAU"), ("COMEX黄金", "GC"), ("COMEX白银", "SI"),
    ]
    def _hm_pct(closes, n):
        if len(closes) <= n or not closes[-n - 1]:
            return None
        base = closes[-n - 1]
        return round((closes[-1] - base) / base * 100, 2) if base else None
    heat_multi_data = []
    print("[dbg] heat: klines keys=", list(klines.keys())[:5], "AU0 len=", len((klines.get("AU0") or [])))
    for _name, _key in HEAT_KL_MAP:
        _arr = klines.get(_key) or []
        if len(_arr) < 21:
            continue
        _closes = [x.get("c") for x in _arr]
        heat_multi_data.append({"name": _name, "p5": _hm_pct(_closes, 5),
                                "p20": _hm_pct(_closes, 20), "p60": _hm_pct(_closes, 60)})
    print("[dbg] heat computed=", len(heat_multi_data))
    _hm2 = None


    # AI 每日金市日报(规则模板:行情回顾+技术面+资金面+明日关注)
    def _rsi14(closes, p=14):
        if len(closes) < p + 1:
            return None
        gains, losses = [], []
        for i in range(1, len(closes)):
            diff = closes[i] - closes[i - 1]
            gains.append(max(diff, 0)); losses.append(max(-diff, 0))
        ag = sum(gains[-p:]) / p; al = sum(losses[-p:]) / p
        return round(100 - 100 / (1 + ag / al), 1) if al else 100.0
    _rep_lines = []
    try:
        _au_it = next((x for x in items if x.get("symbol") == "Au99.99"), None)
        _au_kl = klines.get("AU0") or []
        _closes = [x.get("c") for x in _au_kl]
        _rsi = _rsi14(_closes)
        _xau = intl.get("xau_usd")
        _fx = intl.get("usd_cny")
        _prem = intl.get("premium_pct")
        _lines = ["【行情回顾】"]
        if _au_it:
            _d = _au_it.get("pct") or 0
            _arrow = "▲" if _d > 0 else "▼" if _d < 0 else "—"
            _lines.append(f"- Au99.99 报 {_au_it.get('last')} 元/克({_arrow}{abs(_d):.2f}%),今开 {_au_it.get('open')},最高 {_au_it.get('max')},最低 {_au_it.get('min')}")
        if _xau and _fx:
            _lines.append(f"- 国际现货黄金 {_xau} 美元/盎司;USD/CNY {_fx};折算约 {_xau * _fx / 31.1035:.1f} 元/克")
        _lines.append("")
        _lines.append("【技术面】")
        if _rsi is not None:
            _tag = "超买区(>70),注意回调风险" if _rsi > 70 else "超卖区(<30),关注反弹机会" if _rsi < 30 else "中性区(30-70)"
            _lines.append(f"- 沪金主力 RSI(14)={_rsi},{_tag}")
        if len(_closes) >= 20:
            _ma5 = sum(_closes[-5:]) / 5
            _ma20 = sum(_closes[-20:]) / 20
            _lines.append(f"- MA5={_ma5:.1f} / MA20={_ma20:.1f},价格{'站上' if _closes[-1] > _ma20 else '跌破'} MA20")
        _lines.append("")
        _lines.append("【资金与溢价】")
        if _prem is not None:
            _lines.append(f"- 国内溢价 {_prem:+.2f}%({'境内偏贵' if _prem > 0 else '境内贴水'})")
        try:
            _brent = (oil or {}).get("brent", {}).get("last")
            _g_oil = float(_xau) / float(_brent) if _xau and _brent else 0
            if _g_oil > 0:
                _lines.append(f"- 金油比 {_g_oil:.1f}(1 盎司黄金可兑布伦特桶数)")
        except Exception:
            pass
        _lines.append("")
        _lines.append("【明日关注】")
        _lines.append("- 关注美联储官员表态与美债收益率;议息日前后波动放大")
        _lines.append("- 夜盘 20:00 开盘,注意伦敦金隔夜动向")
        _rep_lines = _lines
    except Exception as e:
        _rep_lines = ["日报生成异常: " + str(e)[:80]]
    daily_report = {
        "date": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d"),
        "generated_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"),
        "body": "\n".join(_rep_lines),
    }

    # 布伦特/WTI 升级为 hf_ 实时价(新浪外盘),保留 30 日收盘线供画图
    intl_by_code = {x["code"]: x for x in extra.get("intl") or []}
    for key, code in (("brent", "hf_OIL"), ("wti", "hf_CL")):
        h = intl_by_code.get(code)
        if h and h.get("last"):
            oil[key]["last"] = h["last"]
            oil[key]["prev_close"] = h.get("prev")
            oil[key]["open"] = h.get("open")
            oil[key]["high"] = h.get("high")
            oil[key]["low"] = h.get("low")
            oil[key]["date"] = h.get("date") or oil[key].get("date", "")

    if not items:
        print("[error] SGE 全部抓取失败，保留原缓存。", file=sys.stderr)
        sys.exit(0)

    payload = {
        "generated_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S"),
        "source": "上海黄金交易所 (SGE) · 国际现货贵金属 · 美元兑人民币 · 新浪财经 · 华尔街见闻",
        "live": sum(1 for x in items if not x.get("stale")),   # 本轮真实抓取数(沿用的缓存值不计)
        "stale_symbols": [x.get("symbol") for x in items if x.get("stale")],  # 沿用缓存的合约清单,便于巡检识别
        "items": items,
        "primary": primary,
        "intl": intl,
        "oil": oil,
        "fx": fx_table,
        "news": news_merged,
        "heat_multi": (heat_multi_data if heat_multi_data is not None else []),
        "daily_report": daily_report,
        "brands_real": fetch_brands_real(),
        "symbol_slug": SYMBOL_SLUG,
        "extra": extra,
        "klines": klines,
    }
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    gold = intl["metals"]["gold"]
    print(f"[ok] 已更新 {len(items)} 个合约 | 国际XAU={intl['xau_usd']} XAG={intl['metals']['silver']['intl_usd']} "
          f"XPT={intl['metals']['platinum']['intl_usd']} | USD/CNY={intl['usd_cny']} | "
          f"溢价 金={gold['premium_pct']}% 银={intl['metals']['silver']['premium_pct']}% "
          f"铂={intl['metals']['platinum']['premium_pct']}% | "
          f"油价 布伦特={oil.get('brent', {}).get('last')} WTI={oil.get('wti', {}).get('last')} "
          f"SC={oil.get('sc', {}).get('last')} | 汇率 {len(fx_table)} 币种 | 快讯 {len(news)} 条")


if __name__ == "__main__":
    main()
