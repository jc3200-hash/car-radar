"""Local Car Radar demo. Run: python3 server.py"""
import json
import re
import subprocess
import sys
import time
import webbrowser
from datetime import datetime, timezone
from html import unescape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Timer
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
BAT = "https://bringatrailer.com"
MODELS = {
    "bmw": ("bmw/e46", "2002", "bmw", "330ci"),
    "325": ("bmw/e46", "2002", "bmw", "325ci"),
    "honda": ("honda/s2000", "2003", "honda", "s2000"),
}
# The embedded directory also works when the UI is opened offline.
html = (ROOT / "index.html").read_text()
directory = json.loads(html.split('id="model-directory">', 1)[1].split('</script>', 1)[0])
for spec in directory:
    for year in spec["years"]:
        make, model = spec["make"].lower(), spec["model"].lower()
        MODELS[f"{make}-{model}-{year}"] = (spec["directory"], str(year), make, model)
cache = {}
lock = Lock()

def fetch(url):
    result = subprocess.run(["curl", "--fail", "--silent", "--show-error",
        "--max-time", "12", "--max-filesize", "12000000", "--user-agent",
        "CarRadarDemo/1.0", url], capture_output=True, timeout=15)
    if result.returncode:
        raise ValueError("来源暂时无法访问")
    return result.stdout.decode("utf-8", errors="replace")

def clean(raw):
    return unescape(re.sub("<[^>]+>", "", raw)).strip()

def parse_listing(page, url, identity):
    title = re.search(r"<title>(.*?)</title>", page, re.I | re.S)
    if not title or not re.search(r"\b" + r"\s+".join(identity) + r"\b", clean(title[1]), re.I):
        raise ValueError("车型未确认")
    specs = [clean(v) for v in re.findall(r"<li>([^<>]{1,160})</li>", page)]
    miles, color, gearbox = "未注明", "", "未注明"
    for value in specs:
        mileage = re.fullmatch(r"([\d,.]+)(k?) Miles(?: Shown)?", value, re.I)
        if mileage:
            number = float(mileage[1].replace(",", "")) * (1000 if mileage[2] else 1)
            miles = ("约 " if mileage[2] else "") + format(int(number), ",")
        if value.endswith(" Paint"):
            color = value[:-6]
        for word, code in [("Manual Transmission","MT"),("Automatic Transmission","AT"),("CVT","CVT")]:
            if word.lower() in value.lower():
                gearbox = code
    status, amount = "状态待核实", None
    for pattern, label in [(r"sold for (?:USD )?\$([\d,]+)", "已成交"),
                           (r"bid to (?:USD )?\$([\d,]+)", "未成交 · 最高出价")]:
        match = re.search(pattern, clean(title[1]), re.I)
        if match:
            status, amount = label, int(match[1].replace(",", ""))
            break
    if amount is None and "ending " in title[1].lower():
        status = "拍卖中 · 采集时出价"
        match = re.search(r'data-testid="current-bid-amount"[^>]*>\s*USD \$([\d,]+)', page)
        if match:
            amount = int(match[1].replace(",", ""))
    return dict(url=url,source="Bring a Trailer",miles=miles,gearbox=gearbox,price=amount,
                status=status,date="读取于 " + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),exterior_color=color)

def discover(model):
    with lock:
        if model in cache and time.monotonic() - cache[model][0] < 300:
            return cache[model][1]
        path, *identity = MODELS[model]
        index = fetch(f"{BAT}/{path}/")
        if "/listing/" not in index:
            raise ValueError("车型目录暂不可读")
        prefix = "-".join(identity)
        links = list(dict.fromkeys(re.findall(
            re.escape(BAT + "/listing/" + prefix) + r"(?:-[a-z0-9-]+)?/", index)))[:4]
        rows, failed = [], 0
        for url in links:
            time.sleep(1)
            try:
                rows.append(parse_listing(fetch(url), url, identity))
            except (ValueError, subprocess.SubprocessError):
                failed += 1
        result = dict(rows=rows, note=f"BaT 目录本页匹配 {len(links)} 条（最多读取 4 条），核实 {len(rows)} 条。"
                      + (f"另有 {failed} 条未能核实。" if failed else ""))
        cache[model] = time.monotonic(), result
        return result

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            body, kind, status = (ROOT/"index.html").read_bytes(), "text/html", 200
        elif path.startswith("/api/discover/") and path.split("/")[-1] in MODELS:
            try:
                data, status = discover(path.split("/")[-1]), 200
            except (OSError, ValueError, subprocess.SubprocessError):
                data, status = {"note":"BaT 本次读取失败。保留上次记录。"}, 503
            body, kind = json.dumps(data, ensure_ascii=False).encode(), "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(status)
        self.send_header("Content-Type", kind+"; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv)>1 else 8765), Handler)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(url, flush=True)
    if "--open" in sys.argv:
        Timer(0.5, lambda: webbrowser.open(url)).start()
    server.serve_forever()
