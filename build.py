#!/usr/bin/env python3
"""
读取 data.json，渲染静态站点（零 Python 依赖，仅标准库）。

产出（均在 docs/，GitHub Pages 以 /docs 为根发布）：
  index.html    行情主页（品牌头部 / 跑马灯 / Hero / 概览 / 行情表 / 图表 / 提醒 / 百科）
  about.html    关于与数据说明
  privacy.html  隐私政策（AdSense 要求）
  site.css      全站样式
  data.json     前端 60s 轮询的数据副本

设计约束：
  - app.js 依赖的 DOM id 全部保留，改版不得破坏交互
  - AdSense loader 必须字面存在于每个页面的 <head>
  - 涨=红 / 跌=绿（中国市场习惯）
"""
import json
import sys
import os
import datetime
from feedback_page import main_html as feedback_main

def page_feedback(data):
    """留言页:复用全站包装,内核由 feedback_page.main_html 提供(拼接式,无 f-string 转义)。"""
    fb = feedback_main()
    s = head_html(
        "留言反馈 - 意见建议与需求沟通 - 金衡网",
        "向金衡网发送意见、建议与功能需求,直达站长邮箱。",
        SITE + "feedback.html")
    s += promo_bar()
    s += topbar_html(data)
    s += ticker_html(data)
    s += nav_html("feedback")
    s += subnav_html("feedback")
    s += '<div class="wrap"><div class="portal">'
    s += side_left("feedback")
    s += '<div class="portal-main">'
    s += '<h1 class="sr-only">留言反馈</h1>'
    s += fb
    s += '</div>'
    s += side_right(data)
    s += '</div></div>'
    s += footer_html()
    s += '<script id="app-data" type="application/json">{}</script>'
    s += '<script src="./ads.js"></script>'
    s += '<script src="./common.js?v=' + TS + '"></script>'
    s += '<script src="./app.js?v=' + TS + '"></script>'
    s += '<script>(function(){'
    s += 'var s=document.getElementById("fbSubmit");'
    s += 'if(!s)return;'
    s += 's.addEventListener("click",function(){'
    s += 'var body=(document.getElementById("fbBody")||{}).value||"";'
    s += 'var name=(document.getElementById("fbName")||{}).value||"匿名";'
    s += 'var mail=(document.getElementById("fbMail")||{}).value||"未填写";'
    s += 'if(!body.trim()){alert("请填写留言内容");return;}'
    s += 'var full="称呼:"+name+"\\n联系邮箱:"+mail+"\\n\\n留言内容:\\n"+body+"\\n\\n时间:"+new Date().toLocaleString();'
    s += 'window.location.href="mailto:"+(window.DATA&&window.DATA.alert_mail||"314726018@qq.com")'
    s += '+("?subject="+encodeURIComponent("【金衡网】用户留言 - "+name))'
    s += '+("&body="+encodeURIComponent(full));'
    s += 'var n=document.getElementById("fbNote");'
    s += 'if(n)n.innerHTML="已唤起邮件客户端,请点击发送完成留言。";'
    s += '});})();</script>'
    s += '</body></html>'
    return s

import html as _html

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "data.json")
DOCS = os.path.join(HERE, "docs")
OUT = os.path.join(DOCS, "index.html")

SITE = "https://www.jinhengwang.cn/"
TS = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y%m%d%H%M")  # 构建时间戳(资源版本号)
ALERT_MAIL = "314726018@qq.com"

# 成品油零售参考价(调价日当日实时更新,平日每日凌晨;数据口径:三桶油挂牌均价)
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "oil_retail.json"), encoding="utf-8") as _f:
        OIL_RETAIL = json.load(_f)
except Exception:
    OIL_RETAIL = {"national": {}, "provinces": {}, "next_adjust": {}, "history": [], "updated": ""}
# 品牌金饰参考配置(溢价=SGE基准+估算溢价;数据文件 docs/brands.json 可编辑)
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "brands.json"), encoding="utf-8") as _f:
        BRANDS = json.load(_f)
except Exception:
    BRANDS = {"brands_gold": [], "gem_note": ""}  # 站长接收邮箱:填写后邮件订阅按钮将唤起邮件客户端预填订阅信息

# 备案期间合规开关:True=收起收费入口与广告(个人非经营形态);备案通过后改 False 重建即完整恢复
COMPLIANCE_MODE = False  # 2026-12-15 备案全部通过，用户确认恢复完整功能（含收费与广告）
ADSENSE_LOADER_REAL = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4401257427601930" crossorigin="anonymous"></script>'
# AdSense 网站代码 — 合规模式下不注入
ADSENSE_LOADER = '' if COMPLIANCE_MODE else ADSENSE_LOADER_REAL
# 百度统计（全站 <head>，site_id=4070c96dd82558032e315515284c693a）
BAIDU_TONGJI = '''<script>
var _hmt = _hmt || [];
(function() {
var hm = document.createElement("script");
hm.src = "https://hm.baidu.com/hm.js?4070c96dd82558032e315515284c693a";
var s = document.getElementsByTagName("script")[0];
s.parentNode.insertBefore(hm, s);
})();
</script>'''
# 爱发电会员下单链接（价格提醒工具包月会员）
AFDIAN_LINK = ("https://afdian.com/order/create?plan_id=b5f89634ff6b11f18db4525400c8052f"
               "&product_type=0&remark=&affiliate_code=")


def load_data():
    try:
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"generated_at": "", "source": "上海黄金交易所 (SGE)", "items": [],
                "primary": {}, "intl": {}}


def esc(s):
    return _html.escape(str(s if s is not None else ""), quote=True)


def fmt(v, d=2):
    try:
        return f"{float(v):,.{d}f}"
    except (TypeError, ValueError):
        return "—"


def delta(item):
    """返回 (涨跌额, 涨跌幅%, 方向 class)；数据不足返回 None。"""
    try:
        o = float(item.get("open"))
        l = float(item.get("last"))
        if not o:
            return None
        chg = l - o
        return chg, chg / o * 100, ("up" if chg > 0 else "down" if chg < 0 else "flat")
    except (TypeError, ValueError):
        return None


CSS = r"""
/* ============ HIG 设计 token 层（平台差异化）============
 * 依据 Apple HIG：通用底层原则统一，但 iOS/iPadOS/macOS 参数不同，禁止一套参数硬套全部平台。
 * 网页按主力设备分支：
 *   指针平台（桌面网页/Mac 浏览器）= 默认 :root，采用 macOS 规则；
 *   触控平台（手机 H5/微信/iPad）= 下方媒体查询覆盖，采用 iOS/iPadOS 规则；
 *   窄视口（<=900px）无论指针类型一律降级为移动端规则（对应 iPad 窗口变窄自动降级）。
 * 单位 pt（网页中与 px 数值等价）；标准间距仅用 4/8/12/16/20/24/32。
 * 字号用 rem：网页不强行启用 iOS Dynamic Type，改用浏览器字号缩放，全站 rem 同步。 */
:root{
  /* ---------- 指针平台基线：macOS ---------- */
  /* 圆角：控件 4pt / 卡片 8pt / 大面板 12pt（macOS 控件更小）*/
  --r-sm:4pt; --r:8pt; --r-lg:12pt; --r-pill:99pt;
  /* 标准间距刻度（跨平台统一）*/
  --s-1:4pt; --s-2:8pt; --s-3:12pt; --s-4:16pt; --s-5:20pt; --s-6:24pt; --s-8:32pt;
  /* 字号层级：macOS 正文 13pt，整体比 iOS 小（13/17 比例），信息密度更高 */
  --fs-large-title:1.75rem; --fs-title:1.25rem; --fs-subtitle:0.9375rem;
  --fs-body:0.8125rem; --fs-footnote:0.6875rem; --fs-caption:0.6875rem;
  /* 焦点环与点击目标：macOS 推荐 28×28pt，最低 20×20pt（不需要 44pt 大触控区）*/
  --focus:var(--accent); --tap:28pt; --tap-min:20pt;
  /* 阴影：指针平台可略清晰，仍柔和、仅用于层级区分 */
  --shadow-1:0 1pt 2pt rgba(16,24,40,.08);
  --shadow-2:0 1pt 2pt rgba(16,24,40,.08),0 8pt 20pt rgba(16,24,40,.10);
  --shadow-lg:0 16pt 36pt rgba(10,18,34,.22);

  /* ---------- 颜色：浅色主题 ---------- */
  --bg:#f4f6f9; --surface:#fff; --surface-2:#fafbfd; --ink:#111827; --ink-2:#3b4658;
  /* --sub 次要文字：#5f6a80 相对白色 4.6:1，满足 WCAG AA 正文 4.5:1（原 #6b778c 仅 4.37:1）*/
  --sub:#5f6a80; --line:#e7ebf1; --line-2:#f0f2f6;
  --gold:#8a6210; --gold-2:#a9780f; --gold-soft:#f6f1e6; --gold-ink:#7a5608;
  --on-gold:#ffffff;  /* 金色按钮上的文字:浅色主题用白 */
  --up:#c9390f; --down:#0d7d4f; --accent:#2f6fed;
  --brand:#0e1626; --brand-2:#16233b;
  --shadow:var(--shadow-2);
}
html.dark{
  /* 深色主题只覆写颜色；阴影由平台 token 决定，避免 平台×主题 组合爆炸 */
  --bg:#0a0e16; --surface:#121a27; --surface-2:#0e1521; --ink:#e9eef7; --ink-2:#c4cede;
  --sub:#9aa7bb; --line:#232e40; --line-2:#1b2433;
  --gold:#e8c260; --gold-2:#f0c75c; --gold-soft:#241f12; --gold-ink:#f0d98a;
  --on-gold:#1a1a1a;  /* 深色主题金色是亮色,按钮文字改深墨以满足 WCAG AA(10.2:1) */
  --up:#ff8a6a; --down:#5edb9c; --accent:#8fb6ff;
  --brand:#0a0e16; --brand-2:#111b2c;
  --focus:var(--accent);
  --shadow-1:0 1pt 2pt rgba(0,0,0,.34);
  --shadow-2:0 1pt 2pt rgba(0,0,0,.4),0 8pt 20pt rgba(0,0,0,.3);
  --shadow-lg:0 16pt 36pt rgba(0,0,0,.5);
}

/* ---------- 触控平台：手机 H5 / 微信 / iPad ----------
 * 触发条件：粗指针（触屏）或无 hover 能力，或视口收窄到 900px 以下。
 * 采用 iOS/iPadOS 规则：44pt 触控、17pt 正文、6/12/16 圆角、阴影更克制。 */
@media (hover:none),(pointer:coarse),(max-width:900px){
  :root{
    /* iOS 圆角：小按钮 6pt / 卡片 12pt / 弹窗底部 sheet 16pt */
    --r-sm:6pt; --r:12pt; --r-lg:16pt;
    /* iOS 字号层级：正文基线 17pt */
    --fs-large-title:2.125rem; --fs-title:1.375rem; --fs-subtitle:1.0625rem;
    --fs-body:1.0625rem; --fs-footnote:0.8125rem; --fs-caption:0.75rem;
    /* 触控目标 44×44pt，底线 28pt（对应 --tap-min）*/
    --tap:44pt; --tap-min:28pt;
    /* 阴影更克制：移动端低透明度 */
    --shadow-1:0 1pt 2pt rgba(16,24,40,.05);
    --shadow-2:0 1pt 2pt rgba(16,24,40,.05),0 8pt 24pt rgba(16,24,40,.06);
    --shadow-lg:0 16pt 40pt rgba(10,18,34,.16);
  }
  html.dark{
    --shadow-1:0 1pt 2pt rgba(0,0,0,.28);
    --shadow-2:0 1pt 2pt rgba(0,0,0,.3),0 8pt 24pt rgba(0,0,0,.24);
    --shadow-lg:0 16pt 40pt rgba(0,0,0,.44);
  }
}
/* HIG iOS/iPadOS：触屏无真实 hover，点击后 :hover 会粘滞。
 * 只在真正无 hover / 粗指针的设备上禁用位移型反馈；颜色/边框反馈保留（属状态反馈，粘滞无害）。
 * 指针平台（Mac 浏览器）不受影响，hover 仍是核心状态。 */
@media (hover:none),(pointer:coarse){
  .ov:hover,.phys-card:hover,.rel:hover,.acad-card:hover,.chan:hover,
  .ccard.cc-link:hover,.heat:hover,.fav:hover{transform:none}
}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:120px;
  /* Dynamic Type:根字号跟随系统设置。用户可在系统/浏览器调大字号，全站 rem 同步缩放 */
  font-size:100%;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);line-height:1.65;
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  font-size:var(--fs-body);-webkit-text-size-adjust:100%;-webkit-font-smoothing:antialiased;
  padding-left:env(safe-area-inset-left);padding-right:env(safe-area-inset-right)}
a{color:inherit;text-decoration:none}
a:hover{color:var(--gold)}
button,input,select{font:inherit}
/* HIG:键盘焦点始终可见。禁止 outline:none，仅在 mouse 操作时隐藏以避免误触视觉噪音 */
:focus-visible{outline:2pt solid var(--focus);outline-offset:2pt;border-radius:var(--r-sm)}
:focus:not(:focus-visible){outline:none}
/* HIG 控件状态:禁用态统一覆盖所有交互控件(默认/按下/hover/禁用/加载 五态齐全)。
 * aria-disabled 兼容非表单元素;pointer-events:none 阻止误触,opacity 表达不可用。 */
.btn:disabled,.btn[aria-disabled=true],button:disabled,button[aria-disabled=true],
.icon-btn:disabled,.fbtn:disabled,.tb-btn:disabled,summary[aria-disabled=true],
input:disabled,select:disabled,textarea:disabled{
  opacity:.45;cursor:not-allowed;pointer-events:none;filter:grayscale(.4)}
/* HIG 无障碍:高对比度偏好。系统开启"增强对比度"时加深文字与边框,保持 WCAG AA 以上。 */
@media (prefers-contrast:more){
  :root{--sub:var(--ink-2);--line:#9aa4b2;--line-2:#c2cad4;--gold-ink:var(--gold)}
  html.dark{--line:#7d8ba1;--line-2:#5b6a80}
  .card,.ov,.phys-card,.chan{border-width:1.5pt}
}
/* HIG 无障碍:forced-colors(Windows 高对比度)。浏览器会强制覆盖颜色,
 * 用系统色关键字保证焦点环/边框/按钮边界不消失;依赖颜色表意的信息由 ▲▼ 符号兜底。 */
@media (forced-colors:active){
  :focus-visible{outline:2pt solid Highlight}
  .card,.ov,.phys-card,.btn,.icon-btn,.tb-btn,input,select{border:1pt solid CanvasText}
  .btn:disabled,button:disabled,input:disabled{opacity:1;color:GrayText;border-color:GrayText}
  .tq-tabs a.on,.tq-tools a.on,.btn.ghost.on{forced-color-adjust:none}
}
/* HIG:最小触控目标 44×44pt。
 * 主按钮/输入框直接设 min-height；小型图标/链接用透明伪元素向外扩展可点区，不改视觉尺寸。 */
.btn,.icon-btn,.nav-toggle,.back-top,.fbtn,input[type=text],input[type=email],
input[type=number],select,button{min-height:var(--tap)}
.tap-target{min-width:var(--tap);min-height:var(--tap);
  display:inline-flex;align-items:center;justify-content:center;position:relative}
/* 小型可点元素：伪元素扩展到 44pt，保持视觉不变 */
.pb-x,.a-del,.faq-list summary,.heat,.tq-tabs a,.tq-tools a,.sym-multi .sp,
.subnav-links a,.foot-col a,.topbar a,.nav-menu a{position:relative}
.pb-x::after,.a-del::after{content:"";position:absolute;left:50%;top:50%;
  width:var(--tap);height:var(--tap);transform:translate(-50%,-50%)}
/* 链接类用 min-height 保证行内可点高度 */
.nav-menu a,.subnav-links a,.foot-col a{min-height:var(--tap);display:inline-flex;align-items:center}
/* HIG 全局兜底：所有裸链接与行内可点元素保证 44pt 高度。
 * 用 flex 居中提升视觉，不改文字大小；窄元素用伪元素向外扩展点击热区到 44pt。 */
a[href],button,summary,[role="button"]{min-height:var(--tap)}
/* 行内文字链接保持 inline 排版，仅用 padding 撑高可点区（flex 会破坏文档流） */
.side-nav a,.subnav-links a,.subnav-home a,.news-list a,.rel a,.mbox a,
.nl-item a,.news-empty a,.foot-col a,.more,.story-link,.fast-item a{display:inline-flex;align-items:center}
/* 超小图标/文字链接：透明伪元素扩展 44×44 热区，视觉尺寸不变 */
.subnav-home a,.more,.tq-tabs a,.tq-tools a,.heat-tabs a,.sp,.heat,
.faq-list summary,.icon-btn,.nav-toggle,.back-top,.pb-x{position:relative}
.subnav-home a::after,.more::after,.tq-tabs a::after,.tq-tools a::after,
.heat-tabs a::after,.sp::after{content:"";position:absolute;left:50%;top:50%;
  width:max(100%,var(--tap));height:var(--tap);transform:translate(-50%,-50%)}
/* 品牌 logo 与 tb-btn 补到 44 */
.brand{min-height:var(--tap);display:inline-flex;align-items:center}
.topbar .tb-btn{min-height:28px;max-height:28px;padding:3px 10px;font-size:0.7188rem}
/* 实测修正(Playwright 390px/1440px 视口)：补齐剩余不达 44pt 的交互元素 */
.mini-list li a,.mini-list a{display:inline-flex;align-items:center;min-height:var(--tap)}
td a,td>a{min-height:var(--tap);display:inline-flex;align-items:center}
.more{min-width:var(--tap);justify-content:center}
.nav-toggle{min-width:var(--tap)}
.subnav-home a{min-width:var(--tap);justify-content:center}
/* HIG:跳转到主内容，仅供键盘/读屏用户使用 */
.skip-link{position:absolute;left:var(--s-3);top:-100pt;z-index:1000;
  background:var(--surface);color:var(--ink);padding:var(--s-3) var(--s-4);
  border-radius:var(--r-sm);box-shadow:var(--shadow-lg);font-size:var(--fs-body)}
.skip-link:focus{top:var(--s-2)}
/* HIG:空/错误/加载态统一容器 */
.state-box{display:flex;flex-direction:column;align-items:center;justify-content:center;
  gap:var(--s-3);padding:var(--s-8) var(--s-4);text-align:center;color:var(--sub)}
.state-box .state-title{font-size:var(--fs-subtitle);color:var(--ink)}
.state-box .state-hint{font-size:var(--fs-footnote)}
.state-box .ico{color:var(--sub);margin-bottom:var(--s-2)}
.state-error .ico{color:var(--up)}
.state-empty .ico{color:var(--gold-2)}
.skeleton{background:linear-gradient(90deg,var(--surface-2) 25%,var(--line-2) 50%,var(--surface-2) 75%);
  background-size:200% 100%;animation:skeleton 1.4s ease-in-out infinite;border-radius:var(--r-sm)}
@keyframes skeleton{0%{background-position:200% 0}100%{background-position:-200% 0}}
/* HIG:SVG 图标垂直居中对齐文字，颜色继承 currentColor */
.ico{display:inline-block;vertical-align:-0.15em;flex:0 0 auto}
.btn .ico,.tb-btn .ico,.badge .ico,.icon-btn .ico{vertical-align:-0.2em}
.num,.ov-val,.hero-price,.tk-v,th,td,.chg,.strong,.unit,.a-val,.qh-meta{font-variant-numeric:tabular-nums;font-feature-settings:"tnum"}
.wrap{max-width:1660px;margin:0 auto;padding:0 var(--s-6);
  padding-left:max(var(--s-6),env(safe-area-inset-left));
  padding-right:max(var(--s-6),env(safe-area-inset-right))}
.up{color:var(--up)}.down{color:var(--down)}.flat{color:var(--sub)}

/* 顶部信息条 */
.topbar{background:var(--brand);color:#aab7cc;font-size:0.75rem;letter-spacing:.2px}
.topbar .wrap{display:flex;align-items:center;gap:var(--s-4);min-height:34px;flex-wrap:wrap}
.topbar .tb-l{display:flex;align-items:center;gap:8px}
.live-dot{width:var(--s-2);height:7px;border-radius:50%;background:#31c48d;
  box-shadow:0 0 0 4px rgba(49,196,141,.15);display:inline-block;animation:pulse 2.4s infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.45}}
.topbar .tb-r{margin-left:auto;display:flex;align-items:center;gap:var(--s-3)}
/* 顶栏右侧统一行高与基线：纯文字(数据生成/数据说明)与胶囊按钮垂直对齐 */
.topbar .tb-r>span,.topbar .tb-r>a{line-height:20px;display:inline-flex;align-items:center}
.tb-clock{font-variant-numeric:tabular-nums;font-feature-settings:"tnum";color:#dbe4f2;white-space:nowrap;letter-spacing:.3px}
@media(max-width:640px){.topbar .tb-r>span.tb-clock{display:none}}
.brand-digest{margin-top:12px;padding:10px 14px;border-left:3px solid var(--gold-2);
  background:var(--gold-soft);border-radius:0 var(--r-sm) var(--r-sm) 0;
  color:var(--ink-2);font-size:0.8125rem;line-height:1.85;max-width:960px}
.brand-digest b{color:var(--gold-ink);font-weight:700}
.topbar a{color:#dbe4f2}
.topbar a:hover{color:var(--gold-2)}
.tb-gen{font-variant-numeric:tabular-nums;font-feature-settings:"tnum"}
/* HIG:窄屏顶栏收敛——隐藏长说明,按钮统一 30px 高,单行左对齐 */
@media(max-width:720px){
  .topbar .tb-l{display:none}
  .topbar .tb-r>a.tb-hide-m{display:none}
  .topbar .wrap{min-height:0;gap:8px;padding-top:4px;padding-bottom:4px}
  .topbar .tb-r{margin-left:0;width:100%;flex-wrap:nowrap;gap:8px}
  .topbar .tb-btn{min-height:30px;padding:3px 10px;font-size:0.7188rem}
  .topbar .tb-gen{font-size:0.7188rem}
  .topbar .tb-gen .gen-val{white-space:nowrap}
  .topbar .gen-label{display:none}
}

/* 跑马灯 */
.ticker{background:var(--gold-soft);border-bottom:1px solid var(--line);overflow:hidden}
.ticker-inner{display:flex;align-items:center;min-height:38px}
.ticker-label{flex:0 0 auto;display:flex;align-items:center;gap:var(--s-1);padding:0 var(--s-3) 0 24px;
  font-size:0.6875rem;font-weight:700;color:var(--gold-ink);letter-spacing:.6px;white-space:nowrap}
.ticker-view{overflow:hidden;flex:1;position:relative;
  -webkit-mask-image:linear-gradient(90deg,transparent,#000 24px,#000 calc(100% - 24px),transparent);
  mask-image:linear-gradient(90deg,transparent,#000 24px,#000 calc(100% - 24px),transparent)}
.ticker-track{display:flex;width:max-content;animation:marquee 46s linear infinite}
.ticker-view:hover .ticker-track{animation-play-state:paused}
@keyframes marquee{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.tk{display:inline-flex;align-items:baseline;gap:var(--s-2);padding:0 20px;white-space:nowrap;font-size:0.75rem;
  border-right:1px solid var(--line)}
.tk .tk-n{color:var(--ink-2);font-weight:600}
.tk .tk-v{font-weight:700;color:var(--ink)}
.tk .tk-c{font-size:0.6875rem;font-weight:700}

/* 导航 */
header.nav{position:sticky;top:0;z-index:60;background:var(--surface);
  border-bottom:1px solid var(--line)}
@supports(backdrop-filter:blur(1px)){
  header.nav{background:color-mix(in srgb,var(--surface) 90%,transparent);
    backdrop-filter:saturate(180%) blur(14px);-webkit-backdrop-filter:saturate(180%) blur(14px)}
}
.nav .wrap{display:flex;align-items:center;gap:var(--s-6);min-height:64px}
.brand{display:flex;align-items:center;gap:var(--s-3);flex:0 0 auto}
.brand-mark{width:36px;height:36px;border-radius:var(--r);display:grid;place-items:center;
  background:linear-gradient(145deg,#e6bd55,#b5840f);color:#231704;font-weight:800;font-size:0.875rem;
  letter-spacing:-.5px;box-shadow:0 4px 12px rgba(180,132,11,.28)}
.brand-txt strong{display:block;font-size:0.9375rem;line-height:1.15;letter-spacing:.3px}
.brand-txt small{display:block;font-size:0.6875rem;letter-spacing:1.4px;color:var(--sub);text-transform:uppercase;margin-top:3px}
.nav-menu{display:flex;align-items:center;gap:4px;flex:1}
.nav-menu a{font-size:0.8438rem;color:var(--ink-2);padding:8px 12px;border-radius:var(--r);transition:.15s;white-space:nowrap}
.nav-menu a:hover{background:var(--surface-2);color:var(--gold)}
.nav-menu a.active{color:var(--gold);font-weight:600}
.nav-act{display:flex;align-items:center;gap:var(--s-2);flex:0 0 auto}
.icon-btn{background:var(--surface-2);border:1px solid var(--line);color:var(--ink-2);
  border-radius:var(--r);padding:var(--s-2) var(--s-3);font-size:0.8125rem;cursor:pointer;transition:.15s;white-space:nowrap}
.icon-btn:hover{border-color:var(--gold-2);color:var(--gold)}
.nav-toggle{display:none;background:none;border:1px solid var(--line);color:var(--ink);
  border-radius:var(--r);padding:var(--s-2) var(--s-2);font-size:1.0625rem;cursor:pointer;line-height:1}

/* Hero */
.hero-wrap{padding:var(--s-6) 0 8px}
.hero{position:relative;overflow:hidden;border-radius:var(--r-lg);color:#fff;
  background:radial-gradient(900px 420px at 82% -10%,rgba(224,179,65,.26),transparent 62%),
             radial-gradient(600px 320px at 8% 110%,rgba(47,111,237,.18),transparent 60%),
             linear-gradient(125deg,#101a2d 0%,#16243d 52%,#0d1424 100%);
  box-shadow:var(--shadow-lg)}
.hero::before{content:"";position:absolute;inset:0;opacity:.16;pointer-events:none;
  background-image:linear-gradient(rgba(255,255,255,.09) 1px,transparent 1px),
                   linear-gradient(90deg,rgba(255,255,255,.09) 1px,transparent 1px);
  background-size:44px 44px;-webkit-mask-image:linear-gradient(90deg,#000,transparent 78%);
  mask-image:linear-gradient(90deg,#000,transparent 78%)}
.hero::after{content:"";position:absolute;right:-60px;top:-90px;width:320px;height:320px;border-radius:50%;
  border:1px solid rgba(224,179,65,.22);box-shadow:0 0 0 44px rgba(224,179,65,.045),0 0 0 88px rgba(224,179,65,.03)}
.hero-grid{position:relative;display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:32pt;
  padding:32pt 32pt 32pt;z-index:1}
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:0.6875rem;letter-spacing:1.2px;
  text-transform:uppercase;color:#e0b341;font-weight:700}
.eyebrow::before{content:"";width:18px;height:1px;background:#e0b341}
.hero h1{font-size:var(--fs-title);line-height:1.35;margin:var(--s-3) 0 8px;font-weight:700;letter-spacing:.3px}
.hero p.lead{color:#aab8cf;font-size:0.8438rem;margin:0 0 24px;max-width:430px}
.hero-price-box{display:flex;align-items:flex-end;gap:16px;flex-wrap:wrap}
.hero-price{font-size:3.625rem;line-height:1;font-weight:750;letter-spacing:-2px;color:#fff}
.hero-unit{font-size:0.875rem;color:#aab8cf;margin-bottom:var(--s-2)}
.hero-chg{display:inline-flex;align-items:center;gap:8px;margin-bottom:8px;font-size:0.875rem;font-weight:700;
  padding:var(--s-1) var(--s-3);border-radius:var(--r);background:rgba(255,255,255,.08);color:#e6edf8}
.hero-chg.up{color:#ff9a7d;background:rgba(212,56,13,.18)}
.hero-chg.down{color:#6fe0aa;background:rgba(18,155,99,.18)}
.hero-meta{margin-top:16px;display:flex;align-items:center;gap:16px;flex-wrap:wrap;color:#9fb0c9;font-size:0.7188rem}
.hero-meta span{display:inline-flex;align-items:center;gap:var(--s-1)}
.hero-side{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-content:center}
.hs{background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.1);border-radius:var(--r-lg);
  padding:var(--s-4) 16px;backdrop-filter:blur(6px)}
.hs .k{font-size:0.7188rem;color:#a9b8cf;display:flex;align-items:center;gap:var(--s-1)}
.hs .v{font-size:var(--s-5);font-weight:700;margin-top:var(--s-2);letter-spacing:-.5px}
.hs .t{font-size:0.6875rem;color:#8c9db8;margin-top:3px}
.hs .v.up{color:#ff8f72}.hs .v.down{color:#5fd6a0}

/* 概览卡 */
.ov-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:var(--s-3);margin:var(--s-4) 0 4px}
.ov{position:relative;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);
  padding:var(--s-4);box-shadow:var(--shadow);overflow:hidden;transition:transform .18s,box-shadow .18s}
.ov:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg)}
.ov::before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--gold-2);opacity:.85}
.ov:nth-child(2)::before{background:var(--accent)}
.ov:nth-child(3)::before{background:#8b5cf6}
.ov:nth-child(4)::before{background:#0ea5a5}
.ov .k{color:var(--sub);font-size:0.75rem;display:flex;align-items:center;justify-content:space-between;gap:8px}
.ov .ic{width:var(--s-6);height:26px;border-radius:var(--r);background:var(--gold-soft);color:var(--gold);
  display:grid;place-items:center;font-size:0.8125rem;flex:0 0 auto}
.ov-val{font-size:1.6875rem;font-weight:730;letter-spacing:-.7px;margin-top:var(--s-2);line-height:1.2}
.ov-val.up{color:var(--up)}.ov-val.down{color:var(--down)}
.ov .u{color:var(--sub);font-size:0.75rem;margin-left:4px;font-weight:400}
.ov .t{color:var(--sub);font-size:0.7188rem;margin-top:var(--s-1)}

/* 区块标题 */
.section{padding-top:14px}
.section-head{display:flex;align-items:flex-end;justify-content:space-between;gap:16px;margin-bottom:10px;flex-wrap:wrap}
.section-head .lbl{font-size:var(--fs-caption);letter-spacing:1.4px;text-transform:uppercase;color:var(--gold);font-weight:700}
.section-head h1,.section-head h2{letter-spacing:.5px;font-size:var(--fs-title);margin:var(--s-1) 0 0;letter-spacing:-.3px;font-weight:700}
.section-head p{color:var(--sub);font-size:0.8125rem;margin:var(--s-1) 0 0}
.section-head .side{color:var(--sub);font-size:0.75rem}
/* HIG:数据时间标签——按时效分层(实时/每日/T+1),构建期统一注入板块标题旁 */
.fresh-tag{display:inline-flex;align-items:center;gap:5px;vertical-align:middle;
  margin-left:10px;padding:3px 9px;border-radius:var(--r-pill);
  border:1px solid var(--line);background:var(--surface-2);color:var(--sub);
  font-size:0.6875rem;font-weight:600;letter-spacing:0;line-height:1.45;white-space:nowrap}
.fresh-tag::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--sub);flex:0 0 auto}
.fresh-tag.fresh-live{border-color:color-mix(in srgb,var(--gold-2) 35%,var(--line));
  background:var(--gold-soft);color:var(--gold-ink)}
.fresh-tag.fresh-live::before{background:var(--gold-2)}
.fresh-tag.fresh-daily{color:var(--ink-2)}
.fresh-tag.fresh-daily::before{background:var(--ink-2)}
.fresh-tag.fresh-t1{color:var(--sub)}
/* HIG:长文本阅读宽度上限(约 45-50 汉字/行),避免 1660 容器里行长过长 */
.section-head p,.hint,.tfoot,.doc p,.doc li,.doc h2,.doc h3,
.card > p,.dr-body,.steps{max-width:760px}

/* 卡片 / 表格 */
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);
  padding:10px;box-shadow:none;transition:border-color .15s}
.card:hover{border-color:var(--gold-2)}
.card-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:16px;flex-wrap:wrap}
.card-head h3{font-size:var(--fs-body);margin:0;display:flex;align-items:center;gap:8px;font-weight:700}
.card-head h3::before{content:"";width:3px;height:15px;border-radius:var(--r-sm);background:var(--gold-2)}
.badge{display:inline-flex;align-items:center;gap:var(--s-1);font-size:0.6875rem;color:var(--sub);
  background:var(--surface-2);border:1px solid var(--line);border-radius:var(--r-lg);padding:4px var(--s-2)}
table{width:100%;border-collapse:collapse;font-size:0.8438rem}
th,td{padding:8px var(--s-2);text-align:right;border-bottom:1px solid var(--line-2);white-space:nowrap}
th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}
th{color:var(--sub);font-weight:600;font-size:0.7188rem;letter-spacing:.3px;background:var(--surface-2)}
tbody tr{transition:background .15s}
tbody tr:hover{background:var(--surface-2)}
tbody tr:last-child td{border-bottom:none}
.lbl{font-weight:650}.sym{color:var(--sub);font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:0.75rem}
.num{font-variant-numeric:tabular-nums}.strong{font-weight:730;color:var(--ink);font-size:0.9375rem}
.unit{color:var(--sub);font-size:0.75rem}
.chg{font-weight:700;font-size:0.7812rem}
.spark{width:76px;height:26px;display:block;margin-left:auto}
.tfoot{margin-top:12px;color:var(--sub);font-size:var(--fs-caption);line-height:1.7}

/* 图表 */
.charts{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.charts .card{overflow-x:auto;-webkit-overflow-scrolling:touch}
.charts .full{grid-column:1/-1}
.chart-box{height:262px;position:relative}
.chart-box.tall{height:280px}
.chip-row{display:flex;gap:var(--s-2);flex-wrap:wrap}
.chip{font-size:0.6875rem;padding:4px var(--s-2);border-radius:var(--r-lg);background:var(--surface-2);
  border:1px solid var(--line);color:var(--sub)}

/* 提醒 */
.alert-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:20px}
.alert-row{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}
.sym-multi{display:flex;flex-wrap:wrap;gap:var(--s-1);margin:4px 0;max-height:132px;overflow-y:auto;scrollbar-width:thin;
  padding:8px;border:1px solid var(--line);border-radius:var(--r-sm);background:var(--surface-2)}
.sym-multi .sp{font-size:0.6875rem;color:var(--ink-2);padding:3px var(--s-2);border-radius:var(--r-lg);cursor:pointer;
  border:1px solid var(--line);background:var(--surface);transition:.12s;white-space:nowrap;user-select:none}
.sym-multi .sp:hover{color:var(--gold);border-color:var(--gold-2)}
.sym-multi .sp.on{color:var(--on-gold);background:var(--gold);border-color:var(--gold);font-weight:650}
.mail-box{margin-top:var(--s-3);padding:12px var(--s-3);border:1px solid var(--line);border-radius:var(--r-sm);background:var(--surface-2)}
.mail-box .hint{margin-bottom:8px}
.alert-row select,.alert-row input{background:var(--surface-2);border:1px solid var(--line);
  color:var(--ink);border-radius:var(--r-sm);padding:var(--s-2) var(--s-3);font-size:0.8438rem;min-width:0}
.alert-row input{width:126px}
.btn{background:var(--gold);color:var(--on-gold);border:none;border-radius:var(--r);
  padding:var(--s-2) var(--s-3);font-size:0.8438rem;font-weight:600;cursor:pointer;
  transition:background .15s,transform .1s,box-shadow .15s;display:inline-flex;align-items:center;
  justify-content:center;gap:var(--s-1)}
.btn:hover{background:var(--gold-2)}
.btn:active{transform:scale(.98)}
.btn:disabled,.btn[aria-disabled=true]{opacity:.45;cursor:not-allowed;pointer-events:none}
.btn.is-loading{position:relative;color:transparent!important;pointer-events:none}
.btn.is-loading::after{content:"";position:absolute;width:14pt;height:14pt;
  border:2pt solid currentColor;border-right-color:transparent;border-radius:var(--r-pill);
  animation:spin .7s linear infinite;top:50%;left:50%;margin:-7pt 0 0 -7pt;
  border-color:var(--on-gold);border-right-color:transparent}
@keyframes spin{to{transform:rotate(360deg)}}
.btn.ghost{background:var(--surface-2);border:1px solid var(--line);color:var(--ink-2)}
.btn.ghost:hover{border-color:var(--gold-2);color:var(--gold);background:var(--gold-soft)}
/* HIG:按钮主次层级——主操作实心、次操作描边、三级文字;小尺寸按钮默认走次要层级 */
.btn.primary{background:var(--gold);color:var(--on-gold);border-color:transparent}
.btn.secondary{background:var(--surface-2);border:1px solid var(--line);color:var(--ink-2)}
.btn.secondary:hover{border-color:var(--gold-2);color:var(--gold);background:var(--gold-soft)}
.btn.quiet{background:transparent;border:1px solid transparent;color:var(--sub)}
.btn.quiet:hover{color:var(--gold);background:var(--gold-soft)}
.btn.mini{font-size:0.75rem;padding:5px 10px;border-radius:var(--r-sm);
  background:var(--surface-2);border:1px solid var(--line);color:var(--ink-2);font-weight:600}
.btn.mini:hover{border-color:var(--gold-2);color:var(--gold);background:var(--gold-soft)}
.btn.mini.gold,.btn.mini.primary{background:var(--gold);color:var(--on-gold);border-color:transparent}
.hint{color:var(--sub);font-size:0.7188rem;line-height:1.75;margin-top:12px}
#alertList{list-style:none;padding:0;margin:0;display:flex;flex-direction:column;gap:8px}
#alertList li{display:flex;align-items:center;gap:var(--s-2);background:var(--surface-2);
  border:1px solid var(--line);border-radius:var(--r-sm);padding:var(--s-2) var(--s-3);font-size:0.8438rem}
.alert-empty{color:var(--sub);font-size:0.8125rem;justify-content:center;padding:20px!important}
.a-sym{font-weight:650}.a-cond{color:var(--sub)}.a-val{font-weight:650;font-variant-numeric:tabular-nums}
.a-del{margin-left:auto;background:none;border:none;color:var(--sub);cursor:pointer;font-size:0.875rem;padding:2px var(--s-1)}
.a-del:hover{color:var(--up)}
.steps{margin:0 0 var(--s-3);padding-left:var(--s-4);color:var(--ink-2);font-size:0.7812rem;line-height:1.9}

/* 科普 */
.prose-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.prose-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);
  padding:var(--s-5);box-shadow:var(--shadow)}
.prose-card .no{font-size:0.6875rem;letter-spacing:1px;color:var(--gold);font-weight:700}
.prose-card h3{font-size:1rem;margin:8px 0 var(--s-2);letter-spacing:-.2px}
.prose-card p{color:var(--ink-2);font-size:0.8438rem;margin:0 0 var(--s-2);line-height:1.85}
.prose-card p:last-child{margin-bottom:0}
.faq-list{margin-top:16px;background:var(--surface);border:1px solid var(--line);
  border-radius:var(--r);overflow:hidden;box-shadow:var(--shadow)}
.faq-list details{border-bottom:1px solid var(--line-2)}
.faq-list details:last-child{border-bottom:none}
.faq-list summary{padding:var(--s-4) 20px;cursor:pointer;font-size:0.875rem;font-weight:600;
  display:flex;align-items:center;gap:var(--s-2);list-style:none}
.faq-list summary::-webkit-details-marker{display:none}
.faq-list summary::before{content:"+";color:var(--gold);font-size:1.0625rem;font-weight:600;line-height:1}
.faq-list details[open] summary::before{content:"−"}
.faq-list details[open] summary{color:var(--gold)}
.faq-list .ans{padding:0 20px var(--s-4) 32pt;color:var(--ink-2);font-size:0.8438rem;line-height:1.85}

/* 广告位 */
.ad-slot{margin:var(--s-5) 0;border:1px dashed var(--line);border-radius:var(--r);padding:16px;
  text-align:center;color:var(--sub);font-size:0.7188rem;background:var(--surface-2);min-height:60px}
.ad-slot.ad-active{border-style:solid;background:transparent;padding:8px}

/* 说明条 */
.note-strip{display:flex;align-items:center;gap:var(--s-3);flex-wrap:wrap;background:var(--surface);
  border:1px solid var(--line);border-radius:var(--r);padding:16px 20px;margin-top:var(--s-5);box-shadow:var(--shadow)}
.note-strip .ni{width:34px;height:34px;border-radius:var(--r);background:var(--gold-soft);color:var(--gold);
  display:grid;place-items:center;font-size:1rem;flex:0 0 auto}
.note-strip .nt{flex:1;min-width:220px}
.note-strip strong{font-size:0.8438rem;display:block}
.note-strip span{font-size:0.75rem;color:var(--sub)}

/* 页脚 */
footer.site{margin-top:52px;background:var(--brand);color:#98a8c0;font-size:0.7812rem}
.foot-grid{display:grid;grid-template-columns:2fr 1fr 1fr 1fr 1fr 1.2fr;gap:16px;padding:var(--s-6) 0 var(--s-4);font-size:0.75rem}
.foot-brand .brand-txt strong{color:#fff}
.foot-brand p{margin:var(--s-3) 0 0;font-size:0.7812rem;line-height:1.9;max-width:290px}
.foot-col h4{color:#fff;font-size:0.8125rem;margin:0 0 var(--s-3);font-weight:650}
.foot-col a{display:block;padding:var(--s-1) 0;color:#98a8c0;font-size:0.7812rem}
.foot-col a:hover{color:var(--gold-2);text-decoration:underline;text-underline-offset:3px}
.foot-bottom{border-top:1px solid var(--line);padding:12px 0 20px;font-size:0.6875rem;color:var(--sub);line-height:1.7}
.foot-bottom strong{color:#b9c6da}
.foot-bottom a{color:#b9c6da;text-decoration:none}
.foot-bottom a:hover{color:var(--gold-2);text-decoration:underline;text-underline-offset:3px}

/* 悬浮 */
.back-top{position:fixed;right:22px;bottom:22px;width:42px;height:42px;border-radius:var(--r);
  background:var(--surface);border:1px solid var(--line);color:var(--ink-2);cursor:pointer;
  box-shadow:var(--shadow-lg);display:none;place-items:center;font-size:1.0625rem;z-index:50}
.back-top.show{display:grid}
.back-top:hover{color:var(--gold);border-color:var(--gold-2)}

/* 内页 */
.page-hero{padding:32pt 0 var(--s-1)}
.page-hero .eyebrow{color:var(--gold)}
.page-hero h1{font-size:var(--fs-large-title);margin:var(--s-2) 0 8px;letter-spacing:-.5px}
.page-hero p{color:var(--sub);font-size:0.875rem;margin:0;max-width:720px}
.doc{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);
  padding:32pt 32pt;box-shadow:var(--shadow);margin-top:var(--s-5)}
.doc h2{font-size:var(--fs-subtitle);margin:32pt 0 var(--s-2);padding-top:var(--s-5);border-top:1px solid var(--line-2)}
.doc h2:first-child{margin-top:0;padding-top:0;border-top:none}
.doc h3{font-size:var(--fs-body);margin:20px 0 8px}
.doc p,.doc li{color:var(--ink-2);font-size:0.875rem;line-height:1.95}
.doc ul{padding-left:20px;margin:8px 0}
.doc code{background:var(--surface-2);border:1px solid var(--line);border-radius:var(--r-sm);
  padding:2px var(--s-2);font-size:0.7812rem;color:var(--gold-ink)}
.doc .muted{color:var(--sub);font-size:0.7812rem}
.doc .callout{background:var(--gold-soft);border-left:3px solid var(--gold-2);
  padding:var(--s-3) var(--s-4);border-radius:0 var(--r-sm) var(--r-sm) 0;margin:16px 0}
.doc .callout p{margin:0;color:var(--gold-ink);font-size:0.8125rem}

/* 响应式 */
@media(max-width:1024px){
  .hero-grid{grid-template-columns:1fr;gap:24px;padding:32px}
  .hero-side{grid-template-columns:repeat(4,1fr)}
  .ov-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
  .foot-grid{grid-template-columns:repeat(4,1fr);gap:var(--s-5);padding:32pt 0 var(--s-6)}
  .foot-brand{grid-column:1/-1}
  .foot-brand p{max-width:none}
}
@media(max-width:900px){
  .nav-menu{display:none;position:absolute;top:64px;left:0;right:0;background:var(--surface);
    border-bottom:1px solid var(--line);flex-direction:column;align-items:stretch;padding:var(--s-2) var(--s-4) 16px;
    box-shadow:var(--shadow-lg)}
  .nav-menu.open{display:flex}
  .nav-menu a{padding:var(--s-3) 12px}
  .nav-toggle{display:block}
  .nav .wrap{gap:12px}
  .charts{grid-template-columns:1fr}
  .charts .full{grid-column:auto}
  .prose-grid{grid-template-columns:1fr}
  .alert-grid{grid-template-columns:1fr}
}
@media(max-width:720px){
  .wrap{padding:0 16px}
  html{scroll-padding-top:140px}
  .ticker-label{padding-left:16px}
  .hero-grid{padding:20px 16px}
  .hero h1{font-size:var(--s-5)}
  .hero-price{font-size:2.875rem;letter-spacing:-1.5px}
  .hero-chg{flex-basis:100%;max-width:max-content;margin:2px 0 0}
  .hero-side{grid-template-columns:1fr 1fr}
  .ov-grid{gap:var(--s-2)}
  .ov{padding:var(--s-3)}
  .ov-val{font-size:var(--s-5)}
  .section{padding-top:12px}
  .section-head h2{font-size:var(--s-5)}
  .card{padding:12px}
  .chart-box{height:230px}
  .doc{padding:var(--s-5) 20px}
  .foot-grid{grid-template-columns:1fr 1fr;gap:16px 20px;padding:20px 0 16px}
  .foot-brand{grid-column:1/-1}
  .foot-brand p{margin-top:8px;font-size:0.75rem;line-height:1.7}
  .foot-col h4{margin-bottom:8px;font-size:0.7812rem}
  .foot-col a{padding:4px 0;font-size:0.75rem}
  table,thead,tbody,th,td,tr{display:block}
  thead{display:none}
  tbody tr{border:1px solid var(--line);border-radius:var(--r);margin-bottom:var(--s-2);padding:var(--s-1) 12px;background:var(--surface-2)}
  td{display:flex;justify-content:space-between;align-items:center;padding:8px 2px;border:none;text-align:right;white-space:normal}
  td::before{content:attr(data-label);color:var(--sub);font-size:0.75rem;font-weight:600;text-align:left;flex:0 0 auto}
  td.lbl,td.sym{text-align:right}
  .spark{width:64px}
}

@media(max-width:420px){
  .hero-side{grid-template-columns:1fr 1fr;gap:var(--s-2)}
  .hs{padding:12px}
  .hs .v{font-size:var(--s-5)}
  .ov-grid{grid-template-columns:1fr}
  .foot-grid{gap:var(--s-3) 16px}
  .topbar .tb-r{width:100%;margin-left:0;padding-bottom:var(--s-1)}
}
@media(max-width:360px){
  .hero-side{grid-template-columns:1fr}
}
button, .fbtn, .tq-tabs a, .tq-tools a, .heat{cursor:pointer}
button:active, .fbtn:active{transform:scale(.97)}
@media(prefers-reduced-motion:reduce){
  *,*::before,*::after{animation-duration:.001ms!important;animation-iteration-count:1!important;
    transition-duration:.001ms!important;scroll-behavior:auto!important}
  html{scroll-behavior:auto}
  /* 跑马灯降级为静态可横向滚动，信息不丢失 */
  .ticker-track{animation:none!important}
  .ticker-view{overflow-x:auto;-webkit-mask-image:none;mask-image:none}
  /* 状态反馈类保留极短的透明度变化，禁用位移/缩放 */
  .btn:active{transform:none}
}

/* ============ 实物金价参考 ============ */
.phys-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--s-3)}
.phys-card{position:relative;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);
  padding:var(--s-4);box-shadow:var(--shadow);overflow:hidden;transition:transform .18s,box-shadow .18s}
.phys-card:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg)}
.phys-card.real{border-color:color-mix(in srgb,var(--gold-2) 45%,var(--line))}
.phys-card.real::before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--gold)}
.phys-card .pk{display:flex;align-items:center;gap:8px;color:var(--sub);font-size:0.75rem;font-weight:600}
.phys-card .pk .dot{width:8px;height:8px;border-radius:50%;background:var(--gold-2);flex:0 0 auto}
.phys-card .pv{font-size:1.5625rem;font-weight:730;letter-spacing:-.6px;margin-top:var(--s-2);line-height:1.1}
.phys-card .pu{color:var(--sub);font-size:0.7188rem;margin-left:4px;font-weight:400}
.phys-card .pn{color:var(--sub);font-size:0.7188rem;margin-top:8px;line-height:1.6}
.assume-row{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:16px 0 4px}
.assume-row .a-item{display:flex;flex-direction:column;gap:var(--s-1)}
.assume-row label{font-size:var(--s-3);color:var(--sub)}
.assume-row input{width:80px;background:var(--surface-2);border:1px solid var(--line);color:var(--ink);
  border-radius:var(--r);padding:var(--s-2) var(--s-2);font-size:0.8438rem}
.btn.mini{padding:var(--s-1) var(--s-3);font-size:0.7812rem}
.phys-note{color:var(--sub);font-size:0.7188rem;line-height:1.8;margin-top:var(--s-3)}
.phys-note b{color:var(--gold-ink)}

/* ============ 工具计算器 ============ */
.tool-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.tool-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:20px;box-shadow:var(--shadow)}
.tool-card h3{font-size:0.9375rem;margin:0 0 var(--s-3);display:flex;align-items:center;gap:8px;font-weight:700}
.tool-card h3::before{content:"";width:3px;height:15px;border-radius:var(--r-sm);background:var(--accent)}
.field{display:flex;flex-direction:column;gap:var(--s-1);margin-bottom:var(--s-3)}
.field label{font-size:0.75rem;color:var(--sub)}
.field input,.field select{background:var(--surface-2);border:1px solid var(--line);color:var(--ink);
  border-radius:var(--r);padding:var(--s-2) var(--s-3);font-size:0.8438rem;width:100%}
.field .hintu{font-size:0.6875rem;color:var(--sub);margin-top:-2px}
.tool-out{margin-top:8px;padding:var(--s-3) 16px;border-radius:var(--r-sm);background:var(--gold-soft);
  color:var(--gold-ink);font-size:0.8438rem;line-height:1.85;border:1px solid color-mix(in srgb,var(--gold-2) 30%,var(--line))}
.tool-out b{font-size:1.1875rem;color:var(--gold-ink);font-variant-numeric:tabular-nums}
.tool-card .src{font-size:0.6875rem;color:var(--sub);margin-top:var(--s-2);line-height:1.7}

/* ============ 术语表 ============ */
.glossary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--s-3)}
.gloss{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-sm);padding:var(--s-4) var(--s-4);box-shadow:var(--shadow)}
.gloss h4{margin:0 0 var(--s-1);font-size:0.8438rem;color:var(--gold-ink);display:flex;align-items:center;gap:8px;font-weight:700}
.gloss h4::before{content:"";width:6px;height:6px;border-radius:var(--r-sm);background:var(--gold-2);flex:0 0 auto}
.gloss p{margin:0;font-size:0.7812rem;color:var(--ink-2);line-height:1.75}

/* ============ 快捷入口 / 相关板块 ============ */
.quick-row{display:flex;flex-wrap:wrap;gap:var(--s-2);margin-top:var(--s-4)}
.quick-row a{padding:var(--s-2) 16px;border:1px solid var(--line);border-radius:var(--r-lg);font-size:0.8125rem;
  background:var(--surface);color:var(--ink-2);box-shadow:var(--shadow);transition:.15s;white-space:nowrap}
.quick-row a:hover{border-color:var(--gold-2);color:var(--gold);background:var(--gold-soft)}
select{background:var(--surface-2);color:var(--ink);border:1px solid var(--line);border-radius:var(--r);padding:var(--s-1) var(--s-2);font-size:0.7812rem;font-family:inherit;cursor:pointer;appearance:none;-webkit-appearance:none;background-image:url("data:image/svg+xml;charset=utf-8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M1 1l4 4 4-4' stroke='%23999' fill='none'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 10px center;padding-right:var(--s-6)}
select:focus{outline:none;border-color:var(--gold-2)}
.tb-btn{background:rgba(184,134,11,.14);border:1px solid var(--gold-2);color:var(--gold);padding:4px var(--s-3);border-radius:var(--r-pill);font-weight:650;white-space:nowrap}
.tb-btn.gold{background:var(--gold);color:var(--on-gold)}
.tb-btn:hover{filter:brightness(1.1)}
@keyframes sk{0%{background-position:200% 0}100%{background-position:-200% 0}}
.skel{background:linear-gradient(90deg,var(--surface-2) 25%,var(--line) 50%,var(--surface-2) 75%);background-size:200% 100%;animation:sk 1.2s infinite;border-radius:var(--r)}
.skel-box{position:absolute;inset:0;z-index:1}
.tq-chart,.chart-box{position:relative}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.sh-sug{position:absolute;top:100%;left:0;right:0;min-width:240px;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);margin-top:var(--s-1);box-shadow:0 8px 28px rgba(15,20,35,.14);max-height:320px;overflow:auto;z-index:60}
.sh-sug a{display:flex;justify-content:space-between;align-items:center;padding:var(--s-2) var(--s-3);color:var(--ink);font-size:0.7812rem;cursor:pointer;text-decoration:none}
.sh-sug a:hover{background:var(--gold-soft)}
.sh-sug a .s-mod{font-size:0.6875rem;color:var(--sub)}
.subnav-search{position:relative;margin-left:var(--s-2)}
.subnav-search input{width:180px;border:1px solid var(--line);border-radius:var(--r);padding:var(--s-1) var(--s-2);font-size:0.75rem;background:var(--surface);color:var(--ink);outline:none}
.subnav-search input:focus{border-color:var(--gold-2);width:220px}
.subnav-search .sh-sug{right:0}
.shc{display:inline-flex;align-items:center;gap:var(--s-1);background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:var(--s-1) 12px;font-size:0.7812rem;font-weight:600;color:var(--ink);transition:.15s}
.shc:hover{border-color:var(--gold-2);background:var(--gold-soft)}
.promo-bar{background:linear-gradient(90deg,#0e1626 0%,#1b3a5c 45%,#0e1626 100%);color:#e8eef5;font-size:0.7812rem;position:relative;z-index:80;overflow:hidden}
.promo-bar .pb-in{max-width:1280px;margin:0 auto;display:flex;align-items:center;gap:12px;padding:8px 16px;flex-wrap:wrap}
.pb-badge{background:var(--gold);color:var(--on-gold);border-radius:var(--r-sm);padding:2px 8px;font-weight:700;font-size:0.6875rem;white-space:nowrap}
.pb-text{flex:1;min-width:260px;line-height:1.5}
.pb-text b{color:#f5c542}
.promo-bar .pb-cta{background:#f5c542;color:#0e1626;border-radius:var(--r-pill);padding:3px 10px;font-weight:700;font-size:0.7188rem;white-space:nowrap;text-decoration:none;min-height:26px;max-height:26px;display:inline-flex;align-items:center}
.pb-cta:hover{filter:brightness(1.08)}
.pb-x{background:none;border:none;color:#8895a8;font-size:1rem;cursor:pointer;padding:2px var(--s-1);line-height:1}
.pb-x:hover{color:#fff}
/* HIG:窄屏会员横条——文案独占一行,按钮紧凑同行,关闭钮靠右 */
@media(max-width:720px){
  .promo-bar .pb-in{padding:6px 12px;gap:8px}
  .promo-bar .pb-badge{display:none}
  .promo-bar .pb-text{flex:1 1 100%;min-width:0;font-size:0.7188rem;line-height:1.5;
    white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .promo-bar .pb-cta{min-height:28px;max-height:28px;padding:3px 12px;display:inline-flex;align-items:center}
  .promo-bar .pb-x{min-height:28px;max-height:28px;margin-left:auto;line-height:1}
}
.rel-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:var(--s-3)}
.rel{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-sm);padding:16px;box-shadow:var(--shadow);transition:.15s}
.rel:hover{transform:translateY(-2px);box-shadow:var(--shadow-lg);border-color:color-mix(in srgb,var(--gold-2) 40%,var(--line))}
.rel .rt{font-size:0.875rem;font-weight:700;display:flex;align-items:center;gap:var(--s-2)}
.rel .rt::before{content:"◈";color:var(--gold-2)}
.rel p{margin:var(--s-2) 0 0;font-size:0.75rem;color:var(--sub);line-height:1.65}

@media(max-width:900px){
  .phys-grid,.glossary,.tool-grid{grid-template-columns:1fr}
  .rel-grid{grid-template-columns:1fr 1fr}
}
@media(max-width:540px){
  .rel-grid{grid-template-columns:1fr}
}

/* ============ 一级导航：大标签（与二级条明确区分） ============ */
.nav-top{display:flex;align-items:stretch;gap:0}
.nav-menu{display:flex;align-items:stretch;gap:0;flex:1;margin-left:var(--s-4)}
.nav-menu .ntab{display:inline-flex;align-items:center;padding:0 var(--s-5);font-size:1rem;font-weight:750;
  color:var(--ink-2);letter-spacing:.5px;border-bottom:3px solid transparent;transition:.15s;white-space:nowrap}
.nav-menu .ntab:hover{color:var(--gold)}
.nav-menu .ntab.active{color:var(--gold);border-bottom-color:var(--gold);background:var(--gold-soft)}
@media(max-width:900px){
  .nav-menu{display:none;position:absolute;top:64px;left:0;right:0;background:var(--surface);
    border-bottom:1px solid var(--line);flex-direction:column;padding:8px;z-index:70}
  .nav-menu.open{display:flex}
  .nav-menu .ntab{padding:var(--s-3) var(--s-4);border-bottom:1px solid var(--line-2);border-left:3px solid transparent}
  .nav-menu .ntab.active{border-bottom-color:var(--line-2);border-left-color:var(--gold)}
}

/* ============ 快讯流 ============ */
.news-list{display:flex;flex-direction:column;gap:0}
.news-item{display:flex;gap:var(--s-3);padding:12px 4px;border-bottom:1px solid var(--line);align-items:flex-start}
.news-item:last-child{border-bottom:none}
.news-item .n-time{flex:0 0 88px;font-size:0.7188rem;color:var(--sub);font-variant-numeric:tabular-nums;padding-top:2px}
.news-item .n-body{flex:1}
.news-item .n-title{font-size:var(--s-3);font-weight:650;line-height:1.5;margin-bottom:4px}
.news-item .n-text{font-size:var(--s-3);color:var(--ink-2);line-height:1.7}
.news-item .n-src{flex:0 0 60px;font-size:0.6875rem;color:var(--sub);text-align:right;padding-top:2px}
.news-item.hot .n-title{color:var(--gold-ink)}
.news-empty{padding:32pt;text-align:center;color:var(--sub);font-size:0.8125rem}

/* ============ 财经日历 ============ */
.cal-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--s-3)}
.cal-item{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-sm);padding:16px;
  box-shadow:var(--shadow);border-left:4px solid var(--line)}
.cal-item.imp-high{border-left-color:#e11d48}
.cal-item.imp-mid{border-left-color:var(--gold-2)}
.cal-item.imp-low{border-left-color:#6b7280}
.cal-item .ci-date{font-size:0.7188rem;color:var(--sub);font-variant-numeric:tabular-nums;letter-spacing:.3px}
.cal-item .ci-name{font-size:0.875rem;font-weight:700;margin:var(--s-1) 0 var(--s-1);line-height:1.45}
.cal-item .ci-meta{font-size:0.7188rem;color:var(--sub);line-height:1.7}
.cal-item .ci-imp{display:inline-flex;align-items:center;gap:4px;font-size:0.6875rem;font-weight:700;
  padding:2px 8px;border-radius:var(--r-lg);margin-top:8px}
.imp-high .ci-imp{background:color-mix(in srgb,#e11d48 12%,transparent);color:#e11d48}
.imp-mid .ci-imp{background:var(--gold-soft);color:var(--gold-ink)}
.imp-low .ci-imp{background:color-mix(in srgb,#6b7280 12%,transparent);color:#6b7280}
.fomc-table{width:100%;border-collapse:collapse;font-size:0.7812rem;margin-top:8px}
.fomc-table th{font-size:var(--s-3);color:var(--sub);text-align:left;padding:8px var(--s-2);background:var(--surface-2);font-weight:650}
.fomc-table td{padding:var(--s-2);border-bottom:1px solid var(--line);color:var(--ink-2);vertical-align:top}
.fomc-table tr:last-child td{border-bottom:none}
.fomc-table .star{color:var(--gold);font-weight:700}

/* ============ 投资学院 ============ */
.acad-cats{display:flex;flex-wrap:wrap;gap:var(--s-2);margin-bottom:20px}
.acad-cat{padding:8px 16px;border:1px solid var(--line);border-radius:var(--r-lg);font-size:0.7812rem;font-weight:600;
  background:var(--surface);color:var(--ink-2);cursor:pointer;transition:.15s}
.acad-cat:hover{border-color:var(--gold-2);color:var(--gold);background:var(--gold-soft)}
.acad-cat.sel{background:var(--gold);color:var(--on-gold);border-color:var(--gold)}
.acad-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-sm);padding:20px;
  box-shadow:var(--shadow);transition:.15s;display:flex;flex-direction:column}
.acad-card:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg)}
.acad-card .a-tag{display:inline-block;font-size:0.6875rem;font-weight:700;letter-spacing:.4px;padding:2px var(--s-2);
  border-radius:var(--r-lg);background:var(--gold-soft);color:var(--gold-ink);margin-bottom:var(--s-2);align-self:flex-start}
.acad-card h3{font-size:0.9375rem;margin:0 0 8px;line-height:1.5;font-weight:700}
.acad-card p{margin:0;font-size:0.7812rem;color:var(--ink-2);line-height:1.75;flex:1}
.acad-card .a-no{font-size:0.6875rem;color:var(--sub);margin-top:12px;letter-spacing:.5px}

/* ============ 数据中心指标卡 ============ */
.ind-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:var(--s-3)}
.ind-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-sm);padding:var(--s-4);
  box-shadow:var(--shadow);text-align:center}
.ind-card .ik{font-size:0.7188rem;color:var(--sub);font-weight:600;margin-bottom:8px}
.ind-card .iv{font-size:1.5rem;font-weight:730;letter-spacing:-.5px;font-variant-numeric:tabular-nums}
.ind-card .iu{font-size:0.6875rem;color:var(--sub);margin-top:var(--s-1)}
.ind-card .iv.up{color:#d4380d}
.ind-card .iv.down{color:#129b63}

@media(max-width:900px){
  .cal-grid{grid-template-columns:1fr}
  .ind-grid{grid-template-columns:1fr 1fr}
}
@media(max-width:540px){
  .ind-grid{grid-template-columns:1fr}
}

/* ============ 常驻二级导航条（小字轻量,与一级大标签区分） ============ */
/* 顶部两行横向导航常驻：主导航 sticky top:0(z60)，二级导航 sticky top:65(z59)。
   主导航实测高 65px，二级 top 设为 65 与之精确衔接，避免 1px 重叠遮挡。
   注意：JS 锚点滚动需按两行总高做偏移，否则目标板块被导航遮住。 */
.subnav{background:var(--surface-2);border-bottom:1px solid var(--line);
  position:sticky;top:65px;z-index:59}
/* 二级导航条：一行放不下自动换行成两行（用户要求），不再横向滚动隐藏入口。
   两行导航整体 sticky 常驻，锚点偏移由 JS 按实际高度动态计算。 */
.subnav-inner{display:flex;align-items:center;gap:8px 12px;min-height:36px;flex-wrap:wrap;min-width:0}
.subnav-home{font-size:0.7188rem;color:var(--sub);white-space:nowrap;flex:0 0 auto}
.subnav-home a{color:var(--sub)}
.subnav-home a:hover{color:var(--gold)}
.subnav-home i{font-style:normal;margin:0 3px;opacity:.5}
.subnav-home b{color:var(--ink-2);font-weight:650}
/* 横向滚动容器：min-width:0 是 flex 子项可收缩的关键，否则 overflow 不生效 */
.subnav-links{display:flex;align-items:center;gap:0;flex-wrap:wrap;flex:1 1 auto;min-width:0}
.subnav-links a{font-size:0.75rem;color:var(--sub);padding:6px var(--s-3);font-weight:500;white-space:nowrap;flex:0 0 auto;transition:.13s;min-height:var(--tap);
  border-right:1px solid var(--line)}
/* 当前栏目高亮：点击哪个哪个亮（JS 切换 .on） */
.subnav-links a.on,.subnav-links a:hover{color:var(--on-gold);background:var(--gold);border-color:var(--gold);font-weight:650}
.subnav-links a:last-child{border-right:none}
@media(max-width:640px){
  .subnav-inner{gap:var(--s-1);padding:var(--s-1) 20px}
  /* 手机保留"首页"入口(HIG:导航不丢功能)，仅缩写省空间 */
  .subnav-home{font-size:0.6875rem;max-width:72px;overflow:hidden}
  .subnav-home i,.subnav-home b{display:none}
  .subnav-links a{border-right:none;padding:6px var(--s-3);border-radius:var(--r);min-height:var(--tap);background:color-mix(in srgb,var(--ink) 4%,transparent);border:1px solid transparent}
}

/* ============ 双栏门户布局（左栏已移除，主栏 + 右栏） ============ */
.portal{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:12px;align-items:start;margin:12px 0}
.portal-r{position:sticky;top:12px;display:flex;flex-direction:column;gap:12px;
  max-height:calc(100vh - 24px);overflow-y:auto;scrollbar-width:thin;
  scrollbar-color:var(--line) transparent;padding-right:2px}
.pmod{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-sm);overflow:hidden}
.pmod-h{padding:8px 12px;font-size:0.8125rem;font-weight:750;color:var(--ink);background:var(--surface-2);
  border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between}
.pmod-h::before{content:"";width:3px;height:13px;background:var(--gold);border-radius:var(--r-sm);margin-right:8px;flex:0 0 auto}
.pmod-h .more{font-size:0.6875rem;color:var(--sub);font-weight:500}
.pmod-h .more:hover{color:var(--gold)}
.pmod-b{padding:8px var(--s-2);font-size:0.7812rem}
.pmod-b .mini-list{list-style:none;margin:0;padding:0}
.pmod-b .mini-list li{padding:var(--s-1) 8px;border-bottom:1px dashed var(--line-2);line-height:1.55;border-radius:var(--r);transition:.12s}
.pmod-b .mini-list li:last-child{border-bottom:none}
.pmod-b .mini-list a{color:var(--ink-2);font-size:0.75rem;transition:.12s}
.mini-list li a::after{content:" ›";color:var(--gold-2);font-weight:700}
.mini-list li:hover{background:var(--surface-2)}
.mini-list li:hover a{color:var(--gold)}
.pmod-b .mini-list a:hover{color:var(--gold)}
.pmod-b .mini-list .t{color:var(--sub);font-size:0.6875rem;margin-right:var(--s-1);font-variant-numeric:tabular-nums}
.side-nav{list-style:none;margin:0;padding:0}
.side-nav li a{display:block;padding:var(--s-2) var(--s-2);font-size:0.7812rem;color:var(--ink-2);border-radius:var(--r-sm);line-height:1.5}
.side-nav li a:hover{background:var(--gold-soft);color:var(--gold)}
.side-nav li a.cur{background:var(--gold-soft);color:var(--gold);font-weight:650}
/* 板块间距唯一来源：所有直接子元素统一 20pt，不再叠加各板块自身 margin/padding。
   HIG 间距刻度：20pt 属标准增量，板块之间留白一致，移除顶部滚动后的断层感。 */
.portal-main{display:flex;flex-direction:column;gap:var(--s-5);min-width:0}
.portal-main>.core-cards{margin:0}
.portal-main>.hero-wrap{padding:0;margin:0}
.portal-main>.section{padding-top:0}
.portal-main>.ticker,.portal-main>.search-hero{margin:0}

/* 模块盒（中栏,金投网式标题栏+更多） */
.m\boxed{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-sm);overflow:hidden}
.mbox-h{padding:var(--s-2) var(--s-3);font-size:0.875rem;font-weight:750;background:var(--surface-2);border-bottom:1px solid var(--line);
  display:flex;align-items:center;justify-content:space-between}
.mbox-h .mh-l{display:flex;align-items:center;gap:8px}
.mbox-h .mh-l::before{content:"";width:3px;height:15px;background:var(--gold);border-radius:var(--r-sm)}
.mbox-h .more{font-size:0.7188rem;color:var(--sub);font-weight:500}
.mbox-h .more:hover{color:var(--gold)}
.mbox-b{padding:10px var(--s-3)}
.mbox-b.tight{padding:0}
.portal-main .card{overflow-x:auto}
.portal-main table{min-width:560px}
.mbox-note{font-size:var(--s-3);color:var(--sub);padding:8px var(--s-3);background:var(--surface-2);border-top:1px solid var(--line);line-height:1.7}

/* 紧凑价格横栏（三栏模式下的 hero 替代） */
.price-strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:1px;background:var(--line);
  border:1px solid var(--line);border-radius:var(--r-sm);overflow:hidden}
.price-cell{background:var(--surface);padding:12px var(--s-3)}
.price-cell .pk{font-size:var(--s-3);color:var(--sub);margin-bottom:var(--s-1)}
.price-cell .pv{font-size:var(--s-5);font-weight:750;letter-spacing:-.5px;font-variant-numeric:tabular-nums;line-height:1.15}
.price-cell .pt{font-size:0.6875rem;color:var(--sub);margin-top:4px}
.ov-strip{display:flex;gap:var(--s-5);flex-wrap:wrap;padding:8px var(--s-3);margin-top:8px;font-size:0.7188rem;color:var(--sub);
  background:var(--surface);border:1px solid var(--line);border-radius:var(--r-sm)}
.ov-strip b{margin-left:4px;font-variant-numeric:tabular-nums}

/* ============ 三大报价模块(金投网式,tab 切换品种) ============ */
.three-quote{display:grid;grid-template-columns:1fr;gap:16px;margin-top:var(--s-3)}
.three-quote>*{min-width:0}.tq-chart canvas,.tq-subchart canvas{max-width:100%!important}
.tq{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-sm);overflow:hidden}
.tq-tabs{display:flex;flex-wrap:wrap;align-items:center;background:var(--surface-2);border-bottom:1px solid var(--line);padding:3px var(--s-1) 2px;row-gap:2px}
.tq-tabs b{font-size:var(--s-3);color:var(--gold-ink);padding:4px 8px;letter-spacing:1px;white-space:nowrap}
.tq-tabs a{font-size:0.7188rem;color:var(--sub);padding:4px var(--s-2);margin:2px 2px;cursor:pointer;white-space:nowrap;
  border:1px solid var(--line);border-radius:var(--r);background:color-mix(in srgb,var(--ink) 4%,transparent);transition:.13s}
.tq-tabs a:hover{color:var(--gold);border-color:var(--gold-2);background:var(--gold-soft)}
.tq-tabs a.on{color:var(--on-gold);background:var(--gold);border-color:var(--gold);font-weight:650}
.tq-mode{margin-left:auto;display:inline-flex}
.tq-mode a{font-size:0.6875rem;padding:var(--s-1) 8px;color:var(--sub)}
.tq-mode a.on{color:var(--on-gold);background:var(--gold);border-color:var(--gold);font-weight:650}
.tq-top{padding:12px var(--s-3) var(--s-1)}
.tq-name{font-size:0.75rem;color:var(--sub);margin-bottom:3px}
.tq-priceline{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}
.tq-price{font-size:1.875rem;font-weight:780;letter-spacing:-1px;font-variant-numeric:tabular-nums;line-height:1.05}
.tq-unit{font-size:0.6875rem;color:var(--sub)}
.tq-chg{font-size:0.7812rem;font-variant-numeric:tabular-nums}
.tq-chg .up{color:var(--up)}
.tq-chg .down{color:var(--down)}
.tq-chart{height:132px;padding:2px 8px 8px;position:relative}
.tq-chart canvas{display:block}
.tq-fxinfo{display:flex;flex-direction:column;justify-content:center;gap:8px;background:var(--surface-2)}
.fxline{display:flex;align-items:baseline;gap:var(--s-2);font-size:0.8125rem;color:var(--ink)}
.fxline.sub{font-size:0.7188rem;color:var(--sub)}
.fxline.sub b{color:var(--ink);font-variant-numeric:tabular-nums}
.fxk{font-size:0.75rem;color:var(--sub)}
.fxv{font-size:1.25rem;font-weight:750;color:var(--ink);font-variant-numeric:tabular-nums}
.fxchg{font-size:0.75rem;font-weight:650}
.fxchg.up{color:var(--up)}
.fxchg.down{color:var(--down)}
.fxnote{font-size:0.6875rem;color:var(--sub);line-height:1.5;border-top:1px dashed var(--line-2);padding-top:var(--s-1)}
.tq-spark{flex:0 0 118px;text-align:right}
.tq-spark svg{width:118px;height:46px}
.tq-sub{font-size:0.6875rem;color:var(--sub);line-height:1.6}

/* ============ 全宽大行情表(金投网式,紧凑+色块涨跌) ============ */
.mega-table{width:100%;border-collapse:collapse;font-size:0.7812rem}
.mega-table th{font-size:0.7188rem;color:var(--sub);background:var(--surface-2);padding:8px var(--s-2);text-align:right;
  font-weight:650;white-space:nowrap;border-bottom:1px solid var(--line)}
.mega-table th:first-child,.mega-table td:first-child{text-align:left}
.mega-table td{padding:8px var(--s-2);text-align:right;border-bottom:1px solid var(--line-2);
  font-variant-numeric:tabular-nums;white-space:nowrap;color:var(--ink)}
.mega-table tbody tr:nth-child(even){background:color-mix(in srgb,var(--surface-2) 50%,transparent)}
.mega-table tbody tr:hover{background:var(--gold-soft)}
.mega-table .sym{color:var(--sub);font-size:0.6875rem}
.pill{display:inline-block;padding:2px var(--s-2);border-radius:var(--r);font-size:0.75rem;font-weight:650}
.pill.up{background:color-mix(in srgb,var(--up) 15%,transparent);color:var(--up)}
.pill.down{background:color-mix(in srgb,var(--down) 15%,transparent);color:var(--down)}
.pill.flat{background:var(--surface-2);color:var(--sub)}
.mega-table .grow td{background:var(--surface-2);color:var(--gold-ink);font-size:0.7188rem;font-weight:750;
  letter-spacing:1.5px;padding:var(--s-2) var(--s-2);text-align:left;border-bottom:1px solid var(--line)}

@media(max-width:1080px){
  .portal{grid-template-columns:minmax(0,1fr) 260px}
}
@media(max-width:900px){
  .portal{grid-template-columns:1fr;gap:12px}
  .portal-r{position:static}
  .price-strip{grid-template-columns:1fr 1fr}
}

/* ============ 首页频道导航网格（5 板块层级一屏展示） ============ */
.chan-grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:12px}
.chan{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:16px;
  box-shadow:var(--shadow);transition:.16s;display:flex;flex-direction:column}
.chan:hover{transform:translateY(-3px);box-shadow:var(--shadow-lg);border-color:color-mix(in srgb,var(--gold-2) 45%,var(--line))}
.chan .ch-t{font-size:0.875rem;font-weight:750;display:flex;align-items:center;gap:var(--s-2);margin-bottom:4px}
.chan .ch-t::before{content:"◈";color:var(--gold-2);font-size:0.75rem}
.chan .ch-t a{color:inherit;text-decoration:none}
.chan .ch-t a:hover{color:var(--gold)}
.chan .ch-d{font-size:0.6875rem;color:var(--sub);margin-bottom:var(--s-2);line-height:1.55}
.chan ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:2px}
.chan li a{display:block;font-size:0.75rem;color:var(--ink-2);padding:4px var(--s-2);border-radius:var(--r-sm);line-height:1.5}
.chan li a:hover{background:var(--gold-soft);color:var(--gold)}
.chan li a::before{content:"›";margin-right:var(--s-1);color:var(--gold-2);font-weight:700}
@media(max-width:1080px){.chan-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:720px){.chan-grid{grid-template-columns:1fr 1fr}}
@media(max-width:480px){.chan-grid{grid-template-columns:1fr}}

/* ============ 章节自动编号（层级视觉强化） ============ */
main{counter-reset:secno}
.section{counter-increment:secno}
.section.no-num{counter-increment:none}
/* ============ 图表工具行/副图/全屏/自选 ============ */
.tq-tools{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:var(--s-1) var(--s-2) var(--s-2);border-top:1px dashed var(--line-2)}
.tq-tools .tt-g{display:inline-flex;align-items:center;gap:2px}
.tq-tools .tt-g::before{content:attr(data-g);font-size:0.6875rem;color:var(--sub);margin-right:1px;letter-spacing:.5px}
.tq-tools a{font-size:0.6875rem;color:var(--ink-2);padding:3px var(--s-2);border-radius:var(--r-sm);cursor:pointer;transition:.12s;white-space:nowrap;
  border:1px solid var(--line);background:var(--surface)}
.tq-tools a:hover{color:var(--gold);border-color:var(--gold-2);background:var(--gold-soft)}
.tq-tools a.on{color:var(--on-gold);background:var(--gold);border-color:var(--gold);font-weight:650}
.tq-subchart{height:96px;padding:2px 8px var(--s-1);position:relative;border-top:1px dashed var(--line-2)}
.tq-subchart canvas{display:block}
#fsOverlay{position:fixed;inset:0;background:var(--brand);z-index:300;display:none;flex-direction:column;padding:var(--s-4) 24px}
#fsOverlay.open{display:flex}
#fsOverlay .fs-h{display:flex;align-items:center;justify-content:space-between;margin-bottom:var(--s-2)}
#fsOverlay .fs-h b{color:#fff;font-size:0.9375rem}
#fsOverlay .fs-h a{color:var(--sub);cursor:pointer;font-size:0.8125rem}
#fsOverlay .fs-h a:hover{color:var(--gold)}
#fsOverlay .fs-body{flex:1;position:relative}
#fsOverlay canvas{display:block}
.fav{cursor:pointer;margin-right:var(--s-1);color:var(--sub);font-size:0.875rem;user-select:none;padding:2px 4px;border-radius:var(--r-sm);transition:.12s;display:inline-block}
.fav:hover{color:var(--gold);background:var(--gold-soft);transform:scale(1.15)}
.fav.on{color:var(--gold)}

.pmod-b .mini-list .mini-sub{font-size:0.6875rem;color:var(--sub);line-height:1.6;margin-top:2px}

.oe-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:var(--s-3) 0}
.oe-spark{background:var(--surface-2);border:1px solid var(--line);border-radius:var(--r);padding:12px var(--s-3)}
@media(max-width:720px){.oe-grid{grid-template-columns:1fr}}

.core-cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:var(--s-3) 0}
.ccard{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:16px var(--s-4);
  box-shadow:var(--shadow);position:relative;overflow:hidden}
.ccard.cc-link{cursor:pointer;transition:.15s}
.ccard.cc-link:hover{border-color:var(--gold-2);transform:translateY(-2px)}
.cc-k{font-size:0.75rem;color:var(--sub);margin-bottom:var(--s-1)}
.cc-sym{color:var(--gold-2);font-size:0.6875rem;margin-left:4px}
.cc-v{font-size:var(--s-6);font-weight:780;letter-spacing:-1px;color:var(--ink);font-variant-numeric:tabular-nums;line-height:1.1}
.cc-f{font-size:0.6875rem;color:var(--sub);margin-top:var(--s-1)}
.fuel-head{display:flex;align-items:center;gap:var(--s-2);flex-wrap:wrap;margin-bottom:12px}
.fuel-adjust{display:grid;grid-template-columns:1fr 2fr;gap:12px;margin-top:var(--s-3)}
@media(max-width:1080px){.core-cards{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:720px){.core-cards{grid-template-columns:1fr 1fr}.fuel-adjust{grid-template-columns:1fr}}
@media(max-width:420px){.core-cards{grid-template-columns:1fr}}

.plan-cards{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--s-3);margin:16px 0}
.plan-card{background:var(--surface-2);border:1px solid var(--line);border-radius:var(--r);padding:var(--s-4);position:relative;transition:.15s}
.plan-card.featured{border-color:var(--gold-2);box-shadow:0 4px 24px rgba(184,134,11,.12)}
.plan-card .hot{position:absolute;top:-10px;right:14px;background:var(--gold);color:var(--on-gold);font-size:0.6875rem;padding:2px var(--s-2);border-radius:var(--r-pill)}
.plan-card .pk{font-size:0.8125rem;color:var(--sub);font-weight:650}
.plan-card .pv{font-size:1.625rem;font-weight:780;color:var(--ink);margin:var(--s-1) 0 var(--s-2)}
.plan-card ul{list-style:none;margin:0 0 var(--s-3);padding:0;font-size:0.7812rem;color:var(--ink);line-height:2}
.steps-row{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:var(--s-3) 0}
.sr-item{background:var(--surface-2);border:1px solid var(--line);border-radius:var(--r);padding:12px 16px;display:flex;flex-direction:column;gap:4px;font-size:0.75rem;color:var(--sub)}
.sr-item b{color:var(--ink);font-size:0.8125rem}
.alert-type{display:flex;gap:8px;margin:var(--s-2) 0}
.alert-type a{padding:var(--s-1) var(--s-3);border:1px solid var(--line);border-radius:var(--r-pill);font-size:0.7812rem;color:var(--sub);cursor:pointer}
.alert-type a.on{color:var(--gold);border-color:var(--gold-2);background:rgba(184,134,11,.1);font-weight:650}
.alert-type .pro-tag{font-size:0.6875rem;color:var(--gold-2)}
.rule-item{display:flex;align-items:center;gap:8px;background:var(--surface-2);border:1px solid var(--line);border-radius:var(--r);padding:8px 12px;font-size:0.7812rem;color:var(--ink)}
.faq-list{display:flex;flex-direction:column;gap:var(--s-2)}
.faq b{font-size:var(--s-3);color:var(--ink)}
.faq p{margin:4px 0 0;font-size:0.7812rem;color:var(--sub);line-height:1.7}
@media(max-width:720px){.plan-cards{grid-template-columns:1fr}.steps-row{grid-template-columns:1fr}}

.heat-tabs{display:inline-flex;gap:var(--s-1);margin-left:var(--s-3);vertical-align:middle}
.heat-tabs a{padding:4px 12px;border:1px solid var(--line);border-radius:var(--r-pill);font-size:0.75rem;color:var(--sub);cursor:pointer}
.heat-tabs a.on{color:var(--gold);border-color:var(--gold-2);background:rgba(184,134,11,.12);font-weight:650}
.heat-legend{display:inline-flex;gap:4px;margin-left:12px;font-size:0.6875rem;color:var(--sub);vertical-align:middle;align-items:center}
.heat-legend .hl{font-style:normal;padding:1px var(--s-2);border-radius:var(--r-sm);color:#fff;font-weight:650}
.heat-legend .dn4{background:#0d5c3c}.heat-legend .dn2{background:#129b63}.heat-legend .flat{background:#8895a8}
.heat-legend .up2{background:#d4380d}.heat-legend .up4{background:#8f2508}

/* ============ 溢价衍生指标卡 ============ */
.deriv-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:12px}
.dcard{background:var(--surface-2);border:1px solid var(--line);border-radius:var(--r);padding:var(--s-3) 16px}
.dcard .dk{font-size:0.75rem;color:var(--sub);margin-bottom:4px}
.dcard .dv{font-size:1.5rem;font-weight:750;color:var(--gold);font-variant-numeric:tabular-nums}
.dcard .dn{font-size:0.6875rem;color:var(--sub);margin-top:4px;line-height:1.6}
@media(max-width:720px){.deriv-grid{grid-template-columns:1fr}}

/* ============ 全品种涨跌热力图 ============ */
.heat-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:8px}
.heat{display:flex;flex-direction:column;gap:3px;padding:var(--s-2) 12px;border-radius:var(--r);text-decoration:none;
  border:1px solid var(--line);background:var(--surface);transition:.12s;line-height:1.3}
.heat:hover{transform:translateY(-2px);box-shadow:var(--shadow)}
.heat .h-n{font-size:0.7188rem;color:var(--ink-2);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.heat .h-v{font-size:0.8438rem;font-weight:750;font-variant-numeric:tabular-nums}
.heat.up .h-v{color:var(--up)}
.heat.down .h-v{color:var(--down)}
.heat.flat .h-v{color:var(--sub)}
.heat.up{background:color-mix(in srgb,var(--up) calc(var(--lv,1)*6%),var(--surface));border-color:color-mix(in srgb,var(--up) calc(var(--lv,1)*18%),var(--line))}
.heat.down{background:color-mix(in srgb,var(--down) calc(var(--lv,1)*6%),var(--surface));border-color:color-mix(in srgb,var(--down) calc(var(--lv,1)*18%),var(--line))}
.heat.lv1{--lv:1}.heat.lv2{--lv:2}.heat.lv3{--lv:3}.heat.lv4{--lv:4}
.heat.up.lv4{background:color-mix(in srgb,var(--up) 22%,var(--surface))}
.heat.down.lv4{background:color-mix(in srgb,var(--down) 22%,var(--surface))}

/* ============ 快讯页:头条卡/时间轴/过滤 ============ */
.news-hero{border:1px solid var(--line);border-left:3px solid var(--gold);border-radius:var(--r-sm);
  background:var(--surface);padding:16px var(--s-4);margin-bottom:16px}
.news-hero .nh-top{display:flex;align-items:center;gap:var(--s-2);margin-bottom:8px;flex-wrap:wrap}
.news-hero .nh-time{font-size:0.7188rem;color:var(--sub)}
.news-hero .nh-title{font-size:1.0625rem;font-weight:750;color:var(--ink);margin-bottom:8px;line-height:1.5}
.news-hero .nh-text{font-size:0.8438rem;color:var(--ink-2);line-height:1.85}
.news-hero .nh-foot{margin-top:var(--s-2);padding-top:var(--s-2);border-top:1px dashed var(--line-2);font-size:0.6875rem;color:var(--sub)}
.news-filter{display:flex;gap:var(--s-1);flex-wrap:wrap}
.fbtn{font-size:0.7188rem;color:var(--sub);padding:4px 12px;border-radius:var(--r-lg);border:1px solid var(--line);
  background:var(--surface);cursor:pointer;transition:.12s}
.fbtn:hover{color:var(--gold);border-color:var(--gold-2)}
.fbtn.on{color:var(--on-gold);background:var(--gold);border-color:var(--gold);font-weight:650}
.news-timeline{position:relative;padding-left:0;display:flex;flex-direction:column;gap:var(--s-2)}
.nl-item{position:relative;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:10px 12px 10px 16px;margin-bottom:6px;transition:.12s}.nl-item:hover{border-color:var(--gold-2);box-shadow:var(--shadow)}
.nl-time{font-size:0.6875rem;color:var(--sub);font-variant-numeric:tabular-nums;margin-bottom:4px}
.nl-head{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:var(--s-1)}
.nl-tag{font-size:var(--s-3);padding:2px 8px;border-radius:var(--r);font-weight:650;white-space:nowrap;flex:0 0 auto}
.nl-tag.t-贵金属{background:var(--gold-soft);color:var(--gold-ink)}
.nl-tag.t-宏观央行{background:color-mix(in srgb,#4a90e2 14%,transparent);color:#2f6fd0}
.nl-tag.t-能源{background:color-mix(in srgb,#e67e22 14%,transparent);color:#c9661a}
.nl-tag.t-外汇{background:color-mix(in srgb,#16a085 14%,transparent);color:#118a6f}
.nl-tag.t-股市{background:color-mix(in srgb,#8e44ad 13%,transparent);color:#7d3ca8}
.nl-tag.t-综合{background:var(--surface-2);color:var(--sub)}
.nl-title{font-size:0.875rem;font-weight:700;color:var(--ink);line-height:1.5}
.nl-text{font-size:0.7812rem;color:var(--ink-2);line-height:1.8;margin-bottom:var(--s-1)}
.nl-meta{font-size:var(--s-3);color:var(--sub)}
.news-empty{padding:20px;text-align:center;color:var(--sub);font-size:0.7812rem}
@media(max-width:720px){
  .heat-grid{grid-template-columns:repeat(3,minmax(0,1fr))}
  .news-hero{padding:var(--s-3) var(--s-3)}
  .news-hero .nh-title{font-size:var(--s-4)}
}

/* ============ 移动端适配覆盖(置于所有主定义之后,确保生效) ============ */
@media(max-width:720px){
  .portal-main table,.portal table{min-width:0}
  .table-scroll{position:relative;overflow-x:auto;-webkit-overflow-scrolling:touch;margin:0 -16px;padding:0 16px}
  .table-scroll .mega-table{display:table;min-width:660px;width:max-content}
  .table-scroll .mega-table thead th{position:sticky;top:0;z-index:2;background:var(--surface-2)}
  .mega-table thead{display:table-header-group}
  .mega-table tbody,.mega-table tr,.mega-table td,.mega-table th{display:table-cell}
  .mega-table tbody tr{border:none;border-bottom:1px solid var(--line-2);border-radius:0;margin:0;padding:0;background:transparent;display:table-row}
  .mega-table tbody tr:hover{background:var(--gold-soft)}
  .mega-table tbody tr:nth-child(even){background:color-mix(in srgb,var(--surface-2) 50%,transparent)}
  .mega-table td{text-align:right;padding:8px var(--s-2);white-space:nowrap;border-bottom:1px solid var(--line-2)}
  .mega-table td::before{content:none}
  .mega-table td.lbl,.mega-table td.sym{text-align:left}
  .mega-table .grow td{text-align:left;background:var(--surface-2);color:var(--gold-ink);font-size:0.7188rem;font-weight:750;letter-spacing:1.5px;padding:var(--s-2) var(--s-2)}
  .mega-table th{display:table-cell;padding:8px var(--s-2);font-size:0.6875rem}
  /* 三大报价模块:窄屏单列 + 缩图防截断 */
  .three-quote{grid-template-columns:1fr}
  .tq-spark{flex:0 0 84px}
  .tq-spark svg{width:84px;height:38px}
  .tq-price{font-size:1.6875rem}
  .tq-body{padding:12px 12px}
}
@media(max-width:900px) and (min-width:721px){
  .tq-price{font-size:var(--s-6)}
  .tq-spark{flex:0 0 96px}
  .tq-spark svg{width:96px;height:42px}
  /* 平板:左栏已移除,右栏(快讯/日历)并为双列网格垫底 */
  .portal{grid-template-columns:1fr}
  .portal-r{grid-column:1/-1;display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:start}
}
"""

FAQ = [
    {"q": "今日金价是多少？", "a": "本页实时展示上海黄金交易所 Au99.99 等合约最新价，以及国际现货黄金（XAU/USD）折算人民币后的价格与国内溢价。数据每小时自动更新，页面每 60 秒检查一次新数据。"},
    {"q": "Au99.99 是什么？和 Au99.95 有什么区别？", "a": "Au99.99 是上海黄金交易所纯度 99.99% 的现货黄金合约，单位元/克，是国内黄金现货最主要的基准报价。Au99.95 纯度为 99.95%，成交活跃度较低，两者价格通常相差很小。iAu99.99 是国际板合约，以人民币计价但面向国际投资者，可观察境内外价差。"},
    {"q": "国内溢价怎么算？为什么会是负数？", "a": "国内溢价 =（SGE Au99.99 元/克 − 国际金价折算元/克）÷ 国际金价折算元/克 × 100%。国际折算价 = XAU/USD × USD/CNY ÷ 31.1034768。溢价为正说明国内比国际贵，常见于实物需求旺盛或进口配额紧张；为负说明国内贴水，可能与人民币汇率预期、境内供给充裕或国际金价短期快速上涨有关。"},
    {"q": "一盎司黄金等于多少克？", "a": "金衡盎司（troy ounce）是国际贵金属计价单位，1 金衡盎司 = 31.1034768 克。注意它与日常用的常衡盎司（28.3495 克）不同。把国际金价换算成人民币每克，需要先乘以美元兑人民币汇率，再除以 31.1034768。"},
    {"q": "账户黄金和实物黄金有什么区别？", "a": "账户黄金（如 SGE 现货合约、银行积存金）不提取实物，交易便捷、买卖价差小；实物黄金（金条、金币、首饰）需额外考虑加工费、保管、鉴定与回购折价，实际买入成本通常显著高于交易所报价。"},
    {"q": "数据多久更新一次？非交易时段显示什么？", "a": "站点每小时抓取一次上海黄金交易所官方行情、国际现货金价与美元兑人民币汇率。非交易时段（夜间、周末、节假日）会显示最近一次有效报价，不会用空值或 0 填充。分时图展示的是最近一个交易时段采集到的价格序列。"},
]

# 备案合规:移除"价格提醒"功能的 FAQ(同步影响首页 FAQ/JSON-LD、关于页、学院页)
if COMPLIANCE_MODE:
    FAQ = [f for f in FAQ if "价格提醒" not in f["q"] and "提醒规则" not in f["q"]]

ARTICLES = [
    {"no": "01", "h": "国内金价与国际金价，为什么不一样？",
     "p": ["很多人在新闻里看到「国际金价突破某美元关口」，换算成人民币每克后，却发现与上海黄金交易所的报价对不上。这中间的差额，就是本页展示的「国内溢价」。",
           "造成价差的原因主要有四类。其一是汇率：国际金价以美元计价，人民币兑美元的任何波动都会直接改变折算后的每克价格。其二是供需：国内婚庆、节庆与投资性实物需求集中释放时，境内买盘会把 SGE 报价推高到国际折算价之上。其三是跨境流通成本与配额：黄金进口存在资质、运输、保险与税费成本，境内外的套利并非瞬时完成，价差因此会持续一段时间。其四是交易时段差异：国际现货黄金近乎全天候交易，而 SGE 有固定交易时段，若国际金价在国内休市时大幅跳动，次日开盘就容易出现明显的溢价或贴水。",
           "因此，看金价不能只看一个数字。把 SGE 现价、XAU/USD、USD/CNY 与国内溢价放在一起观察，才能判断当前的高价究竟来自全球金价上涨，还是来自人民币汇率与境内供需的阶段性变化。"]},
    {"no": "02", "h": "读懂合约代码：Au99.99、Au99.95、iAu99.99、Ag99.99",
     "p": ["上海黄金交易所的合约代码由「元素符号 + 纯度」构成。Au 是黄金，Ag 是白银，Pt 是铂金，Pd 是钯金；后面的数字代表纯度百分比，例如 Au99.99 即纯度 99.99% 的黄金现货，Au99.95 为 99.95%。",
           "iAu99.99 中的 i 指国际板（International Board），以人民币计价、面向境外参与者，是观察境内外金价联动的重要窗口。计价单位也要注意：黄金、铂金、钯金按「元/克」报价，白银按「元/千克」报价，跨品种比较时务必先统一单位。",
           "本页行情表把六个常用合约并列展示，并对每个合约给出今开、最高、最低与相对今开的涨跌幅。分时图与 K 线以成交最活跃的 Au99.99 为主力，多品种对比图则把不同品种的日内走势归一化成百分比，方便直接比较强弱。"]},
    {"no": "03", "h": "影响黄金价格的五个核心变量",
     "p": ["黄金同时具备货币属性、避险属性与商品属性，因此价格驱动因素比一般商品复杂。第一是实际利率：黄金本身不生息，当债券实际收益率上升，持有黄金的机会成本提高，金价通常承压；反之则受支撑。",
           "第二是美元走势：国际金价以美元标价，美元走弱时，同样数量的其他货币可以买到更多黄金，需求上升往往推高价格。第三是地缘政治与金融风险事件，避险资金会在短期内集中流入黄金。第四是各国央行的储备配置，近年来央行持续购金构成中长期需求底仓。第五是通胀预期与实物消费季节性，包括中国与印度的婚庆、节庆用金高峰。",
           "对国内投资者而言，还要额外叠加一层人民币汇率：即使国际金价横盘，人民币贬值也会让以人民币计价的黄金看起来在上涨。这正是本页同时展示 USD/CNY 与国内溢价的原因。"]},
    {"no": "04", "h": "如何看懂分时图与 K 线",
     "p": ["分时图把某一交易时段内按时间顺序采集到的成交价连成曲线，适合观察日内节奏：价格沿均线缓慢抬升通常代表买盘持续，快速冲高后回落则可能是短线获利了结。",
           "K 线（蜡烛图）把一段连续的价格压缩成四个数值——开盘价、最高价、最低价、收盘价。实体表示开收盘区间，上下影线表示期间触及的极端价格。本页 K 线由分时序列按固定间隔聚合而成，属于「分时聚合 K 线」，用于观察日内结构，不等同于交易所日 K 线。按中国市场习惯，本页上涨用红色、下跌用绿色。",
           "多品种对比图把黄金、白银、铂金的日内走势都归一化到起点 0%，这样即便单位与价格量级完全不同，也能直观看出哪个品种当天更强。需要注意的是，日内走势受流动性与采样影响较大，不宜单独作为决策依据。"]},
    {"no": "05", "h": "常见黄金投资方式的区别",
     "p": ["交易所现货合约（如 SGE Au99.99）报价透明、买卖价差小，适合关注价格本身的投资者；银行积存金门槛低、可定投，但需留意点差与赎回规则；黄金 ETF 在证券账户内交易，流动性好、跟踪误差小；实物金条与金币具备持有感，但要承担加工费、鉴定、保管与回购折价。",
           "不同方式的成本结构差别很大。以实物金条为例，买入价通常在交易所基准价之上加若干元/克的加工与流通费用，回购时又可能低于基准价，这意味着金价需要上涨一段幅度才能回本。相比之下，账户类产品的成本更多体现在点差与管理费上。",
           "无论选择哪种方式，都建议先明确自己的持有期限与风险承受能力，并区分「看好金价」与「想持有实物」这两个不同目标。"]},
    {"no": "06", "h": "本页数据是怎么来的",
     "p": ["上海黄金交易所合约行情来自交易所官方行情接口，每个合约取最近一个交易时段的价格序列，并保留今开、最高、最低与交易所给出的更新时间。国际现货黄金 XAU/USD 与美元兑人民币汇率分别取自公开行情接口。所有数据在服务端每小时抓取一次并生成为静态文件，浏览器端每 60 秒检查是否有新版本。",
           "国内溢价与国际折算价由上述原始数据计算得出：先把 XAU/USD 按 USD/CNY 换算成人民币每盎司，再除以 31.1034768 得到每克价格，最后与 SGE Au99.99 比较得出百分比。若某个上游抓取失败，系统会回退到上一次的有效数据，避免页面出现空白或错误数字。",
           "本站为行情聚合展示，所有价格以上海黄金交易所及相应机构官方发布为准，内容仅作信息参考，不构成投资建议或交易依据。"]},
    {"no": "07", "h": "今日银价怎么看？三个最容易踩的单位坑",
     "p": ["国内白银报价以「元/千克」为单位，国际白银（XAG/USD）以「美元/盎司」为单位，两者直接对比毫无意义。正确换算：国际银价 × 美元兑人民币 ÷ 31.1034768 × 1000，得到元/千克后再与 SGE Ag99.99 比较。本页「多品种国内溢价」已代你完成这一步。",
           "第二个坑是含税口径：境内白银现货报价内含增值税因素，因此 SGE 白银对国际价的溢价天然偏高（常见 10% 以上），这不是套利机会，而是税制差异。把溢价直接理解为「白银被高估」是常见误读。",
           "第三个坑是波动弹性：白银盘子小、工业属性强，涨跌幅通常是黄金的 1.5～3 倍。看银价别只看绝对数字，把它与金价放在一起看相对强弱，信息量更大——本页对比图已把金银铂归一化到同一坐标。"]},
    {"no": "08", "h": "铂金多少钱一克？为什么比黄金便宜",
     "p": ["铂金（Pt）曾是四大贵金属中最贵的一个，但近十年多数时间反而低于黄金。核心原因在需求结构：铂金约一半需求来自汽车尾气催化剂，电动车渗透率上升直接削弱了这一底仓；而黄金的货币与储备需求则持续扩张。",
           "国内铂金现货报价看上海黄金交易所 Pt99.95（元/克），国际上看 XPT/USD（美元/盎司）。两者对比同样要先经过汇率与盎司-克换算，本页溢价表已直接给出「SGE 境内价 vs 国际折算价」的偏离程度。",
           "铂金流动性显著弱于金银：SGE 铂金合约成交清淡，买卖价差大，实物铂金回购渠道也少。它的价格弹性虽大，但进出的摩擦成本高，把它当「便宜的黄金」来配置是一种常见误解。"]},
    {"no": "09", "h": "Au(T+D) 延期合约是什么？和现货有何不同",
     "p": ["Au(T+D) 是上海黄金交易所的黄金延期交收合约：约定在未来某一日期交收，但可以无限递延。它与现货最大的区别是引入了「多空双向」——可以先卖后买，也可以加保证金杠杆，因此成交远比现货活跃，是国内黄金投机的最主流工具。",
           "延期合约的特有成本是「递延费」（延期补偿费）：当市场多空不平衡时，一方要向另一方支付一定比例的费用，方向每日都可能切换。长期持仓时递延费的累积成本不可忽视，这与持有现货完全不同。",
           "本页行情表同时展示 Au99.99 现货、Au(T+D) 延期与 mAu(T+D) 迷你延期：三者价差通常很小，但延期合约的价格里包含了对隔夜与资金成本的定价，波动节奏也可能与现货略有不同步。"]},
    {"no": "10", "h": "黄金 ETF、积存金与纸黄金，选哪个",
     "p": ["黄金 ETF 在证券账户内交易，跟踪国内金价、流动性好、费率透明（管理费约 0.5%/年），适合已有证券账户、想灵活进出的投资者；缺点是需要开证券账户，且买卖时机依赖自己的判断。",
           "银行积存金按克或按金额定期买入，门槛低、可设置自动定投，适合「无脑攒金」；但要留意银行的点差（买卖价差）与赎回规则，部分产品只能按金额赎回而不能提实物。",
           "「纸黄金」是银行的账户黄金，报价紧跟国际金价，交易时间长；但它只是记账资产，不对应实物，也有点差成本。三者的共同点：都无法变成手里的一块金子。真要实物，请回到本页科普第 05 篇提到的加工费、保管与回购折价问题，把成本算清楚再决定。"]},
    {"no": "11", "h": "今日油价：布伦特、WTI 和上海原油是什么关系",
     "p": ["国际上引用最多的两个基准：布伦特（Brent）出产于北大西洋，覆盖欧洲、非洲与中东原油定价，全球约三分之二原油贸易以其为参照；WTI（西得克萨斯轻质原油）是美国基准。两者走势高度相关，价差反映区域供需与运输成本。",
           "上海原油（SC）是上海国际能源交易中心的期货合约，以人民币计价、单位是「元/桶」，它既承接国际油价走势，又叠加了人民币汇率因素：国际油价涨、人民币贬值时，SC 的涨幅会被放大。",
           "一个常见误读：把国际油价直接当成国内加油站的油价。国内成品油价格遵循调价机制（每 10 个工作日一调，并有调控上下限），与国际油价联动但不同步。看懂了这三个价格的关系，再判断「油价涨了明天加油贵不贵」就准确得多。"]},
    {"no": "12", "h": "人民币汇率：在岸、离岸与中间价的区别",
     "p": ["新闻里的「人民币汇率」其实有三个口径：中间价是中国外汇交易中心每个交易日开盘前公布的基准价；在岸价（CNY）是境内银行间市场的成交价，浮动受管理；离岸价（CNH）在境外市场交易，波动更自由，常被视为市场情绪的温度计。",
           "本页展示的是公开接口的折算汇率，接近在岸口径，适合看「大数」与换算参考；真正的换汇成交价是各银行牌价，含买入/卖出点差，通常比中间价差 0.2%～0.5%。换大额外汇前值得先比一比不同银行的牌价。",
           "汇率对贵金属投资者还有一层意义：国际金价以美元计价，人民币贬值时，即使国际金价横盘，以人民币计价的国内金价也会走高——这也是本页同时展示汇率与国内溢价的原因。"]},
]


GLOSSARY = [
    {"t": "国内溢价", "d": "SGE 现货价相对「国际金价折算人民币」的偏离百分比。为正说明国内比国际贵，常见于实物需求旺、进口配额紧；为负称贴水。"},
    {"t": "递延费", "d": "Au(T+D) 等延期合约的特有成本：多空失衡时一方每日向另一方支付的费用，方向每日可能切换，长期持仓不可忽视。"},
    {"t": "T+D 延期", "d": "上海黄金交易所的黄金延期交收合约，可多空双向、带保证金杠杆，是国内黄金投机最主流的工具，成交远旺于现货。"},
    {"t": "基础金价", "d": "通常指 SGE Au99.99 等现货基准报价，是投资金条、积存金与首饰定价的锚点；实物买卖在此基础上加减工费与价差。"},
    {"t": "工费 / 佣金", "d": "实物金的加工与品牌溢价，按元/克或按件收取。投资金条约 +8~15 元/克，足金首饰常 +60~120 元/克，3D/古法金更高。"},
    {"t": "升水 / 贴水", "d": "升水指某市场价格高于基准（如国内溢价）；贴水指低于基准。用于描述境内外、期现、远近月之间的价格结构。"},
    {"t": "K 金", "d": "黄金与其他金属的合金，数字代表含金量：18K≈75%、14K≈58.3%、9K≈37.5%。硬度高、适合镶嵌，单价低于足金。"},
    {"t": "3D 硬金", "d": "电铸工艺制成的足金（99.9%），硬度高、造型立体，但按「一口价」卖、克单价远高于基础金价，回收仍按克重。"},
    {"t": "成色 / 纯度", "d": "Au99.99 即含金量 99.99%（万足金），Au99.95 为 99.95%。国内首饰常见足金 999（99.9%）。"},
    {"t": "金衡盎司", "d": "国际贵金属计价单位，1 金衡盎司 = 31.1034768 克；与日常常衡盎司（28.3495 克）不同，换算时务必用对。"},
    {"t": "上海金", "d": "上海黄金交易所推出的人民币黄金基准价（SHAU），每日两次定价，是国内黄金现货与衍生品的重要参考。"},
    {"t": "国际板 iAu", "d": "iAu99.99 是 SGE 国际板合约，以人民币计价、面向境外投资者，是观察境内外金价联动的窗口。"},
    {"t": "积存金", "d": "银行按克或金额定期买入黄金的账户产品，门槛低、可定投，部分支持赎回或提实物，留意点差与赎回规则。"},
    {"t": "回收折价", "d": "金店/机构回购实物金时低于基础金价的差额（常 −4~8 元/克），是买入到卖出之间必须跨越的成本。"},
    {"t": "伦敦金定盘", "d": "LBMA 每日两次公布的黄金定盘价，是国际现货黄金的权威参考，与 COMEX 期货共同构成全球定价体系。"},
]


# ---------------------------------------------------------------- 页面骨架

def head_html(title, desc, canonical, extra=""):
    if isinstance(extra, dict):
        extra = '<script type="application/ld+json">' + json.dumps(extra, ensure_ascii=False) + "</script>"
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
    <meta http-equiv="Pragma" content="no-cache">
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0e1626" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0a0e16" media="(prefers-color-scheme: dark)">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="金衡网,贵金属行情,今日金价,黄金价格,实时金价,上海黄金交易所,Au99.99,国际金价,国内溢价,白银价格,铂金价格,今日油价,布伦特原油,WTI,上海原油,人民币汇率,美元汇率">
<meta name="author" content="金衡网">
<meta name="robots" content="index,follow">
<meta property="og:site_name" content="金衡网 · 贵金属行情门户">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(canonical)}">
<link rel="canonical" href="{esc(canonical)}">
<meta name="google-site-verification" content="fg3VNE2jruGx8MIMWrvQDV9DXioc2BZQcWEDKzUmh9k">
<meta name="baidu-site-verification" content="codeva-DKiQ1mj51I" />
<link rel="icon" type="image/svg+xml" href="./favicon.svg">
<link rel="apple-touch-icon" href="./favicon.svg">
<link rel="manifest" href="./manifest.json">
{ADSENSE_LOADER}
{BAIDU_TONGJI}
{extra}
<link rel="stylesheet" href="./site.css?v={TS}">
<script src="./common.js?v={TS}"></script>
</head>
"""


# ============ HIG 内联 SVG 图标库 ============
# 统一规格:20×20 viewBox / 1.5pt 线粗 / currentColor / 圆头圆角,风格对齐 SF Symbols。
# 尺寸通过 size 参数控制,颜色由 currentColor 继承,自动适配深浅色主题。
def ico(name, size=18):
    _p = {
        # 月亮(深色)/太阳(浅色)——主题切换
        "moon": '<path d="M16.5 12.3A6.8 6.8 0 0 1 7.7 3.5a6.8 6.8 0 1 0 8.8 8.8Z"/>',
        "sun": '<circle cx="10" cy="10" r="3.6"/><path d="M10 2v2M10 16v2M2 10h2M16 10h2M4.3 4.3l1.4 1.4M14.3 14.3l1.4 1.4M15.7 4.3l-1.4 1.4M5.7 14.3l-1.4 1.4"/>',
        # 汉堡菜单 / 关闭
        "menu": '<path d="M3 5.5h14M3 10h14M3 14.5h14"/>',
        "close": '<path d="M5 5l10 10M15 5 5 15"/>',
        # 返回顶部 / 向上箭头
        "up": '<path d="M10 16V4M5 9l5-5 5 5"/>',
        "arrow-right": '<path d="M4 10h12M11 5l5 5-5 5"/>',
        # 留言信封
        "mail": '<rect x="2.5" y="4.5" width="15" height="11" rx="2"/><path d="m3 6 7 5 7-5"/>',
        # 时钟(巡检/更新)
        "clock": '<circle cx="10" cy="10" r="7.2"/><path d="M10 6v4.3l2.8 1.8"/>',
        # 复制
        "copy": '<rect x="7" y="7" width="10.5" height="10.5" rx="2"/><path d="M13 7V5.5A1.5 1.5 0 0 0 11.5 4h-7A1.5 1.5 0 0 0 3 5.5v7A1.5 1.5 0 0 0 4.5 14H6"/>',
        # 铃铛(提醒)
        "bell": '<path d="M6 8a4 4 0 0 1 8 0c0 4 1.5 5 1.5 5h-11S6 12 6 8Z"/><path d="M8.5 16a1.6 1.6 0 0 0 3 0"/>',
        # 钻石(行情标识)
        "diamond": '<path d="M10 2.5 17 10l-7 7.5L3 10l7-7.5Z"/>',
        # 铃铛/时钟组合不用,提醒已合规隐藏
    }
    body = _p.get(name, "")
    return (f'<svg class="ico" width="{size}" height="{size}" viewBox="0 0 20 20" '
            f'fill="none" stroke="currentColor" stroke-width="1.5" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
            f'{body}</svg>')


def topbar_html(data):
    _alert_btn = "" if COMPLIANCE_MODE else '<a class="tb-btn gold" href="./alerts.html">🔔 金市异动提醒</a>'
    return f"""<div class="topbar"><div class="wrap">
  <div class="tb-l"><span class="live-dot"></span><span>数据源：上海黄金交易所 · 国际现货黄金 · 美元兑人民币</span></div>
  <div class="tb-r">
    <span class="tb-clock" id="tbClock" aria-label="东八区实时时钟">东八区 --:--:--</span>
    <span id="genTime" class="tb-gen"><span class="gen-label">数据生成：</span><span class="gen-val">{esc(data.get('generated_at') or '—')}</span></span>
    <a href="./about.html" class="tb-hide-m">数据说明</a>
    <a class="tb-btn tb-hide-m" href="./feedback.html">{ico("mail",15)} 留言反馈</a>
    {_alert_btn}
  </div>
</div></div>"""


def search_hero_html(data):
    """金投网式:无 hero。返回紧凑搜索条(并入 subnav 行)。"""
    return ""


def ticker_html(data):
    items = data.get("items") or []
    chips = []
    for it in items:
        d = delta(it)
        if d:
            chg, pct, cls = d
            arrow = "▲" if chg > 0 else "▼" if chg < 0 else "—"
            c = f'<span class="tk-c {cls}">{arrow} {abs(pct):.2f}%</span>'
        else:
            c = '<span class="tk-c flat">—</span>'
        chips.append(
            f'<div class="tk"><span class="tk-n">{esc(it.get("label"))} {esc(it.get("symbol"))}</span>'
            f'<span class="tk-v num">{fmt(it.get("last"))}</span>{c}</div>')
    # 油价
    oil = data.get("oil") or {}
    for key in ("brent", "wti", "sc"):
        x = oil.get(key) or {}
        if x.get("last") is None:
            continue
        prev = x.get("prev_close") or x.get("prev_settle")
        if prev:
            pct = (x["last"] - prev) / prev * 100
            cls = "up" if pct > 0 else "down" if pct < 0 else "flat"
            arrow = "▲" if pct > 0 else "▼" if pct < 0 else "—"
            c = f'<span class="tk-c {cls}">{arrow} {abs(pct):.2f}%</span>'
        else:
            c = '<span class="tk-c flat">—</span>'
        chips.append(
            f'<div class="tk"><span class="tk-n">{esc(x.get("name"))}</span>'
            f'<span class="tk-v num">{fmt(x.get("last"))}</span>'
            f'<span class="flat" style="font-size:10px">{esc(x.get("unit"))}</span>{c}</div>')
    # 汇率（主币种）
    for r in (data.get("fx") or [])[:5]:
        chips.append(
            f'<div class="tk"><span class="tk-n">{esc(r.get("code"))}/CNY</span>'
            f'<span class="tk-v num">{fmt(r.get("cny"), 4)}</span></div>')
    if not chips:
        chips = ['<div class="tk"><span class="tk-n">行情加载中</span></div>']
    track = "".join(chips + chips)  # 复制一份实现无缝滚动
    return ('<div class="ticker"><div class="ticker-inner">'
            '<div class="ticker-label">' + ico("diamond", 13) + ' 实时行情</div>'
            f'<div class="ticker-view"><div class="ticker-track">{track}</div></div>'
            '</div></div>')


# 五大板块数据源（主导航下拉 + 常驻二级导航条 + 首页频道网格共用）
NAV_SECTIONS = [
    ("quotes", "行情中心", "./index.html", [
        # 顺序严格对齐首页正文 section 顺序，避免导航与页面错位。
        # 第 1 组 · 总览(先看价)：本页锚点,平滑滚动不跳转
        ("行情概览", "./index.html#overview"),
        # 贵金属行情首页 #quotes 板块已完整覆盖(与独立频道页内容重复),
        # 归入本页锚点组并改名,不再与独立频道混在一起。
        ("贵金属行情", "./index.html#quotes"),
        # 第 2 组 · 实物与参考价(正文 physical→oil，顺序与首页一致)
        ("实物金价", "./index.html#physical"),
        ("品牌金价", "./index.html#brandPrice"),
        ("标准金条名录", "./index.html#brands"),
        ("汽柴油", "./index.html#fuel"),
        ("国际原油", "./index.html#oil"),
        # 第 3 组 · 分类频道(首页已新增对应板块,本页锚点,不跳转)
        ("期货频道", "./index.html#futures"),
        ("国际市场", "./index.html#intl"),
        ("全球股指", "./index.html#indices"),
        ("汇率频道", "./index.html#fx"),
        # 第 4 组 · 分析工具(本页锚点)
        ("涨跌热力图", "./index.html#heat"),
        ("溢价对照", "./index.html#premium"),
        ("走势图表", "./index.html#charts"),
        ("工具计算", "./index.html#tools"),
    ]),
    ("data", "数据中心", "./data.html", [
        ("关键指标", "./data.html#indicators"),
        ("溢价数据", "./data.html#premium"),
        ("汇率一览", "./data.html#fx"),
        # 顺序与 data.html 正文 section 顺序一致(fx→trend→history)，避免导航与页面错位。
        # 独立K线页 history.html 仍保留,入口在 #trend 板块"看完整K线图"按钮与页脚。
        ("历史走势", "./data.html#trend"),
        ("历史日线", "./data.html#history"),
    ]),
    ("calendar", "财经日历", "./calendar.html", [
        ("经济事件", "./calendar.html#events"),
        ("FOMC 议息", "./calendar.html#fomc"),
        ("央行决议", "./calendar.html#cb"),
    ]),
    ("news", "金融快讯", "./news.html", [
        ("7×24 快讯", "./news.html#live"),
    ]),
    ("academy", "投资学院", "./academy.html", [
        ("科普文章", "./academy.html#articles"),
        ("术语速查", "./academy.html#glossary"),
        ("常见问题", "./academy.html#faq"),
    ]),
    ("alerts", "价格提醒", "./alerts.html", [
        ("会员套餐", "./alerts.html#plans"),
        ("设置提醒", "./alerts.html#alertForm"),
        ("常见问题", "./alerts.html#faq"),
    ]),
]

# 备案合规:移除"价格提醒"入口(一级/二级/左栏共用此结构,过滤一次三处生效)
if COMPLIANCE_MODE:
    NAV_SECTIONS = [
        (k, t, u, [(st, su) for st, su in subs if "价格提醒" not in st and "#alerts" not in su])
        for k, t, u, subs in NAV_SECTIONS
        if k != "alerts"
    ]


def nav_html(active=""):
    """一级导航：5 大板块大标签（金投网式）。子栏目由常驻二级导航条承载，不设悬停下拉。"""
    parts = []
    for key, text, url, subs in NAV_SECTIONS:
        cls = "ntab active" if key == active else "ntab"
        parts.append(f'<a class="{cls}" href="{url}">{text}</a>')
    a = "".join(parts)
    return f"""<header class="nav"><div class="wrap nav-top">
  <a class="brand" href="./index.html" aria-label="金衡网 首页">
    <span class="brand-mark">Au</span>
    <span class="brand-txt"><strong>金衡网</strong><small>贵金属行情门户</small></span>
  </a>
  <nav class="nav-menu" id="navMenu">{a}</nav>
  <div class="nav-act">
    <button class="icon-btn" id="themeBtn" type="button" aria-label="切换深浅色" aria-pressed="false">{ico("moon",17)} <span>主题</span></button>
    <button class="nav-toggle" id="navToggle" type="button" aria-label="打开菜单" aria-expanded="false">{ico("menu",20)}</button>
  </div>
</div></header>"""


def subnav_html(active=""):
    """常驻二级导航条：当前板块的子栏目始终可见（门户层级外显），附面包屑。
    同页锚点加 data-anchor 交给 JS 平滑滚动：横向滚动容器下浏览器原生锚点会
    把滚动预算用在横向对齐上，导致纵向落点停在中途，故必须显式拦截。
    """
    sec = next((s for s in NAV_SECTIONS if s[0] == active), None)
    if not sec:
        return ""
    _, title, url, subs = sec
    # 当前板块页面文件名：板块主链接去掉 ./ 即为当前页
    cur_page = url.replace("./", "")
    _links = []
    for t, u in subs:
        _key = u.split("#", 1)[1] if "#" in u else u.replace("./", "").replace(".html", "")
        if "#" in u and u.startswith("./"):
            page = u.split("#", 1)[0].replace("./", "")
            if page == cur_page:  # 同页锚点：交给 JS 平滑滚动，避开横向滚动容器的原生锚点偏差
                anchor = u.split("#", 1)[1]
                _links.append(f'<a href="{u}" data-anchor="{esc(anchor)}" data-nav="{esc(_key)}">{esc(t)}</a>')
                continue
        _links.append(f'<a href="{u}" data-nav="{esc(_key)}">{esc(t)}</a>')
    links = "".join(_links)
    return f"""<div class="subnav"><div class="wrap subnav-inner">
  <span class="subnav-home"><a href="./index.html">首页</a> <i>›</i> <b>{esc(title)}</b></span>
  <nav class="subnav-links">{links}</nav>
</div></div>"""


def side_left(active):
    """左栏频道导航已按用户要求移除。
    入口全部由顶部横向导航承载：一级 nav-menu(5 板块) + 二级 subnav-links(当前板块子栏目)，
    两行均常驻页面顶部(sticky)，不再需要竖排左栏。保留此函数签名以免改动十余处调用点。
    """
    return ""


def side_right(data):
    """三栏布局右栏：快讯 / 财经日历 / 投资学院 / 术语速查（金投网式侧栏）。"""
    news = (data.get("news") or [])[:10]
    if news:
        # 快讯标题即正文摘要,再叠一段 mini-sub 会整行重复;只保留时间+标题一行
        news_li = "".join(
            f'<li><span class="t">{esc((n.get("time") or "")[5:16])}</span>'
            f'<a href="./news.html">{esc(n.get("title"))}</a></li>'
            for n in news)
    else:
        news_li = '<li><a href="./news.html">快讯加载中，点击查看 →</a></li>'
    ev_li = "".join(
        f'<li><span class="t">{esc(d[0][5:10])}</span><a href="./calendar.html">{esc(d[1])}</a>'
        f'<div class="mini-sub">{esc(d[3])}</div></li>'
        for d in ECON_EVENTS[:7])
    ac_li = "".join(
        f'<li><a href="./academy.html#articles">{esc(a["h"])}</a>'
        f'<div class="mini-sub">{esc(a["p"][0][:56])}…</div></li>'
        for a in ACAD_ARTICLES[:6])
    gl_li = "".join(
        f'<li><a href="./academy.html#glossary"><b>{esc(g["t"])}</b> {esc(g["d"][:40])}…</a></li>'
        for g in GLOSSARY[:8])
    return f"""<aside class="portal-r">
  <div class="pmod"><div class="pmod-h">实时快讯<a class="more" href="./news.html">更多 »</a></div>
    <div class="pmod-b"><ul class="mini-list">{news_li}</ul></div></div>
  <div class="pmod"><div class="pmod-h">财经日历<a class="more" href="./calendar.html">更多 »</a></div>
    <div class="pmod-b"><ul class="mini-list">{ev_li}</ul></div></div>
  <div class="pmod"><div class="pmod-h">投资学院<a class="more" href="./academy.html">更多 »</a></div>
    <div class="pmod-b"><ul class="mini-list">{ac_li}</ul></div></div>
  <div class="pmod"><div class="pmod-h">术语速查<a class="more" href="./academy.html#glossary">更多 »</a></div>
    <div class="pmod-b"><ul class="mini-list">{gl_li}</ul></div></div>
</aside>"""


def _quote_data(qd, data):
    """品种页数据提取:返回 (last, open_, high, low, prev, pct, chg, unit, series, kl)。"""
    it = None
    for x in data.get("items") or []:
        if x.get("symbol") == qd["symbol"]:
            it = x
            break
    fut = None
    for x in (data.get("extra") or {}).get("futures") or []:
        if x.get("code") == qd["symbol"] or x.get("name") == qd["symbol"]:
            fut = x
            break
    intl_x = None
    for x in (data.get("extra") or {}).get("intl") or []:
        if x.get("code") == qd["symbol"]:
            intl_x = x
            break
    oil_x = (data.get("oil") or {}).get(qd["symbol"].lower()) if qd["type"] == "oil" else None
    idx_x = None
    for x in (data.get("extra") or {}).get("indices") or []:
        if x.get("name") == qd["symbol"]:
            idx_x = x
            break
    series, last, open_, high, low, prev, pct, unit = [], None, None, None, None, None, None, ""
    if qd["src"] == "items" and it:
        last, open_, high, low, unit = it.get("last"), it.get("open"), it.get("max"), it.get("min"), it.get("unit") or ""
        prev = it.get("prev_close") or it.get("open")
        pct = (last - prev) / prev * 100 if (last is not None and prev) else it.get("pct")
        series = it.get("series") or []
    elif qd["src"] == "futures" and fut:
        last, open_, high, low, unit = fut.get("last"), fut.get("open"), fut.get("high"), fut.get("low"), fut.get("unit") or ""
        prev = fut.get("prev_settle") or fut.get("prev")
        series = fut.get("series") or []
        pct = (last - prev) / prev * 100 if (last and prev) else None
    elif qd["src"] == "intl" and intl_x:
        last, open_, high, low, unit = intl_x.get("last"), intl_x.get("open"), intl_x.get("high"), intl_x.get("low"), intl_x.get("unit") or ""
        prev = intl_x.get("prev")
        series = intl_x.get("series") or []
        pct = (last - prev) / prev * 100 if (last and prev) else None
    elif qd["src"] == "oil" and oil_x:
        last, unit = oil_x.get("last"), oil_x.get("unit") or ""
        prev = oil_x.get("prev_close") or oil_x.get("prev_settle")
        pct = (last - prev) / prev * 100 if (last and prev) else None
        series = oil_x.get("series") or []
    elif qd["src"] == "indices" and idx_x:
        last, pct, unit = idx_x.get("last"), idx_x.get("pct"), "点"
        prev = idx_x.get("prev")
        open_, high, low = idx_x.get("open"), None, None
    kl = (data.get("klines") or {}).get(qd["kl"]) or []
    if qd["type"] == "idx":
        kl = []  # 股指暂无日线
    return {"last": last, "open": open_, "high": high, "low": low, "prev": prev,
            "pct": pct, "unit": unit, "series": series, "kl": kl}


def page_quote(qd, data):
    """品种详情页:每品种一个独立 URL,含实时价/图表/周期切换/报价表/百科/同类品种。"""
    q = _quote_data(qd, data)
    last, pct, unit = q["last"], q["pct"], q["unit"] or ""
    cls = "up" if (pct or 0) > 0 else "down" if (pct or 0) < 0 else "flat"
    arrow = "▲" if (pct or 0) > 0 else "▼" if (pct or 0) < 0 else "—"
    pct_txt = f"{arrow} {abs(pct or 0):.2f}%" if pct is not None else "—"
    chg = (q["last"] - q["prev"]) if (q["last"] is not None and q["prev"]) else None
    gen = data.get("generated_at") or ""
    # 同频道品种导航
    peers = [x for x in QUOTE_DEFS if x["channel"] == qd["channel"] and x["slug"] != qd["slug"]]
    peers_html = "".join(f'<a class="shc" href="./quote-{x["slug"]}.html">{esc(x["name"])}</a>' for x in peers)
    # 内联数据(分时 series + KL)
    qd_data = json.dumps({
        "name": qd["name"], "symbol": qd["symbol"], "unit": unit,
        "series": (q["series"] or [])[-500:] if q["series"] else [],
        "kl": q["kl"][-250:],
        "time": (next((x for x in data.get("items") or [] if x.get("symbol") == qd["symbol"]), {}) or {}).get("time") or "",
    }, ensure_ascii=False)
    head = head_html(
        f"{qd['name']}最新价格_{qd['name']}今日行情走势图_实时报价 - 金衡网",
        f"{qd['name']}({qd['symbol']})最新价格、今日行情走势图、历史K线与品种百科。数据每 5 分钟随上海黄金交易所与国际市场自动更新。{qd['wiki'][:60]}",
        SITE + f"quote-{qd['slug']}.html",
        {"@context": "https://schema.org", "@type": "BreadcrumbList",
         "itemListElement": [
             {"@type": "ListItem", "position": 1, "name": "行情中心", "item": SITE + "index.html#quotes"},
             {"@type": "ListItem", "position": 2, "name": qd["name"], "item": SITE + f"quote-{qd['slug']}.html"}]})
    body = f"""{promo_bar()}
{topbar_html(data)}
{ticker_html(data)}
{nav_html("quotes")}
{subnav_html("quotes")}
<div class="wrap"><div class="portal">{side_left("quotes")}<div class="portal-main">
  <h1 class="sr-only">{qd['name']}行情</h1>
  <section class="section" id="qhead" style="padding-top:20px">
    <div class="card">
      <div class="quote-hero">
        <div class="qh-main">
          <div class="qh-name">{esc(qd['name'])} <span class="sym">{esc(qd['symbol'])}</span></div>
          <div class="qh-price num {cls}">{fmt(last)} <span class="pu">{unit}</span></div>
          <div class="qh-chg {cls}">{pct_txt}{f'({chg:+.2f})' if chg is not None else ''}</div>
        </div>
        <div class="qh-grid">
          <div class="qh-cell"><span>今开</span><b class="num">{fmt(q['open'])}</b></div>
          <div class="qh-cell"><span>昨收</span><b class="num">{fmt(q['prev'])}</b></div>
          <div class="qh-cell"><span>最高</span><b class="num up">{fmt(q['high'])}</b></div>
          <div class="qh-cell"><span>最低</span><b class="num down">{fmt(q['low'])}</b></div>
        </div>
        <div class="qh-meta">数据更新:{esc(gen)} · 数据来源:{esc(qd['src'] == 'items' and '上海黄金交易所' or qd['src'] == 'futures' and '国内期货交易所' or qd['src'] == 'intl' and '国际市场公开报价' or qd['src'] == 'oil' and '国际原油市场' or '公开指数行情')}</div>
      </div>
    </div>
  </section>

  <section class="section" id="qchart">
    <div class="section-head">
      <div><div class="lbl">CHART</div><h2>{esc(qd['name'])}走势图</h2></div>
      <div class="side"><button class="btn mini" data-share="qChart" type="button">📷 分享</button></div>
    </div>
    <div class="card">
      <div class="tq-tabs"><b>周期</b>
        <a class="on" data-qm="0">分时</a>
        <a data-qm="1">日K</a>
        <a data-qm="2">周K</a>
        <a data-qm="3">月K</a>
      </div>
      <div class="chart-box"><div class="skel skel-box" data-skel="qChart"></div><canvas id="qChart" height="380"></canvas></div>
      <div class="hint">分时图为日内走势;日/周/月K 由日线数据聚合。共 {len(q['kl'])} 根日K数据。</div>
    </div>
  </section>

  <section class="section" id="qwiki">
    <div class="section-head"><div><div class="lbl">WIKI · 品种百科</div><h2>关于{esc(qd['name'])}</h2></div></div>
    <div class="card"><p style="font-size:13.5px;line-height:2;color:var(--ink);margin:0">{qd['wiki']}</p></div>
  </section>

  <section class="section" id="qpeers">
    <div class="section-head"><div><div class="lbl">RELATED</div><h2>同类品种</h2></div></div>
    <div class="card"><div class="sh-chips" style="justify-content:flex-start">{peers_html}</div></div>
  </section>
</div>{side_right(data)}</div></div>
{footer_html()}
<script id="app-data" type="application/json">{json.dumps({"gen": gen}, ensure_ascii=False)}</script>
<script src="./vendor/chart.umd.min.js"></script>
<script src="./app.js?v={TS}"></script>
<script>
var QD = {qd_data};
(function () {{
  function fmt(v) {{ return (v == null || isNaN(v)) ? "—" : (+v).toFixed(2).replace(/\B(?=(\d{{3}})+(?!\d))/g, ","); }}
  function themeColors() {{
    var dark = document.documentElement.getAttribute("data-theme") === "dark";
    return {{ grid: dark ? "rgba(255,255,255,.07)" : "rgba(15,20,35,.08)", sub: dark ? "#8895a8" : "#5b6472" }};
  }}
  function drawLine(canvas, labels, series, unit) {{
    if (!canvas || series.length < 3 || typeof Chart === "undefined") return;
    var c = themeColors();
    new Chart(canvas, {{
      type: "line",
      data: {{ labels: labels, datasets: [{{ label: QD.name, data: series, borderColor: "#b8860b", borderWidth: 1.8, pointRadius: 0, tension: .25, fill: true, backgroundColor: "rgba(184,134,11,.10)" }}] }},
      options: {{ responsive: true, maintainAspectRatio: false, animation: false, interaction: {{ mode: "index", intersect: false }},
        plugins: {{ legend: {{ display: false }} }},
        scales: {{ x: {{ ticks: {{ maxTicksLimit: 8, color: c.sub, font: {{ size: 10 }} }}, grid: {{ display: false }} }},
                  y: {{ position: "right", ticks: {{ maxTicksLimit: 6, color: c.sub, font: {{ size: 10 }} }}, grid: {{ color: c.grid }} }} }} }}
    }});
  }}
  function drawKL(canvas, kl) {{
    if (!canvas || kl.length < 5 || typeof Chart === "undefined") return false;
    try {{
      var c = themeColors();
      new Chart(canvas, {{
        type: "candlestick",
        data: {{ labels: kl.map(function (x, i) {{ return (x.d || "").slice(5); }}),
          datasets: [{{ label: QD.name, data: kl.map(function (x) {{ return {{ x: 0, o: x.o, h: x.h, l: x.l, c: x.c }}; }}) }}],
        }} ,
        options: {{ responsive: true, maintainAspectRatio: false, animation: false, plugins: {{ legend: {{ display: false }} }},
          scales: {{ x: {{ ticks: {{ maxTicksLimit: 10, color: c.sub }}, grid: {{ display: false }} }},
                    y: {{ position: "right", ticks: {{ maxTicksLimit: 6, color: c.sub }}, grid: {{ color: c.grid }} }} }} }}
      }});
      return true;
    }} catch (e) {{ return false; }}
  }}
  function aggKL(kl, mode) {{
    var per = mode === "w" ? 5 : 20;
    var out = [];
    for (var i = 0; i < kl.length; i += per) {{
      var chunk = kl.slice(i, i + per);
      if (!chunk.length) break;
      out.push({{ d: chunk[0].d, o: chunk[0].o, h: Math.max.apply(null, chunk.map(function (x) {{ return x.h; }})),
                 l: Math.min.apply(null, chunk.map(function (x) {{ return x.l; }})), c: chunk[chunk.length - 1].c }});
    }}
    return out;
  }}
  var MODE = 0;
  function render() {{
    var cv = document.getElementById("qChart");
    if (!cv) return;
    if (typeof Chart.getChart === "function") {{
      var old = Chart.getChart(cv); if (old) old.destroy();
    }}
    if (MODE === 0 && QD.series && QD.series.length > 3) {{
      drawLine(cv, QD.series.map(function (_, i) {{ return i + 1; }}), QD.series, QD.unit);
    }} else if (QD.kl && QD.kl.length > 5) {{
      var ok = drawKL(cv, QD.kl);
      if (!ok && MODE === 1) {{
        drawLine(cv, QD.kl.map(function (x) {{ return (x.d || "").slice(5); }}), QD.kl.map(function (x) {{ return x.c; }}), QD.unit);
      }}
      if (MODE === 2) {{
        drawLine(cv, aggKL(QD.kl, "w").map(function (x) {{ return (x.d || "").slice(5); }}), aggKL(QD.kl, "w").map(function (x) {{ return x.c; }}), QD.unit);
      }}
      if (MODE === 3) {{
        drawLine(cv, aggKL(QD.kl, "m").map(function (x) {{ return (x.d || "").slice(5); }}), aggKL(QD.kl, "m").map(function (x) {{ return x.c; }}), QD.unit);
      }}
    }}
  }}
  document.querySelectorAll("[data-qm]").forEach(function (a) {{
    a.addEventListener("click", function () {{
      document.querySelectorAll("[data-qm]").forEach(function (t) {{ t.classList.toggle("on", t === a); }});
      MODE = +(a.getAttribute("data-qm") || 0);
      render();
    }});
  }});
  // 分时无数据时默认日K
  if (!(QD.series && QD.series.length > 3)) {{
    MODE = 1;
    document.querySelectorAll("[data-qm]").forEach(function (t) {{ t.classList.toggle("on", (t.getAttribute("data-qm") || 0) === "1"); }});
  }}
  render();
}})();
</script>
"""
    return head + body


CHANNEL_DEFS = [
    {"slug": "gjs", "name": "贵金属行情", "desc": "上海黄金交易所全部现货与延期合约实时行情:Au99.99、Au(T+D)、Ag99.99 等九大品种,人民币计价,5 分钟自动更新。",
     "ids": ["au9999", "au9995", "au100g", "iau9999", "autd", "mautd", "ag9999", "agtd", "pt9995"]},
    {"slug": "qh", "name": "国内期货主力", "desc": "上期所/大商所/郑商所/上期能源主力连续合约:沪金沪银、有色、黑色系、农产品与原油,共 13 个品种。",
     "ids": ["au0", "ag0", "cu0", "al0", "zn0", "ni0", "sn0", "rb0", "sc0", "m0", "i0", "c0", "cf0"]},
    {"slug": "intl", "name": "国际市场行情", "desc": "伦敦金 XAU、COMEX 黄金白银与布伦特/WTI 原油实时行情,美元计价,覆盖全球定价基准。",
     "ids": ["xau", "gc", "si", "brent", "wti"]},
    {"slug": "gp", "name": "全球股指", "desc": "A 股三大指数+恒生+美股三大指数,中美港三地市场一览。",
     "ids": ["sh000001", "sz399001", "sz399006", "hsi", "djia", "ixic", "spx"]},
    {"slug": "fx", "name": "人民币汇率", "desc": "11 大主流货币兑人民币实时汇率,含双向换算器与中间价口径说明。",
     "ids": []},
]


def _channel_row(qd, data):
    """频道页品种行。"""
    q = _quote_data(qd, data)
    pct = q["pct"]
    cls = "up" if (pct or 0) > 0 else "down" if (pct or 0) < 0 else "flat"
    arrow = "▲" if (pct or 0) > 0 else "▼" if (pct or 0) < 0 else "—"
    pct_txt = f"{arrow} {abs(pct or 0):.2f}%" if pct is not None else "—"
    return {"name": qd["name"], "symbol": qd["symbol"], "last": q["last"], "pct_txt": pct_txt,
            "open": q["open"], "high": q["high"], "low": q["low"], "slug": qd["slug"],
            "unit": q["unit"] or "", "cls": cls}


def home_channel_table(slug, data, limit=8):
    """首页频道板块用的紧凑行情表：复用频道行数据，行内不含跳转。
    返回 (表格HTML, 条数)；数据缺失时返回空表并保持结构稳定。
    """
    ids_by_slug = {
        "futures": ["au0", "ag0", "cu0", "al0", "zn0", "ni0", "rb0", "sc0"],
        "intl": ["xau", "gc", "si", "brent", "wti"],
        "indices": ["sh000001", "sz399001", "sz399006", "hsi", "djia", "ixic", "spx"],
    }
    rows = []
    for qd in QUOTE_DEFS:
        if qd["slug"] not in ids_by_slug.get(slug, []):
            continue
        r = _channel_row(qd, data)
        rows.append(
            f'<tr><td class="lbl">{esc(r["name"])}</td><td class="sym">{esc(r["symbol"])}</td>'
            f'<td class="num strong">{fmt(r["last"])}</td>'
            f'<td class="num strong {r["cls"]}">{r["pct_txt"]}</td>'
            f'<td class="unit">{r["unit"]}</td></tr>')
        if len(rows) >= limit:
            break
    if not rows:
        rows = ['<tr><td colspan="5" class="unit">当前无报价，稍后自动更新</td></tr>']
    head = ('<thead><tr><th>品种</th><th>代码</th><th>最新价</th><th>涨跌幅</th><th>单位</th></tr></thead>')
    return f'<table class="mega-table">{head}<tbody>{"".join(rows)}</tbody></table>'


def trend_svg(data, symbol="AU0", limit=90, w=920, h=240):
    """用真实日线收盘价生成内联 SVG 走势图（构建期静态生成，零 JS 依赖）。
    用于数据中心 #trend 板块，使"历史走势"导航落在本页且不跨页跳转。
    涨红跌绿遵循中国市场习惯；首尾标注日期与价格。"""
    kl = (data.get("klines") or {}).get(symbol) or []
    kl = kl[-limit:]
    closes = []
    for k in kl:
        try:
            closes.append((k.get("d"), float(k.get("c"))))
        except (TypeError, ValueError):
            continue
    if len(closes) < 2:
        return ('<div class="callout">历史走势数据累积中，达到 2 个交易日后自动显示。</div>')
    vals = [v for _, v in closes]
    vmin, vmax = min(vals), max(vals)
    span = (vmax - vmin) or 1.0
    pad_x, pad_y = 46, 18
    plot_w, plot_h = w - pad_x * 2, h - pad_y * 2
    n = len(vals)
    pts = []
    for i, v in enumerate(vals):
        x = pad_x + (plot_w * i / (n - 1))
        y = pad_y + plot_h * (1 - (v - vmin) / span)
        pts.append((x, y))
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    up = vals[-1] >= vals[0]
    stroke = "var(--up)" if up else "var(--down)"
    area_pts = f"{pad_x},{pad_y+plot_h} {poly} {pad_x+plot_w},{pad_y+plot_h}"
    def y_of(frac):
        return pad_y + plot_h * (1 - frac)
    grid = ""
    for i in range(5):
        gy = pad_y + plot_h * i / 4
        gv = vmax - span * i / 4
        grid += (f'<line x1="{pad_x}" y1="{gy:.1f}" x2="{pad_x+plot_w}" y2="{gy:.1f}" '
                 f'stroke="var(--line)" stroke-width="1" opacity=".6"/>'
                 f'<text x="{pad_x-8}" y="{gy+4:.1f}" text-anchor="end" '
                 f'font-size="11" fill="var(--sub)">{gv:,.0f}</text>')
    last_x, last_y = pts[-1]
    first_date, last_date = closes[0][0], closes[-1][0]
    # SVG 的 height 属性不接受 "auto"（浏览器报 attribute 解析错误）；
    # 用 viewBox 保持比例 + width:100%，不写 height，由 CSS 按 viewBox 自动定高。
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" '
            f'aria-label="沪金主力近 {n} 个交易日收盘价走势，由 {first_date} 至 {last_date}">'
            f'{grid}'
            f'<polygon points="{area_pts}" fill="{stroke}" opacity=".08"/>'
            f'<polyline points="{poly}" fill="none" stroke="{stroke}" stroke-width="2" '
            f'stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="3.5" fill="{stroke}"/>'
            f'<text x="{pad_x}" y="{h-2}" font-size="11" fill="var(--sub)">{first_date}</text>'
            f'<text x="{pad_x+plot_w}" y="{h-2}" text-anchor="end" font-size="11" '
            f'fill="var(--sub)">{last_date}　{vals[-1]:,.2f} 元/克</text>'
            f'</svg>')


def page_channel(ch, data):
    """频道列表页:该品类全部品种行情表,行直达品种页(金投网式)。"""
    gen = data.get("generated_at") or ""
    fx_mode = ch["slug"] == "fx"
    if fx_mode:
        fx = data.get("fx") or []
        rows_html = "".join(
            f'<tr><td class="lbl">{esc(x["name"])}</td><td class="sym">{esc(x["code"])}</td>'
            f'<td class="num strong">{fmt(x["cny"])}</td><td class="unit">{esc(x.get("unit") or "元")}</td>'
            f'<td class="unit">{esc(x.get("note") or "")}</td></tr>'
            for x in fx)
        table_head = '<thead><tr><th>币种</th><th>代码</th><th>兑人民币</th><th>单位</th><th>说明</th></tr></thead>'
    else:
        items = [x for x in QUOTE_DEFS if x["slug"] in ch["ids"]]
        rows_html = ""
        for qd in items:
            r = _channel_row(qd, data)
            rows_html += (f'<tr style="cursor:pointer" data-goto="./quote-{r["slug"]}.html">'
                          f'<td class="lbl">{esc(r["name"])}</td><td class="sym">{esc(r["symbol"])}</td>'
                          f'<td class="num strong">{fmt(r["last"])}</td>'
                          f'<td class="num strong {r["cls"]}">{r["pct_txt"]}</td>'
                          f'<td class="num">{fmt(r["open"])}</td>'
                          f'<td class="num up">{fmt(r["high"])}</td>'
                          f'<td class="num down">{fmt(r["low"])}</td>'
                          f'<td class="unit">{r["unit"]}</td></tr>')
        table_head = '<thead><tr><th>品种</th><th>代码</th><th>最新价</th><th>涨跌幅</th><th>今开</th><th>最高</th><th>最低</th><th>单位</th></tr></thead>'
    chs = "".join(f'<a class="shc" href="./channel-{x["slug"]}.html">{esc(x["name"])}</a>'
                  for x in CHANNEL_DEFS if x["slug"] != ch["slug"])
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList",
          "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "行情中心", "item": SITE + "index.html#quotes"},
              {"@type": "ListItem", "position": 2, "name": ch["name"], "item": SITE + f"channel-{ch['slug']}.html"}]}
    head = head_html(
        f"{ch['name']} - 行情列表 - 金衡网",
        ch["desc"],
        SITE + f"channel-{ch['slug']}.html",
        ld)
    fx_extra = ""
    fx_scripts = ""
    if fx_mode:
        fx_extra = '''
  <section class="section" id="fxtool">
    <div class="section-head"><div><div class="lbl">CONVERTER</div><h2>外币 ⇄ 人民币 换算器</h2></div></div>
    <div class="card">
      <div class="assume-row">
        <div class="a-item"><label>金额</label><input id="fcAmt" type="number" step="0.01" value="1000"></div>
        <div class="a-item"><label>从币种</label><select id="fcCur"><option value="USD">美元 USD</option><option value="EUR">欧元 EUR</option><option value="JPY">日元 JPY</option><option value="HKD">港币 HKD</option><option value="GBP">英镑 GBP</option><option value="CNY">人民币 CNY</option></select></div>
        <div class="a-item"><label>兑换到</label><select id="fcCur2"><option value="CNY">人民币 CNY</option><option value="USD">美元 USD</option><option value="EUR">欧元 EUR</option><option value="JPY">日元 JPY</option><option value="HKD">港币 HKD</option><option value="GBP">英镑 GBP</option></select></div>
      </div>
      <div class="phys-card" style="margin:10px 0"><div class="pk">换算结果</div><div class="pv" id="fcOut">—</div><div class="pn" id="fcRate">汇率:—</div></div>
      <div class="hint">以兑人民币中间价为锚交叉计算;实际兑换含银行点差。</div>
    </div>
  </section>'''
        fx_data = json.dumps({"fx": data.get("fx") or []}, ensure_ascii=False)
        fx_scripts = (f'<script>var DATA={fx_data};window.DATA=DATA;function fmt(v){{return (v==null||isNaN(v))?"—":(+v).toFixed(2);}}</script>'
                      '<script src="./vendor/chart.umd.min.js"></script>'
                      '<script src="./app.js?v=' + TS + '"></script>'
                      '<script src="./common.js?v=' + TS + '"></script>'
                      '''<script>
(function(){
  var fx=(window.DATA&&window.DATA.fx)||[];var RATE={CNY:1};
  fx.forEach(function(r){RATE[r.code]=r.cny;});
  var NAMES={CNY:"人民币",USD:"美元",EUR:"欧元",JPY:"日元",HKD:"港币",GBP:"英镑",KRW:"韩元",AUD:"澳元",SGD:"新加坡元",CHF:"瑞士法郎",CAD:"加元",THB:"泰铢"};
  var J100={JPY:1,KRW:1};
  var amt=document.getElementById("fcAmt"),cur=document.getElementById("fcCur"),cur2=document.getElementById("fcCur2"),out=document.getElementById("fcOut"),rate=document.getElementById("fcRate");
  function fc(){var a=parseFloat(amt.value),f=cur.value,t=cur2.value,rf=RATE[f],rt=RATE[t];
    if(!isFinite(a)||!rf||!rt){out.textContent="—";rate.textContent="汇率:—";return;}
    var cny=J100[f]?a/100*rf:a*rf;var res=J100[t]?cny*100/rt:cny/rt;
    out.textContent=fmt(res)+" "+(NAMES[t]||t);
    var cross=J100[t]?(rf/rt*100):(rf/rt);
    rate.textContent="1 "+(NAMES[f]||f)+" = "+fmt(cross)+" "+(NAMES[t]||t)+"(经人民币中间价交叉)";
  }
  amt.addEventListener("input",fc);cur.addEventListener("change",fc);cur2.addEventListener("change",fc);fc();
})();
</script>''')
    else:
        fx_scripts = ('<script src="./common.js?v=' + TS + '"></script>'
                      '<script src="./app.js?v=' + TS + '"></script>'
                      '''<script>
document.addEventListener("click", function (e) {
  var tr = e.target.closest("tr[data-goto]");
  if (tr) location.href = tr.getAttribute("data-goto");
});
</script>''')
    body = (promo_bar() + '\n'
            + f'{topbar_html(data)}\n'
            + f'{ticker_html(data)}\n'
            + f'{nav_html("quotes")}\n'
            + f'{subnav_html("quotes")}\n'
            '<div class="wrap"><div class="portal">' + side_left("quotes") + '<div class="portal-main">\n'
            f'  <h1 class="sr-only">{ch["name"]}</h1>\n'
            '  <section class="section" id="chList" style="padding-top:20px">\n'
            '    <div class="section-head">\n'
            f'      <div><div class="lbl">QUOTES · 频道</div><h1>{esc(ch["name"])}</h1>\n'
            f'        <p>{ch["desc"]}</p></div>\n'
            f'      <div class="side">数据更新:{esc(gen)}</div>\n'
            '    </div>\n'
            '    <div class="card">\n'
            f'      <table class="mega-table">\n'
            f'        {table_head}\n'
            f'        <tbody>{rows_html}</tbody>\n'
            '      </table>\n'
            '      <div class="hint">点击任意行进入品种详情页(分时/K线/百科/同类品种)。</div>\n'
            '    </div>\n'
            f'{fx_extra}\n'
            '    <div class="card" style="margin-top:14px">\n'
            '      <div class="card-head"><h3 style="font-size:14px">其他频道</h3></div>\n'
            f'      <div class="sh-chips" style="justify-content:flex-start">{chs}</div>\n'
            '    </div>\n'
            '  </section>\n'
            '</div>' + side_right(data) + '</div></div>\n'
            f'{footer_html()}\n'
            '<script src="./vendor/chart.umd.min.js"></script>\n'
            f'{fx_scripts}\n'
            '<script src="./ads.js"></script>\n'
            '</body></html>')
    return head + body


def footer_html():
    return f"""<footer class="site">
  <div class="wrap foot-grid">
    <div class="foot-brand">
      <a class="brand" href="./index.html" style="margin-bottom:6px">
        <span class="brand-mark">Au</span>
        <span class="brand-txt"><strong>金衡网</strong><small>贵金属行情门户</small></span>
      </a>
      <p>一站式贵金属行情门户：实时行情、数据中心、财经日历、金融快讯、投资学院五大板块。数据聚合展示，仅供参考，不构成投资建议。</p>
    </div>
    <div class="foot-col"><h4>行情中心</h4>
      <a href="./index.html#quotes">实时行情</a><a href="./index.html#premium">溢价对照</a>
      <a href="./index.html#physical">实物金价</a><a href="./index.html#charts">走势图表</a>
      <a href="./index.html#fuel">油价汇率</a><a href="./index.html#tools">工具计算</a></div>
    <div class="foot-col"><h4>数据中心</h4>
      <a href="./data.html#indicators">关键指标</a><a href="./history.html">历史走势</a>
      <a href="./data.html#fx">汇率一览</a><a href="./data.html#history">历史日线</a></div>
    <div class="foot-col"><h4>日历快讯</h4>
      <a href="./calendar.html#events">经济事件</a><a href="./calendar.html#fomc">FOMC 议息</a>
      <a href="./calendar.html#cb">央行决议</a><a href="./news.html">7×24 快讯</a></div>
    <div class="foot-col"><h4>投资学院</h4>
      <a href="./academy.html#articles">科普文章</a><a href="./academy.html#glossary">术语速查</a>
      <a href="./academy.html#faq">常见问题</a><a href="./feedback.html">留言反馈</a><a href="./about.html">关于本站</a>
      <a href="./privacy.html">隐私政策</a></div>
    <div class="foot-col"><h4>联系我们</h4>
      <a href="mailto:314726018@qq.com?subject=%E6%84%8F%E8%A7%81%E5%BB%BA%E8%AE%AE">意见建议</a>
      <a href="mailto:314726018@qq.com?subject=%E6%95%B0%E6%8D%AE%E7%BA%A0%E9%94%99">数据纠错</a>
      <a href="./feedback.html">在线留言板</a>
      <span style="font-size:11px">48h 内回复</span></div>
  </div>
  <div class="wrap foot-bottom">
    <strong>免责声明：</strong>本站为行情信息聚合展示，价格以上海黄金交易所及相应机构官方发布为准。
    所有内容仅供信息参考，不构成任何投资建议、要约或交易依据。黄金价格波动较大，投资需自行判断并承担风险。<br>
    数据更新：每 30 分钟自动抓取 · 浏览器每 60 秒检查更新 · 非交易时段显示最近一次有效报价 · 快讯来自华尔街见闻公开流<br>
    © 2026 金衡网 · 本站为个人自建的行情信息整理页面,内容仅供参考,不构成投资建议。<br>
    <span class="beian"><a href="https://beian.miit.gov.cn/" target="_blank" rel="nofollow">京ICP备2026081714号-2</a> · <a href="https://beian.mps.gov.cn/#/query/webSearch?code=11010502064729" target="_blank" rel="nofollow">京公网安备11010502064729号</a></span>
  </div>
</footer>
<button class="back-top" id="backTop" type="button" aria-label="返回顶部">{ico("up",20)}</button>
"""


def faq_ld(faq):
    ld = {"@context": "https://schema.org", "@type": "FAQPage",
          "mainEntity": [{"@type": "Question", "name": f["q"],
                          "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in faq]}
    return json.dumps(ld, ensure_ascii=False)


def promo_bar():
    """即梦式顶部公告横条:会员推广,可关闭(24h 记忆),全站顶部。"""
    if COMPLIANCE_MODE:
        return ""
    _html = """<div class="promo-bar" id="promoBar">
  <div class="pb-in">
    <span class="pb-badge">__ICO_BELL__ 会员</span>
    <span class="pb-text">价格提醒会员:不限规则条数 + 涨跌幅触发,品种触价后邮件通知</span>
    <a class="pb-cta" href="./alerts.html">免费试用</a>
    <a class="pb-cta" data-afdian="1" href="__AFDIAN_LINK__" target="_blank" rel="noopener">开通会员</a>
    <button class="pb-x" id="pbClose" type="button" aria-label="关闭公告">__ICO_CLOSE__</button>
  </div>
</div>
<script>
(function () {
  try {
    if (localStorage.getItem("promo_hidden_until") > Date.now()) {
      var el = document.getElementById("promoBar");
      if (el) el.style.display = "none";
      return;
    }
  } catch (e) {}
  var x = document.getElementById("pbClose");
  if (x) x.addEventListener("click", function () {
    document.getElementById("promoBar").style.display = "none";
    try { localStorage.setItem("promo_hidden_until", Date.now() + 864e5); } catch (e) {}
  });
})();
</script>"""
    return (_html.replace("__ICO_BELL__", ico("bell", 14))
                  .replace("__ICO_CLOSE__", ico("close", 16))
                  .replace("__AFDIAN_LINK__", AFDIAN_LINK))


def state_box(kind, title, hint=""):
    """HIG 统一状态组件：空态/加载态/错误态。
    kind: empty | loading | error —— 决定图标与配色；SVG 沿用全局 ico() 规范。"""
    _icon = {"empty": "clock", "loading": "clock", "error": "close"}.get(kind, "clock")
    _cls = {"empty": "state-empty", "loading": "state-loading", "error": "state-error"}.get(kind, "")
    _hint = f'<div class="state-hint">{hint}</div>' if hint else ""
    return (f'<div class="state-box {_cls}" role="status">{ico(_icon, 28)}'
            f'<div class="state-title">{title}</div>{_hint}</div>')


def ad_slot():
    return '' if COMPLIANCE_MODE else '<div class="ad-slot" aria-label="广告位"></div>'



# 品种详情页定义:symbol→(名称, slug, 频道, 类型, KL键, 数据源, 百科文案)
QUOTE_DEFS = []


def _q(name, symbol, slug, channel, ktype, kl_key, src, wiki):
    QUOTE_DEFS.append({"name": name, "symbol": symbol, "slug": slug, "channel": channel,
                       "type": ktype, "kl": kl_key, "src": src, "wiki": wiki})


# SGE 现货(9)
_q("黄金 Au99.99", "Au99.99", "au9999", "gjs", "sge", "AU0", "items",
   "Au99.99 是上海黄金交易所挂牌的现货黄金合约,成色 99.99%,最小交易单位 100 克/手,以人民币元/克计价。它是国内现货金价的定价基准,本站所有实物金价、品牌金饰参考价均以此为锚。保证金比例与交割规则以上金所公布为准。")
_q("金 99.95", "Au99.95", "au9995", "gjs", "sge", "AU0", "items",
   "Au99.95 是上金所现货黄金合约,成色 99.95%,以 3 千克/手的大宗规格交易,参与方以机构与用金企业为主,是国内金锭现货流通的重要品种。")
_q("金 100g", "Au100g", "au100g", "gjs", "sge", "AU0", "items",
   "Au100g 是上金所 100 克规格的现货黄金合约,面向中小投资者的实物交割品种,门槛低于大宗合约,适合希望持有交易所标准实物的个人。")
_q("国际板金 iAu99.99", "iAu99.99", "iau9999", "gjs", "sge", "XAU", "items",
   "iAu99.99 是上金所国际板黄金合约,在上海自贸区挂牌,境外投资者可通过国际会员参与,价格与国际市场联动更紧密,是观察内外价差的重要参考。")
_q("黄金延期 Au(T+D)", "Au(T+D)", "autd", "gjs", "sge", "AU0", "items",
   "Au(T+D) 是上金所黄金延期交收合约,保证金交易(约 10% 起),可多空双向,每日收取递延费。它是国内黄金投机最主流的场内工具,风险显著高于现货合约。")
_q("迷你金延期 mAu(T+D)", "mAu(T+D)", "mautd", "gjs", "sge", "AU0", "items",
   "mAu(T+D) 是 100 克/手的迷你版黄金延期合约,降低参与门槛,规则与 Au(T+D) 一致,适合小资金体验杠杆交易。")
_q("白银 Ag99.99", "Ag99.99", "ag9999", "gjs", "sge", "AG0", "items",
   "Ag99.99 是上金所现货白银合约,15 千克/手,以元/千克计价。白银兼具贵金属与工业金属双重属性,波动率通常高于黄金。")
_q("白银延期 Ag(T+D)", "Ag(T+D)", "agtd", "gjs", "sge", "AG0", "items",
   "Ag(T+D) 是上金所白银延期交收合约,15 千克/手,保证金交易,规则同黄金延期,是白银投机的主要场内工具。")
_q("铂金 Pt99.95", "Pt99.95", "pt9995", "gjs", "sge", "XPT", "items",
   "Pt99.95 是上金所现货铂金合约,1 千克/手。铂金合约成交清淡,常出现无当日结算价的情况;铂金现货更多通过华通铂金市场等场外渠道交易。")
# 期货主力(13)
_q("沪金主力", "nf_AU0", "au0", "qh", "fut", "AU0", "futures",
   "沪金主力是上海期货交易所黄金期货的主力连续合约,以元/克计价,15 千克/手,保证金约 10%。它与 SGE 现货价高度联动,是机构对冲与投机的主力工具。")
_q("沪银主力", "nf_AG0", "ag0", "qh", "fut", "AG0", "futures",
   "沪银主力是上期所白银期货主力连续合约,15 千克/手。白银期货波动大于黄金,日内振幅常达 2-3%。")
_q("沪铜主力", "nf_CU0", "cu0", "qh", "fut", "CU0", "futures",
   "沪铜主力是上期所阴极铜期货主力合约,5 吨/手,是全球铜价的重要参考(与 LME 铜联动)。铜被称为「经济金属」,与宏观景气度高度相关。")
_q("沪铝主力", "nf_AL0", "al0", "qh", "fut", "AL0", "futures",
   "沪铝主力是上期所铝期货主力合约,5 吨/手。电解铝受供给侧与能耗政策影响显著。")
_q("沪锌主力", "nf_ZN0", "zn0", "qh", "fut", "ZN0", "futures",
   "沪锌主力是上期所锌期货主力合约,5 吨/手,镀锌板需求是核心变量。")
_q("沪镍主力", "nf_NI0", "ni0", "qh", "fut", "NI0", "futures",
   "沪镍主力是上期所镍期货主力合约,1 吨/手。镍与不锈钢及新能源电池产业链相关,历史上多次出现极端波动行情。")
_q("沪锡主力", "nf_SN0", "sn0", "qh", "fut", "SN0", "futures",
   "沪锡主力是上期所锡期货主力合约,1 吨/手,锡是电子焊料核心金属,供给端集中于少数国家。")
_q("螺纹钢主力", "nf_RB0", "rb0", "qh", "fut", "RB0", "futures",
   "螺纹钢主力是上期所螺纹钢期货主力合约,10 吨/手,是中国黑色系商品的风向标,与地产、基建景气度强相关。")
_q("上海原油", "nf_SC0", "sc0", "qh", "fut", "SC0", "futures",
   "上海原油(SC)是上期能源的人民币计价原油期货,中国唯一国际化期货品种,境外投资者可直接参与,价格叠加了汇率与运费因素。")
_q("豆粕主力", "nf_M0", "m0", "qh", "fut", "M0", "futures",
   "豆粕主力是大商所豆粕期货主力合约,10 吨/手,受美豆、南美天气与国内生猪存栏影响。")
_q("铁矿石主力", "nf_I0", "i0", "qh", "fut", "I0", "futures",
   "铁矿石主力是大商所铁矿石期货主力合约,100 吨/手,供给端集中于澳洲与巴西四大矿山。")
_q("玉米主力", "nf_C0", "c0", "qh", "fut", "C0", "futures",
   "玉米主力是大商所玉米期货主力合约,10 吨/手,受临储政策、进口配额与饲用需求影响。")
_q("棉花主力", "nf_CF0", "cf0", "qh", "fut", "CF0", "futures",
   "棉花主力是郑商所棉花期货主力合约,5 吨/手,受新疆棉产量、全球纺织需求与政策影响。")
# 国际现货(3)
_q("伦敦金 XAU", "XAU", "xau", "intl", "intl", "XAU", "intl",
   "伦敦金(XAU/USD)是全球黄金现货定价基准,以美元/盎司计价,24 小时场外交易。所有国内金价(现货、期货、金饰)都以其为最终定价锚。")
_q("COMEX 黄金", "GC", "gc", "intl", "intl", "GC", "intl",
   "COMEX 黄金期货是全球黄金期货定价基准,纽约商品交易所交易,美元/盎司计价,是全球黄金持仓与投机情绪的风向标。")
_q("COMEX 白银", "SI", "si", "intl", "intl", "SI", "intl",
   "COMEX 白银期货是全球白银期货基准,美元/盎司计价,金银比交易的核心标的。")
# 原油(2)
_q("布伦特原油", "Brent", "brent", "oil", "oil", "OIL", "oil",
   "布伦特(Brent)是北海布伦特油田原油基准,全球约 2/3 原油现货以此定价,美元/桶计价,1 桶 = 158.97 升。")
_q("WTI 原油", "WTI", "wti", "oil", "oil", "CL", "oil",
   "WTI 是美国西德州中质原油基准,纽约商品交易所交易,受美国库存、页岩油产量与管道运输影响。")
# 股指(7)
_q("上证指数", "上证指数", "sh000001", "gp", "idx", "", "indices",
   "上证指数是上海证券交易所全部上市股票的综合指数,是中国 A 股市场的代表性指数,基点 100 点(1990 年)。")
_q("深证成指", "深证成指", "sz399001", "gp", "idx", "", "indices",
   "深证成指是深圳证券交易所成分股指数,代表深市核心资产走势。")
_q("创业板指", "创业板指", "sz399006", "gp", "idx", "", "indices",
   "创业板指是深交所创业板市场核心指数,成分以科技创新与成长型企业为主,波动率高于主板。")
_q("恒生指数", "恒生指数", "hsi", "gp", "idx", "", "indices",
   "恒生指数是香港股市最重要的市场指数,成分涵盖港交所市值最大的上市公司。")
_q("道琼斯指数", "道琼斯指数", "djia", "gp", "idx", "", "indices",
   "道琼斯工业平均指数是美国 30 家蓝筹公司的价格加权指数,是全球历史最悠久的股指之一。")
_q("纳斯达克指数", "纳斯达克指数", "ixic", "gp", "idx", "", "indices",
   "纳斯达克综合指数涵盖纳斯达克全部上市股票,科技股权重极高,是全球科技股风向标。")
_q("标普 500", "标普指数", "spx", "gp", "idx", "", "indices",
   "标普 500 是美国 500 家大市值公司的市值加权指数,被普遍视为衡量美国大盘股表现的最佳指标。")


SYMBOL_SLUG = {qd["symbol"]: qd["slug"] for qd in QUOTE_DEFS}

METAL_DEFS = [("gold", "黄金", "Au99.99"), ("silver", "白银", "Ag99.99"),
              ("platinum", "铂金", "Pt99.95"), ("palladium", "钯金", "Pd99.95")]


def oil_rows(oil):
    """能源行情表：布伦特 / WTI / 上海原油。涨跌基准：前收（Brent/WTI）或昨结（SC）。"""
    rows = []
    for key in ("brent", "wti", "sc"):
        x = oil.get(key) or {}
        last = x.get("last")
        if last is None:
            continue
        prev = x.get("prev_close") or x.get("prev_settle")
        if prev:
            chg = (last - prev) / prev * 100
            cls = "up" if chg > 0 else "down" if chg < 0 else "flat"
            chg_html = (f'<span class="chg {cls}">{"▲" if chg > 0 else "▼" if chg < 0 else "—"} '
                        f'{abs(chg):.2f}%</span>')
        else:
            chg_html = '<span class="flat">—</span>'
        rows.append(
            "<tr>"
            f'<td class="lbl" data-label="品种">{esc(x.get("name"))}</td>'
            f'<td class="sym" data-label="代码">{esc(x.get("symbol"))}</td>'
            f'<td class="num strong" data-label="最新价">{fmt(last)}</td>'
            f'<td data-label="涨跌幅">{chg_html}</td>'
            f'<td class="unit" data-label="单位">{esc(x.get("unit"))}</td>'
            f'<td class="unit" data-label="日期">{esc(x.get("date") or "—")}</td>'
            "</tr>")
    return "".join(rows)


def fx_rows(fx):
    """人民币汇率表：1（或 100）外币兑人民币 + 1 人民币兑外币。"""
    rows = []
    for r in fx or []:
        unit_note = "100" if r.get("unit") == 100 else "1"
        rows.append(
            "<tr>"
            f'<td class="lbl" data-label="币种">{esc(r.get("name"))}</td>'
            f'<td class="sym" data-label="代码">{esc(r.get("code"))}</td>'
            f'<td class="num strong" data-label="兑人民币">{unit_note} {esc(r.get("code"))} = {fmt(r.get("cny"), 4)}</td>'
            f'<td class="unit" data-label="计价单位">{unit_note} 外币</td>'
            "</tr>")
    return "".join(rows)


def grouped_rows(data):
    """全宽大行情表:SGE + 国内期货主力 + 全球股指 + 国际现货/能源,分组铺开(金投网式)。"""
    def chg_cells(last, base):
        try:
            if last is None or base in (None, 0, ""):
                raise ValueError
            d = float(last) - float(base)
            pct = d / float(base) * 100
            cls = "up" if d > 0 else "down" if d < 0 else "flat"
            arrow = "▲ +" if d > 0 else ("▼ " if d < 0 else "— ")
            return (f'<td class="num strong {cls}">{d:+,.2f}</td>'
                    f'<td><span class="pill {cls}">{arrow}{abs(pct):.2f}%</span></td>')
        except (TypeError, ValueError):
            return '<td class="num">—</td><td><span class="pill flat">—</span></td>'

    def row(name, code, last, base, open_, high, low, unit):
        c = chg_cells(last, base)
        return ("<tr>"
                f'<td class="lbl">{esc(name)}</td>'
                f'<td class="sym">{esc(code)}</td>'
                f'<td class="num strong">{fmt(last)}</td>{c}'
                f'<td class="num">{fmt(open_)}</td>'
                f'<td class="num up">{fmt(high)}</td>'
                f'<td class="num down">{fmt(low)}</td>'
                f'<td class="unit">{esc(unit)}</td></tr>')

    rows = []
    rows.append('<tr class="grow"><td colspan="9">◆ 上海黄金交易所 SGE</td></tr>')
    for it in data.get("items") or []:
        rows.append(row(it.get("label"), it.get("symbol"), it.get("last"),
                        it.get("open"), it.get("open"), it.get("max"), it.get("min"), it.get("unit")))
    ex = data.get("extra") or {}
    if ex.get("futures"):
        rows.append('<tr class="grow"><td colspan="9">◆ 国内期货主力 · 上期所 / 上期能源</td></tr>')
        for x in ex["futures"]:
            rows.append(row(x.get("name"), x.get("code"), x.get("last"), x.get("prev"),
                            x.get("open"), x.get("high"), x.get("low"), x.get("unit")))
    if ex.get("indices"):
        rows.append('<tr class="grow"><td colspan="9">◆ 全球股指</td></tr>')
        for x in ex["indices"]:
            rows.append(row(x.get("name"), x.get("code"), x.get("last"), x.get("prev"),
                            x.get("open"), x.get("high"), x.get("low"), x.get("unit") or "点"))
    if ex.get("intl") or ex.get("dxy"):
        rows.append('<tr class="grow"><td colspan="9">◆ 国际现货 · 能源 · 美元指数</td></tr>')
        for x in ex.get("intl") or []:
            rows.append(row(x.get("name"), x.get("code"), x.get("last"), x.get("prev"),
                            x.get("open"), x.get("high"), x.get("low"), x.get("unit")))
        D = ex.get("dxy")
        if D:
            rows.append(row(D.get("name"), "USD Index", D.get("last"), D.get("prev"),
                            D.get("open"), D.get("high"), D.get("low"), D.get("unit") or "点"))
    return "".join(rows)


def heat_grid(data):
    """全品种涨跌热力图:SGE+期货+股指+国际现货,色阶映射涨跌幅。"""
    def cell(name, last, base, link=None):
        # 品种页直链(items symbol / futures code / intl code / oil key)
        if link is None:
            sym = None
            for x in data.get("items") or []:
                if x.get("label") == name or x.get("symbol") == name:
                    sym = x.get("symbol"); break
            if not sym:
                for x in (data.get("extra") or {}).get("futures") or []:
                    if x.get("name") == name:
                        sym = x.get("code"); break
            if not sym:
                for x in (data.get("extra") or {}).get("intl") or []:
                    if x.get("name") == name:
                        sym = x.get("code"); break
            slug = SYMBOL_SLUG.get(sym)
            link = f"./quote-{slug}.html" if slug else "./index.html#quotes"
        try:
            if last is None or base in (None, 0, ""):
                raise ValueError
            d = float(last) - float(base)
            pct = d / float(base) * 100
        except (TypeError, ValueError):
            return ('<a class="heat flat" href="' + link + '"><span class="h-n">' + esc(name) +
                    '</span><span class="h-v">—</span></a>')
        cls = "up" if d > 0 else "down" if d < 0 else "flat"
        a = abs(pct)
        lv = "lv4" if a >= 4 else "lv3" if a >= 2 else "lv2" if a >= 1 else "lv1"
        arrow = "▲" if d > 0 else "▼" if d < 0 else "—"
        return ('<a class="heat ' + cls + ' ' + lv + '" href="' + link + '" title="' + esc(name) +
                ' ' + ("+" if d > 0 else "") + fmt(d) + '">' +
                '<span class="h-n">' + esc(name) + '</span>' +
                '<span class="h-v">' + arrow + ' ' + ("+" if pct > 0 else "") + fmt(pct) + '%</span></a>')

    cells = []
    for it in data.get("items") or []:
        cells.append(cell(it.get("label"), it.get("last"), it.get("open")))
    ex = data.get("extra") or {}
    for x in ex.get("futures") or []:
        cells.append(cell(x.get("name"), x.get("last"), x.get("prev")))
    for x in ex.get("indices") or []:
        if x.get("chg") is not None and x.get("pct") is not None:
            dd, pct = x["chg"], x["pct"]
            cls = "up" if dd > 0 else "down" if dd < 0 else "flat"
            a = abs(pct or 0)
            lv = "lv4" if a >= 4 else "lv3" if a >= 2 else "lv2" if a >= 1 else "lv1"
            arrow = "▲" if dd > 0 else "▼" if dd < 0 else "—"
            cells.append('<a class="heat ' + cls + ' ' + lv + '" href="./index.html#quotes" title="' + esc(x.get("name")) +
                         '"><span class="h-n">' + esc(x.get("name")) + '</span>' +
                         '<span class="h-v">' + arrow + ' ' + ("+" if pct > 0 else "") + fmt(abs(pct)) + '%</span></a>')
        else:
            cells.append(cell(x.get("name"), x.get("last"), x.get("prev")))
    for x in ex.get("intl") or []:
        cells.append(cell(x.get("name"), x.get("last"), x.get("prev")))
    D = ex.get("dxy")
    if D:
        cells.append(cell("美元指数", D.get("last"), D.get("prev")))
    return '<div class="heat-grid">' + "".join(cells) + '</div>'


def metals_rows(intl, data=None):
    """多品种溢价对照表静态行（首屏可用，app.js 刷新后重建）。
    SGE 无成交的品种（如钯金长期休市）自动隐藏，有数据时自动出现。"""
    m = intl.get("metals") or {}
    rows = []
    for key, label, sge_sym in METAL_DEFS:
        x = m.get(key) or {}
        if x.get("sge") is None and x.get("premium_pct") is None:
            # SGE 无成交品种:显式说明而非隐藏,回答"为什么只有金银"
            rows.append(
                "<tr>"
                f'<td class="lbl" data-label="品种">{label} <span class="sym">{sge_sym}</span></td>'
                f'<td colspan="4" data-label="说明" style="color:var(--sub);font-size:12.5px">'
                f'上海黄金交易所 {label} 合约长期无成交,暂无法计算国内溢价;'
                '国际价格(美元/盎司)仍在后台跟踪,待境内恢复报价或接入可靠现货源后自动展示。</td></tr>')
            continue
        prem = x.get("premium_pct")
        cls = "up" if (prem or 0) >= 0 else "down"
        prem_txt = f"{prem:+.2f}%" if prem is not None else "—"
        prem_cell = "—" if prem is None else f'<span class="chg {cls}">{prem_txt}</span>'
        unit = esc(x.get("unit") or "")
        rows.append(
            "<tr>"
            f'<td class="lbl" data-label="品种">{label} <span class="sym">{sge_sym}</span></td>'
            f'<td class="num" data-label="境内报价">{"—" if x.get("sge") is None else fmt(x.get("sge"))} <span class="unit">{unit}</span></td>'
            f'<td class="num" data-label="国际折算">{fmt(x.get("intl_cny"))} <span class="unit">{unit}</span></td>'
            f'<td data-label="国内溢价">{prem_cell}</td>'
            f'<td class="unit" data-label="口径">{esc(x.get("intl_symbol") or "")} × USD/CNY</td>'
            "</tr>")
    # 黄金延期 Au(T+D) 递延溢价（多空失衡核心指标）
    try:
        autd = None
        for it in (data or {}).get("items") or []:
            if it.get("symbol") == "Au(T+D)":
                autd = it
                break
        g = m.get("gold") or {}
        if autd and autd.get("last") is not None and g.get("intl_cny"):
            base = float(g["intl_cny"])
            d = float(autd["last"]) - base
            pct = d / base * 100
            cls = "up" if d > 0 else "down" if d < 0 else "flat"
            prem_txt = f"{pct:+.2f}%"
            rows.append(
                "<tr>"
                f'<td class="lbl" data-label="品种">黄金延期（递延溢价） <span class="sym">Au(T+D)</span></td>'
                f'<td class="num" data-label="境内报价">{fmt(autd.get("last"))} <span class="unit">元/克</span></td>'
                f'<td class="num" data-label="国际折算">{fmt(base)}</td>'
                f'<td data-label="国内溢价"><span class="chg {cls}">{prem_txt}</span></td>'
                f'<td class="unit" data-label="口径">Au(T+D) 相对国际金 · 递延费方向</td>'
                "</tr>")
    except (TypeError, ValueError):
        pass
    return "".join(rows)


# ---------------------------------------------------------------- 首页

def page_index(data):
    # 备案合规模式:金条板块导购措辞中性化;开关关闭后原文案自动还原
    _bar_lead = ("上海黄金交易所可提供标准金条的签约精炼企业名录(共 12 家),名录以交易所官网公布为准。标准金条参考价随基准价自动更新。"
                 if COMPLIANCE_MODE else
                 "上海黄金交易所可提供标准金条的签约精炼企业名录(共 12 家),名录以交易所官网公布为准。投资金条买卖参考价随基准价自动更新。")
    _bar_hint = ("名录为公开信息整理,签约企业名单与规格请以上海黄金交易所官网公布为准。标准金条由上述签约企业按交易所标准提供,具体规格与成色以各企业公告为准。"
                 if COMPLIANCE_MODE else
                 "名录为公开信息整理,签约企业名单与规格请以上海黄金交易所官网公布为准。标准金条可通过上金所交易平台或上述企业柜台购买,回购规则以各企业公告为准。")
    _bar_title = "标准金条参考价(随基准价联动)" if COMPLIANCE_MODE else "投资金条买卖参考(随基准价联动)"
    _bar_buy = "标准金条参考价" if COMPLIANCE_MODE else "标准金条买入"
    _bar_buy_note = "(渠道加价参考)" if COMPLIANCE_MODE else "(企业柜台升水)"
    _bar_rec = "金条折算价" if COMPLIANCE_MODE else "金条回购"
    _bar_rec_note = "基准 −5 ~ −10 元/克折价(估算口径)" if COMPLIANCE_MODE else "基准 −5 ~ −10 元/克折价,验重+损耗费"
    _real = data.get("brands_real") or {}
    _real_mode = bool(_real.get("brands"))
    _BRAND_NOTE = ("<b>说明：</b>以上为各品牌官网<b>今日实际挂牌价</b>（不含工费，经金价查询网聚合，报价时间见行内），实际成交以门店为准；铂金列为各品牌铂金挂牌价。"
                   if _real_mode else
                   "<b>说明：</b>以上为「基准金价 + 行业典型加价 / 折价」的<b>参考估算值</b>，用于理解实物金买卖价差结构，<b>非周大福、老凤祥等品牌实时挂牌价</b>。品牌金价由各家每日公布、含独立工费与促销，需以门店为准。")
    items = data.get("items") or []
    intl = data.get("intl") or {}
    prim = data.get("primary") or {}
    sym = prim.get("symbol") or "Au99.99"

    # 首页新增四个频道板块：让导航入口全部落在本页锚点，消除整页跳转。
    _CH_HOME = [
        ("futures", "FUTURES · 国内期货", "国内期货主力", "上期所/大商所/郑商所主力连续合约，人民币计价。"),
        ("intl", "GLOBAL · 国际市场", "国际市场行情", "伦敦金、COMEX 金银与国际原油，美元计价，全球定价基准。"),
        ("indices", "INDICES · 全球股指", "全球股指", "A 股、恒生与美股三大指数，中美港三地一览。"),
    ]
    _channel_sections = ""
    for _slug, _lbl, _title, _desc in _CH_HOME:
        _channel_sections += (
            f'\n  <!-- ============ {_title} ============ -->\n'
            f'  <section class="section" id="{_slug}">\n'
            f'    <div class="section-head"><div><div class="lbl">{_lbl}</div><h2>{_title}</h2>'
            f'<p>{_desc}</p></div></div>\n'
            # .charts 是 1fr 1fr 双列网格；单card 必须加 .full 占满整行，
            # 否则右半列空着，出现大片无意义留白（用户指出）。
            f'    <div class="charts"><div class="card full">'
            f'{home_channel_table(_slug, data)}'
            f'<div class="tfoot">数据每轮自动更新，涨跌幅以今开为基准计算；涨红跌绿。</div>'
            f'</div></div>\n  </section>\n')

    sym_pool = []
    for it in items:
        sym_pool.append((it.get("symbol"), it.get("label") + " " + it.get("symbol")))
    for k, nm in (("BRENT", "布伦特原油"), ("WTI", "WTI原油"), ("SC", "上海原油")):
        sym_pool.append((k, nm))
    for x in (data.get("extra") or {}).get("futures") or []:
        sym_pool.append((x.get("code"), x.get("name")))
    for x in (data.get("extra") or {}).get("indices") or []:
        sym_pool.append((x.get("code"), x.get("name")))
    for x in (data.get("extra") or {}).get("intl") or []:
        sym_pool.append((x.get("code"), x.get("name")))
    D = (data.get("extra") or {}).get("dxy")
    if D:
        sym_pool.append(("DINIW", "美元指数"))
    # 油价衍生:折算元/升 + 金油比 + spark
    oil = data.get("oil") or {}
    fx = data.get("fx") or []
    fx_usd = next((r.get("cny") for r in fx if r.get("code") == "USD"), 0) or (intl.get("usd_cny") or 0)
    oil_b = oil.get("brent") or {}
    oil_w = oil.get("wti") or {}
    brent_last = oil_b.get("last")
    wti_last = oil_w.get("last")
    gold_last = next((it.get("last") for it in items if it.get("symbol") == "Au99.99"), None)
    brent_l = brent_last * fx_usd / 158.97 if (brent_last and fx_usd) else None
    wti_l = wti_last * fx_usd / 158.97 if (wti_last and fx_usd) else None
    gold_oil_barrel = (gold_last * 31.1035) / (brent_last * fx_usd) if (brent_last and fx_usd and gold_last) else None
    _oil_kl = (data.get("klines") or {}).get("OIL") or []
    _pts = _oil_kl[-60:]
    _svg = ""
    if len(_pts) >= 5:
        _vals = [x["c"] for x in _pts]
        _lo, _hi = min(_vals), max(_vals)
        _rng = (_hi - _lo) or 1
        _W, _H = 900, 90
        _step = _W / (len(_vals) - 1)
        _poly = " ".join(f"{i*_step:.1f},{_H-6-(v-_lo)/_rng*(_H-12):.1f}" for i, v in enumerate(_vals))
        _up = _vals[-1] >= _vals[0]
        _color = "#d4380d" if _up else "#129b63"
        _svg = (f'<svg viewBox="0 0 {_W:.0f} {_H}" style="width:100%;height:60px;display:block">'
                f'<polyline points="{_poly}" fill="none" stroke="{_color}" stroke-width="2"/></svg>'
                f'<div style="font-size:10.5px;color:var(--sub)">{esc(_pts[0]["d"])} → {esc(_pts[-1]["d"])} · {fmt(_vals[0])} → {fmt(_vals[-1])} 美元/桶</div>')
    _bl_html = fmt(brent_l, 2) if brent_l else "—"
    # 核心价格卡片数据
    gen_time = data.get("generated_at") or ""
    au_item = next((it for it in items if it.get("symbol") == "Au99.99"), None)
    _au_last = au_item.get("last") if au_item else None
    _au_open = au_item.get("open") if au_item else None
    _au_prev = au_item.get("open") if au_item else None  # 今开基准
    gold_chg_html = '<span class="flat">—</span>'
    if au_item and _au_last and _au_open:
        _d = _au_last - _au_open
        _p = _d / _au_open * 100
        _cls = "up" if _d > 0 else "down" if _d < 0 else "flat"
        _arrow = "▲" if _d > 0 else "▼" if _d < 0 else "—"
        gold_chg_html = f'<span class="{_cls}">{_arrow} {fmt(_d)} ({_p:+.2f}%)</span>'
    gold_html = fmt(_au_last) if _au_last else "—"
    # 实物金参考:金条买入 ≈ 基准金价+30 元/克(估算)
    gold_barret = fmt(_au_last + 30) if _au_last else "—"
    _nr = (OIL_RETAIL.get("national") or {})
    gas92 = fmt(_nr.get("92")) if _nr.get("92") else "—"
    _na = OIL_RETAIL.get("next_adjust") or {}
    next_adjust = _na.get("date", "待公告")
    usd_row = next((r for r in fx if r.get("code") == "USD"), None)
    usd_html = fmt(usd_row.get("cny"), 4) if usd_row else "—"
    _wl_html = fmt(wti_l, 2) if wti_l else "—"
    _go_html = fmt(gold_oil_barrel, 1) if gold_oil_barrel else "—"
    # 品牌金银珠宝参考价矩阵(今日/昨日/涨跌/回收/金条)
    _au_item = next((it for it in items if it.get("symbol") == "Au99.99"), None)
    _au_base_price = _au_item.get("last") if _au_item else None
    _au_prev_price = _au_item.get("open") if _au_item else None
    _pt_base = next((it.get("last") for it in items if it.get("symbol") == "Pt99.95"), None)
    _ag_base = next((it.get("last") for it in items if it.get("symbol") == "Ag99.99"), None)
    _ag_unit_div = 1000.0 if _ag_base and _ag_base > 100 else 1.0
    brand_rows = ""
    _real = data.get("brands_real") or {}
    _real_map = {x.get("name"): x for x in (_real.get("brands") or [])}
    _real_mode = bool(_real.get("brands"))
    _brs = (BRANDS.get("brands_gold") or [])
    for _b in _brs:
        _rb = _real_map.get(_b.get("name"))
        _prem = _b.get("premium") or 0
        _bb = _b.get("buyback") or 0
        _today = _au_base_price + _prem if _au_base_price else None
        _yest = _au_prev_price + _prem if _au_prev_price else None
        _chg = _today - _yest if (_today and _yest) else None
        _cls = "up" if (_chg or 0) > 0 else "down" if (_chg or 0) < 0 else "flat"
        _chg_txt = ('<span class="chg ' + _cls + '">' + ("+" if _chg > 0 else "") + fmt(_chg) + "</span>") if _chg is not None else "—"
        if _rb and _rb.get("price"):
            # 实价模式:今日挂牌价+铂金挂牌价(涨跌需昨日数据,首日显示报价日期)
            _pt_txt = fmt(_rb.get("platinum")) + " 元/克" if _rb.get("platinum") else "—"
            brand_rows += (
                f'<tr><td class="lbl">{esc(_b.get("name"))}</td>'
                f'<td class="num strong">{fmt(_rb.get("price"))}</td>'
                f'<td colspan="3" class="unit">{esc(_rb.get("date") or "")} 报价</td>'
                f'<td class="num">{_pt_txt}</td></tr>')
        elif _real_mode:
            # 实价模式但源站暂无该品牌报价:占位,不混用估算值
            brand_rows += (
                f'<tr><td class="lbl">{esc(_b.get("name"))}</td>'
                f'<td class="num">—</td>'
                f'<td colspan="3" class="unit">今日暂无报价</td>'
                f'<td class="num">—</td></tr>')
        else:
            _rec = _au_base_price - _bb if _au_base_price else None
            _bar_b = _au_base_price + (BRANDS.get("gold_bar_premium") or 22) if _au_base_price else None
            brand_rows += (
                f'<tr><td class="lbl">{esc(_b.get("name"))}</td>'
                f'<td class="num strong">{fmt(_today)}</td>'
                f'<td class="num">{fmt(_yest)}</td>'
                f'<td class="num">{_chg_txt}</td>'
                f'<td class="num">{fmt(_rec)}</td>'
                f'<td class="num">{fmt(_bar_b)}</td></tr>')
    # 金饰价解读(构建期按真实挂牌价与 SGE 基准价生成,不编造昨日涨跌)
    _real_prices = [(x.get("name"), x.get("price")) for x in (_real.get("brands") or [])
                    if isinstance(x.get("price"), (int, float)) and x.get("price") > 0]
    if _real_prices:
        _hi = max(_real_prices, key=lambda t: t[1])
        _lo = min(_real_prices, key=lambda t: t[1])
        _dg = (f'今日 <b>{len(_real_prices)} 家</b>品牌足金挂牌价 <b>{fmt(_lo[1])}–{fmt(_hi[1])} 元/克</b>，'
               f'最高 {esc(_hi[0])} {fmt(_hi[1])} 元/克，最低 {esc(_lo[0])} {fmt(_lo[1])} 元/克。')
        if _au_base_price and _au_base_price > 0:
            _dlo, _dhi = _lo[1] - _au_base_price, _hi[1] - _au_base_price
            _plo, _phi = _dlo / _au_base_price * 100, _dhi / _au_base_price * 100
            _dg += (f'对照上金所 Au99.99 基准价 <b>{fmt(_au_base_price)} 元/克</b>，'
                    f'品牌溢价约 <b>{fmt(_dlo)}–{fmt(_dhi)} 元/克</b>（{fmt(_plo, 1)}%–{fmt(_phi, 1)}%）。')
        _dg += '挂牌价不含工费，各品牌报价时间与门店成交价略有差异。'
        _brand_digest = f'<div class="brand-digest">{_dg}</div>'
    else:
        _brand_digest = ""
    _bar_prem = BRANDS.get("gold_bar_premium") or 22
    bar_p = fmt(_au_base_price + _bar_prem) if _au_base_price else "—"
    bar_prem = _bar_prem
    bar_rec = fmt(_au_base_price - 7) if _au_base_price else "—"
    _k18fee = BRANDS.get("k18_fee") or 160
    k18 = fmt(_au_base_price * 0.75 + _k18fee) if _au_base_price else "—"
    _pt_prem = BRANDS.get("pt_premium") or 180
    pt950 = fmt(_pt_base + _pt_prem) if _pt_base else "—"
    pt_prem = _pt_prem
    _ag_fee = BRANDS.get("silver_fee") or 2.2
    _ag_gram = _ag_base / _ag_unit_div if _ag_base else None
    ag = fmt(_ag_gram + _ag_fee) if _ag_gram else "—"
    ag_fee = _ag_fee
    gem_note = BRANDS.get("gem_note", "")
    # 会员收款入口：爱发电按月赞助（下单链接见顶部 AFDIAN_LINK）
    _prov = OIL_RETAIL.get("provinces") or {}
    prov_names = list(_prov.keys())
    prov0 = prov_names[1] if len(prov_names) > 1 else (prov_names[0] if prov_names else "全国平均")
    prov_opts = "".join(f'<option value="{esc(pn)}">{esc(pn)}</option>' for pn in prov_names)
    fuel_updated = OIL_RETAIL.get("updated", "")
    _na = OIL_RETAIL.get("next_adjust") or {}
    na_date = _na.get("date", "待公告")
    na_expect = _na.get("expect", "") + " · " + _na.get("source", "")
    _hist = OIL_RETAIL.get("history") or []
    hist_html = "<br>".join(f"▸ {esc(h.get('date'))} {esc(h.get('change'))}" for h in _hist[:3]) or state_box('empty', '暂无记录', '数据累积后将在此展示')
    _provs92 = {pn: v.get("92") for pn, v in _prov.items() if v.get("92")}
    _lo_p = min(_provs92, key=_provs92.get) if _provs92 else "—"
    _hi_p = max(_provs92, key=_provs92.get) if _provs92 else "—"
    lo_prov, lo_v = _lo_p, fmt(_provs92.get(_lo_p)) if _lo_p != "—" else "—"
    hi_prov, hi_v = _hi_p, fmt(_provs92.get(_hi_p)) if _hi_p != "—" else "—"
    _nr = OIL_RETAIL.get("national") or {}
    n92 = fmt(_nr.get("92")) if _nr.get("92") else "—"
    n95 = fmt(_nr.get("95")) if _nr.get("95") else "—"
    n98 = fmt(_nr.get("98")) if _nr.get("98") else "—"
    n0 = fmt(_nr.get("0")) if _nr.get("0") else "—"
    sym_pills = "".join(
        f'<a class="sp" data-v="{esc(sv)}" title="点击选中/取消">{esc(sl)}</a>'
        for sv, sl in sym_pool)
    # 价格提醒已独立为 alerts.html（见 page_alerts）
    alerts_block = ""

    faq_html = "".join(
        f'<details><summary>{esc(f["q"])}</summary><div class="ans">{esc(f["a"])}</div></details>'
        for f in FAQ)
    article_html = "".join(
        '<article class="prose-card"><div class="no">' + esc(a["no"]) + ' / GUIDE</div>'
        '<h3>' + esc(a["h"]) + '</h3>' + "".join('<p>' + esc(p) + '</p>' for p in a["p"]) + '</article>'
        for a in ARTICLES)
    glossary_html = "".join(
        '<div class="gloss"><h4>' + esc(g["t"]) + '</h4><p>' + esc(g["d"]) + '</p></div>'
        for g in GLOSSARY)
    # 频道导航网格：5 大板块 + 各子栏目，层级一屏可见
    chan_desc = {
        "quotes": "实时行情 / 溢价 / 实物金价",
        "data": "金银比 / 汇率 / 历史日线",
        "calendar": "FOMC / 非农 / CPI 日程",
        "news": "7×24 财经快讯流",
        "academy": "18 篇科普 / 术语 / 问答",
    }
    chan_html = "".join(
        '<div class="chan">'
        '<div class="ch-t"><a href="' + url + '">' + esc(text) + '</a></div>'
        '<div class="ch-d">' + chan_desc.get(key, "") + '</div>'
        '<ul>' + "".join('<li><a href="' + u + '">' + esc(t) + '</a></li>' for t, u in subs[:5]) + '</ul>'
        '</div>'
        for key, text, url, subs in NAV_SECTIONS)

    website_ld = json.dumps({
        "@context": "https://schema.org", "@type": "WebSite", "name": "金衡网",
        "url": SITE, "description": "实时黄金价格、上海黄金交易所行情、国际金价与国内溢价",
        "inLanguage": "zh-CN"}, ensure_ascii=False)
    ld = (f'<script type="application/ld+json">{faq_ld(FAQ)}</script>\n'
          f'<script type="application/ld+json">{website_ld}</script>')

    prem = intl.get("premium_pct")
    prem_cls = "up" if (prem or 0) >= 0 else "down"
    prem_txt = f"{prem:+.2f}%" if prem is not None else "—"
    silver_usd = fmt(((intl.get("metals") or {}).get("silver") or {}).get("intl_usd"))
    oil = data.get("oil") or {}
    fx = data.get("fx") or []

    # 主力合约日内区间（概览卡静态首屏值，app.js 会在数据刷新后覆盖）
    main_item = next((x for x in items if x.get("symbol") == "Au99.99"), None)
    ov_open = fmt(main_item.get("open")) if main_item else "—"
    ov_high = fmt(main_item.get("max")) if main_item else "—"
    ov_low = fmt(main_item.get("min")) if main_item else "—"
    try:
        ov_range = f"{(float(main_item['max']) - float(main_item['min'])) / float(main_item['open']) * 100:.2f}%" if main_item else "—"
    except (TypeError, ValueError, ZeroDivisionError, KeyError):
        ov_range = "—"

    heat = heat_grid(data)
    payload = dict(data)
    payload["alert_mail"] = ALERT_MAIL
    payload["oil_retail"] = OIL_RETAIL
    payload["symbol_slug"] = SYMBOL_SLUG
    data_json = json.dumps(payload, ensure_ascii=False)

    return f"""{head_html(
        "金衡网 - 今日黄金价格_实时金价_原油白银行情查询_上海黄金交易所",
        "实时黄金白银铂金价格、今日油价（布伦特/WTI/上海原油）与人民币汇率：上海黄金交易所 Au99.99、Au(T+D)、Ag99.99 等合约最新价，国际现货 XAU/XAG/XPT，多品种国内溢价对照，附走势图表与知识百科。",
        SITE, ld)}
<body>
{promo_bar()}
{topbar_html(data)}
{search_hero_html(data)}
{ticker_html(data)}
{nav_html('quotes')}
{subnav_html('quotes')}

<div class="wrap">

  <div class="portal">{side_left('quotes')}
  <div class="portal-main">

  <!-- ============ 核心价格卡片区(P0 首屏强曝光) ============ -->
  <section class="core-cards" id="core">
    <div class="ccard">
      <div class="cc-k">基准金价 <span class="cc-sym">Au99.99</span></div>
      <div class="cc-v">{gold_html}</div>
      <div class="cc-f">{gold_chg_html} · 更新 {gen_time}</div>
    </div>
    <div class="ccard">
      <div class="cc-k">实物金参考 <span class="cc-sym">金条/首饰</span></div>
      <div class="cc-v">{gold_barret} <span style="font-size:14px;color:var(--sub)">元/克</span></div>
      <div class="cc-f">金条买入 · 首饰含工费 · 见下方实物金估算</div>
    </div>
    <div class="ccard cc-link" onclick="location.href='./index.html#fuel'">
      <div class="cc-k">92# 汽油 <span class="cc-sym">全国参考</span></div>
      <div class="cc-v">{gas92} <span style="font-size:14px;color:var(--sub)">元/升</span></div>
      <div class="cc-f">下次调价:{next_adjust} · 点击查看汽柴油</div>
    </div>
    <div class="ccard">
      <div class="cc-k">美元兑人民币 <span class="cc-sym">USD/CNY</span></div>
      <div class="cc-v">{usd_html}</div>
      <div class="cc-f">央行中间价口径 · 更新 {gen_time}</div>
    </div>
  </section>

  <!-- ============ 三大报价模块（金投网式,tab 切换） ============ -->
  <section class="section" id="dailyReport" style="display:none">
    <div class="section-head">
      <div><div class="lbl">DAILY BRIEF · AI 日报</div><h2>今日金市日报</h2>
        <p>自动生成:行情回顾 / 技术面 / 资金面 / 明日关注,每日随数据管道更新</p></div>
      <div class="side" id="drDate">—</div>
    </div>
    <div class="card">
      <div class="dr-body" id="drBody" style="font-size:13px;line-height:2;color:var(--ink);white-space:pre-wrap"></div>
      <div class="hint">日报由规则引擎自动生成,仅供参考,不构成投资建议。</div>
    </div>
  </section>

  <section class="hero-wrap" id="overview">
    <div class="three-quote">
      <div class="tq" id="qm1">
        <div class="tq-tabs"><b>贵金属</b><a class="on" data-i="0">现货黄金</a><a data-i="1">黄金延期</a><a data-i="2">国际板金</a><a data-i="3">白银</a><a data-i="4">COMEX金</a><a data-i="5">COMEX银</a><span class="tq-mode"><a class="on" data-m="0">分时</a><a data-m="1">日K</a></span></div>
        <div class="tq-top">
          <div class="tq-name" id="qm1Name">现货黄金 Au99.99</div>
          <div class="tq-priceline"><span class="tq-price num" id="qm1Price">—</span><span class="tq-unit" id="qm1Unit">元/克</span><span class="tq-chg" id="qm1Chg">—</span></div>
        </div>
        <div class="tq-chart"><div class="skel skel-box" data-skel="qm1"></div><canvas id="qm1Chart" height="132"></canvas></div>
        <div class="tq-subchart" id="qm1SubBox" style="display:none"><canvas id="qm1Sub" height="90"></canvas></div>
        <div class="tq-tools" id="qm1Tools"><span class="tt-g" data-g="ind"><a data-ind="ma" class="on">MA</a><a data-ind="boll">BOLL</a><a data-ind="none">无</a></span><span class="tt-g" data-g="sub"><a data-sub="macd">MACD</a><a data-sub="kdj">KDJ</a><a data-sub="rsi">RSI</a></span><span class="tt-g" data-g="period"><a data-p="d" class="on">日</a><a data-p="w">周</a><a data-p="m">月</a></span><span class="tt-g"><a data-share="qm1Chart">📷 分享</a><a data-act="fs">⛶ 全屏</a></span></div>
        <div class="tq-spark" id="qm1Spark" style="display:none"></div>
      </div>
      <div class="tq" id="qm2">
        <div class="tq-tabs"><b>外汇牌价</b><a class="on" data-i="0">美元</a><a data-i="1">欧元</a><a data-i="2">日元</a><a data-i="3">港币</a><a data-i="4">英镑</a></div>
        <div class="tq-top">
          <div class="tq-name" id="qm2Name">美元兑人民币 USD/CNY</div>
          <div class="tq-priceline"><span class="tq-price num" id="qm2Price">—</span><span class="tq-unit" id="qm2Unit">人民币</span><span class="tq-chg" id="qm2Chg">—</span></div>
        </div>
        <div class="tq-chart tq-fxinfo">
          <div class="fxline"><span class="fxk">美元指数 DXY</span><span class="fxv" id="qm2Dxy">—</span><span class="fxchg" id="qm2DxyChg">—</span></div>
          <div class="fxline sub"><span>日内高 <b id="qm2DxyH">—</b></span><span>日内低 <b id="qm2DxyL">—</b></span></div>
          <div class="fxline sub"><span>1 CNY ≈ <b id="qm2Inv">—</b> USD</span></div>
          <div class="fxnote">外汇为银行中间价口径,无分时/K线数据;切换上方币种查看对应牌价</div>
        </div>
      </div>
      <div class="tq" id="qm3">
        <div class="tq-tabs"><b>能源与商品</b><a class="on" data-i="0">布伦特</a><a data-i="1">WTI</a><a data-i="2">上海原油</a><a data-i="3">沪铜</a><a data-i="4">沪铝</a><a data-i="5">沪锌</a><a data-i="6">沪镍</a><a data-i="7">沪锡</a><a data-i="8">螺纹钢</a><a data-i="9">豆粕</a><a data-i="10">铁矿石</a><a data-i="11">玉米</a><a data-i="12">棉花</a><span class="tq-mode"><a class="on" data-m="0">日线</a><a data-m="1">日K</a></span></div>
        <div class="tq-top">
          <div class="tq-name" id="qm3Name">布伦特原油</div>
          <div class="tq-priceline"><span class="tq-price num" id="qm3Price">—</span><span class="tq-unit" id="qm3Unit">美元/桶</span><span class="tq-chg" id="qm3Chg">—</span></div>
        </div>
        <div class="tq-chart"><div class="skel skel-box" data-skel="qm3"></div><canvas id="qm3Chart" height="132"></canvas></div>
        <div class="tq-subchart" id="qm3SubBox" style="display:none"><canvas id="qm3Sub" height="90"></canvas></div>
        <div class="tq-tools" id="qm3Tools"><span class="tt-g" data-g="ind"><a data-ind="ma" class="on">MA</a><a data-ind="boll">BOLL</a><a data-ind="none">无</a></span><span class="tt-g" data-g="sub"><a data-sub="macd">MACD</a><a data-sub="kdj">KDJ</a><a data-sub="rsi">RSI</a></span><span class="tt-g" data-g="period"><a data-p="d" class="on">日</a><a data-p="w">周</a><a data-p="m">月</a></span><span class="tt-g"><a data-share="qm3Chart">📷 分享</a><a data-act="fs">⛶ 全屏</a></span></div>
        <div class="tq-spark" id="qm3Spark" style="display:none"></div>
      </div>
    </div>
  </section>

  {alerts_block}

  <section class="section" id="quotes">
    <div class="section-head">
      <div><div class="lbl">MARKET QUOTES</div><h2>上海黄金交易所 · 实时行情</h2>
        <p>现货、延期与 100g 合约并列对照，涨跌幅以今开为基准计算。</p></div>
      <div class="side">涨 <span class="up">红</span> / 跌 <span class="down">绿</span> · 单位见每行</div>
    </div>
    <div class="card">
      <div class="card-head"><h3>合约行情</h3>
        <div class="chip-row"><span class="badge">{ico("clock",13)} 每小时抓取</span><span class="chip">SGE 官方行情</span></div></div>
      <div class="table-scroll">
      <table class="mega-table">
        <thead><tr><th>品种</th><th>代码</th><th>最新价</th><th>涨跌额</th><th>涨跌幅</th><th>今开</th><th>最高</th><th>最低</th><th>单位</th></tr></thead>
        <tbody id="tbody">{grouped_rows(data)}</tbody>
      </table>
      </div>
      <div class="tfoot">「今开 / 最高 / 最低」为当日（或最近交易时段）区间；「最新价」为最近一笔成交。非交易时段显示最近一次有效报价。日内走势为分时序列迷你图，仅示意节奏，不代表完整逐笔成交。</div>
    </div>
  </section>

  <!-- ============ 实物金价参考 ============ -->
  <section class="section" id="physical">
    <div class="section-head">
      <div><div class="lbl">PHYSICAL GOLD · RETAIL REFERENCE</div><h2>实物金价参考</h2>
        <p>以 SGE Au99.99 为基准金价，按常见零售加价 / 折价估算投资金条、回收价与首饰金价。所有数字随实时基准自动更新。</p></div>
      <div class="side">基准 = Au99.99 实时价</div>
    </div>
    <div class="card">
      <div class="card-head"><h3>实物金价估算</h3>
        <div class="chip-row"><span class="badge">{ico("clock",13)} 随实时基准更新</span><span class="chip">参考估算</span></div></div>
      <div class="assume-row">
        <div class="a-item"><label>金条加价 (元/克)</label><input id="asBar" type="number" step="0.5" value="12"></div>
        <div class="a-item"><label>回收折价 (元/克)</label><input id="asRec" type="number" step="0.5" value="5"></div>
        <div class="a-item"><label>首饰工费 (元/克)</label><input id="asJew" type="number" step="1" value="70"></div>
        <div class="a-item"><label>3D/古法工费 (元/克)</label><input id="as3d" type="number" step="1" value="120"></div>
        <div class="a-item"><label>积存金点差 (%)</label><input id="asAcc" type="number" step="0.1" value="0.5"></div>
        <button class="btn mini" id="asReset" type="button">恢复默认</button>
      </div>
      <div class="phys-grid">
        <div class="phys-card real"><div class="pk"><span class="dot"></span>基准金价（SGE Au99.99）</div>
          <div class="pv" id="physBase">—<span class="pu">元/克</span></div>
          <div class="pn">上海黄金交易所实时现货价</div></div>
        <div class="phys-card"><div class="pk">投资金条（买入）</div>
          <div class="pv" id="physBar">—<span class="pu">元/克</span></div>
          <div class="pn">基准 + 金条加价，银行 / 金店买卖价差小</div></div>
        <div class="phys-card"><div class="pk">金条回收价</div>
          <div class="pv" id="physRec">—<span class="pu">元/克</span></div>
          <div class="pn">基准 − 回收折价，回购通常低于基准</div></div>
        <div class="phys-card"><div class="pk">足金 999 首饰（买入）</div>
          <div class="pv" id="physJew">—<span class="pu">元/克</span></div>
          <div class="pn">基准 + 首饰工费，含加工与品牌溢价</div></div>
        <div class="phys-card"><div class="pk">3D / 古法金（买入）</div>
          <div class="pv" id="phys3d">—<span class="pu">元/克</span></div>
          <div class="pn">基准 + 高工费，工艺溢价更高</div></div>
        <div class="phys-card"><div class="pk">银行积存金</div>
          <div class="pv" id="physAcc">—<span class="pu">元/克</span></div>
          <div class="pn">基准 ×（1 + 点差），可定投赎回</div></div>
        <div class="phys-card"><div class="pk">投资金币（熊猫等）</div>
          <div class="pv" id="physCoin">—<span class="pu">元/克</span></div>
          <div class="pn">基准 + 金币溢价，官方渠道按克＋升水</div></div>
        <div class="phys-card"><div class="pk">纪念/收藏金币</div>
          <div class="pv" id="physCoin2">—<span class="pu">元/克</span></div>
          <div class="pn">基准 + 收藏溢价，题材与发行量影响大</div></div>
        <div class="phys-card"><div class="pk">黄金首饰回收</div>
          <div class="pv" id="physJewRec">—<span class="pu">元/克</span></div>
          <div class="pn">按克计价，折价大于金条（含损耗）</div></div>
        <div class="phys-card"><div class="pk">白银回收</div>
          <div class="pv" id="physAgRec">—<span class="pu">元/千克</span></div>
          <div class="pn">Ag9999 价 × 约 97%（回收扣减）</div></div>
        <div class="phys-card"><div class="pk">铂金 / 钯金回收</div>
          <div class="pv" id="physPtRec">—<span class="pu">元/克</span></div>
          <div class="pn">境内价 × 约 97%（钯金见数据中心）</div></div>
      </div>
      <div class="callout" style="background:var(--gold-soft);border-left:3px solid var(--gold-2);padding:14px 18px;margin:16px 0;border-radius:0 10px 10px 0">
        <p style="margin:0;color:var(--gold-ink);font-size:13.5px;line-height:1.8">
          <b>关键规则:工费不计入回收价。</b>买入时支付的金价 + 工费,在回收时只按「当日基准金价 − 回收折价」计价——
          工费部分全损。以足金首饰为例:买入 = 基准 + 工费 70 元/克,回收 = 基准 − 折价 15 元/克,
          一买一卖的实际价差 ≈ 85 元/克。因此<b>保值属性:投资金条 ≫ 足金首饰</b>。</p>
      </div>
      <table class="mega-table">
        <thead><tr><th>品类</th><th>回收折价参考</th><th>关键规则</th></tr></thead>
        <tbody>
          <tr><td class="lbl">投资金条</td><td class="num">5 ~ 10 元/克</td><td>品牌回购需验重,收损耗费;未拆封原盒溢价可部分回收</td></tr>
          <tr><td class="lbl">足金首饰</td><td class="num">12 ~ 30 元/克</td><td><b>工费全损</b>;灼烧验金有 0.5%~2% 损耗扣重</td></tr>
          <tr><td class="lbl">3D / 古法金</td><td class="num">25 ~ 40 元/克</td><td>空心/复杂工艺损耗更高,扣重明显</td></tr>
          <tr><td class="lbl">K 金(18K)</td><td class="num">按含金量 75% 折算后再扣 40 ~ 60 元/克</td><td>提纯成本高,回收价 ≈ 0.75 × 基准 − 折价</td></tr>
          <tr><td class="lbl">银饰 Ag999</td><td class="num">银料价的 80% ~ 90%</td><td>单件价值低,邮寄检测费占比高</td></tr>
          <tr><td class="lbl">金币(熊猫)</td><td class="num">接近基准,扣 5 ~ 10 元/克</td><td>原封原盒有收藏溢价,拆封按金价回收</td></tr>
        </tbody>
      </table>
      <div class="hint">以上折价为行业常见区间,具体以回收商当日挂牌与检测结论为准;建议保留购买凭证与证书,大额回收多家比价。</div>
      <div class="phys-note">{_BRAND_NOTE}</div>
    </div>
  </section>

  <section class="section" id="brandPrice">
    <div class="section-head">
      <div><div class="lbl">BRAND PRICES · 品牌金价</div><h2>品牌今日挂牌价</h2>
        <p>各品牌官网每日公布的足金饰品挂牌价（不含工费），与 SGE 基准价对照，看懂品牌溢价来自哪里。</p></div>
      <div class="side">每日随各品牌官网更新</div>
    </div>
    <div class="card">
      <table class="mega-table">
        <thead><tr><th>品牌</th><th>今日足金挂牌价</th><th colspan="3">报价时间</th><th>铂金挂牌价</th></tr></thead>
        <tbody>{brand_rows}</tbody>
      </table>
      {_brand_digest}
      <div class="phys-note">{_BRAND_NOTE}</div>
    </div>
  </section>

  <!-- ============ 品牌金银珠宝参考(P0 用户需求) ============ -->
  <!-- ============ 标准金条企业名录(上金所) ============ -->
  <section class="section" id="brands">
    <div class="section-head">
      <div><div class="lbl">STANDARD GOLD BARS · 标准金条</div><h1>标准金条企业名录</h1>
        <p>{_bar_lead}</p></div>
      <div class="side">名录来源:上海黄金交易所公开信息</div>
    </div>
    <div class="card">
      <div class="card-head"><h3>上金所标准金条签约企业</h3>
        <div class="chip-row"><span class="chip">规格:1kg / 500g / 100g / 50g</span><span class="chip"> purity:Au99.99</span></div></div>
      <table class="mega-table">
        <thead><tr><th>企业名称</th><th>总部所在地</th><th>类型</th><th>说明</th></tr></thead>
        <tbody>
          <tr><td class="lbl">中国黄金集团黄金珠宝股份有限公司</td><td>北京</td><td>央企精炼/零售龙头</td><td>标准金条与品牌金饰双线,渠道最广</td></tr>
          <tr><td class="lbl">山东黄金集团有限公司</td><td>山东济南</td><td>大型金矿集团</td><td>自有矿山,原料端优势显著</td></tr>
          <tr><td class="lbl">紫金矿业集团股份有限公司</td><td>福建上杭</td><td>矿业巨头</td><td>金铜双主业,海外矿山布局领先</td></tr>
          <tr><td class="lbl">中金黄金股份有限公司</td><td>北京</td><td>央企上市金企</td><td>中国黄金集团旗下上市平台</td></tr>
          <tr><td class="lbl">山东招金金银精炼有限公司</td><td>山东招远</td><td>精炼龙头</td><td>招金集团旗下,上金所老牌精炼企业</td></tr>
          <tr><td class="lbl">湖南黄金集团有限责任公司</td><td>湖南长沙</td><td>金锑钨矿业</td><td>锑产量全球领先,黄金主业稳定</td></tr>
          <tr><td class="lbl">赤峰吉隆黄金药业股份有限公司</td><td>内蒙古赤峰</td><td>上市金企</td><td>境内外矿山并举</td></tr>
          <tr><td class="lbl">灵宝黄金集团股份有限公司</td><td>河南灵宝</td><td>上市金企</td><td>中原地区老牌黄金企业</td></tr>
          <tr><td class="lbl">山东恒邦冶炼股份有限公司</td><td>山东烟台</td><td>冶炼企业</td><td>多金属综合冶炼回收</td></tr>
          <tr><td class="lbl">国投金企(北京)投资有限公司</td><td>北京</td><td>央企投资平台</td><td>国投集团黄金板块</td></tr>
          <tr><td class="lbl">沈阳造币有限公司</td><td>辽宁沈阳</td><td>造币企业</td><td>投资金条与纪念币铸造</td></tr>
          <tr><td class="lbl">成都印钞有限公司</td><td>四川成都</td><td>造币企业</td><td>投资金条铸造</td></tr>
        </tbody>
      </table>
      <div class="hint">{_bar_hint}</div>
    </div>
    <div class="card">
      <div class="card-head"><h3>{_bar_title}</h3>
        <div class="chip-row"><span class="chip">基准 = SGE Au99.99</span><span class="chip">参考估算</span></div></div>
      <table class="mega-table">
        <thead><tr><th>品类</th><th>参考价</th><th>口径</th></tr></thead>
        <tbody>
          <tr><td class="lbl">{_bar_buy}</td><td class="num strong">{bar_p} 元/克</td><td>基准 +{bar_prem} 元/克{_bar_buy_note}</td></tr>
          <tr><td class="lbl">{_bar_rec}</td><td class="num strong">{bar_rec} 元/克</td><td>{_bar_rec_note}</td></tr>
          <tr><td class="lbl">18K 彩金(含 75% 金)</td><td class="num strong">{k18} 元/克</td><td>金价 × 75% + 工艺费,工费另计</td></tr>
          <tr><td class="lbl">铂金 Pt950 首饰</td><td class="num strong">{pt950} 元/克</td><td>SGE 铂金基准 +{pt_prem} 元/克首饰溢价</td></tr>
          <tr><td class="lbl">银饰 Ag999</td><td class="num strong">{ag} 元/克</td><td>银料价 +{ag_fee} 元/克工费,按件定价差异大</td></tr>
        </tbody>
      </table>
      <div class="hint">钻石按 4C 标准(克拉/颜色/净度/切工)单独定价,玉石翡翠按种水色工评估,均无统一每日报价,请以品牌门店与权威鉴定证书为准。品牌足金首饰零售价请参考各品牌门店当日挂牌。</div>
    </div>

    <div class="card">
      <div class="card-head"><h3>购买渠道对比</h3><span class="chip">四种正规途径</span></div>
      <table class="mega-table">
        <thead><tr><th>渠道</th><th>入门门槛</th><th>费率/点差</th><th>便利性</th><th>适合人群</th></tr></thead>
        <tbody>
          <tr><td class="lbl">上金所 iBTB 商城</td><td class="num">1kg 起为主</td><td class="num">交易所费率,最低</td><td>需上金所会员账户</td><td>大额投资者</td></tr>
          <tr><td class="lbl">银行渠道(工行/建行/招行等)</td><td class="num">1g 起(积存金)</td><td class="num">点差 0.5%~1.5%</td><td class="num">★★★★★ 最便利</td><td>定投小额储蓄型</td></tr>
          <tr><td class="lbl">企业柜台(名录企业)</td><td class="num">50g 起为主</td><td class="num">升水 10~30 元/克</td><td>需到店,回购网点有限</td><td>实物偏好者</td></tr>
          <tr><td class="lbl">黄金 ETF(证券账户)</td><td class="num">约 1 元起</td><td class="num">佣金万分之一级</td><td class="num">★★★★★ 最灵活</td><td>不取实物的纯投资者</td></tr>
        </tbody>
      </table>
      <div class="hint">黄金 ETF(如华安黄金 518880)跟踪金价但无实物交割;要"看得见摸得着"选银行积存金或企业金条,要成本效率选 ETF。</div>
    </div>

    <div class="card">
      <div class="card-head"><h3>回购须知</h3><span class="chip">卖出前必读</span></div>
      <table class="mega-table">
        <thead><tr><th>环节</th><th>要点</th><th>提醒</th></tr></thead>
        <tbody>
          <tr><td class="lbl">凭证</td><td>购买发票、证书、原包装务必保留</td><td>无凭证部分渠道拒收或折价更高</td></tr>
          <tr><td class="lbl">检测</td><td>灼烧验色 + 电子称重 + 光谱抽检</td><td>损耗扣重 0.5%~2% 属正常范围</td></tr>
          <tr><td class="lbl">时效</td><td>基准价按回购当时实时报价</td><td>大额建议盘中多次询价,价差可观</td></tr>
          <tr><td class="lbl">渠道</td><td>优先回购原购买渠道;跨渠道折价更高</td><td>大额回收多家比价,价差可达 5~15 元/克</td></tr>
          <tr><td class="lbl">安全</td><td>当面交割、当场结算</td><td>警惕高回收价陷阱(压秤/克扣手续费)</td></tr>
        </tbody>
      </table>
      <div class="hint">各企业回购门槛、手续费与网点以企业当期公告为准;银行回购通常仅限本行售出产品。</div>
    </div>

    <div class="card">
      <div class="card-head"><h3>上金所现货合约一览</h3>
        <div class="chip-row"><span class="chip">实物合约</span><span class="chip">延期合约(T+D)</span><span class="chip">国际板</span></div></div>
      <table class="mega-table">
        <thead><tr><th>合约</th><th>代码</th><th>交易单位</th><th>交割方式</th><th>说明</th></tr></thead>
        <tbody>
          <tr><td class="lbl">金现货 Au99.99</td><td>AU</td><td>100 克/手</td><td>实物交割</td><td>本站基准金价来源,最活跃现货合约</td></tr>
          <tr><td class="lbl">金现货 Au99.95</td><td>—</td><td>3 千克/手</td><td>实物交割</td><td>大宗金锭,机构参与为主</td></tr>
          <tr><td class="lbl">金现货 Au100g</td><td>—</td><td>100 克/手</td><td>实物交割</td><td>小额实物投资品种</td></tr>
          <tr><td class="lbl">金延期 Au(T+D)</td><td>—</td><td>1 千克/手</td><td>延期交收,保证金 10%+</td><td>可多空双向+杠杆,国内黄金投机主力</td></tr>
          <tr><td class="lbl">迷你金延期 mAu(T+D)</td><td>—</td><td>100 克/手</td><td>延期交收</td><td>小资金参与的延期品种</td></tr>
          <tr><td class="lbl">国际板 iAu99.99</td><td>—</td><td>100 克/手</td><td>实物交割(自贸区)</td><td>境外投资者可参与,联动国际定价</td></tr>
          <tr><td class="lbl">银现货 Ag99.99</td><td>AG</td><td>15 千克/手</td><td>实物交割</td><td>白银现货主力</td></tr>
          <tr><td class="lbl">银延期 Ag(T+D)</td><td>—</td><td>15 千克/手</td><td>延期交收</td><td>白银杠杆品种</td></tr>
          <tr><td class="lbl">铂金 Pt99.95</td><td>—</td><td>1 千克/手</td><td>实物交割</td><td>成交清淡,常无当日结算价</td></tr>
          <tr><td class="lbl">钯金 Pd99.95</td><td>—</td><td>1 千克/手</td><td>实物交割</td><td>长期无成交,行情罕见更新</td></tr>
        </tbody>
      </table>
      <div class="hint">延期合约(T+D)带保证金杠杆,盈亏同放大,仅适合有经验的投资者;交易时间分日市与夜市,夜盘 20:00-02:30 与国际市场重叠。</div>
    </div>
  </section>

  <section class="section" id="fuel">
    <div class="section-head">
      <div><div class="lbl">FUEL PRICES</div><h2>国内成品油价</h2>
        <p>92#/95#/98# 汽油与 0# 柴油全国零售参考价,支持省市切换;调价窗口按发改委 10 个工作日机制。</p></div>
    </div>
    <div class="card">
      <div class="fuel-head">
        <select id="fuelProv" aria-label="选择省市">{prov_opts}</select>
        <span class="badge">{ico("clock",13)} 数据更新:{fuel_updated}</span>
        <span class="chip">口径:中石油/中石化/中海油 挂牌均价(发改委统一定价)</span>
      </div>
      <table class="mega-table">
        <thead><tr><th>品号(三桶油统一挂牌)</th><th>全国平均</th><th id="fuelProvHead">{prov0}</th><th>较全国</th></tr></thead>
        <tbody>
          <tr><td class="lbl">92# 汽油</td><td class="num strong">{n92} 元/升</td><td class="num strong" id="fp92">—</td><td class="num" id="fd92">—</td></tr>
          <tr><td class="lbl">95# 汽油</td><td class="num strong">{n95} 元/升</td><td class="num strong" id="fp95">—</td><td class="num" id="fd95">—</td></tr>
          <tr><td class="lbl">98# 汽油</td><td class="num strong">{n98} 元/升</td><td class="num strong" id="fp98">—</td><td class="num" id="fd98">—</td></tr>
          <tr><td class="lbl">0# 柴油</td><td class="num strong">{n0} 元/升</td><td class="num strong" id="fp0">—</td><td class="num" id="fd0">—</td></tr>
        </tbody>
      </table>
      <div class="hint" style="margin-top:12px"><b>省际参考:</b>92# 全国最低 <b>{lo_prov} {lo_v} 元/升</b>,最高 <b>{hi_prov} {hi_v} 元/升</b>(海南含养路费);切换上方省市可查看对应挂牌参考。</div>
      <div class="fuel-adjust">
        <div class="dcard"><div class="dk">柴油牌号参考(低凝柴油)</div><div class="dn" style="font-size:12px;line-height:1.9">
          <b>0#</b> 常温适用(全年大部地区) · 按上表 0# 价<br>
          <b>-10#</b> 冬季适用(长江以北) ≈ 0# + 0.15 元/升<br>
          <b>-20#</b> 寒区适用(东北/西北冬季) ≈ 0# + 0.30 元/升<br>
          <b>-35#</b> 高寒适用(东北北部/青藏) ≈ 0# + 0.50 元/升
        </div></div>
        <div class="dcard"><div class="dk">调价机制与油品标准</div><div class="dn" style="font-size:12px;line-height:1.9">
          <b>调价机制</b>:每 10 个工作日调整一次,设 40 美元/桶地板价与 130 美元/桶天花板价<br>
          <b>油品标准</b>:全国执行国 VI B 标准,92#/95# 为车用乙醇汽油(E10,含 10% 乙醇)<br>
          <b>原油联动</b>:原油每变动 1 美元/桶,对应成品油约 0.06 元/升(税前粗算)<br>
          <b>口径</b>:三桶油挂牌均价,不含加油站促销折扣
        </div></div>
      </div>
      <div class="fuel-adjust">
        <div class="dcard"><div class="dk">下次调价窗口</div><div class="dv" style="font-size:18px">{na_date}</div><div class="dn">{na_expect}</div></div>
        <div class="dcard"><div class="dk">最近调价记录</div><div class="dn" style="font-size:12px">{hist_html}</div></div>
      </div>
      <div class="hint">零售价为参考值,具体以当地加油站当日挂牌为准;调价窗口以国家发改委公告为准。</div>
    </div>
  </section>


  <!-- ============ 油价与汇率 ============ -->
  <!-- ============ 国际原油(P0 拆分) ============ -->
  <section class="section" id="oil">
    <div class="section-head">
      <div><div class="lbl">CRUDE OIL · 国际原油</div><h2>国际原油行情</h2>
        <p>布伦特、WTI 与上海原油三大基准对照;原油到成品油的换算与联动关系一页看懂。</p></div>
      <div class="side">油价涨红 跌绿 · 布伦特为全球 2/3 原油定价参考</div>
    </div>
    <div class="charts">
      <div class="card"><div class="card-head"><h3>国际与境内油价</h3>
        <div class="chip-row"><span class="chip">布伦特 Brent</span><span class="chip">WTI</span><span class="chip">上海原油 SC</span></div></div>
        <table class="mega-table">
          <thead><tr><th>品种</th><th>代码</th><th>最新价</th><th>涨跌幅</th><th>单位</th><th>日期</th></tr></thead>
          <tbody id="energyBody">{oil_rows(oil)}</tbody>
        </table>
        <div class="tfoot">布伦特 / WTI 为国际基准原油（美元/桶，前收为基准）；上海原油为上期能源 SC 主力连续（元/桶，昨结为基准）。国内成品油调价与国际油价联动，但存在调控上下限与调价窗口，本表不直接等于加油站价格。</div>
      <!-- 油价衍生:折算/走势/金油比 -->
      <div class="oil-extra">
        <div class="oe-grid">
          <div class="dcard"><div class="dk">布伦特 折算人民币</div><div class="dv">{_bl_html} <span style="font-size:12px">元/升</span></div><div class="dn">美元/桶 × 汇率 ÷ 158.97 升,原料口径</div></div>
          <div class="dcard"><div class="dk">WTI 折算人民币</div><div class="dv">{_wl_html} <span style="font-size:12px">元/升</span></div><div class="dn">同口径折算,跨市场价差参考</div></div>
          <div class="dcard"><div class="dk">金油比</div><div class="dv">{_go_html} <span style="font-size:12px">桶/盎司</span></div><div class="dn">1 盎司黄金可兑换的布伦特桶数</div></div>
        </div>
        <div class="oe-spark">
          <div class="dk" style="margin-bottom:6px">布伦特 近 60 个交易日收盘</div>
          {_svg}
        </div>
      </div>
      </div>
      <div class="card">
        <div class="card-head"><h3>原油换算器</h3><span class="chip">美元/桶 ⇄ 元/升</span></div>
        <div class="assume-row">
          <div class="a-item"><label>原油价格(美元/桶)</label><input id="ocUsd" type="number" step="0.01" value="96"></div>
          <div class="a-item"><label>USD/CNY 汇率</label><input id="ocFx" type="number" step="0.0001" value="6.6851"></div>
        </div>
        <div class="phys-card" style="margin:10px 0"><div class="pk">折算结果</div><div class="pv" id="ocOut">—<span class="pu">元/升</span></div><div class="pn">美元/桶 × 汇率 ÷ 158.97(1 桶 = 158.97 升),原料成本口径,不含税费与炼化</div></div>
        <div class="card-head" style="margin:14px 0 8px"><h3>三大原油基准</h3></div>
        <ol class="steps">
          <li><b>布伦特 Brent(北海)</b>:全球约 2/3 原油现货的定价基准,反映欧洲与亚洲市场</li>
          <li><b>WTI(美国西德州)</b>:北美市场基准,受美国库存与管道运输影响</li>
          <li><b>上海原油 SC</b>:中国唯一国际化期货品种,人民币计价,叠加汇率因素</li>
          <li><b>换算常识</b>:1 桶 = 158.97 升;原油每变动 1 美元/桶 ≈ 成品油 0.06 元/升(税前)</li>
        </ol>
        <div class="hint">国内成品油零售价(见汽柴油板块)= 原料成本 + 炼化 + 税费(消费税/增值税)+ 流通费用,与原油联动但不同步。</div>
      </div>
    </div>
  </section>

  {_channel_sections}
  <!-- ============ 人民币汇率(P0 拆分) ============ -->
  <section class="section" id="fx">
    <div class="section-head">
      <div><div class="lbl">CNY FX · 人民币汇率</div><h2>人民币汇率</h2>
        <p>主流货币兑人民币实时汇率与双向换算器;中间价、在岸/离岸口径一次讲清。</p></div>
      <div class="side">汇率为 1 单位外币折算人民币</div>
    </div>
    <div class="charts">
      <div class="card"><div class="card-head"><h3>人民币汇率</h3>
        <div class="chip-row"><span class="chip">USD/CNY {fmt(intl.get('usd_cny'), 4)}</span></div></div>
        <table class="mega-table">
          <thead><tr><th>币种</th><th>代码</th><th>兑人民币</th><th>计价单位</th></tr></thead>
          <tbody id="fxBody">{fx_rows(fx)}</tbody>
        </table>
        <div class="tfoot">汇率取自公开汇率接口的 1 美元折算口径，与银行柜台实时牌价存在点差；日元 / 韩元 / 泰铢按 100 单位展示。</div>
      </div>
      <div class="card">
        <div class="card-head"><h3>任意币种 ⇄ 任意币种 换算器</h3><span class="chip">11 币种交叉兑换</span></div>
        <div class="assume-row">
          <div class="a-item"><label>金额</label><input id="fcAmt" type="number" step="0.01" value="1000"></div>
          <div class="a-item"><label>从币种</label><select id="fcCur"><option value="USD">美元 USD</option><option value="EUR">欧元 EUR</option><option value="JPY">日元 JPY</option><option value="HKD">港币 HKD</option><option value="GBP">英镑 GBP</option><option value="KRW">韩元 KRW</option><option value="AUD">澳元 AUD</option><option value="SGD">新加坡元 SGD</option><option value="CHF">瑞士法郎 CHF</option><option value="CAD">加元 CAD</option><option value="THB">泰铢 THB</option><option value="CNY">人民币 CNY</option></select></div>
          <div class="a-item"><label>兑换到</label><select id="fcCur2"><option value="CNY">人民币 CNY</option><option value="USD">美元 USD</option><option value="EUR">欧元 EUR</option><option value="JPY">日元 JPY</option><option value="HKD">港币 HKD</option><option value="GBP">英镑 GBP</option><option value="KRW">韩元 KRW</option><option value="AUD">澳元 AUD</option><option value="SGD">新加坡元 SGD</option><option value="CHF">瑞士法郎 CHF</option><option value="CAD">加元 CAD</option><option value="THB">泰铢 THB</option></select></div>
        </div>
        <div class="phys-card" style="margin:10px 0"><div class="pk">换算结果</div><div class="pv" id="fcOut">—<span class="pu">元</span></div><div class="pn" id="fcRate">汇率:—</div></div>
        <div class="card-head" style="margin:14px 0 8px"><h3>汇率口径说明</h3></div>
        <ol class="steps">
          <li><b>中间价</b>:央行每日 9:15 公布,银行挂牌价围绕其波动(±2%)</li>
          <li><b>在岸 CNY</b>:境内银行间市场汇率;离岸 CNH:香港市场汇率,两者偶有价差</li>
          <li><b>换算提示</b>:结果为中间价口径,实际兑换需加银行买卖点差(约 0.3%~0.5%)</li>
          <li><b>对金价</b>:人民币贬值时,以人民币计价的国际金价被动走高——这就是看 USD/CNY 的原因</li>
        </ol>
        <div class="hint">汇率数据来源于公开行情接口,每 30 分钟更新。</div>
      </div>
    </div>
  </section>


  <!-- ============ 全品种涨跌热力图 ============ -->
  <section class="section" id="heat">
    <div class="section-head">
      <div><div class="lbl">HEAT MAP</div><h2>全品种涨跌热力图</h2>
        <p>一屏看清所有品种当日强弱;红涨绿跌,色深代表幅度。</p></div>
    </div>
    <div class="card">
      <div class="card-head"><h3>涨跌幅一览</h3>
        <span class="heat-tabs" id="heatTabs"><a class="on" data-p="today">今日</a><a data-p="5">5 日</a><a data-p="20">20 日</a><a data-p="60">60 日</a></span>
        <span class="heat-legend">色阶:<i class="hl dn4">-4%</i><i class="hl dn2">-2%</i><i class="hl flat">0</i><i class="hl up2">+2%</i><i class="hl up4">+4%</i>(红涨绿跌,色深代表幅度)</span>
      </div>
      <div id="heatToday">{heat}</div><div id="heatMultiBox" style="display:none"></div>
      <div class="hint" id="heatNote">口径:今日 = SGE 合约较今开(期货较昨结,现货/指数较昨收);5/20/60 日 = 各品种以对应交易日收盘为基准的累计涨跌(基于日线行情)。格里数字为百分比,点击品种可进行情区。</div>
    </div>
    <div class="mbox-note">覆盖上海黄金交易所、国内期货主力、全球股指、国际现货与美元指数;涨跌幅口径:SGE 以今开为基准,期货以昨结,现货与指数以昨收。</div>
  </section>

  <!-- ============ 多品种溢价 ============ -->
  <section class="section" id="premium">
    <div class="section-head">
      <div><div class="lbl">CROSS-MARKET PREMIUM</div><h2>多品种国内溢价</h2>
        <p>黄金、白银的境内报价与国际折算价对照;铂金/钯金因 SGE 合约长期无成交,溢价暂无法计算(表内附说明)。</p></div>
      <div class="side">溢价为正 = 境内贵于国际折算</div>
    </div>
    <div class="card">
      <div class="card-head"><h3>溢价对照</h3>
        <div class="chip-row"><span class="chip">Au99.99 ↔ XAU</span><span class="chip">Ag99.99 ↔ XAG</span><span class="chip">Pt99.95 ↔ XPT</span></div></div>
      <table class="mega-table">
        <thead><tr><th>品种</th><th>境内报价 (SGE)</th><th>国际折算</th><th>国内溢价</th><th>口径</th></tr></thead>
        <tbody id="metalsBody">{metals_rows(intl, data)}</tbody>
      </table>
      <div class="deriv-grid">
        <div class="dcard"><div class="dk">金银比</div><div class="dv" id="drGoldSilver">—</div><div class="dn">XAU ÷ XAG,历史均值约 70-80,极端高低常对应情绪拐点</div></div>
        <div class="dcard"><div class="dk">金油比</div><div class="dv" id="drGoldOil">—</div><div class="dn">1 盎司黄金可兑换的布伦特原油桶数</div></div>
        <div class="dcard"><div class="dk">金铂比</div><div class="dv" id="drGoldPlat">—</div><div class="dn">XAU ÷ XPT,观察铂金相对强弱</div></div>
      </div>
      <div class="tfoot">国际折算 = 国际美元价 × USD/CNY ÷ 31.1034768（白银为元/千克口径，再 × 1000）。溢价 =（SGE − 折算）÷ 折算 × 100%。注意：境内白银报价含增值税因素，对国际价的溢价天然偏高；各品种口径详见「关于本站」。</div>
    </div>
  </section>

  <!-- ============ 图表 ============ -->
  <section class="section" id="charts">
    <div class="section-head">
      <div><div class="lbl">CHARTS &amp; ANALYSIS</div><h2>走势图表</h2>
        <p>分时、K 线与多品种强弱对比，从不同尺度观察价格行为。</p></div>
    </div>
    <div class="charts">
      <div class="card"><div class="card-head"><h3>{esc(sym)} 分时走势</h3><span class="badge">最近交易时段</span></div>
        <div class="chart-box"><div class="skel skel-box" data-skel="lineChart"></div><canvas id="lineChart"></canvas></div></div>
      <div class="card"><div class="card-head"><h3>{esc(sym)} K 线</h3><span class="badge">分时聚合</span></div>
        <div class="chart-box"><div class="skel skel-box" data-skel="kChart"></div><canvas id="kChart"></canvas></div></div>
      <div class="card full"><div class="card-head"><h3>多品种日内强弱对比(任意叠加)</h3> <button class="btn mini" data-share="cmpChart" type="button">📷 分享</button>
        <div class="sym-multi" id="cmpBox" style="margin:6px 0">
          <a class="sp on" data-v="Au99.99">黄金 Au99.99</a><a class="sp on" data-v="Ag99.99">白银 Ag99.99</a><a class="sp on" data-v="Pt99.95">铂金 Pt99.95</a><a class="sp" data-v="Au99.95">金 99.95</a><a class="sp" data-v="Au100g">金 100g</a><a class="sp" data-v="Au(T+D)">金延期</a><a class="sp" data-v="Ag(T+D)">银延期</a><a class="sp" data-v="iAu99.99">国际板金</a><a class="sp" data-v="mAu(T+D)">迷你延期</a><a class="sp" data-v="Pd99.95">钯金</a>
        </div>
        <div class="hint" style="margin:0 0 8px">点击品种名切换叠加,至少保留 1 个;全部以各自开盘价归一化为 0%。</div></div>
        <div class="hint" style="margin:6px 0 10px"><b>读法</b>:三条线都以各自品种「今日开盘价」为零点归一化——线上方 = 日内跑赢开盘,下方 = 跑输,直接对比金/银/铂今天谁更强;悬停曲线可看任意时刻的具体数值。</div>
        <div class="chart-box tall"><div class="skel skel-box" data-skel="cmpChart"></div><canvas id="cmpChart"></canvas></div></div>
    </div>
    <div class="tfoot" style="margin-top:12px">K 线由分时序列按固定间隔聚合生成，用于观察日内结构，不等同于交易所日 K 线；对比图以各自时段起点归一化为 0%。</div>
  </section>

  <!-- ============ 工具计算器 ============ -->
  <section class="section" id="tools">
    <div class="section-head">
      <div><div class="lbl">CALCULATORS · 工具</div><h2>黄金工具计算器</h2>
        <p>纯本地计算，自动读取实时基准金价与汇率。输入即算，不上传任何数据。</p></div>
    </div>
    <div class="tool-grid">
      <div class="tool-card">
        <h3>① 克 ↔ 金衡盎司</h3>
        <div class="tool-tip">任一栏输入数字,另一栏自动换算。买金饰称"克",国际报价用"盎司",这个工具帮你两头对照。</div>
        <div class="field"><label>克 (g)</label><input id="t1g" type="number" step="0.01" placeholder="1"></div>
        <div class="field"><label>金衡盎司 (oz)</label><input id="t1o" type="number" step="0.0001" placeholder="0.03215"></div>
        <div class="src">1 金衡盎司 = 31.1034768 克（与日常常衡盎司 28.35g 不同）</div>
      </div>
      <div class="tool-card">
        <h3>② 美元金价 → 人民币金价</h3>
        <div class="tool-tip">两个框已自动填入最新国际金价与汇率,直接看结果或改数字。买国际金、看国际盘必备换算。</div>
        <div class="field"><label>国际金价 (美元/盎司)</label><input id="t2usd" type="number" step="0.1"></div>
        <div class="field"><label>美元兑人民币</label><input id="t2fx" type="number" step="0.0001"></div>
        <div class="tool-out" id="t2out">—</div>
        <div class="src" id="t2src"></div>
      </div>
      <div class="tool-card">
        <h3>③ 实物金买卖成本估算</h3>
        <div class="tool-tip">算一笔实物金买卖的真实盈亏:买入价含工费,卖出按回收价(低于基准),直观看到价差有多大。</div>
        <div class="field"><label>克重 (g)</label><input id="t3g" type="number" step="0.1" value="10"></div>
        <div class="field"><label>买入价 (元/克)</label><input id="t3b" type="number" step="0.01"></div>
        <div class="field"><label>卖出 / 回收价 (元/克)</label><input id="t3s" type="number" step="0.01"></div>
        <div class="tool-out" id="t3out">—</div>
      </div>
      <div class="tool-card">
        <h3>④ 持仓盈亏计算</h3>
        <div class="tool-tip">输入持仓克重与买入成本,现价自动联动实时金价,实时看盈亏金额与收益率。</div>
        <div class="field"><label>克重 (g)</label><input id="t4g" type="number" step="0.1" value="10"></div>
        <div class="field"><label>成本价 (元/克)</label><input id="t4b" type="number" step="0.01"></div>
        <div class="field"><label>现价 (元/克)</label><input id="t4n" type="number" step="0.01"></div>
        <div class="tool-out" id="t4out">—</div>
      </div>
    </div>
  </section>

  <!-- ============ 模拟交易盘 ============ -->
  <section class="section" id="sim">
    <div class="section-head">
      <div><div class="lbl">PAPER TRADING · 模拟盘</div><h2>黄金模拟交易盘</h2>
        <p>虚拟资金 100 万元,按实时金价模拟买卖,零风险练习。数据仅存本机浏览器。</p></div>
      <div class="side">按 Au99.99 实时价成交</div>
    </div>
    <div class="card">
      <div class="plan-cards" style="grid-template-columns:repeat(3,minmax(0,1fr))">
        <div class="plan-card"><div class="pk">虚拟现金</div><div class="pv" id="simCash">1,000,000 <span style="font-size:12px">元</span></div></div>
        <div class="plan-card"><div class="pk">持仓市值</div><div class="pv" id="simHoldVal">0 <span style="font-size:12px">元</span></div></div>
        <div class="plan-card"><div class="pk">总资产盈亏</div><div class="pv" id="simPnl">—</div></div>
      </div>
      <div class="assume-row">
        <div class="a-item"><label>操作</label><select id="simDir"><option value="buy">📥 买入(基准+工费70)</option><option value="sell">📤 卖出(回收价:基准-15)</option></select></div>
        <div class="a-item"><label>克重 (g)</label><input id="simG" type="number" step="1" value="100"></div>
        <div class="a-item"><button class="btn" id="simGo" type="button">执行交易</button><button class="btn ghost" id="simReset" type="button">重置账户</button></div>
      </div>
      <table class="mega-table" style="margin-top:12px">
        <thead><tr><th>买入时间</th><th>克重</th><th>买入价(元/克)</th><th>现价</th><th>浮动盈亏</th></tr></thead>
        <tbody id="simRows"><tr><td colspan="5">{state_box('empty', '暂无持仓', '用上方表单买入第一笔模拟黄金')}</td></tr></tbody>
      </table>
      <div class="hint">模拟盘仅供练习;买入按 基准+70 工费,卖出按 基准-15 回收价,还原真实价差体验。刷新页面数据保留(localStorage)。</div>
    </div>
  </section>

  {ad_slot()}

</div>{side_right(data)}</div>

  {ad_slot()}

</div>
{footer_html()}
<script id="app-data" type="application/json">{data_json}</script>
<script src="./vendor/chart.umd.min.js"></script>
<script src="./vendor/chartjs-chart-financial.umd.min.js"></script>
<script src="./ads.js"></script>
<script src="./app.js?v={TS}"></script>
</body>
</html>"""


# ---------------------------------------------------------------- 关于页

def page_about(data):
    faq_html = "".join(
        f'<details><summary>{esc(f["q"])}</summary><div class="ans">{esc(f["a"])}</div></details>'
        for f in FAQ)
    _alert_about = ("" if COMPLIANCE_MODE else
        "    <p>价格提醒功能完全在浏览器本地运行：规则保存在 localStorage，比对在客户端完成，触发时通过浏览器桌面通知提示。我们不会把你的提醒规则、目标价格或任何个人信息上传到服务器。</p>\n")
    return f"""{head_html(
        "关于本站 · 数据来源与指标算法 | 金衡网",
        "金衡网的数据来源、更新机制、国内溢价与国际折算价的计算口径，以及完整免责声明与常见问题。",
        SITE + "about.html")}
<body>
{promo_bar()}
{topbar_html(data)}
{ticker_html(data)}
{nav_html('about')}
{subnav_html('about')}
<div class="wrap"><div class="portal">{side_left('')}<div class="portal-main">
  <div class="page-hero"><span class="eyebrow">ABOUT THIS SITE</span>
    <h1>数据来源与指标说明</h1>
    <p>我们尽可能把每一个数字是怎么来的讲清楚，方便你判断这些数据的适用范围。</p></div>
  <div class="doc">
    <h2 id="source">一、数据来源</h2>
    <p>本站为行情信息聚合展示，不产生原始报价。所有价格均来自以下公开渠道：</p>
    <ul>
      <li><strong>上海黄金交易所（SGE）</strong>：Au99.99、Au99.95、iAu99.99、Ag99.99、Pt99.95、Pd99.95 六个合约的最新价、今开、最高、最低与分时序列，取自交易所官方行情接口。</li>
      <li><strong>国际现货黄金 XAU/USD</strong>：取自公开的贵金属报价接口，单位为美元/金衡盎司。</li>
      <li><strong>美元兑人民币 USD/CNY</strong>：取自公开的汇率接口。</li>
    </ul>
    <p>页面每小时由自动任务抓取一次上述数据并生成静态文件。浏览器每 60 秒检查一次是否有新版本，若发现更新则自动刷新展示。非交易时段（夜间、周末、节假日）显示最近一次有效报价，不会以 0 或空值填充。</p>
    <div class="callout"><p>若某个上游接口临时不可用，系统会回退到上一次成功抓取的数据，并在下一次任务中重试，避免页面出现空白或明显错误的数字。</p></div>

    <h2 id="method">二、指标与算法</h2>
    <h3>国际折算价（元/克）</h3>
    <p>国际现货黄金以「美元 / 金衡盎司」报价，1 金衡盎司 = 31.1034768 克。折算公式为：</p>
    <p><code>国际折算价 = XAU/USD × USD/CNY ÷ 31.1034768</code></p>
    <h3>国内溢价</h3>
    <p>衡量上海黄金交易所 Au99.99 相对国际折算价的偏离程度：</p>
    <p><code>国内溢价 =（SGE Au99.99 − 国际折算价）÷ 国际折算价 × 100%</code></p>
    <p>溢价为正表示国内价格高于国际折算价，为负表示贴水。造成偏离的常见因素包括人民币汇率波动、境内实物供需、跨境流通成本与配额、以及境内外交易时段不同步。</p>
    <h3>涨跌幅</h3>
    <p>行情表中的涨跌幅以「今开」为基准计算：<code>(最新价 − 今开) ÷ 今开 × 100%</code>。按中国市场习惯，上涨以红色表示、下跌以绿色表示。</p>
    <h3>图表口径</h3>
    <p>分时图展示最近一个交易时段采集到的价格序列。K 线由该分时序列按固定间隔聚合为开、高、低、收四价，属于日内结构示意，不等同于交易所发布的日 K 线。多品种对比图把各品种序列以时段起点归一化为 0%，以便在同一坐标系下比较强弱。</p>

    <h2>三、更新与可用性</h2>
    <p>站点托管于 GitHub Pages，采用静态页面 + 定时构建的方式运行，没有后端数据库，也不要求用户登录。行情抓取、页面生成与发布均由自动化任务完成。页面本身可在桌面、平板与手机浏览器中使用，并支持浅色 / 深色主题，主题偏好保存在本机。</p>
{_alert_about}
    <h2 id="faq">四、常见问题</h2>
    <p>以下是读者最常问的几个问题，点击可展开答案。</p>
  </div>
  <div class="faq-list" style="margin-top:16px">{faq_html}</div>

  <h2 style="font-size:18px;margin:34px 0 12px">五、免责声明</h2>
  <div class="doc" style="margin-top:0">
    <p>本站所有内容仅用于行情信息展示与知识科普，<strong>不构成任何投资建议、要约、招揽或交易依据</strong>。黄金及其他贵金属价格波动较大，历史表现不代表未来结果。</p>
    <p>数据可能存在延迟、缺漏或上游口径调整，最终价格请以上海黄金交易所及相关机构官方发布为准。因使用本站信息而产生的任何直接或间接损失，本站不承担责任。</p>
    <p>本站不投放第三方广告，也不向第三方共享你的个人信息。</p>
    <p class="muted">最后更新：2026 年 11 月 · <a href="./privacy.html" style="color:var(--gold)">查看隐私政策 →</a></p>
  </div>
  {ad_slot()}
</div>{side_right(data)}</div></div>
{footer_html()}
<script src="./ads.js"></script>
</body>
</html>"""


# ---------------------------------------------------------------- 隐私页

def page_privacy(data):
    _alert_p1 = "" if COMPLIANCE_MODE else "你在本站填写的任何提醒规则都只保存在你自己的浏览器中。"
    _alert_li = "" if COMPLIANCE_MODE else "      <li>你设置的价格提醒规则（合约、方向、目标价）。</li>\n"
    _alert_sec2 = "" if COMPLIANCE_MODE else (
        '    <h2>二、浏览器通知</h2>\n'
        '    <p>价格提醒可选择开启浏览器桌面通知。开启时浏览器会向你请求授权，授权状态由浏览器管理，我们无法读取你的身份，也无法在页面关闭后向你推送消息。你可以随时在浏览器设置中撤回该授权。</p>\n')
    _alert_cookie = "主题偏好" if COMPLIANCE_MODE else "提醒规则与主题偏好"
    _alert_outro = "主题偏好" if COMPLIANCE_MODE else "主题与提醒规则"
    return f"""{head_html(
        "隐私政策 | 金衡网",
        "金衡网的隐私政策：说明本站如何使用 localStorage、浏览器通知、第三方广告 Cookie 以及你的选择权。",
        SITE + "privacy.html")}
<body>
{promo_bar()}
{topbar_html(data)}
{ticker_html(data)}
{nav_html()}
<div class="wrap"><div class="portal">{side_left('')}<div class="portal-main">
  <div class="page-hero"><span class="eyebrow">PRIVACY POLICY</span>
    <h1>隐私政策</h1>
    <p>本站不要求注册、不要求登录，也不会主动收集你的姓名、邮箱、电话等个人身份信息。</p></div>
  <div class="doc">
    <p class="muted">生效日期：2026 年 11 月 11 日 · 最近更新：2026 年 11 月 11 日</p>

    <h2>一、我们收集哪些信息</h2>
    <p><strong>我们不收集可识别个人身份的信息。</strong>本站是纯静态站点，没有用户账户系统，没有服务端数据库，也不提供评论、留言或上传功能。{_alert_p1}</p>
    <p>为了运行基本功能，站点会使用浏览器本地存储（localStorage）保存以下偏好：</p>
    <ul>
      <li>浅色 / 深色主题选择；</li>
{_alert_li}    </ul>
    <p>这些数据仅存在于你当前设备的当前浏览器中，不会上传给我们，也不会被用于跨设备追踪。你可以随时通过清除浏览器站点数据删除它们。</p>

{_alert_sec2}
    <h2>三、Cookie 与本地存储</h2>
    <p>本站仅使用浏览器本地存储保存{_alert_cookie}，不设置广告类 Cookie。</p>
    <ul>
      <li>你可以通过 <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener noreferrer" style="color:var(--gold)">Google 广告设置</a> 选择停用个性化广告；</li>
      <li>也可以访问 <a href="https://www.aboutads.info" target="_blank" rel="noopener noreferrer" style="color:var(--gold)">aboutads.info</a> 停用部分第三方供应商的个性化广告 Cookie；</li>
      <li>使用浏览器自带的「阻止第三方 Cookie」或广告拦截插件，同样可以限制此类数据处理。</li>
    </ul>
    <p>如需了解 Google 如何处理数据，请参阅 <a href="https://policies.google.com/technologies/ads" target="_blank" rel="noopener noreferrer" style="color:var(--gold)">Google 广告技术与隐私说明</a>。本站不对第三方的数据处理行为负责。</p>

    <h2>四、第三方链接与外部数据源</h2>
    <p>本站包含指向上海黄金交易所等外部网站的链接。点击这些链接后，你将受目标站点自身隐私政策约束。本站行情数据来自公开接口，抓取过程不涉及任何个人信息。</p>

    <h2>五、访问日志</h2>
    <p>站点托管在 GitHub Pages 上，托管服务商可能会为安全与运维目的记录标准访问日志（如 IP 地址、请求时间、User-Agent）。这些日志由托管方管理，本站运营者不用于用户画像或营销。详情请参阅 GitHub 的隐私声明。</p>

    <h2>六、儿童隐私</h2>
    <p>本站内容面向一般公众，不针对 13 岁以下儿童，也不会有意收集儿童信息。若你认为儿童向我们提供了个人信息，请通过下述方式联系，我们会及时删除。</p>

    <h2>七、政策变更</h2>
    <p>本政策可能随功能或法律要求调整，更新后会在本页标注新的生效日期。重大变更会在首页提示。</p>

    <h2>八、联系我们</h2>
    <p>如对本隐私政策或本站数据处理有疑问，可通过项目代码仓库的 Issue 功能留言，或查看 <a href="./about.html" style="color:var(--gold)">关于本站</a> 页面了解站点信息。</p>
    <div class="callout"><p>简言之：本站没有账号、没有表单、没有后端数据库；除了浏览器本地保存的{_alert_outro}，我们不收集你的个人信息。</p></div>
  </div>
  {ad_slot()}
</div>{side_right(data)}</div></div>
{footer_html()}
<script src="./ads.js"></script>
</body>
</html>"""


# ---------------------------------------------------------------- SEO 产物

FAVICON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#e6bd55"/><stop offset="1" stop-color="#b5840f"/></linearGradient></defs>
<rect width="64" height="64" rx="14" fill="url(#g)"/>
<text x="32" y="43" font-family="-apple-system,'Segoe UI',sans-serif" font-size="27" font-weight="800" fill="#231704" text-anchor="middle">Au</text>
</svg>
"""


def sitemap_xml(lastmod):
    urls = [
        (SITE, "hourly", "1.0"),
        (SITE + "data.html", "hourly", "0.9"),
        (SITE + "calendar.html", "weekly", "0.8"),
        (SITE + "news.html", "hourly", "0.8"),
        (SITE + "academy.html", "monthly", "0.7"),
        (SITE + "alerts.html", "hourly", "0.8"),
        (SITE + "history.html", "daily", "0.7"),
        (SITE + "about.html", "monthly", "0.5"),
        (SITE + "privacy.html", "yearly", "0.3"),
    ] + [
        (SITE + f"quote-{qd['slug']}.html", "hourly", "0.8") for qd in QUOTE_DEFS
    ] + [
        (SITE + f"channel-{ch['slug']}.html", "hourly", "0.8") for ch in CHANNEL_DEFS
    ]
    body = "".join(
        f"<url><loc>{loc}</loc><lastmod>{lastmod}</lastmod>"
        f"<changefreq>{freq}</changefreq><priority>{pri}</priority></url>"
        for loc, freq, pri in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n")


ROBOTS = f"""User-agent: *
Allow: /

Sitemap: {SITE}sitemap.xml
"""

MANIFEST = {
    "name": "金衡网 · 贵金属行情门户",
    "short_name": "金衡网",
    "description": "上海黄金交易所实时行情、国际金价、白银铂金钯金与多品种国内溢价",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "background_color": "#0e1626",
    "theme_color": "#0e1626",
    "icons": [
        {"src": "./favicon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"},
        {"src": "./favicon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "maskable"},
    ],
}


# IndexNow 推送密钥（Bing/360/搜狗/Yandex 收录协议）：key 文件发布在站点根目录供引擎校验
INDEXNOW_KEY = "7f62035e56707ee1c721b77b11de07f8"


# ---------------------------------------------------------------- 历史数据累积

HIST = os.path.join(DOCS, "history.json")


def update_history(data):
    """把本次行情并入按日累积的 OHLC 历史（docs/history.json 随仓库提交，永久保留）。
    当天首次记录锁定开盘价；后续构建只抬高/降低高低点并更新收盘。"""
    hist = {}
    try:
        with open(HIST, encoding="utf-8") as f:
            hist = json.load(f)
    except Exception:
        pass

    gen = str(data.get("generated_at") or "")
    today = gen[:10] if len(gen) >= 10 else datetime.date.today().isoformat()

    def upd(key, last, series):
        s = [float(x) for x in (series or []) if isinstance(x, (int, float))]
        if not s:
            if last is None:
                return
            s = [float(last)]
        h = hist.setdefault(key, {})
        day = h.get(today)
        if day:
            day["h"] = max(day["h"], max(s))
            day["l"] = min(day["l"], min(s))
            if last is not None:
                day["c"] = float(last)
        else:
            h[today] = {"o": s[0], "h": max(s), "l": min(s),
                        "c": float(last) if last is not None else s[-1]}

    for it in data.get("items") or []:
        if it.get("symbol") and it.get("last") is not None:
            upd("SGE:" + it["symbol"], it.get("last"), it.get("series"))
    intl = data.get("intl") or {}
    if intl.get("xau_usd") is not None:
        upd("INTL:XAU", intl["xau_usd"], [])
    if intl.get("usd_cny") is not None:
        upd("INTL:USDCNY", intl["usd_cny"], [])

    hist["_updated"] = gen or datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(HIST, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
    return hist


# ---------------------------------------------------------------- 历史走势页

def history_table_rows(hist, key, limit=30):
    """key 品种的最近 N 天日线（倒序，涨跌相对前一日收盘）。"""
    h = hist.get(key) or {}
    days = sorted(h.keys())[-limit:][::-1]
    rows = []
    prev = None
    for i, day in enumerate(days):
        d = h[day]
        chg = None
        if i < len(days) - 1:
            prev_day = days[i + 1]
            pc = h[prev_day]["c"]
            if pc:
                chg = (d["c"] - pc) / pc * 100
        cls = "up" if (chg or 0) > 0 else "down" if (chg or 0) < 0 else "flat"
        chg_txt = ("—" if chg is None else
                   f'<span class="chg {cls}">{("+" if chg > 0 else "")}{chg:.2f}%</span>')
        rows.append(
            "<tr>"
            f'<td class="num" data-label="日期">{day}</td>'
            f'<td class="num" data-label="开盘">{fmt(d["o"])}</td>'
            f'<td class="num up" data-label="最高">{fmt(d["h"])}</td>'
            f'<td class="num down" data-label="最低">{fmt(d["l"])}</td>'
            f'<td class="num strong" data-label="收盘">{fmt(d["c"])}</td>'
            f'<td data-label="涨跌幅">{chg_txt}</td>'
            "</tr>")
    return "".join(rows), len(days)


def alerts_sections_html(data):
    """价格提醒页正文:会员套餐 / 设置提醒表单 / 常见问题（原首页板块迁移）。"""
    items = data.get("items") or []
    sym_pool = []
    for it in items:
        sym_pool.append((it.get("symbol"), it.get("label") + " " + it.get("symbol")))
    for k, nm in (("BRENT", "布伦特原油"), ("WTI", "WTI原油"), ("SC", "上海原油")):
        sym_pool.append((k, nm))
    for x in (data.get("extra") or {}).get("futures") or []:
        sym_pool.append((x.get("code"), x.get("name")))
    for x in (data.get("extra") or {}).get("indices") or []:
        sym_pool.append((x.get("code"), x.get("name")))
    for x in (data.get("extra") or {}).get("intl") or []:
        sym_pool.append((x.get("code"), x.get("name")))
    sym_pills = "".join(
        '<a class="sp" data-v="{esc(sv)}" title="点击选中/取消">{esc(sl)}</a>'
        for sv, sl in sym_pool)
    return f'''  <section class="section" id="plans">
<div class="section-head">
  <div><div class="lbl">PRICE ALERTS · 邮件提醒服务</div><h2>金市异动,第一时间知道</h2>
    <p>覆盖 SGE 合约、国内期货、国际现货、股指与能源共 40+ 品种,每 30 分钟自动巡检。近 30 个交易日,黄金出现 <b style="color:var(--gold-2)">9 次</b>单日波动超 1.5%——每一次,都可以让邮件先告诉你。</p></div>
</div>

<div class="plan-cards">
  <div class="plan-card featured">
    <div class="pk">价格提醒会员 · 爱发电按月赞助</div>
    <div class="pv">不限条数 <span style="font-size:13px;font-weight:500;color:var(--sub)">+ 价格触发 + 涨跌幅触发</span></div>
    <ul>
      <li>✓ 提醒规则不限条数</li>
      <li>✓ 价格触发(高于 / 低于 / 等于) + 涨跌幅触发(单日涨超 / 跌超)</li>
      <li>✓ 全部 40+ 品种，每 30 分钟自动巡检</li>
      <li>✓ 触发后 30 分钟内邮件送达，当日同规则不重复发</li>
      <li>✓ 爱发电付款后自动开通，到期自动失效，无需人工</li>
    </ul>
    <div class="hint" style="margin:0 0 12px">请先在下方「设置提醒规则」里填写接收邮箱，再点开通；邮箱会自动带入爱发电订单，付款后即自动生效。</div>
    <a class="btn" data-afdian="1" href="{AFDIAN_LINK}" target="_blank" rel="noopener" style="width:100%">前往爱发电开通</a>
  </div>
</div>

<div class="card">
  <div class="steps-row">
    <div class="sr-item"><b>① 设规则</b><span>选择品种与触发价格</span></div>
    <div class="sr-item"><b>② 填邮箱</b><span>填写接收提醒的邮箱地址</span></div>
    <div class="sr-item"><b>③ 等通知</b><span>每 30 分钟巡检,触发后邮件提醒</span></div>
  </div>
</div>

<div class="card" id="alertForm">
  <div class="card-head" style="margin-bottom:10px"><h3>设置提醒规则</h3>
    <div class="chip-row"><span class="badge">{ico("clock",13)} 每 30 分钟巡检</span><span class="chip" id="quotaChip">会员不限条数</span></div></div>
  <div class="alert-type" id="alertTypeBox">
    <a class="on" data-t="price">🎯 价格触发</a>
    <a data-t="pct">📈 涨跌幅触发</a>
  </div>
  <div class="sym-multi" id="alertSymBox" aria-label="选择品种(可多选)">{sym_pills}</div>
  <div class="hint" style="margin:4px 2px">可多选品种;每个品种将分别建立提醒规则。</div>
  <div class="alert-row" id="rowPrice">
    <select id="alertDir" aria-label="提醒方向"><option value="above">≥ 高于</option><option value="below">≤ 低于</option><option value="equal">= 等于</option></select>
    <input id="alertVal" type="number" step="0.01" placeholder="目标价格" aria-label="目标价格">
  </div>
  <div class="alert-row" id="rowPct" style="display:none">
    <select id="pctDir" aria-label="涨跌方向"><option value="up">📈 单日涨幅超过</option><option value="down">📉 单日跌幅超过</option></select>
    <input id="pctVal" type="number" step="0.1" placeholder="如 2 表示 2%" aria-label="涨跌幅">
  </div>
  <div class="alert-row">
    <input id="mailAddr" type="email" placeholder="接收邮箱" aria-label="接收邮箱" style="flex:1 1 180px">
    <button class="btn" id="mailSubmit" type="button">保存提醒</button>
  </div>
  <div class="hint" id="mailNote">邮箱仅用于发送提醒,不公开;当日同一规则重复触发不重复发送。</div>
  <button class="btn ghost" id="copyQuote" type="button" style="margin-top:4px">{ico("copy",14)} 复制当前行情摘要</button>
  <div style="margin-top:14px">
    <div class="card-head" style="margin-bottom:8px"><h3 style="font-size:14px">我的提醒规则</h3><span class="chip" id="ruleCount">0 条</span></div>
    <div id="ruleListBox" style="display:flex;flex-direction:column;gap:6px"></div>
  </div>
</div>

    <div class="card" id="faq">
      <div class="card-head" style="margin-bottom:10px"><h3>常见问题</h3></div>
  <div class="faq-list">
    <div class="faq"><b>Q:提醒规则怎么设置?</b><p>在下方选择品种、触发方向与价格,填写接收邮箱保存即可,无需注册账号。</p></div>
    <div class="faq"><b>Q:邮件多久能送达?</b><p>行情每 30 分钟巡检一次,触发后 30 分钟内送达。</p></div>
    <div class="faq"><b>Q:怎么开通、规则有上限吗?</b><p>价格提醒为会员功能，在爱发电按月赞助后自动开通，不限规则条数，并支持价格与涨跌幅两种触发。开通时请把接收提醒的邮箱填在下方表单中，系统会自动带入爱发电订单，付款后无需人工操作。</p></div>
    <div class="faq"><b>Q:如何退订?</b><p>回复任意提醒邮件即可退订;或在本页删除对应规则。</p></div>
    <div class="faq"><b>Q:数据准确吗?</b><p>行情来源于上海黄金交易所公开数据与国际市场公开报价,每 30 分钟更新;提醒仅为信息通知,不构成投资建议。</p></div>
  </div>
</div>
  </section>'''


def page_alerts(data):
    """价格提醒独立页:金市异动第一时间知道（爱发电会员 + 邮件提醒）。"""
    head = head_html(
        "价格提醒 - 金市异动第一时间知道(邮件通知) - 金衡网",
        "金衡网价格提醒会员:覆盖 SGE 合约、国内期货、国际现货、股指与能源 40+ 品种,价格与涨跌幅双触发,每 30 分钟巡检,邮件送达。爱发电按月赞助,自动开通。",
        SITE + "alerts.html")
    body = f"""{promo_bar()}
{topbar_html(data)}
{ticker_html(data)}
{nav_html("alerts")}
{subnav_html("alerts")}
<div class="wrap"><div class="portal">{side_left("alerts")}<div class="portal-main">
{alerts_sections_html(data)}
</div>{side_right(data)}</div></div>
{footer_html()}
<script id="app-data" type="application/json">{json.dumps({"alert_mail": ALERT_MAIL}, ensure_ascii=False)}</script>
<script src="./ads.js"></script>
<script src="./common.js?v={TS}"></script>
<script src="./app.js?v={TS}"></script>
</body></html>"""
    return head + body

def page_history(data, hist):
    # 数据回填:KL.AU0(沪金主力约 250 根真实日线)+ KL.XAU(伦敦金)为基底,逐时累积覆盖最新几天
    _au_kl = (data.get("klines") or {}).get("AU0") or []
    _xau_kl = (data.get("klines") or {}).get("XAU") or []
    _au_base = {}
    for _k in _au_kl:
        _d = _k.get("d")
        if _d:
            _au_base[_d] = {"o": _k.get("o"), "h": _k.get("h"), "l": _k.get("l"), "c": _k.get("c")}
    _au_merged = dict(_au_base)
    _au_merged.update(hist.get("SGE:Au99.99") or {})
    _xau_base = {}
    for _k in _xau_kl:
        _d = _k.get("d")
        if _d:
            _xau_base[_d] = {"o": _k.get("o"), "h": _k.get("h"), "l": _k.get("l"), "c": _k.get("c")}
    _xau_merged = dict(_xau_base)
    _xau_merged.update(hist.get("INTL:XAU") or {})
    hist2 = dict(hist)
    hist2["SGE:Au99.99"] = _au_merged
    hist2["INTL:XAU"] = _xau_merged
    n_days = len(_au_merged)
    au_rows, _ = history_table_rows(hist2, "SGE:Au99.99", limit=90)
    if not n_days:
        au_rows = '<tr><td colspan="6">' + state_box('loading', '数据累积中', '明日起逐日展示') + '</td></tr>'
    hist_data = json.dumps({"au": _au_merged, "xau": _xau_merged},
                           ensure_ascii=False)
    empty_note = "" if n_days >= 2 else (
        '<div class="callout" style="background:var(--gold-soft);border-left:3px solid var(--gold-2);'
        'padding:14px 18px;margin:14px 0;border-radius:0 10px 10px 0">'
        '<p style="margin:0;color:var(--gold-ink);font-size:13px">历史数据自今日开始逐小时累积，'
        '蜡烛图将在积累 2 天后自动出现；表格每日新增一行，30 天后趋于完整。</p></div>')
    return f"""{head_html(
        "金价历史走势_黄金价格日线历史 | 金衡网",
        "上海黄金交易所沪金主力连续日线(约一年历史)+ Au99.99 逐时精确累积：每日开高低收与涨跌幅，日线蜡烛图，数据逐日自动累积。",
        SITE + "history.html")}
<body>
{promo_bar()}
{topbar_html(data)}
{ticker_html(data)}
{nav_html('data')}
{subnav_html('data')}
<div class="wrap"><div class="portal">{side_left('data')}<div class="portal-main">
  <div class="page-hero"><span class="eyebrow">HISTORICAL PRICES</span>
    <h1>金价历史走势</h1>
    <p>沪金主力连续合约日线(约一年)与 Au99.99 逐时精确累积。数据每小时自动累积，长期保存。</p></div>

  <div class="card">
    <div class="card-head"><h3>Au99.99 日线蜡烛图</h3>
      <div class="chip-row"><span class="badge">日 K · 自动累积</span><span class="chip">涨红 跌绿</span></div></div>
    {empty_note}
    <div class="chart-box tall"><canvas id="histChart"></canvas></div>
  </div>

  <div class="card" style="margin-top:16px">
    <div class="card-head"><h3>最近 90 个交易日</h3>
      <div class="chip-row"><span class="chip">单位 元/克</span></div></div>
    <table class="mega-table">
      <thead><tr><th>日期</th><th>开盘</th><th>最高</th><th>最低</th><th>收盘</th><th>涨跌幅</th></tr></thead>
      <tbody id="histBody">{au_rows}</tbody>
    </table>
    <div class="tfoot">日线由每小时抓取的行情聚合而成（当日首笔为开盘、持续更新高低与收盘）；非交易日不产生新行。本表仅供行情参考，不构成投资建议。</div>
  </div>

  {ad_slot()}
</div>{side_right(data)}</div></div>
{footer_html()}
<script id="hist-data" type="application/json">{hist_data}</script>
<script src="./vendor/chart.umd.min.js"></script>
<script src="./vendor/chartjs-chart-financial.umd.min.js"></script>
<script src="./ads.js"></script>
<script>
(function () {{
  "use strict";
  try {{
    var H = JSON.parse(document.getElementById("hist-data").textContent || "{{}}");
    var au = H.au || {{}};
    var days = Object.keys(au).sort();
    if (days.length < 2 || typeof Chart === "undefined") return;
    var candles = days.map(function (d) {{
      var x = au[d];
      return {{ x: d, o: x.o, h: x.h, l: x.l, c: x.c }};
    }});
    var el = document.getElementById("histChart");
    if (!el) return;
    new Chart(el, {{
      type: "candlestick",
      data: {{ labels: days, datasets: [{{ label: "沪金主力 AU0 日线", data: candles.map(function (c, i) {{
        return {{ x: i + 1, o: c.o, h: c.h, l: c.l, c: c.c }};
      }}),
        color: {{ up: "#d4380d", down: "#129b63", unchanged: "#8895a8" }} }}] }},
      options: {{
        responsive: true, maintainAspectRatio: false,
        plugins: {{ legend: {{ display: false }} }},
        scales: {{
          x: {{ type: "category", ticks: {{ color: "#77839a", font: {{ size: 10 }}, maxTicksLimit: 10 }}, grid: {{ display: false }} }},
          y: {{ ticks: {{ color: "#77839a", font: {{ size: 10 }} }}, grid: {{ color: "#eef0f3" }} }}
        }}
      }}
    }});
    if (document.documentElement.classList.contains("dark")) {{
      var cs = Chart.getChart("histChart");
      if (cs) {{
        cs.options.scales.y.grid.color = "#1b2433";
        cs.update();
      }}
    }}
  }} catch (e) {{ /* 历史数据缺失时静默 */ }}
}})();
</script>
</body>
</html>"""


# ---------------------------------------------------------------- 金融快讯
def _news_tag(t):
    """按关键词给快讯分类(用于过滤与标签)。"""
    import re as _re
    s = (t.get("title") or "") + (t.get("text") or "")
    if _re.search(r"黄金|白银|贵金属|金价|金饰|铂金|钯金|金条", s):
        return "贵金属"
    if _re.search(r"美联储|FOMC|利率|央行|货币政策|LPR|降准|降息|MLF|通胀|CPI|PPI|GDP", s, _re.I):
        return "宏观央行"
    if _re.search(r"原油|OPEC|油价|天然气|煤炭|能源|成品油", s, _re.I):
        return "能源"
    if _re.search(r"美元|汇率|人民币|日元|欧元|英镑|外汇|离岸", s):
        return "外汇"
    if _re.search(r"A股|港股|美股|沪指|创业板|指数|IPO|市值|股市|纳指|道琼|上市公司|财报", s):
        return "股市"
    return "综合"


def page_news(data):
    news = data.get("news") or []
    if news:
        top = news[0]
        top_title = top.get("title") or ""
        top_text = top.get("text") or ""
        if top_title and top_text.startswith(top_title):
            _rest = top_text[len(top_title):].strip()
            # 正文开头与标题重复时剔除标题。但若剔除后只剩标点+括号来源(如"。（彭博）")，
            # 说明正文就是标题本身——此时不显示正文行，避免出现孤立句号。
            # 逐字符过滤：括号及其内容、标点、空白全部视为非实质。
            _core, _depth = [], 0
            for _c in _rest:
                if _c in "（([":
                    _depth += 1
                    continue
                if _c in "）)]":
                    _depth = max(0, _depth - 1)
                    continue
                if _depth:
                    continue
                if _c in "。（）()[]【】,，、;；:：!！?？·… \t\n":
                    continue
                _core.append(_c)
            top_text = _rest if len(_core) >= 4 else ""
        tag0 = _news_tag(top)
        # 正文与标题重复时 top_text 为空，不输出 nh-text，避免孤立句号/空行。
        hero_text = '<div class="nh-text">' + esc(top_text) + '</div>' if top_text else ""
        hero = (
            '<div class="news-hero" data-cat="' + tag0 + '">'
            '<div class="nh-top"><span class="nl-tag t-' + tag0 + '">' + esc(tag0) + '</span>'
            '<span class="nh-time">◷ ' + esc(top.get("time")) + ' · ' + esc(top.get("source")) + '</span></div>'
            '<div class="nh-title">' + esc(top.get("title")) + '</div>'
            + hero_text +
            '<div class="nh-foot">快讯持续滚动更新,更多内容见下方时间轴 · 数据源:' + esc(top.get("source")) + '公开资讯流</div>'
            '</div>')
        items_html = ""
        for n in news[1:]:
            tg = _news_tag(n)
            items_html += (
                '<div class="nl-item" data-cat="' + tg + '">'
                '<div class="nl-time">' + esc((n.get("time") or "")[5:16]) + '</div>'
                '<div class="nl-dot"></div>'
                '<div class="nl-body">'
                '<div class="nl-head"><span class="nl-tag t-' + tg + '">' + esc(tg) + '</span>'
                '<span class="nl-title">' + esc(n.get("title")) + '</span></div>'
                '<div class="nl-text">' + esc(n.get("text")) + '</div>'
                '<div class="nl-meta">' + esc(n.get("source")) + '</div>'
                '</div></div>')
        if not items_html:
            items_html = state_box('empty', '暂无更多快讯', '快讯每 30 分钟更新，稍后刷新即可看到新内容')
    else:
        hero = state_box('loading', '快讯加载中', '正在获取最新财经资讯，请稍候')
        items_html = ""
    head = head_html(
        "财经快讯 - 7×24 实时金融快讯 - 金衡网",
        "7×24 小时实时财经快讯:覆盖贵金属、宏观央行、能源商品、外汇与全球股市,按分类筛选阅读,30 分钟随数据管道自动更新。",
        SITE + "news.html")
    body = f"""{promo_bar()}
{topbar_html(data)}
{ticker_html(data)}
{nav_html("news")}
{subnav_html("news")}
<div class="wrap"><div class="portal">{side_left("news")}<div class="portal-main">
<main>
  <h1 class="sr-only">金融快讯 · 7×24 实时资讯流</h1>
  <section class="section" id="live">
    <div class="mbox-h"><span class="mh-l">7×24 实时快讯</span>
      <div class="news-filter" id="newsFilter">
        <button class="fbtn on" data-cat="all">全部</button>
        <button class="fbtn" data-cat="贵金属">贵金属</button>
        <button class="fbtn" data-cat="宏观央行">宏观央行</button>
        <button class="fbtn" data-cat="能源">能源</button>
        <button class="fbtn" data-cat="外汇">外汇</button>
        <button class="fbtn" data-cat="股市">股市</button>
        <button class="fbtn" data-cat="综合">综合</button>
      </div></div>
    {hero}
    <div class="news-timeline">{items_html}</div>
    <div class="mbox-note"><b>资讯说明:</b>快讯由华尔街见闻公开资讯流聚合展示,版权归原发布方所有;分类标签由本站按关键词自动归档,仅供筛选阅读。内容不构成任何投资建议。</div>
  </section>
</main>
</div>{side_right(data)}</div></div>
{footer_html()}
<script id="app-data" type="application/json">{{}}</script>
<script src="./ads.js"></script>
<script src="./common.js?v={TS}"></script>
<script src="./app.js?v={TS}"></script>
<script>
(function(){{
  var f = document.getElementById("newsFilter");
  if (!f) return;
  f.addEventListener("click", function (e) {{
    var b = e.target.closest(".fbtn"); if (!b) return;
    f.querySelectorAll(".fbtn").forEach(function (x) {{ x.classList.remove("on"); }});
    b.classList.add("on");
    var cat = b.getAttribute("data-cat");
    document.querySelectorAll(".news-hero, .nl-item").forEach(function (it) {{
      it.style.display = (cat === "all" || it.getAttribute("data-cat") === cat) ? "" : "none";
    }});
  }});
}})();
</script>
</body></html>"""
    return head + body


# 2026 年 FOMC 议息日程（来源：美联储官网 fomccalendars.htm）
FOMC_2026 = [
    ("1月27-28日", "1月28日", False, "1月27-28日议息会议"),
    ("3月17-18日", "3月18日", True, "含经济预测与点阵图"),
    ("4月28-29日", "4月29日", False, "常规议息会议"),
    ("6月16-17日", "6月17日", True, "含经济预测与点阵图"),
    ("7月28-29日", "7月29日", False, "常规议息会议"),
    ("9月15-16日", "9月16日", True, "含经济预测与点阵图"),
    ("10月27-28日", "10月28日", False, "常规议息会议"),
    ("12月8-9日", "12月9日", True, "含经济预测与点阵图"),
]

# 近期重点经济事件(均经核实;时间为北京时间)
ECON_EVENTS = [
    ("2026-12-04 周五 21:30", "美国 11 月非农就业人口", "高", "约 +2.9 万(10月)", "美国劳工统计局每月首个周五公布,直接影响美联储政策预期"),
    ("2026-12-08-09 周二三", "美联储 FOMC 议息会议(12月)", "高", "3.75-4.00%(10月)", "12月 8-9 日召开,9 日 03:00 公布利率决议,含经济预测与点阵图"),
    ("2026-12-10 周四 21:30", "美国 11 月 CPI 同比", "高", "3.7%(10月)", "通胀核心指标,直接牵引利率预期与金价"),
    ("2026-12-17 周四", "欧洲央行利率决议", "中", "2.50%", "欧元区政策利率,影响美元指数与金价"),
    ("2026-12-18 周五", "日本央行利率决议", "中", "1.25%", "影响日元汇率与全球套息交易"),
    ("2027-01-22 周五", "日本央行利率决议", "中", "—", "2027 年首次议息"),
    ("2027-01-27-28 周三四", "美联储 FOMC 议息会议(2027年1月)", "高", "—", "2027 年首次议息,含经济预测"),

    ("每月首个周五 21:30", "美国失业率(与非农同发)", "高", "失业率 %", "就业健康度指标,联储双重使命之一"),
    ("每月 1 日前后 9:45/22:45", "财新制造业 PMI / 美国 ISM 制造业 PMI", "中", "荣枯线 50", "制造业景气先行指标,影响商品需求预期"),
    ("每月 10 日前后 21:30", "美国 PPI 生产者物价指数", "中", "环比/同比", "CPI 领先指标,反映上游通胀压力"),
    ("每周三 22:30", "美国 EIA 原油库存周报", "中", "库存变动(万桶)", "直接影响 WTI 与布伦特油价"),
    ("每月 15-17 日 10:00", "中国工业增加值 / 社零总额", "中", "同比增速", "中国实体需求核心数据,影响工业金属"),
    ("每月 20 日前后", "美国成屋销售 / 新屋开工", "中", "年化数量", "地产是美国周期敏感指标,关联联储政策"),
    ("每月末", "欧元区 CPI 初值", "中", "同比", "决定 ECB 路径,影响美元指数与金价"),
    ("每季度首月 21:30", "美国 GDP 增速", "高", "环比折年率", "决定货币政策大方向的核心数据"),
]

# 各国央行利率决议节奏(来源:各国央行官网公开日历)
CENTRAL_BANKS = [
    ("美联储 FED", "每年 8 次议息(1/3/4/6/7/9/10/12 月)", "3.75-4.00%", "2025-12-10 降 25bp"),
    ("欧洲央行 ECB", "每年约 8 次,通常 1/3/4/6/7/9/10/12 月", "2.50%", "2025-09-10 降 25bp"),
    ("日本央行 BOJ", "每年约 8 次,季度末含展望报告", "1.25%", "2026-09-18 加 25bp"),
    ("中国人民银行 PBOC", "每月 20 日公布 LPR;MLF/逆回购每日操作", "1 年 LPR 3.0%", "2025-05-20 调降"),
    ("英国央行 BOE", "每年 8 次议息", "3.75%", "2025-12-18 降 25bp"),
    ("瑞士央行 SNB", "每年 4 次季度议息", "0.00%", "2025-06 降至零利率"),
    ("加拿大央行 BOC", "每年 8 次固定议息日", "2.25%", "2025-07 降 25bp"),
    ("澳大利亚央行 RBA", "每年 8 次议息", "3.60%", "2025-08 降 25bp"),
    ("印度央行 RBI", "每年 6 次双月议息", "5.50%", "待更新"),
    ("韩国央行 BOK", "每年 8 次议息", "2.50%", "待更新"),
]


def page_calendar(data):
    events_html = "".join(
        f'<div class="cal-item imp-{"high" if imp=="高" else "mid" if imp=="中" else "low"}">'
        f'<div class="ci-date">◷ {esc(date)}</div>'
        f'<div class="ci-name">{esc(name)}</div>'
        f'<div class="ci-meta">前值 / 现值：{esc(prev)}<br>{esc(desc)}</div>'
        f'<span class="ci-imp">{"★ 高重要性" if imp=="高" else "◆ 中重要性" if imp=="中" else "◇ 低重要性"}</span>'
        f'</div>'
        for date, name, imp, prev, desc in ECON_EVENTS)

    fomc_rows = "".join(
        f'<tr><td><strong>{esc(meet)}</strong></td><td>{esc(dec)}</td>'
        f'<td class="{"star" if star else ""}">{"★ 是" if star else "—"}</td><td>{esc(note)}</td></tr>'
        for meet, dec, star, note in FOMC_2026)

    cb_rows = "".join(
        f'<tr><td><strong>{esc(name)}</strong></td><td>{esc(freq)}</td>'
        f'<td>{esc(rate)}</td><td>{esc(last)}</td></tr>'
        for name, freq, rate, last in CENTRAL_BANKS)

    head = head_html(
        "财经日历 - 美联储议息/非农/CPI 时间表 - 金衡网",
        "2026-2027 年重要财经事件日历：美联储 FOMC 八次议息日程、美国非农与 CPI 公布时间、各国央行利率决议节奏。日期来源为官方公开日程。",
        SITE + "calendar.html")
    body = f"""{promo_bar()}
{topbar_html(data)}
{ticker_html(data)}
{nav_html("calendar")}
{subnav_html("calendar")}
<div class="wrap"><div class="portal">{side_left('calendar')}<div class="portal-main">
  <section class="section" id="events">
    <div class="section-head">
      <div><div class="lbl">CALENDAR · 财经日历</div><h1>重要经济事件日历</h1>
        <p>与金价直接相关的核心事件：非农、CPI、美联储议息、各国央行决议。时间为北京时间。</p></div>
      <div class="side">日期来源：官方公开日程</div>
    </div>
    <div class="cal-grid">{events_html}</div>
    <div class="note-strip" style="margin-top:18px">
      <div class="ni">◈</div>
      <div class="nt"><strong>日历说明</strong>
        <span>非农每月首个周五 21:30（夏令时 20:30）、CPI 每月月中前后公布；具体日期以美国劳工统计局当月公告为准。FOMC 日程来自美联储官网公开议程。</span></div>
    </div>
  </section>

  <section class="section" id="fomc">
    <div class="section-head">
      <div><div class="lbl">FEDERAL RESERVE</div><h2>2026 年 FOMC 议息日程</h2>
        <p>美联储每年召开 8 次议息会议；标注「★」的会议发布经济预测摘要（SEP）与点阵图，通常引发更大波动。</p></div>
      <div class="side">来源：federalreserve.gov</div>
    </div>
    <div class="card">
      <div class="card-head"><h3>2026 年议息会议</h3>
        <div class="chip-row"><span class="chip">8 次会议</span><span class="badge">4 次含点阵图</span></div></div>
      <table class="fomc-table">
        <thead><tr><th>会期</th><th>决议公布日</th><th>点阵图 / SEP</th><th>备注</th></tr></thead>
        <tbody>{fomc_rows}</tbody>
      </table>
      <div class="phys-note" style="margin-top:14px"><b>决议发布时间：</b>美联储在会期第二日美东时间 14:00 发布声明（北京时间次日凌晨 02:00 / 夏令时 03:00），主席新闻会 30 分钟后召开。纪要于会后第三周公布。</div>
    <div class="charts" style="margin-top:18px">
      <div class="card">
        <div class="card-head"><h3>如何解读 FOMC 会议</h3><span class="chip">看门道</span></div>
        <table class="mega-table">
          <thead><tr><th>看点</th><th>说明</th><th>对金价影响</th></tr></thead>
          <tbody>
            <tr><td class="lbl">利率决议</td><td>加/降/维持 25bp 变动与利率区间</td><td>降息利多,加息利空</td></tr>
            <tr><td class="lbl">点阵图 SEP</td><td>19 位委员对未来利率预测的散点,中位数=利率终点预期</td><td>点阵上移=更鹰派=利空金价</td></tr>
            <tr><td class="lbl">声明措辞</td><td>对比上次声明变化(如"通胀取得进展"→"通胀停滞")</td><td>转鹰承压,转鸽反弹</td></tr>
            <tr><td class="lbl">鲍威尔记者会</td><td>会后 30 分钟问答,"数据依赖"等关键表态</td><td>短线最大波动来源</td></tr>
            <tr><td class="lbl">经济预测摘要</td><td>GDP/失业率/PCE 通胀预测更新</td><td>GDP 下调+通胀上调=滞胀信号,利多金价</td></tr>
          </tbody>
        </table>
        <div class="hint">议息日常伴随金价异动,可留意当日行情波动。</div>
      </div>
    </div>
    </div>
  </section>

  <section class="section" id="cb">
    <div class="section-head">
      <div><div class="lbl">CENTRAL BANKS</div><h2>各国央行利率决议节奏</h2>
        <p>主要央行的议息频率、当前利率与最近一次变动（截至 2026 年 11 月）。</p></div>
    </div>
    <div class="card">
      <table class="fomc-table">
        <thead><tr><th>央行</th><th>议息节奏</th><th>当前利率</th><th>最近一次变动</th></tr></thead>
        <tbody>{cb_rows}</tbody>
      </table>

    <div class="charts" style="margin-top:18px">
      <div class="card">
        <div class="card-head"><h3>央行利率如何影响金价</h3><span class="chip">传导机制</span></div>
        <table class="mega-table">
          <thead><tr><th>政策动作</th><th>对金价的影响</th><th>传导逻辑</th></tr></thead>
          <tbody>
            <tr><td class="lbl">降息</td><td class="num up">利多金价</td><td>持有黄金的机会成本(放弃的利息)下降,资金流向黄金等无息资产</td></tr>
            <tr><td class="lbl">加息</td><td class="num down">利空金价</td><td>利率上升,债券/存款收益更有吸引力,黄金吸引力下降</td></tr>
            <tr><td class="lbl">量化宽松 QE</td><td class="num up">利多金价</td><td>货币供应增加,货币贬值预期推动避险买盘</td></tr>
            <tr><td class="lbl">缩表 QT</td><td class="num down">偏空</td><td>回收流动性,美元走强压制金价</td></tr>
            <tr><td class="lbl">实际利率 = 名义利率 − 通胀</td><td class="num">核心变量</td><td>实际利率为负时(通胀高于利率)金价最强——这是过去数年金价牛市的底层逻辑</td></tr>
          </tbody>
        </table>
        <div class="hint">央行议息当日金价波动往往放大;点阵图与声明措辞的变化常比利率本身更重要。</div>
      </div>
      <div class="card">
        <div class="card-head"><h3>主要央行的政策工具速查</h3><span class="chip">进阶知识</span></div>
        <table class="mega-table">
          <thead><tr><th>央行</th><th>核心利率工具</th><th>其他常用工具</th></tr></thead>
          <tbody>
            <tr><td class="lbl">美联储 FED</td><td>联邦基金利率目标区间</td><td>公开市场操作、QE/QT 资产购买、贴现窗口、SRF 回购便利</td></tr>
            <tr><td class="lbl">欧洲央行 ECB</td><td>三大关键利率(主要再融资 MRO/存款便利/边际贷款)</td><td>APP/PEPP 资产购买、TLTRO 长期再融资</td></tr>
            <tr><td class="lbl">中国人民银行 PBOC</td><td>LPR 贷款市场报价利率、MLF 中期借贷便利</td><td>逆回购(每日)、降准、结构性货币政策工具、PSL</td></tr>
            <tr><td class="lbl">日本央行 BOJ</td><td>无担保隔夜拆借利率</td><td>收益率曲线控制 YCC(已调整)、JGB 国债购买</td></tr>
            <tr><td class="lbl">英国央行 BOE</td><td>Bank Rate 银行利率</td><td>资产购买 APF、主动出售 gilt 英债</td></tr>
          </tbody>
        </table>
        <div class="hint">PBOC 的货币政策框架以数量型+价格型工具并用为主;理解 MLF→LPR 传导是看懂中国利率的关键。</div>
      </div>
    </div>
    </div>
  </section>
</div>{side_right(data)}</div></div>
{footer_html()}
<script id="app-data" type="application/json">{json.dumps({}, ensure_ascii=False)}</script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
<script src="./ads.js"></script>
<script src="./common.js?v={TS}"></script>
<script src="./app.js?v={TS}"></script>
</body></html>"""
    return head + body


# ---------------------------------------------------------------- 投资学院
ACAD_ARTICLES = [
    {"cat": "基础入门", "no": "01", "h": "一克黄金多少钱？金价单位与换算速查",
     "p": ["国内黄金以「元/克」计价，国际黄金以「美元/盎司」计价。1 金衡盎司 = 31.1034768 克。",
           "换算公式：人民币金价 = 美元金价 × 美元兑人民币 ÷ 31.1035。本站的「工具计算」板块可实时换算。"]},
    {"cat": "基础入门", "no": "02", "h": "Au99.99 是什么？SGE 常见合约一览",
     "p": ["Au99.99 指含金量 99.99% 的黄金现货合约，是上海黄金交易所最活跃的现货品种。",
           "Au99.95（99.95%）、Au100g（100 克小金条）、Au(T+D) 延期交收、Ag99.99 白银、Pt99.95 铂金、Pd99.95 钯金。"]},
    {"cat": "基础入门", "no": "03", "h": "国际金价与国内金价为何不一样？",
     "p": ["国际金价以美元/盎司计价，国内金价以人民币/克计价。两者折算后的价差叫「国内溢价」。",
           "溢价为正，说明境内金比国际贵，常见于实物需求旺、进口配额紧；为负称贴水。"]},
    {"cat": "实物黄金", "no": "04", "h": "基础金价和金店价格差在哪里？",
     "p": ["基础金价是 SGE Au99.99 现货报价，是投资金条、积存金与首饰定价的锚点。",
           "金店价格 = 基础金价 + 工费 + 品牌溢价。投资金条约 +8~15 元/克，足金首饰常 +60~120 元/克，3D/古法金更高。"]},
    {"cat": "实物黄金", "no": "05", "h": "黄金首饰怎么回收？回购折价怎么算？",
     "p": ["金店/机构回购实物金时，通常低于基础金价 4~8 元/克。回收按克重计，与你买时的工费无关。",
           "买入到卖出之间必须跨越的折价 + 工费，就是实物金的交易成本。"]},
    {"cat": "实物黄金", "no": "06", "h": "3D 硬金、古法金、K 金怎么选？",
     "p": ["3D 硬金是电铸工艺足金，硬度高、造型立体，按「一口价」卖、克单价远高于基础金价。",
           "K 金是黄金合金，18K≈75% 含金量，硬度高适合镶嵌。回收时都按克重 × 含金量计算。"]},
    {"cat": "投资工具", "no": "07", "h": "黄金 ETF vs 实物金 vs 积存金，怎么选？",
     "p": ["黄金 ETF（如 518880）在证券账户买卖，门槛低、流动性好，跟踪金价。",
           "积存金适合定投，可提实物；实物金条适合长期持有，但有工费与回购折价。"]},
    {"cat": "投资工具", "no": "08", "h": "Au(T+D) 延期合约：杠杆、递延费与风险",
     "p": ["Au(T+D) 是保证金交易（约 8~12 倍杠杆），可多空双向，日内交易活跃。",
           "递延费是多空失衡时一方每日向另一方支付的费用，方向每日可能切换，长期持仓不可忽视。"]},
    {"cat": "宏观分析", "no": "10", "h": "美联储利率如何影响金价？",
     "p": ["利率上升 → 持有黄金的机会成本上升 → 金价承压；利率下降 → 金价获支撑。",
           "实际利率（名义利率 − 通胀）是金价的长期锚：实际利率下行，金价上行。"]},
    {"cat": "宏观分析", "no": "11", "h": "非农、CPI 与金价：交易日历怎么看？",
     "p": ["非农（每月首个周五）与 CPI（每月月中）是美联储决策的核心输入，公布瞬间金价常剧烈波动。",
           "本站「财经日历」板块提供 2026-2027 年完整 FOMC 日程与非农/CPI 时间表。"]},
    {"cat": "宏观分析", "no": "12", "h": "人民币汇率：在岸、离岸与中间价的区别",
     "p": ["中间价由央行每日公布；在岸（CNY）在境内市场波动 ±2%；离岸（CNH）在境外市场自由波动。",
           "人民币贬值时，即使国际金价横盘，以人民币计价的国内金价也会走高——这也是本站同时展示汇率与国内溢价的原因。"]},
    {"cat": "数据指标", "no": "13", "h": "金银比、金油比、金铂比：从比值看相对价值",
     "p": ["金银比 = 金价 ÷ 银价，历史区间约 40~90，比值极高时白银可能补涨。",
           "金油比 = 金价 ÷ 油价，反映避险需求强弱；金铂比类似，用于观察贵金属内部分化。"]},
    {"cat": "数据指标", "no": "14", "h": "国内溢价指标：从溢价看实物需求",
     "p": ["溢价 =（SGE 价 − 国际折算价）÷ 国际折算价 × 100%。",
           "溢价持续为正且扩大，往往对应国内实物需求旺、进口配额紧；溢价转负则可能预示需求走弱。"]},
    {"cat": "数据指标", "no": "15", "h": "通胀保值：黄金是抗通胀资产吗？",
     "p": ["长期看，黄金对恶性通胀有保值作用；但温和通胀时期，实际利率若上升，金价也会承压。",
           "黄金的「抗通胀」属性主要体现在长期（10 年以上）维度，短期波动大，不能简单等同于通胀保值工具。"]},
    {"cat": "风险教育", "no": "16", "h": "杠杆交易的风险：为什么 T+D 容易爆仓",
     "p": ["杠杆放大收益的同时放大亏损。8 倍杠杆下，金价反向波动 12% 即可亏损全部保证金。",
           "控制仓位、设置止损、避免满仓，是杠杆交易的基本纪律。"]},
    {"cat": "风险教育", "no": "17", "h": "警惕「金店回购陷阱」与高溢价销售",
     "p": ["部分「一口价」金饰的克单价远高于基础金价，回收时却按克重计算，价差可达 200+ 元/克。",
           "买前先算克单价，对比基础金价；投资需求优先选按克计价的金条。"]},
    {"cat": "风险教育", "no": "18", "h": "常见黄金投资误区",
     "p": ["误区一：金价只涨不跌——黄金波动率不低，短期回撤 10%+ 常见。",
           "误区二：首饰=投资——首饰含工费，回收折价大，不是好的投资载体。",
           "误区三：看涨就加杠杆——杠杆是工具不是策略，仓位管理才是。"]},
]


def page_academy(data):
    cats = sorted(set(a["cat"] for a in ACAD_ARTICLES))
    cards = "".join(
        f'<article class="acad-card" data-cat="{esc(a["cat"])}">'
        f'<span class="a-tag">{esc(a["cat"])}</span>'
        f'<h3>{esc(a["h"])}</h3>'
        f'<p>{" ".join(esc(x) for x in a["p"])}</p>'
        f'<div class="a-no">GUIDE {esc(a["no"])}</div></article>'
        for a in ACAD_ARTICLES)
    cat_html = "".join(
        f'<button class="acad-cat{"" if i else " sel"}" data-cat="{esc(c)}">{esc(c)}</button>'
        for i, c in enumerate(cats))
    glossary_html = "".join(
        f'<div class="gloss"><h4>{esc(g["t"])}</h4><p>{esc(g["d"])}</p></div>'
        for g in GLOSSARY)
    faq_html = "".join(
        f'<details><summary>{esc(f["q"])}</summary><div class="ans">{esc(f["a"])}</div></details>'
        for f in FAQ)
    head = head_html(
        "投资学院 - 黄金投资入门到进阶 - 金衡网",
        "黄金投资学院：18 篇系统科普（基础入门、实物黄金、投资工具、宏观分析、数据指标、风险教育）+ 15 条术语速查 + 常见问题。",
        SITE + "academy.html")
    body = f"""{promo_bar()}
{topbar_html(data)}
{ticker_html(data)}
{nav_html("academy")}
{subnav_html("academy")}
<div class="wrap"><div class="portal">{side_left('academy')}<div class="portal-main">
  <section class="section" id="articles">
    <div class="section-head">
      <div><div class="lbl">ACADEMY · 投资学院</div><h1>黄金投资系统学习</h1>
        <p>从「一克黄金多少钱」到「美联储利率如何影响金价」，18 篇科普按六大主题分类，零基础也能看懂。</p></div>
      <div class="side">18 篇 · 6 大主题</div>
    </div>
    <div class="acad-cats" id="acadCats">{cat_html}
      <button class="acad-cat sel" data-cat="all">全部</button></div>
    <div class="rel-grid" id="acadGrid" style="grid-template-columns:repeat(3,minmax(0,1fr))">{cards}</div>
    <div class="note-strip" style="margin-top:20px">
      <div class="ni">◈</div>
      <div class="nt"><strong>内容定位</strong>
        <span>全部文章为投资知识科普，不构成任何投资建议。投资有风险，决策需独立判断。</span></div>
    </div>
  </section>

  <section class="section" id="glossary">
    <div class="section-head">
      <div><div class="lbl">GLOSSARY · 术语表</div><h2>黄金 / 贵金属术语速查</h2>
        <p>15 个高频术语，读懂行情表与实物金价背后的口径差异。</p></div>
    </div>
    <div class="glossary">{glossary_html}</div>
  </section>

  <section class="section" id="faq">
    <div class="section-head">
      <div><div class="lbl">FAQ · 常见问题</div><h2>投资常见疑问</h2></div>
    </div>
    <div class="card"><div class="faq-list">{faq_html}</div></div>
  </section>
</div>{side_right(data)}</div></div>
{footer_html()}
<script id="app-data" type="application/json">{json.dumps({}, ensure_ascii=False)}</script>
<script src="./ads.js"></script>
<script src="./common.js?v={TS}"></script>
<script>
(function(){{
  var cats=document.getElementById('acadCats');
  if(!cats)return;
  cats.addEventListener('click',function(e){{
    var b=e.target.closest('.acad-cat'); if(!b)return;
    cats.querySelectorAll('.acad-cat').forEach(function(x){{x.classList.remove('sel')}});
    b.classList.add('sel');
    var c=b.getAttribute('data-cat');
    document.querySelectorAll('#acadGrid .acad-card').forEach(function(card){{
      card.style.display=(c==='all'||card.getAttribute('data-cat')===c)?'':'none';
    }});
  }});
}})();
</script>
</body></html>"""
    return head + body


# ---------------------------------------------------------------- 数据中心
def page_data(data, hist):
    intl = data.get("intl") or {}
    mets = intl.get("metals") or {}
    gold = mets.get("gold") or {}
    silver = mets.get("silver") or {}
    plat = mets.get("platinum") or {}
    pall = mets.get("palladium") or {}
    oil = data.get("oil") or {}
    fx = data.get("fx") or []

    # 历史走势图（静态 SVG,本页锚点 #trend,供二级导航"历史走势"滚动定位）
    trend_chart_svg = trend_svg(data, "AU0", limit=90)

    # 衍生指标
    def ratio(a, b, unit=""):
        try:
            if a and b and float(b) != 0:
                return f"{float(a)/float(b):,.2f}{unit}"
        except Exception:
            pass
        return "—"

    gold_last = gold.get("sge")
    silver_last = silver.get("sge")
    plat_last = plat.get("sge")
    brent_last = (oil.get("brent") or {}).get("last")
    xau_usd = intl.get("xau_usd")
    usd_cny = intl.get("usd_cny")

    gold_silver = ratio(gold_last, (silver_last or 0) / 1000 if silver_last else None)  # 元/克 vs 元/克
    gold_oil = ratio(gold_last, brent_last)
    gold_plat = ratio(gold_last, plat_last)

    ind_cards = (
        f'<div class="ind-card"><div class="ik">金银比 (Au/Ag)</div><div class="iv">{gold_silver}</div><div class="iu">金价 ÷ 银价（克口径）</div></div>'
        f'<div class="ind-card"><div class="ik">金油比 (Au/Brent)</div><div class="iv">{gold_oil}</div><div class="iu">元/克 ÷ 美元/桶</div></div>'
        f'<div class="ind-card"><div class="ik">金铂比 (Au/Pt)</div><div class="iv">{gold_plat}</div><div class="iu">金价 ÷ 铂金价</div></div>'
        f'<div class="ind-card"><div class="ik">美元兑人民币</div><div class="iv">{fmt(usd_cny, 4)}</div><div class="iu">实时汇率</div></div>'
        f'<div class="ind-card"><div class="ik">国际金价 (XAU)</div><div class="iv">{fmt(xau_usd)}</div><div class="iu">美元/盎司</div></div>'
        f'<div class="ind-card"><div class="ik">黄金国内溢价</div><div class="iv {"up" if (gold.get("premium_pct") or 0) >= 0 else "down"}">{fmt(gold.get("premium_pct"))}%</div><div class="iu">SGE vs 国际折算</div></div>'
        f'<div class="ind-card"><div class="ik">白银国内溢价</div><div class="iv {"up" if (silver.get("premium_pct") or 0) >= 0 else "down"}">{fmt(silver.get("premium_pct"))}%</div><div class="iu">Ag99.99 vs 国际折算</div></div>'
        f'<div class="ind-card"><div class="ik">钯金国际价</div><div class="iv">{fmt(pall.get("intl_usd"))}</div><div class="iu">美元/盎司</div></div>'
    )

    # 汇率表（完整）
    fx_rows_html = "".join(
        f'<tr><td class="lbl">{esc(r.get("name"))}</td><td class="sym">{esc(r.get("code"))}</td>'
        f'<td class="num strong">{fmt(r.get("cny"), 4)}</td>'
        f'<td class="num">{fmt(r.get("per_cny"), 4)}</td></tr>'
        for r in fx)

    # 溢价明细
    prem_rows = ""
    for key, label in (("gold", "黄金 Au99.99"), ("silver", "白银 Ag99.99"),
                       ("platinum", "铂金 Pt99.95"), ("palladium", "钯金 Pd99.95")):
        x = mets.get(key) or {}
        if x.get("sge") is None and x.get("premium_pct") is None:
            continue
        cls = "up" if (x.get("premium_pct") or 0) >= 0 else "down"
        prem_rows += (
            f'<tr><td class="lbl">{label}</td><td class="num">{fmt(x.get("sge"))} <span class="unit">{esc(x.get("unit"))}</span></td>'
            f'<td class="num">{fmt(x.get("intl_cny"))}</td>'
            f'<td><span class="chg {cls}">{fmt(x.get("premium_pct"))}%</span></td>'
            f'<td class="unit">{esc(x.get("intl_symbol"))}</td></tr>')

    # 历史数据（Au99.99 最近 15 天）
    au_hist = hist.get("SGE:Au99.99") or {}
    hist_rows, _hist_n = history_table_rows(hist, "SGE:Au99.99", limit=15)

    head = head_html(
        "数据中心 - 金银比/国内溢价/汇率/历史走势 - 金衡网",
        "贵金属数据中心：金银比、金油比、金铂比等关键指标看板，国内溢价明细，11 币种汇率表，Au99.99 历史日线数据。",
        SITE + "data.html")
    body = f"""{promo_bar()}
{topbar_html(data)}
{ticker_html(data)}
{nav_html("data")}
{subnav_html("data")}
<div class="wrap"><div class="portal">{side_left('data')}<div class="portal-main">
  <section class="section" id="indicators">
    <div class="section-head">
      <div><div class="lbl">DATA CENTER · 数据中心</div><h1>关键指标看板</h1>
        <p>金银比、金油比、溢价与汇率——一屏看懂贵金属的相对价值与境内外价差。随数据管道每 30 分钟更新。</p></div>
      <div class="side">数据生成：{esc(data.get("generated_at") or "—")}</div>
    </div>
    <div class="ind-grid">{ind_cards}</div>
  </section>

  <section class="section" id="premium">
    <div class="section-head">
      <div><div class="lbl">PREMIUM</div><h2>多品种国内溢价明细</h2>
        <p>境内 SGE 报价 vs 国际现货折算（国际金价 × 汇率 ÷ 31.1035）。为正=境内贵，为负=贴水。</p></div>
    </div>
    <div class="card">
      <table>
        <thead><tr><th>品种</th><th>境内报价</th><th>国际折算</th><th>国内溢价</th><th>口径</th></tr></thead>
        <tbody>{prem_rows}</tbody>
      </table>
    </div>
  </section>

  <section class="section" id="fx">
    <div class="section-head">
      <div><div class="lbl">FOREX</div><h2>汇率一览（11 币种）</h2>
        <p>美元、欧元、日元、英镑等主流币种兑人民币，以及人民币兑各币种。</p></div>
    </div>
    <div class="card">
      <table>
        <thead><tr><th>币种</th><th>代码</th><th>兑人民币</th><th>人民币兑</th></tr></thead>
        <tbody>{fx_rows_html}</tbody>
      </table>
    </div>
  </section>

  <section class="section" id="trend">
    <div class="section-head">
      <div><div class="lbl">TREND · 历史走势</div><h2>沪金主力收盘价走势</h2>
        <p>近 90 个交易日收盘价走势，数据来自上海黄金交易所沪金主力连续合约，涨红跌绿。</p></div>
      <div class="side"><a class="btn ghost" href="./history.html">看完整 K 线图 →</a></div>
    </div>
    <div class="card">
      {trend_chart_svg}
      <div class="tfoot">走势由每轮抓取的真实日线收盘价绘制；完整蜡烛图见独立历史页。仅供参考，不构成投资建议。</div>
    </div>
  </section>

  <section class="section" id="history">
    <div class="section-head">
      <div><div class="lbl">HISTORY</div><h2>沪金主力日线(近 90 日)</h2>
        <p>约一年真实日线(沪金主力连续)与 Au99.99 逐时精确累积合并;随站点运行继续累积。</p></div>
      <div class="side"><a class="btn ghost" href="./history.html">看完整走势图 →</a></div>
    </div>
    <div class="card">
      <div class="card-head" style="margin-bottom:10px"><div><h3 style="font-size:14px">数据表</h3></div><div class="chip-row"><button class="btn mini" id="csvHist" type="button">⬇ 导出 CSV</button></div></div>
      <table id="histTable">
        <thead><tr><th>日期</th><th>开盘</th><th>最高</th><th>最低</th><th>收盘</th><th>涨跌幅</th></tr></thead>
        <tbody>{hist_rows}</tbody>
      </table>
    </div>
  </section>
</div>{side_right(data)}</div></div>
{footer_html()}
<script id="app-data" type="application/json">{json.dumps({}, ensure_ascii=False)}</script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
<script src="./ads.js"></script>
<script src="./common.js?v={TS}"></script>
<script src="./app.js?v={TS}"></script>
</body></html>"""
    return head + body


# ---------------------------------------------------------------- 入口


def apply_static_compliance():
    """备案期间:静态广告文件与 app.js 运行时文案改中性版;开关关闭时从备份原样还原。"""
    bdir = os.path.join(HERE, "_compliance_backup")
    if not os.path.isdir(bdir):
        return
    def _read_backup(name):
        with open(os.path.join(bdir, name), "r", encoding="utf-8") as f:
            return f.read()
    def _write(name, text):
        with open(os.path.join(DOCS, name), "w", encoding="utf-8") as f:
            f.write(text)
    if not COMPLIANCE_MODE:
        for name in ("ads.txt", "ads.js", "app.js"):
            try:
                _write(name, _read_backup(name))
            except OSError:
                pass
        return
    _write("ads.txt", "# 备案期间暂不投放第三方广告\n")
    _write("ads.js", "/* 备案期间:第三方广告脚本与广告位暂停 */\n")
    app = _read_backup("app.js")
    pairs = [
        ('暂无本地规则;提交订阅后此处展示,可随时删除。', '暂无本地规则;保存后此处展示,可随时删除。'),
        ("'邮件订阅通道即将开放。'", "'邮件提醒通道整理中,请稍后再试。'"),
        ("'已保存涨跌幅规则(本地)。请先在下方填写接收邮箱，再<a href=\"' + AFDIAN_LINK + '\" data-afdian=\"1\" target=\"_blank\" rel=\"noopener\" style=\"color:var(--gold-2)\">开通会员</a>，邮箱会自动带入订单，付款后自动生效。'",
         "'已保存涨跌幅规则(本地)。该类型目前处于内测阶段,引擎暂按价格提醒处理。'"),
        ("'已保存规则(本地)。请点击发送完成订阅，并在爱发电开通会员；开通自动生效后触发时 30 分钟内邮件送达。'",
         "'已保存规则(本地)。已唤起邮件客户端,请点击发送完成登记;触发时 30 分钟内自动送达。'"),
        (r'"订阅类型:邮件价格提醒\n品种("', r'"登记类型:邮件价格提醒\n品种("'),
        ('"【金衡网】邮件提醒订阅 - "', '"【金衡网】邮件提醒登记 - "'),
        ('ms.textContent = "提交订阅"', 'ms.textContent = "保存提醒"'),
    ]
    for a, b in pairs:
        app = app.replace(a, b)
    _write("app.js", app)


def inject_global_a11y():
    """HIG 无障碍后处理：skip link、主内容 id、裸 input 的 aria-label。
    放在生成流程末尾统一执行，避免逐模板修改遗漏。幂等：重复运行不会叠加。"""
    import re as _re
    skip = ('<a class="skip-link" href="#main">跳转到主要内容</a>')
    # 工具计算区数字输入框的无障碍名称（这些 input 仅有可见文字标签，读屏无法关联）
    _input_labels = {
        "fcAmt": "折算金额", "asBar": "金条克重", "asRec": "回收折价每克", "asJew": "首饰工费每克",
        "as3d": "3D硬金工费", "asAcc": "账户金点差百分比", "ocUsd": "国际金价美元每盎司",
        "ocFx": "美元兑人民币汇率", "t2usd": "国际银价美元每盎司", "t2fx": "美元兑人民币汇率",
        "t3g": "黄金克重", "t3b": "买入价每克", "t3s": "卖出价每克",
        "t4g": "黄金克重", "t4b": "买入价每克", "t4n": "手续费每克", "simG": "模拟交易克重",
        "t1g": "黄金克重", "t1o": "国内溢价百分比",
    }
    import glob as _glob
    for path in _glob.glob(os.path.join(DOCS, "*.html")):
        try:
            with open(path, "r", encoding="utf-8") as f:
                html = f.read()
            orig = html
            # 有显式 body 标签就注入其后；无 body 标签的模板(quote/channel)注入到首个 wrap 前
            if 'class="skip-link"' not in html:
                if "<body>" in html:
                    html = html.replace("<body>", "<body>\n" + skip, 1)
                elif "</head>" in html:
                    html = html.replace("</head>", "</head>\n" + skip, 1)
            if 'id="main"' not in html:
                if "<main>" in html:
                    html = html.replace("<main>", '<main id="main">', 1)
                elif '<div class="portal-main">' in html:
                    html = html.replace('<div class="portal-main">',
                                        '<div class="portal-main" id="main">', 1)
                elif '<div class="portal">' in html:
                    html = html.replace('<div class="portal">',
                                        '<div class="portal" id="main">', 1)
            # 给裸 input 补 aria-label（仅补没有 aria/placeholder 的）
            for _iid, _label in _input_labels.items():
                html = _re.sub(
                    r'(<input\b[^>]*\bid="' + _re.escape(_iid) + r'"[^>]*?)(/?>)',
                    lambda m: (m.group(1) if 'aria-label' in m.group(1)
                               else m.group(1) + ' aria-label="' + _label + '"') + m.group(2),
                    html)
            if html != orig:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(html)
        except OSError:
            pass



def inject_data_freshness_labels(data):
    # HIG 数据时间标签：按时效分层(实时/每日/T+1)在板块标题旁标注更新时刻。
    # 构建期一处后处理覆盖全站；幂等：先清除旧徽章再重新注入。
    # 静态资料板块(企业名录/术语表/FAQ/关于/同类品种等)不标注，避免误导。
    import re as _re
    import glob as _glob

    gen = str(data.get("generated_at") or "")
    _m = _re.search(r"(\d{2}:\d{2})", gen)
    live_hm = _m.group(1) if _m else "--:--"

    def _iso(s):
        s = str(s or "")
        m = _re.search(r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})", s)
        if m:
            return "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3)))
        return s[:10] if len(s) >= 10 else "—"

    daily_date = _iso((data.get("daily_report") or {}).get("date"))
    brand_date = _iso((data.get("brands_real") or {}).get("date"))
    klines = (data.get("klines") or {}).get("AU0") or []
    kline_date = _iso(klines[-1].get("d")) if klines else "—"

    # 实时：随数据管道 30 分钟抓取的行情类板块
    live_ids = {
        "quotes", "physical", "oil", "futures", "intl", "indices", "fx",
        "heat", "premium", "charts", "tools", "sim",
        "indicators", "qchart", "chList", "fxtool",
    }
    # 每日：品牌挂牌价 / AI 日报
    daily_ids = {"brandPrice", "dailyReport"}
    # T+1：交易日收盘后更新的日线数据
    t1_ids = {"trend", "history"}

    def badge(sid):
        if sid in t1_ids:
            return ('<span class="fresh-tag fresh-t1" title="日线数据按交易日收盘后更新">'
                    '日线 T+1 · 最新 ' + kline_date + '</span>')
        if sid in daily_ids:
            d = brand_date if sid == "brandPrice" else daily_date
            return ('<span class="fresh-tag fresh-daily" title="每日随数据管道更新">'
                    '每日更新 · ' + d + '</span>')
        return ('<span class="fresh-tag fresh-live" title="数据生成 ' + gen + '">'
                '更新于 ' + live_hm + ' · 实时</span>')

    clearing = _re.compile(r'<span class="fresh-tag[^>]*>.*?</span>', _re.S)
    sec_re = _re.compile(r'(<section\b[^>]*\bid="([^"]+)"[^>]*>)(.*?)(</section>)', _re.S)
    total = 0

    for path in _glob.glob(os.path.join(DOCS, "*.html")):
        try:
            with open(path, "r", encoding="utf-8") as f:
                html = f.read()
        except OSError:
            continue
        orig = html
        html = clearing.sub("", html)

        def _sec(m):
            nonlocal total
            sid, body = m.group(2), m.group(3)
            if sid in live_ids or sid in daily_ids or sid in t1_ids:
                hi = body.find('class="section-head"')
                if hi >= 0:
                    frag = body[hi:hi + 700]
                    # 已有"数据更新/数据生成"标注的板块不重复注入(如频道页)
                    if ("数据更新:" in frag) or ("数据生成：" in frag):
                        return m.group(0)
                    hm = _re.search(r'</h[12]>', body[hi:hi + 900])
                    if hm:
                        at = hi + hm.start()
                        total += 1
                        return m.group(1) + body[:at] + badge(sid) + body[at:] + m.group(4)
            return m.group(0)

        html = sec_re.sub(_sec, html)

        # 快讯页：标题栏为 .mbox-h，没有 section-head，单独注入
        if os.path.basename(path) == "news.html":
            mh = _re.search(r'(<div class="mbox-h">\s*<span class="mh-l">[^<]*</span>)', html)
            if mh:
                html = html[:mh.end()] + badge("live") + html[mh.end():]
                total += 1

        if html != orig:
            with open(path, "w", encoding="utf-8") as f:
                f.write(html)

    print("[ok] 数据时间标签注入 %d 处（实时/每日/T+1 分层）" % total)


def main():
    data = load_data()
    os.makedirs(DOCS, exist_ok=True)

    hist = update_history(data)

    pages = [
        (os.path.join(DOCS, "index.html"), page_index(data)),
        (os.path.join(DOCS, "data.html"), page_data(data, hist)),
        (os.path.join(DOCS, "calendar.html"), page_calendar(data)),
        (os.path.join(DOCS, "news.html"), page_news(data)),
        (os.path.join(DOCS, "academy.html"), page_academy(data)),
        (os.path.join(DOCS, "about.html"), page_about(data)),
        (os.path.join(DOCS, "feedback.html"), page_feedback(data)),
        (os.path.join(DOCS, "privacy.html"), page_privacy(data)),
        (os.path.join(DOCS, "history.html"), page_history(data, hist)),
    ]
    if not COMPLIANCE_MODE:
        pages.append((os.path.join(DOCS, "alerts.html"), page_alerts(data)))
    # 品种详情页(34 页,每品种一个独立 URL)
    quote_pages = 0
    for qd in QUOTE_DEFS:
        try:
            path = os.path.join(DOCS, f"quote-{qd['slug']}.html")
            with open(path, "w", encoding="utf-8") as f:
                f.write(page_quote(qd, data))
            quote_pages += 1
        except Exception as e:
            print(f"[warn] 品种页 {qd['slug']} 生成失败: {e}", file=sys.stderr)
    print(f"[ok] 品种详情页 {quote_pages} 页")
    for ch in CHANNEL_DEFS:
        try:
            with open(os.path.join(DOCS, f"channel-{ch['slug']}.html"), "w", encoding="utf-8") as f:
                f.write(page_channel(ch, data))
        except Exception as e:
            print(f"[warn] 频道页 {ch['slug']} 失败: {e}", file=sys.stderr)
    print(f"[ok] 频道页 {len(CHANNEL_DEFS)} 页")
    for path, content in pages:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    with open(os.path.join(DOCS, "site.css"), "w", encoding="utf-8") as f:
        f.write(CSS)

    # 前端 ./data.json 副本（60s 轮询用）
    with open(os.path.join(DOCS, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # SEO 三件套 + PWA manifest
    gen = str(data.get("generated_at") or "")
    lastmod = (gen[:10] if len(gen) >= 10 else
               datetime.date.today().isoformat())
    with open(os.path.join(DOCS, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap_xml(lastmod))
    with open(os.path.join(DOCS, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(ROBOTS)
    with open(os.path.join(DOCS, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(FAVICON)
    with open(os.path.join(DOCS, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(MANIFEST, f, ensure_ascii=False, indent=2)

    apply_static_compliance()
    inject_global_a11y()
    inject_data_freshness_labels(data)
    print("[ok] 备案合规模式" if COMPLIANCE_MODE else "[ok] 完整模式")

    # IndexNow key 校验文件（必须位于 https://<host>/<key>.txt）
    with open(os.path.join(DOCS, INDEXNOW_KEY + ".txt"), "w", encoding="utf-8") as f:
        f.write(INDEXNOW_KEY)

    print("[ok] 已生成 index/about/privacy/history + sitemap/robots/favicon/manifest "
          f"（{len(data.get('items', []))} 个合约，历史 {sum(1 for k in hist if k.startswith('SGE:'))} 品种）")


if __name__ == "__main__":
    main()
