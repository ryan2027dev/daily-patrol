FROM python:3.12-alpine
WORKDIR /app
RUN printf '%s' "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>免费资源资讯</title><style>body{font-family:system-ui,sans-serif;max-width:720px;margin:10vh auto;padding:24px;line-height:1.8;color:#17202a}a{display:block;margin:16px 0;font-size:20px}</style></head><body><h1>免费资源资讯</h1><p>把资讯和网络给到不知道的人。我们整理免费资源与资讯入口，让还不知道这些信息的人也能免费获取资讯、连接网络。</p><a href='https://alphapatrol.prod.page/bloggers'>博主与免费资源资讯</a><a href='https://9usk2q.bot-keep.xyz/briefing'>每日简报</a></body></html>" > index.html
EXPOSE 8080
CMD ["python", "-m", "http.server", "8080"]
