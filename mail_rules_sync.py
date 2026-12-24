#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自动解析 QQ 邮箱里的价格提醒订阅邮件 -> 生成 rules.json（仅会员生效）。

只作为 CI 运行时临时文件，不提交到公开仓库（含用户邮箱）。
环境变量：MAIL_IMAP_USER / MAIL_IMAP_PASS（GitHub Secrets）。
"""
import os, json, imaplib, email, re, sys, datetime
from email.header import decode_header

BASE = os.path.dirname(os.path.abspath(__file__))
MEMBERS_PATH = os.path.join(BASE, "members.json")
RULES_PATH = os.path.join(BASE, "rules.json")
IMAP_HOST = "imap.qq.com"
IMAP_PORT = 993
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
SUBJECT_KEY = "邮件提醒订阅"


def dec(s):
    out = ""
    for part, enc in decode_header(s or ""):
        if isinstance(part, bytes):
            out += part.decode(enc or "utf-8", "replace")
        else:
            out += part
    return out


def body_text(msg):
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                raw = part.get_payload(decode=True)
                if raw:
                    cs = part.get_content_charset() or "utf-8"
                    return raw.decode(cs, "replace")
        return ""
    raw = msg.get_payload(decode=True)
    if raw is None:
        return str(msg.get_payload() or "")
    return raw.decode(msg.get_content_charset() or "utf-8", "replace")


def field(text, name):
    m = re.search(r"^\s*" + re.escape(name) + r"\s*[:：]\s*(.+)$", text, re.M)
    return m.group(1).strip() if m else ""


def parse_mail(text):
    """按 app.js 生成的订阅邮件正文解析出 (email, [rule...])。"""
    addr_m = EMAIL_RE.search(field(text, "接收邮箱"))
    if not addr_m:
        return None, []
    addr = addr_m.group(0).lower()
    sm = re.search(r"^\s*品种(?:\(\d+\))?\s*[:：]\s*(.+)$", text, re.M)
    sym_line = sm.group(1).strip() if sm else ""
    syms = [s.strip() for s in re.split(r"[、,，;；/]+", sym_line) if s.strip()]
    if not syms:
        return None, []
    rtype = "pct" if "涨跌幅" in field(text, "触发类型") else "price"
    dir_txt = field(text, "方向") or field(text, "涨跌方向")
    rules = []
    if rtype == "pct":
        pv = re.search(r"[\d.]+", field(text, "阈值"))
        if not pv:
            return addr, []
        d = "up" if "涨" in dir_txt else "down"
        for sym in syms:
            rules.append({"email": addr, "symbol": sym, "type": "pct", "dir": d, "pct": float(pv.group(0))})
    else:
        tv = re.search(r"[\d.]+", field(text, "目标价"))
        if not tv:
            return addr, []
        d = "below" if "低于" in dir_txt else "equal" if "等于" in dir_txt else "above"
        for sym in syms:
            rules.append({"email": addr, "symbol": sym, "type": "price", "dir": d, "target": float(tv.group(0))})
    return addr, rules


def main():
    user = os.environ.get("MAIL_IMAP_USER", "314726018@qq.com").strip()
    code = os.environ.get("MAIL_IMAP_PASS", "").strip()
    if not code:
        print("[mail-rules] IMAP 授权码未配置，跳过")
        sys.exit(0)

    members = set()
    try:
        with open(MEMBERS_PATH, encoding="utf-8") as f:
            members.update(k.strip().lower() for k in (json.load(f).get("members") or {}))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    if not members:
        print("[mail-rules] 暂无有效会员，跳过规则解析")
        with open(RULES_PATH, "w", encoding="utf-8") as f:
            json.dump([], f)
        return

    m = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT, timeout=40)
    m.login(user, code)
    m.select("INBOX", readonly=True)
    _, cnt = m.search(None, "ALL")
    ids = cnt[0].split() if cnt and cnt[0] else []
    # 扫描最近 300 封，兼顾覆盖与执行速度
    scan = ids[-300:]
    found = []
    for uid in scan:
        try:
            _, data = m.fetch(uid, "(BODY.PEEK[])")
            if not data or not data[0]:
                continue
            msg = email.message_from_bytes(data[0][1])
            if SUBJECT_KEY not in dec(msg.get("Subject", "")):
                continue
            addr, rules = parse_mail(body_text(msg))
            if addr and addr in members and rules:
                found.extend(rules)
        except Exception as e:
            print(f"[mail-rules] 邮件 {uid} 解析失败: {str(e)[:80]}")
    m.logout()

    # 按 email+symbol+type+dir+阈值去重
    dedup = {}
    for r in found:
        key = (r["email"], r["symbol"], r["type"], r["dir"], r.get("target", r.get("pct")))
        dedup[key] = r
    out = list(dedup.values())
    with open(RULES_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"[mail-rules] 扫描 {len(scan)} 封，会员有效规则 {len(out)} 条")


if __name__ == "__main__":
    main()
