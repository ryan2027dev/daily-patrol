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
            try:
                req = urllib.request.Request("https://raw.githubusercontent.com/ryan2027dev/daily-patrol/main/bloggers.json", headers={"User-Agent": "daily-patrol/1.0"})
                data = json.loads(urllib.request.urlopen(req, timeout=10).read().decode())
            except Exception as e:
                data = {"updated": "", "items": [{"platform": "", "author": "", "title": f"load error {type(e).__name__}", "url": "", "postedAt": ""}]}
            items = "".join(f"<li>[{i.get('platform','')}] <a href='{i.get('url','')}'>{i.get('title','')}</a><br><small>@{i.get('author','')} · {i.get('postedAt','')}</small></li>" for i in data.get("items", []))
            html = f"<!doctype html><meta charset=utf-8><title>博主资讯 X/TikTok/YouTube</title><body style='font-family:sans-serif;max-width:720px;margin:40px auto;padding:0 16px'><h1>博主资讯 · X / TikTok / YouTube</h1><p>更新：{data.get('updated','')}（每小时刷一次）</p><ul>{items}</ul></body>"
            body = html.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
        c = rows()
        when = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(c["at"]))
        items = "".join(
            f"<li>{'✅' if r['ok'] else '❌'} {r['name']} — {r['detail']} · {r['ms']}ms<br><small>{r['url']}</small></li>"
            for r in c["rows"])
        html = f"<!doctype html><meta charset=utf-8><title>每日巡检</title><body style='font-family:sans-serif;max-width:640px;margin:40px auto;padding:0 16px'><h1>每日巡检</h1><p><a href='/bloggers'>博主资讯 X/TikTok/YouTube →</a></p><p>最近检查：{when}（每小时刷新一次缓存）</p><ul>{items}</ul></body>"
        body = html.encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    HTTPServer(("0.0.0.0", port), H).serve_forever()
