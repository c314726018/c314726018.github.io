#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""爱发电会员自动同步：查有效订单 -> 提取下单备注里的邮箱 -> 按月份算到期 -> 写 members.json。

只作为 CI 运行时临时文件，不提交到公开仓库（含用户邮箱）。
环境变量：AFDIAN_USER_ID / AFDIAN_TOKEN（GitHub Secrets）；AFDIAN_PLAN_ID 可选，限定方案。
"""
import os, json, hashlib, time, urllib.request, datetime, re, sys

UID = os.environ.get("AFDIAN_USER_ID", "").strip()
TOKEN = os.environ.get("AFDIAN_TOKEN", "").strip()
PLAN_ID = os.environ.get("AFDIAN_PLAN_ID", "").strip()
HOST = "ifdian.net"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "members.json")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def api(path, params):
    ps = json.dumps(params, separators=(",", ":"))
    ts = str(int(time.time()))
    kv = f"params{ps}ts{ts}user_id{UID}"
    sign = hashlib.md5((TOKEN + kv).encode("utf-8")).hexdigest()
    body = json.dumps({"user_id": UID, "params": ps, "ts": ts, "sign": sign}).encode("utf-8")
    req = urllib.request.Request(
        "https://" + HOST + "/api/open/" + path,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "jinhengwang-afdian-sync"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def add_months(d, months):
    y = d.year + (d.month - 1 + months) // 12
    m = (d.month - 1 + months) % 12 + 1
    import calendar
    day = min(d.day, calendar.monthrange(y, m)[1])
    return d.replace(year=y, month=m, day=day)


def order_time(out_trade_no):
    s = re.sub(r"\D", "", out_trade_no or "")[:14]
    if len(s) < 14:
        return None
    try:
        return datetime.datetime.strptime(s, "%Y%m%d%H%M%S")
    except ValueError:
        return None


def main():
    if not (UID and TOKEN):
        print("[afdian] 凭据未配置，跳过同步")
        sys.exit(0)
    orders = []
    page = 1
    while True:
        try:
            r = api("query-order", {"page": page})
        except Exception as e:
            print(f"[afdian] 第 {page} 页查询失败: {type(e).__name__} {str(e)[:100]}")
            break
        if r.get("ec") != 200:
            print("[afdian] 接口返回", r.get("ec"), r.get("em"))
            break
        data = r.get("data") or {}
        batch = data.get("list") or []
        orders.extend(batch)
        total_page = int(data.get("total_page") or 0)
        if page >= total_page or not batch:
            break
        page += 1
        if page > 20:
            break

    today = datetime.date.today()
    valid = {}
    skipped = {"not_paid": 0, "wrong_plan": 0, "no_email": 0, "expired": 0, "bad_time": 0}
    for o in orders:
        if int(o.get("status") or 0) != 2:
            skipped["not_paid"] += 1
            continue
        if PLAN_ID and (o.get("plan_id") or "") != PLAN_ID:
            skipped["wrong_plan"] += 1
            continue
        m = EMAIL_RE.search(o.get("remark") or "")
        if not m:
            skipped["no_email"] += 1
            continue
        dt = order_time(o.get("out_trade_no"))
        if not dt:
            skipped["bad_time"] += 1
            continue
        months = max(1, int(o.get("month") or 1))
        expire = add_months(dt.date(), months)
        if expire < today:
            skipped["expired"] += 1
            continue
        em = m.group(0).lower()
        if em not in valid or expire > valid[em]["expire"]:
            valid[em] = {"expire": expire.isoformat(), "order": o.get("out_trade_no"), "months": months}

    out = {"updated": datetime.datetime.now().isoformat(timespec="seconds"), "members": valid}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"[afdian] 订单 {len(orders)} 笔，有效会员 {len(valid)} 人，跳过 {skipped}")
    print("[afdian] 已写入 members.json（不提交仓库）")


if __name__ == "__main__":
    main()
