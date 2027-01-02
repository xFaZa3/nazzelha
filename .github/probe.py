import json, os, urllib.request, urllib.error, time
UA = "Nazzelha/4.1 (+https://github.com/xFaZa3/nazzelha)"
def get(url, data=None, timeout=8):
    h = {"User-Agent": UA, "Accept": "application/json"}
    if data: h["Content-Type"] = "application/json"
    return urllib.request.urlopen(urllib.request.Request(url, data, h), timeout=timeout)
text = get("https://instances.cobalt.best/instances.json", timeout=20).read()
items = json.loads(text)
os.makedirs("app/src/main/assets", exist_ok=True)
open("app/src/main/assets/instances.json", "wb").write(text)
for service, link in (("youtube", "https://www.youtube.com/watch?v=jNQXAC9IVRw"),
                      ("instagram", "https://www.instagram.com/reel/DhoApKYtLMU/")):
    usable = sorted([i for i in items if (i.get("services") or {}).get(service) is True and i.get("online") is not False
                     and "turnstileSitekey" not in json.dumps(i)], key=lambda i: -float(i.get("score") or 0))
    good, errors = [], []
    for i in usable[:8]:
        base = i.get("api") or i.get("url")
        base = base if base.startswith("http") else "https://" + base
        if "imput.net" in base or "cobalt.tools" in base: continue
        try:
            try: r = json.load(get(base, json.dumps({"url": link}).encode()))
            except urllib.error.HTTPError as e: r = json.load(e)
            if r.get("status") in ("tunnel", "redirect"):
                n = len(get(r["url"]).read(2048))
                (good if n else errors).append(base if n else "empty")
            else: errors.append((r.get("error") or {}).get("code") or r.get("status"))
        except Exception as e: errors.append(type(e).__name__)
    print("::notice::%s listed=%d usable=%d working=%s errors=%s" % (service, len(items), len(usable), good, errors))
