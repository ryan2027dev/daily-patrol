import json, os, time, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TARGETS = [
    ("ZopCloud 简报", "https://daily-patrol.zopcloud.zop.dev/briefing"),
    ("ZopCloud 博主资讯", "https://daily-patrol.zopcloud.zop.dev/bloggers"),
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


# --- 每日简报（2026-12-29 从 Botkeep 挪来，纯标准库，适配 ZopCloud 小规格）---
import urllib.parse, datetime as _dt
_bcache = {"at": 0, "items": [], "errors": [], "ai": False}
_KW = ["free","skill","claude","agent","mcp","vps","gpu","credit","tier","open source","hosting","cloud"]
def _bscore(t, bonus=0):
    t=t.lower(); return sum(2 for k in _KW if k in t)+bonus
def _bfetch(url):
    req=urllib.request.Request(url, headers={"User-Agent":"daily-patrol-briefing/1.0"})
    return urllib.request.urlopen(req, timeout=12).read()

def ai_score(items):
    """用 AMD Token Factory 模型给简报条目打分排序；没 Key 或失败就保留关键词分。"""
    key = os.environ.get("RADEON_API_KEY","").strip()
    if not key or not items:
        return items, False
    titles = "\n".join(f"{i+1}. [{it['source']}] {it['title'][:160]}" for i,it in enumerate(items[:30]))
    prompt = ("你是资讯编辑。下面是今天抓到的条目，按对独立开发者/找免费资源的人的价值打分，"
              "只输出 JSON 数组，每项 {\"i\":序号,\"s\":0到100的分数,\"why\":\"一句话中文理由\"}，不要其他文字。\n" + titles)
    body = json.dumps({"model": os.environ.get("RADEON_MODEL","DeepSeek-V4.1-Flash"),
                       "messages":[{"role":"user","content":prompt}],
                       "max_tokens":1500,"temperature":0.2}).encode()
    try:
        req = urllib.request.Request("https://developer.amd.com.cn/radeon/api/v1/chat/completions",
            data=body, headers={"Authorization":f"Bearer {key}","Content-Type":"application/json","User-Agent":"daily-patrol-briefing/1.0"})
        resp = json.loads(urllib.request.urlopen(req, timeout=60).read().decode())
        text = resp["choices"][0]["message"]["content"]
        m = __import__("re").search(r"\[.*\]", text, __import__("re").S)
        scores = json.loads(m.group(0)) if m else []
        for sc in scores:
            idx = int(sc.get("i",0))-1
            if 0 <= idx < len(items):
                items[idx]["score"] = int(sc.get("s", items[idx]["score"]))
                items[idx]["why"] = str(sc.get("why",""))[:80]
        items.sort(key=lambda i:i["score"], reverse=True)
        return items, True
    except Exception:
        return items, False

def briefing_items():
    if time.time()-_bcache["at"] < 3600 and _bcache["items"]:
        return _bcache
    items, errors, seen = [], [], set()
    SOURCE=os.environ.get("SOURCE","hn").lower()
    if SOURCE in ("producthunt","v2ex","github"):
        try:
            if SOURCE=="producthunt":
                import xml.etree.ElementTree as ET
                root=ET.fromstring(_bfetch("https://www.producthunt.com/feed"))
                ns={"a":"http://www.w3.org/2005/Atom"}
                for e in root.findall("a:entry",ns)[:30]:
                    t=e.findtext("a:title","",ns); link=e.find("a:link",ns).get("href")
                    items.append({"source":"Product Hunt","title":t,"url":link,"score":_bscore(t,3),"points":0})
            elif SOURCE=="v2ex":
                for it in json.loads(_bfetch("https://www.v2ex.com/api/topics/hot.json"))[:30]:
                    t=it.get("title",""); items.append({"source":"V2EX","title":t,"url":it.get("url",""),"score":_bscore(t,2),"points":it.get("replies",0)})
            else:
                gsince=(_dt.datetime.now(_dt.timezone.utc)-_dt.timedelta(days=7)).strftime("%Y-%m-%d")
                for q in ["free tier","agent skills","mcp server","free hosting"]:
                    url=f"https://api.github.com/search/repositories?q={urllib.parse.quote(q+f' pushed:>{gsince}')}&sort=stars&order=desc&per_page=10"
                    for repo in json.loads(_bfetch(url)).get("items",[]):
                        link=repo.get("html_url")
                        if link in seen: continue
                        seen.add(link); title=f"{repo.get('full_name')}: {repo.get('description') or ''}".strip()
                        items.append({"source":"GitHub","title":title,"url":link,"score":_bscore(title,min(repo.get("stargazers_count",0)//50,5)),"points":repo.get("stargazers_count",0)})
        except Exception as ex: errors.append(f"{SOURCE}: {type(ex).__name__}")
        items.sort(key=lambda i:i["score"],reverse=True)
        if items: _bcache.update({"at":time.time(),"items":items[:30],"errors":errors,"ai":False})
        else: _bcache["errors"]=errors
        return _bcache
    since=int((_dt.datetime.now(_dt.timezone.utc)-_dt.timedelta(days=2)).timestamp())
    for q in ["Claude skills","agent skills","free tier AI","free VPS","free GPU"]:
        try:
            url=f"https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=10&numericFilters=created_at_i>{since}&query={urllib.parse.quote(q)}"
            for hit in json.loads(_bfetch(url)).get("hits",[]):
                link=hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
                if link in seen: continue
                seen.add(link)
                items.append({"source":"Hacker News","title":hit.get("title") or "","url":link,"score":_bscore(hit.get("title") or "", min(hit.get("points",0)//20,5)),"points":hit.get("points",0)})
        except Exception as e: errors.append(f"HN {q}: {type(e).__name__}")
    gsince=(_dt.datetime.now(_dt.timezone.utc)-_dt.timedelta(days=14)).strftime("%Y-%m-%d")
    for q in ["claude skills","agent skills","free tier cloud","mcp server"]:
        try:
            url=f"https://api.github.com/search/repositories?q={urllib.parse.quote(q+f' pushed:>{gsince}')}&sort=updated&order=desc&per_page=10"
            for repo in json.loads(_bfetch(url)).get("items",[]):
                link=repo.get("html_url")
                if not link or link in seen: continue
                seen.add(link)
                title=f"{repo.get('full_name')}: {repo.get('description') or ''}".strip()
                items.append({"source":"GitHub","title":title,"url":link,"score":_bscore(title, min(repo.get("stargazers_count",0)//50,5)),"points":repo.get("stargazers_count",0)})
        except Exception as e: errors.append(f"GitHub {q}: {type(e).__name__}")
    items.sort(key=lambda i:i["score"], reverse=True)
    items, ai_ok = ai_score(items[:30])
    if items:
        _bcache.update({"at":time.time(),"items":items[:30],"errors":errors,"ai":ai_ok})
    else:
        _bcache["errors"]=errors
    return _bcache

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ("/", "/radar", "/health") and os.environ.get("RADAR_HTML"):
            body = os.environ["RADAR_HTML"].encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
        if self.path == "/briefing":
            import html as _h, datetime
            b = briefing_items()
            when = datetime.datetime.fromtimestamp(b["at"], datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M") if b["at"] else "—"
            cards = "".join(
                f"<article class='card'><div class='meta'><span class='badge score'>{i['score']}分</span><span>{_h.escape(i['source'])}</span><span>{i['points']}</span></div>"
                f"<a class='t' href='{_h.escape(i['url'], quote=True)}' target='_blank' rel='noopener'>{_h.escape(i['title'])}</a>"
                + (f"<div style='color:var(--mut);font-size:14px;margin-top:4px'>{_h.escape(i.get('why',''))}</div>" if i.get('why') else "")
                + "</article>"
                for i in b["items"]) or "<article class='card'>本轮没抓到内容，稍后刷新。</article>"
            html = f"""<!doctype html><html lang=zh-CN><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>每日简报</title><style>
:root{{--bg:#f6f7f9;--card:#fff;--ink:#17202b;--mut:#5c6a7a;--line:#e3e8ef;--acc:#0b6e4f;--acc2:#0b57d0}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0f141a;--card:#171f29;--ink:#eef3f8;--mut:#9fb0c1;--line:#263241;--acc:#3ecf9a}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.7 system-ui,-apple-system,'PingFang SC','Microsoft YaHei',sans-serif}}
.wrap{{max-width:820px;margin:0 auto;padding:22px 14px 50px}}
.hero{{background:linear-gradient(135deg,#0b6e4f,#0b57d0);color:#fff;border-radius:18px;padding:26px 24px;margin-bottom:16px}}
.hero h1{{margin:0 0 6px;font-size:28px}}.hero p{{margin:0;opacity:.95;font-size:14px}}.hero a{{color:#fff;font-weight:700}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin-bottom:12px;overflow-wrap:anywhere}}
.meta{{display:flex;gap:8px;align-items:center;color:var(--mut);font-size:13px;margin-bottom:6px}}
.badge.score{{background:var(--acc2);color:#fff;font-weight:700;font-size:12px;border-radius:6px;padding:1px 9px}}
a.t{{color:var(--ink);font-weight:600;text-decoration:none}}a.t:hover{{color:var(--acc)}}
footer{{color:var(--mut);font-size:13px;margin-top:24px}}</style></head><body><div class=wrap>
<header class=hero><h1>每日简报</h1><p>HN + GitHub 每小时刷一次，AMD Token Factory 模型 AI 打分排序（无 Key 时关键词排序）。最近刷取：{when}（北京时间）· 共 {len(b['items'])} 条<br><a href='/bloggers'>博主资讯 →</a> · <a href='/'>每日巡检 →</a></p></header>
{cards}
<footer>公益分享 · 自动抓取排序，领取前以官网规则为准，要绑卡/手机号的不要交。</footer>
</div></body></html>"""
            body = html.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
        if self.path == "/bloggers":
            try:
                req = urllib.request.Request("https://raw.githubusercontent.com/ryan2027dev/daily-patrol/main/bloggers.json", headers={"User-Agent": "daily-patrol/1.0"})
                data = json.loads(urllib.request.urlopen(req, timeout=10).read().decode())
            except Exception as e:
                data = {"updated": "", "items": []}
            import html as _h, datetime
            items_data = sorted(data.get("items", []), key=lambda i: i.get("postedAt",""), reverse=True)
            now = datetime.datetime.now(datetime.timezone.utc)
            def age(ts):
                try:
                    d = datetime.datetime.fromisoformat(ts.replace("Z","+00:00"))
                    days = (now-d).days
                    return "今天" if days==0 else ("昨天" if days==1 else f"{days}天前"), d.strftime("%m-%d")
                except Exception:
                    return "", ""
            cards=""
            for i in items_data:
                a,md = age(i.get("postedAt",""))
                plat=_h.escape(i.get("platform",""))
                cards += f"<article class='card' data-p='{plat}'><div class='meta'><span class='badge {plat}'>{plat}</span><span>@{_h.escape(i.get('author',''))}</span><span>{md} · {a}</span></div><a class='t' href='{_h.escape(i.get('url',''))}' target='_blank' rel='noopener'>{_h.escape(i.get('title',''))}</a></article>"
            upd=_h.escape(data.get("updated",""))
            html = f"""<!doctype html><html lang=zh-CN><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>博主资讯 · 免费资源</title><style>
:root{{--bg:#f6f7f9;--card:#fff;--ink:#17202b;--mut:#5c6a7a;--line:#e3e8ef;--acc:#0b6e4f}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0f141a;--card:#171f29;--ink:#eef3f8;--mut:#9fb0c1;--line:#263241;--acc:#3ecf9a}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,-apple-system,'PingFang SC','Microsoft YaHei',sans-serif}}
.wrap{{max-width:860px;margin:0 auto;padding:26px 16px 50px}}
.hero{{background:linear-gradient(135deg,#0b6e4f,#0b57d0);color:#fff;border-radius:18px;padding:26px 24px}}
.hero h1{{margin:0 0 6px;font-size:28px}}.hero p{{margin:0;opacity:.94;font-size:14px}}
.filters{{display:flex;gap:8px;margin:18px 0;flex-wrap:wrap}}
.filters button{{border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 16px;cursor:pointer;font-size:14px}}
.filters button.on{{background:var(--acc);color:#fff;border-color:var(--acc)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin-bottom:10px}}
.meta{{display:flex;gap:10px;align-items:center;color:var(--mut);font-size:13px;margin-bottom:5px;flex-wrap:wrap}}
.badge{{font-weight:700;font-size:12px;border-radius:6px;padding:1px 8px;background:#e8eef5;color:#33475e}}
.badge.X{{background:#111;color:#fff}}.badge.TikTok{{background:#fe2c55;color:#fff}}.badge.YouTube{{background:#c00;color:#fff}}
a.t{{color:var(--ink);text-decoration:none;font-weight:600}}a.t:hover{{color:var(--acc)}}
footer{{color:var(--mut);font-size:13px;margin-top:26px}}
</style></head><body><div class=wrap>
<header class=hero><h1>博主资讯</h1><p>X / TikTok / YouTube 上分享免费云电脑、VPS、托管的新帖，每小时刷一次，按发布时间排序。最近刷取：{upd}（UTC）· 共 {len(items_data)} 条</p></header>
<div class=filters><button class=on onclick="f(this,'')">全部</button><button onclick="f(this,'X')">X</button><button onclick="f(this,'TikTok')">TikTok</button><button onclick="f(this,'YouTube')">YouTube</button></div>
{cards}
<footer>公益分享 · 帖子内容为博主原话，领取前以官网规则为准，要绑卡/手机号的不要交。</footer>
</div><script>function f(b,p){{document.querySelectorAll('.filters button').forEach(x=>x.classList.remove('on'));b.classList.add('on');document.querySelectorAll('.card').forEach(c=>c.style.display=(!p||c.dataset.p===p)?'':'none')}}</script></body></html>"""
            body = html.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
        c = rows()
        import html as _h, datetime
        when = datetime.datetime.fromtimestamp(c["at"], datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M") if c["at"] else "—"
        cards = "".join(
            f"<article class='card'><div class='meta'>"
            f"<span class='badge {'ok' if r['ok'] else 'down'}'>{'正常' if r['ok'] else '异常'}</span>"
            f"<span>{_h.escape(str(r['detail']))} · {r['ms']}ms</span></div>"
            f"<a class='t' href='{_h.escape(r['url'], quote=True)}' target='_blank' rel='noopener'>{_h.escape(r['name'])}</a>"
            f"<div style='color:var(--mut);font-size:13px;overflow-wrap:anywhere'>{_h.escape(r['url'])}</div></article>"
            for r in c["rows"])
        html = f"""<!doctype html><html lang=zh-CN><head><meta charset=utf-8>
<meta name=viewport content='width=device-width,initial-scale=1'><title>每日巡检</title>
<style>
:root{{--bg:#f6f7f9;--card:#fff;--ink:#17202b;--mut:#5c6a7a;--line:#e3e8ef;--acc:#0b6e4f;--acc2:#0b57d0}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0f141a;--card:#171f29;--ink:#eef3f8;--mut:#9fb0c1;--line:#263241;--acc:#3ecf9a}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.75 system-ui,-apple-system,'PingFang SC','Microsoft YaHei',sans-serif}}
.wrap{{max-width:820px;margin:0 auto;padding:22px 14px 50px}}
.hero{{background:linear-gradient(135deg,#0b6e4f,#0b57d0);color:#fff;border-radius:18px;padding:26px 24px;margin-bottom:16px}}
.hero h1{{margin:0 0 6px;font-size:28px;line-height:1.3}}.hero p{{margin:0;opacity:.95;font-size:14px;line-height:1.6}}
.hero a{{color:#fff;font-weight:700}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin-bottom:12px;overflow-wrap:anywhere}}
.meta{{display:flex;gap:8px;align-items:center;color:var(--mut);font-size:13px;margin-bottom:6px;flex-wrap:wrap}}
.badge{{font-weight:700;font-size:12px;border-radius:6px;padding:1px 9px;background:#e8eef5;color:#33475e;white-space:nowrap}}
.badge.ok{{background:#0b6e4f;color:#fff}}.badge.down{{background:#c0392b;color:#fff}}.badge.score{{background:var(--acc2);color:#fff}}
a{{color:var(--acc2);text-decoration:none}}a:hover{{text-decoration:underline}}
a.t{{color:var(--ink);font-weight:600;font-size:16px;line-height:1.55}}
footer{{color:var(--mut);font-size:13px;margin-top:24px}}
details{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 16px;margin-top:16px}}
summary{{cursor:pointer;font-weight:600}}
pre{{white-space:pre-wrap;word-break:break-word;font-size:13px;line-height:1.6;color:var(--mut)}}
</style></head><body><div class=wrap>
<header class=hero><h1>每日巡检</h1>
<p>最近检查：{when}（北京时间，每小时刷新一次缓存）<br>
<a href='/briefing'>每日简报 →</a> · <a href='/bloggers'>博主资讯 X / TikTok / YouTube →</a></p></header>
{cards}
<footer>公益分享 · 状态为自动探测结果，以各站实际页面为准。</footer>
</div></body></html>"""
        body = html.encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
