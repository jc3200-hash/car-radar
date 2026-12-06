"""Local Car Radar demo. Run: python3 server.py"""
import json
import browser_agent
import re
import sqlite3
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from markets import collect, market_url, indexed_candidates
import sys
import time
import webbrowser
from datetime import datetime, timezone
from html import unescape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Timer
from urllib.parse import urlparse, unquote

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
full_catalog = json.loads((ROOT/"catalog.js").read_text().split("=",1)[1].rstrip(";\n"))
us_models={(str(year),make.lower(),(family+variant).lower()) for make,specs in full_catalog.items() for family,variant,years in specs for year in years}
MODELS={k:v for k,v in MODELS.items() if tuple(v[1:]) in us_models}
for make, specs in full_catalog.items():
    for family, variant, years in specs:
        for year in years:
            model = family + variant
            key = f"epa:{make}:{year}:{family}:{variant}"
            MODELS[key] = (None,str(year),make,model)

DB = Path(os.environ.get("CAR_RADAR_DB", str(ROOT / "radar.sqlite3")))
with sqlite3.connect(DB) as db:
    db.execute("CREATE TABLE IF NOT EXISTS cache_en (model TEXT, source TEXT, checked REAL, result TEXT, PRIMARY KEY(model,source))")
source_locks = {name:Lock() for name in ("Bring a Trailer","Cars & Bids","Carvana","Cars.com")}
source_pause = {}

def fetch(url):
    result = subprocess.run(["curl","--silent","--show-error","--max-time","10","--max-filesize","12000000",
        "--user-agent","CarRadar/1.0","--write-out","\n%{http_code}", url],capture_output=True,timeout=13)
    if result.returncode:
        raise ValueError("Connection failed or timed out.")
    page, _, code = result.stdout.decode("utf-8", errors="replace").rpartition("\n")
    if code in ("403","429") or "Just a moment...</title>" in page[:1200]:
        raise ValueError(f"Automated access restricted (HTTP {code})")
    if code != "200":
        raise ValueError("Source returned HTTP "+code)
    return page

def clean(raw):
    return unescape(re.sub("<[^>]+>", "", raw)).strip()

def parse_listing(page, url, identity):
    title = re.search(r"<title>(.*?)</title>", page, re.I | re.S)
    if not title or not re.search(r"\b" + r"\s+".join(map(re.escape,identity)) + r"\b", clean(title[1]), re.I):
        raise ValueError("Model could not be verified.")
    specs = [clean(v) for v in re.findall(r"<li>([^<>]{1,160})</li>", page)]
    miles, color, gearbox = "Not specified", "", "Not specified"
    for value in specs:
        mileage = re.fullmatch(r"([\d,.]+)(k?) Miles(?: Shown)?", value, re.I)
        if mileage:
            number = float(mileage[1].replace(",", "")) * (1000 if mileage[2] else 1)
            miles = ("~ " if mileage[2] else "") + format(int(number), ",")
        if value.endswith(" Paint"):
            color = value[:-6]
        for word, code in [("Manual Transmission","MT"),("Automatic Transmission","AT"),("CVT","CVT")]:
            if word.lower() in value.lower():
                gearbox = code
    status, amount = "Status unverified", None
    for pattern, label in [(r"sold for (?:USD )?\$([\d,]+)", "Sold"),
                           (r"bid to (?:USD )?\$([\d,]+)", "Unsold · High bid")]:
        match = re.search(pattern, clean(title[1]), re.I)
        if match:
            status, amount = label, int(match[1].replace(",", ""))
            break
    if amount is None and "ending " in title[1].lower():
        status = "Auction · Last observed bid"
        match = re.search(r'data-testid="current-bid-amount"[^>]*>\s*USD \$([\d,]+)', page)
        if match:
            amount = int(match[1].replace(",", ""))
    return dict(url=url,source="Bring a Trailer",miles=miles,gearbox=gearbox,price=amount,
                status=status,date="Checked " + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),exterior_color=color)

def bat(model):
    path,*identity=MODELS[model]
    if not path:
        path=re.sub(r"[^a-z0-9-]","-",identity[1].lower())
    index=fetch(f"{BAT}/{path}/")
    if "/listing/" not in index:
        raise ValueError("No readable listings in the directory.")
    prefix="-".join("-".join(identity).lower().split())
    links=list(dict.fromkeys(re.findall(re.escape(BAT+"/listing/"+prefix)+r"(?:-[a-z0-9-]+)?/",index)))[:4]
    rows=[]; failures=0
    for url in links:
        time.sleep(1)
        try:
            rows.append(parse_listing(fetch(url),url,identity))
        except (ValueError,OSError,subprocess.SubprocessError):
            failures+=1
    return rows, f"{len(links)} directory matches, {len(rows)} verified, {failures} unavailable."

def source_report(model,source):
    _,*identity=MODELS[model]
    link=(BAT+"/"+(MODELS[model][0] or re.sub(r"[^a-z0-9-]","-",identity[1].lower()))+"/"
          if source=="Bring a Trailer" else market_url(source,identity))
    with source_locks[source],sqlite3.connect(DB,timeout=10) as db:
        now=time.time()
        saved=db.execute("SELECT checked,result FROM cache_en WHERE model=? AND source=?",(model,source)).fetchone()
        previous=json.loads(saved[1]) if saved else {}
        if saved and now-saved[0] < (300 if previous.get("ok") else 120):
            return previous
        stamp=datetime.now(timezone.utc).isoformat(timespec="minutes")
        try:
            if now < source_pause.get(source,0):
                raise ValueError("Source restricted automated access. Try again later.")
            rows,note=bat(model) if source=="Bring a Trailer" else collect(source,identity,fetch,stamp)
            report=dict(ok=True,rows=rows,note=note)
        except (ValueError,OSError,subprocess.SubprocessError) as error:
            if "HTTP 403" in str(error) or "HTTP 429" in str(error):
                source_pause[source]=now+120
            rows=[dict(r,date=r["date"] if r["date"].startswith("Cached") else "Cached · "+r["date"]) for r in previous.get("rows",[])]
            report=dict(ok=False,rows=rows,note=str(error))
        if not report["ok"] and os.environ.get("BRAVE_SEARCH_API_KEY"):
            try:
                report["candidates"]=indexed_candidates(source,identity,os.environ["BRAVE_SEARCH_API_KEY"])
            except (OSError,ValueError):
                report["note"]+=". Search index unavailable."
        report.update(source=source,url=link,checked=stamp)
        db.execute("INSERT OR REPLACE INTO cache_en VALUES(?,?,?,?)",(model,source,now,json.dumps(report)))
        return report

def discover(model):
    with ThreadPoolExecutor(max_workers=4) as pool:
        reports=list(pool.map(partial(source_report,model),source_locks))
    return dict(rows=[r for item in reports for r in item["rows"]],sources=reports,note="")

class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body=json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        # JSON-only same-origin local endpoint. Cross-origin HTML forms cannot start jobs.
        if self.path != "/api/agent/jobs":
            return self.send_json({"note":"Not found."},404)
        if not self.headers.get("Content-Type","").startswith("application/json"):
            return self.send_json({"note":"JSON required."},415)
        origin=self.headers.get("Origin")
        if origin and origin != "http://"+self.headers.get("Host",""):
            return self.send_json({"note":"Origin rejected."},403)
        try:
            length=int(self.headers.get("Content-Length","0"))
            if not 0<length<=4096:raise ValueError("Invalid request.")
            payload=json.loads(self.rfile.read(length))
            model,source=payload.get("model"),payload.get("source")
            if model not in MODELS or source not in source_locks:raise ValueError("Unknown vehicle or source.")
            _,*identity=MODELS[model]
            if source=="Bring a Trailer":
                url=BAT+"/"+(MODELS[model][0] or identity[1].lower())+"/"
            else:
                url=market_url(source,identity)
            return self.send_json(browser_agent.start(model,source,identity,url,DB),202)
        except (ValueError,TypeError,AttributeError) as error:
            return self.send_json({"note":str(error)},400)

    def do_GET(self):
        path = urlparse(self.path).path
        model = unquote(path[len("/api/discover/"):])
        if path == "/api/agent/status":
            return self.send_json(browser_agent.public_status())
        elif path.startswith("/api/agent/jobs/"):
            job=browser_agent.get(path.rsplit("/",1)[-1])
            return self.send_json(job or {"note":"Job not found."},200 if job else 404)
        elif path == "/":
            body, kind, status = (ROOT/"index.html").read_bytes(), "text/html", 200
        elif path == "/catalog.js":
            body, kind, status = (ROOT/"catalog.js").read_bytes(), "application/javascript", 200
        elif path.startswith("/api/discover/") and model in MODELS:
            try:
                data, status = discover(model), 200
            except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError):
                data, status = {"note":"Search failed. Showing saved records."}, 503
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
