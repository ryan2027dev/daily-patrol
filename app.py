import json, os, time, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

TARGETS = [
    ("Botkeep 收集器", "https://9usk2q.bot-keep.xyz/feed.json"),
    ("Botkeep 简报", "https://9usk2q.bot-keep.xyz/briefing"),
    ("CFnew 面板", "https://cfnew.xy.kg/"),
    ("Hax 免费VPS", "https://hax.co.id/"),
    ("vyce 免费VPS", "https://vyce.cloud/"),
    ("Botkeep 官网", "https://botkeep.cloud/"),
    ("Hostless 官网", "https://hostless.cloud/"),
    ("blitz 官网", "https://blitz.cloud/"),
]
cache = {"at": 0, "rows": []}

def check(name, url):
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "daily-patrol/1.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception as e:
        return {"name": name, "url": url, "ok": False, "detail": type(e).__name__, "ms": int((time.time()-t0)*1000)}
    return {"name": name, "url": url, "ok": code < 500, "detail": str(code), "ms": int((time.time()-t0)*1000)}

def rows():
    if time.time() - cache["at"] > 3600 or not cache["rows"]:
        cache["rows"] = [check(n, u) for n, u in TARGETS]
        cache["at"] = time.time()
    return cache

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body = b"ok"
            self.send_response(200); self.send_header("Content-Type", "text/plain"); self.end_headers(); self.wfile.write(body); return
        if self.path == "/bloggers":
            import html as _h
            from datetime import datetime, timezone, timedelta
            try:
                req = urllib.request.Request("https://raw.githubusercontent.com/ryan2027dev/daily-patrol/main/bloggers.json", headers={"User-Agent": "daily-patrol/1.0"})
                data = json.loads(urllib.request.urlopen(req, timeout=10).read().decode())
            except Exception as e:
                data = {"updated": "", "items": [{"platform": "", "author": "", "title": f"load error {type(e).__name__}", "url": "", "postedAt": ""}]}
            raw = data.get("items", []) if isinstance(data, dict) else []
            raw = sorted([i for i in raw if isinstance(i, dict)], key=lambda i: str(i.get("postedAt", "")), reverse=True)
            today = datetime.now(timezone(timedelta(hours=8))).date()
            colors = {"X": "#000000", "TikTok": "#fe2c55", "YouTube": "#ff0000"}
            cards = []
            for i in raw:
                plat = str(i.get("platform", "") or "未知")
                author = str(i.get("author", "") or "")
                title = str(i.get("title", "") or "(无标题)")
                url = str(i.get("url", "") or "#")
                posted = str(i.get("postedAt", "") or "")
                mmdd, rel = posted[5:10], ""
                try:
                    d = datetime.strptime(posted[:10], "%Y-%m-%d").date()
                    mmdd = d.strftime("%m-%d")
                    n = (today - d).days
                    rel = "今天" if n <= 0 else "昨天" if n == 1 else f"{n}天前"
                except Exception:
                    pass
                cards.append(
                    "<article class='card' data-p='" + _h.escape(plat, quote=True) + "'>"
                    "<div class='meta'><span class='badge' style='background:" + colors.get(plat, "#666666") + "'>" + _h.escape(plat) + "</span>"
                    "<span class='author'>@" + _h.escape(author) + "</span>"
                    "<span class='date'>" + _h.escape(mmdd) + ((" · " + rel) if rel else "") + "</span></div>"
                    "<a class='title' href='" + _h.escape(url, quote=True) + "' target='_blank' rel='noopener noreferrer'>" + _h.escape(title) + "</a></article>"
                )
            updated = _h.escape(str(data.get("updated", "") if isinstance(data, dict) else ""))
            page = (
                "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<title>博主资讯 · X/TikTok/YouTube</title><style>"
                ":root{--bg:#f4f6fb;--card:#ffffff;--text:#16181d;--muted:#6b7280;--border:#e5e7eb;--btn:#ffffff}"
                "@media (prefers-color-scheme:dark){:root{--bg:#0f1115;--card:#1a1d24;--text:#e8eaf0;--muted:#9aa3b2;--border:#2a2f3a;--btn:#1a1d24}}"
                "*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;line-height:1.6}"
                ".hero{background:linear-gradient(135deg,#4f46e5,#9333ea 55%,#ec4899);color:#fff;padding:44px 20px 36px;text-align:center}"
                ".hero h1{margin:0 0 8px;font-size:34px;letter-spacing:2px}.hero p{margin:4px 0;opacity:.92;font-size:14px}"
                ".wrap{max-width:760px;margin:0 auto;padding:18px 14px 8px}"
                ".filter{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin:4px 0 18px}"
                ".filter button{border:1px solid var(--border);background:var(--btn);color:var(--text);border-radius:999px;padding:7px 18px;font-size:14px;cursor:pointer}"
                ".filter button.active{background:#4f46e5;border-color:#4f46e5;color:#fff;font-weight:600}"
                ".card{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:16px 18px;margin:0 0 14px;box-shadow:0 1px 4px rgba(0,0,0,.05)}"
                ".meta{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px;font-size:13px}"
                ".badge{color:#fff;border-radius:6px;padding:2px 9px;font-weight:700;font-size:12px}"
                ".author{font-weight:600;word-break:break-all}.date{color:var(--muted);margin-left:auto;white-space:nowrap}"
                ".title{color:var(--text);text-decoration:none;font-size:16px;word-break:break-word;overflow-wrap:anywhere}"
                ".title:hover{color:#6366f1;text-decoration:underline}"
                ".empty{text-align:center;color:var(--muted);padding:40px 0}"
                "footer{text-align:center;color:var(--muted);font-size:13px;padding:22px 16px 36px}"
                "@media (max-width:480px){.hero{padding:32px 16px 26px}.hero h1{font-size:27px}.card{padding:14px}}"
                "</style></head><body>"
                "<header class='hero'><h1>博主资讯</h1>"
                "<p>X / TikTok / YouTube 博主动态聚合</p>"
                "<p>每小时刷一次 · 最近刷取：" + (updated or "未知") + " · 共 " + str(len(raw)) + " 条</p></header>"
                "<main class='wrap'><nav class='filter'>"
                "<button type='button' class='active' data-f='all'>全部</button>"
                "<button type='button' data-f='X'>X</button>"
                "<button type='button' data-f='TikTok'>TikTok</button>"
                "<button type='button' data-f='YouTube'>YouTube</button></nav>"
                + ("".join(cards) if cards else "<p class='empty'>暂无内容，请稍后再来看看。</p>")
                + "</main><footer>公益分享 · 内容来自公开平台，仅供学习交流，版权归原作者所有；如有侵权，请联系删除。</footer>"
                "<script>document.querySelectorAll('.filter button').forEach(function(b){b.addEventListener('click',function(){"
                "document.querySelectorAll('.filter button').forEach(function(x){x.classList.remove('active')});b.classList.add('active');"
                "var f=b.getAttribute('data-f');document.querySelectorAll('.card').forEach(function(c){"
                "c.style.display=(f==='all'||c.getAttribute('data-p')===f)?'':'none';});});});</script>"
                "</body></html>"
            )
            body = page.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
        c = rows()
        import html as _h
        from datetime import datetime, timezone, timedelta
        when = datetime.fromtimestamp(c["at"], timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
        ok_n = sum(1 for r in c["rows"] if r["ok"])
        cards = []
        for r in c["rows"]:
            cards.append(
                "<article class='card'>"
                "<div class='top'><span class='name'>" + _h.escape(str(r["name"])) + "</span>"
                "<span class='badge " + ("ok" if r["ok"] else "bad") + "'>" + ("✅ 正常" if r["ok"] else "❌ 异常") + "</span></div>"
                "<div class='meta'><span>状态码 <b>" + _h.escape(str(r["detail"])) + "</b></span>"
                "<span>耗时 <b>" + str(r["ms"]) + " ms</b></span></div>"
                "<a class='url' href='" + _h.escape(str(r["url"]), quote=True) + "' target='_blank' rel='noopener noreferrer'>" + _h.escape(str(r["url"])) + "</a></article>"
            )
        html = (
            "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>每日巡检</title><style>"
            ":root{--bg:#f4f6fb;--card:#ffffff;--text:#16181d;--muted:#6b7280;--border:#e5e7eb;--link:#4f46e5}"
            "@media (prefers-color-scheme:dark){:root{--bg:#0f1115;--card:#1a1d24;--text:#e8eaf0;--muted:#9aa3b2;--border:#2a2f3a;--link:#a5b4fc}}"
            "*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;line-height:1.6}"
            ".hero{background:linear-gradient(135deg,#0f766e,#2563eb 55%,#7c3aed);color:#fff;padding:44px 20px 36px;text-align:center}"
            ".hero h1{margin:0 0 8px;font-size:34px;letter-spacing:2px}.hero p{margin:4px 0;opacity:.92;font-size:14px}"
            ".hero a{display:inline-block;margin-top:14px;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.45);color:#fff;text-decoration:none;border-radius:999px;padding:8px 20px;font-size:14px;font-weight:600}"
            ".wrap{max-width:760px;margin:0 auto;padding:18px 14px 8px}"
            ".card{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:16px 18px;margin:0 0 14px;box-shadow:0 1px 4px rgba(0,0,0,.05)}"
            ".top{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px}"
            ".name{font-size:17px;font-weight:700;word-break:break-word}"
            ".badge{margin-left:auto;border-radius:999px;padding:2px 12px;font-weight:700;font-size:13px;white-space:nowrap}"
            ".badge.ok{background:#dcfce7;color:#166534}.badge.bad{background:#fee2e2;color:#991b1b}"
            "@media (prefers-color-scheme:dark){.badge.ok{background:#14532d;color:#bbf7d0}.badge.bad{background:#7f1d1d;color:#fecaca}}"
            ".meta{display:flex;gap:18px;flex-wrap:wrap;color:var(--muted);font-size:14px;margin-bottom:6px}.meta b{color:var(--text)}"
            ".url{color:var(--link);text-decoration:none;font-size:13px;word-break:break-all}.url:hover{text-decoration:underline}"
            "footer{text-align:center;color:var(--muted);font-size:13px;padding:22px 16px 36px}"
            "@media (max-width:480px){.hero{padding:32px 16px 26px}.hero h1{font-size:27px}.card{padding:14px}}"
            "</style></head><body>"
            "<header class='hero'><h1>每日巡检</h1>"
            "<p>各目标站点可用性巡检 · 正常 " + str(ok_n) + " / " + str(len(c["rows"])) + "</p>"
            "<p>最近检查：" + when + "（北京时间，每小时刷新一次缓存）</p>"
            "<a href='/bloggers'>博主资讯 X/TikTok/YouTube →</a></header>"
            "<main class='wrap'>" + "".join(cards) + "</main>"
            "<footer>每日巡检 · 状态码小于 500 视为正常</footer>"
            "</body></html>"
        )
        body = html.encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    HTTPServer(("0.0.0.0", port), H).serve_forever()
