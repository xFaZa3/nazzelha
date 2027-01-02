import hmac, json, os, subprocess, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

KEY = os.environ.get("API_KEY", "")
TUNNEL = os.environ.get("ALLOW_TUNNEL") == "1"
HOSTS = ("instagram.com", "tiktok.com", "facebook.com", "fb.watch", "youtube.com", "youtu.be",
         "pinterest.com", "pin.it", "snapchat.com", "threads.net", "threads.com")
cache, hits = {}, {}


def on(host, domains):
    return any(host == d or host.endswith("." + d) for d in domains)


def cobalt(url):
    body = json.dumps({"url": url, "videoQuality": "1080", "youtubeVideoCodec": "h264", "alwaysProxy": False})
    req = urllib.request.Request("http://cobalt:9000/", body.encode(),
                                 {"Accept": "application/json", "Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=6))
    status = r.get("status")
    if status == "picker":
        link = next(p["url"] for p in r["picker"] if p.get("type") == "video")
    elif status == "redirect" or (status == "tunnel" and TUNNEL):
        link = r["url"]
    else:
        raise RuntimeError("cobalt: %s %s" % (status, r.get("error", {}).get("code", "")))
    return {"title": r.get("filename", "video").rsplit(".", 1)[0], "thumbnail": "",
            "formats": [{"url": link, "height": 0, "headers": {}}], "engine": "cobalt"}


def ytdlp(url, youtube):
    if youtube:
        raise RuntimeError("YouTube links only work from the IP that extracted them")
    cmd = ["yt-dlp", "-J", "--no-playlist", "--no-warnings", "--socket-timeout", "8", "--retries", "1",
           "--js-runtimes", "node"]
    if os.path.exists("/cookies/cookies.txt"):
        cmd += ["--cookies", "/cookies/cookies.txt"]
    run = subprocess.run(cmd + ["--", url], capture_output=True, text=True, timeout=15)
    if run.returncode:
        raise RuntimeError(run.stderr.strip().splitlines()[-1][:200])
    info = json.loads(run.stdout)
    info = (info.get("entries") or [info])[0]
    if (info.get("age_limit") or 0) >= 18:
        raise RuntimeError("blocked")
    formats = [{"url": f["url"], "height": f.get("height") or 0, "headers": f.get("http_headers", {})}
               for f in info.get("formats", [])
               if f.get("protocol") in ("http", "https") and f.get("ext") == "mp4"
               and f.get("vcodec") != "none" and f.get("acodec") != "none"]
    if not formats:
        raise RuntimeError("no ready MP4")
    return {"title": info.get("title", "video"), "thumbnail": info.get("thumbnail", ""),
            "formats": formats, "engine": "yt-dlp"}


def extract(url):
    now = time.time()
    if url in cache and now - cache[url][0] < 3600:
        return cache[url][1]
    youtube = on(urlparse(url).hostname, ("youtube.com", "youtu.be"))
    try:
        result = cobalt(url)
    except Exception as first:
        try:
            result = ytdlp(url, youtube)
        except Exception as second:
            raise RuntimeError("%s | %s" % (first, second))
    for old in [k for k, v in cache.items() if now - v[0] >= 3600]:
        cache.pop(old, None)
    cache[url] = (now, result)
    return result


class Handler(BaseHTTPRequestHandler):
    timeout = 20

    def reply(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != "/extract":
            return self.reply(404, {"error": "not found"})
        if not KEY or not hmac.compare_digest(self.headers.get("X-Api-Key", "").encode(), KEY.encode()):
            return self.reply(401, {"error": "bad key"})
        ip, minute = self.headers.get("X-Forwarded-For", ""), int(time.time() // 60)
        seen = hits.get(ip, (minute, 0))
        hits[ip] = (minute, seen[1] + 1 if seen[0] == minute else 1)
        if hits[ip][1] > 20:
            return self.reply(429, {"error": "slow down"})
        try:
            url = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 4096)))["url"]
            parsed = urlparse(url)
            if parsed.scheme not in ("http", "https") or not on(parsed.hostname or "", HOSTS):
                return self.reply(400, {"error": "unsupported site"})
            self.reply(200, extract(url))
        except Exception as error:
            self.reply(502, {"error": str(error)[:300]})


ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
