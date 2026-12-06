"""Bounded local jobs. No model credentials are sent to the web UI."""
import json
import math
import os
import re
import subprocess
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from markets import identity_match

ROOT = Path(__file__).resolve().parent
SOURCES = {
    "Bring a Trailer": ("bringatrailer.com", r"/listing/[a-zA-Z0-9-]+/"),
    "Cars & Bids": ("carsandbids.com", r"/auctions/[a-zA-Z0-9]+(?:/[a-zA-Z0-9-]+)?/?"),
    "Carvana": ("carvana.com", r"/vehicle/[0-9]+/?"),
    "Cars.com": ("cars.com", r"/vehicledetail/[a-zA-Z0-9-]+/?"),
}
jobs = {}
guard = threading.Lock()

def configuration():
    python = os.environ.get("CAR_RADAR_AGENT_PYTHON", str(ROOT/".venv-agent/bin/python"))
    chrome = os.environ.get("CAR_RADAR_CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    model = os.environ.get("CAR_RADAR_AGENT_MODEL", "")
    base = os.environ.get("CAR_RADAR_AGENT_BASE_URL", "")
    problem = ""
    if not Path(python).is_file():
        problem = "Install the optional Browser Agent environment first."
    elif subprocess.run([python,"-c","import importlib.util; raise SystemExit(importlib.util.find_spec('browser_use') is None)"],
                        capture_output=True,timeout=8).returncode:
        problem = "Install requirements-agent.txt in the agent environment."
    elif not Path(chrome).is_file():
        problem = "Set CAR_RADAR_CHROME to a Chrome executable."
    elif not model:
        problem = "Set CAR_RADAR_AGENT_MODEL to your model name."
    elif not base and not (os.environ.get("OPENAI_API_KEY") or os.environ.get("CAR_RADAR_AGENT_API_KEY")):
        problem = "Set a model API key or CAR_RADAR_AGENT_BASE_URL for a local model."
    return dict(ready=not problem,note=problem or "Local browser and model configured.",model=model,
                python=python,chrome=chrome,base_url=base)

def public_status():
    c = configuration()
    return {k:c[k] for k in ("ready","note","model")}

def normalize(findings, source, identity):
    host, pattern = SOURCES[source]
    stamp = datetime.now(timezone.utc).isoformat(timespec="minutes")
    rows = {}
    for item in findings.get("listings", [])[:4]:
        if not isinstance(item,dict): continue
        url = urlsplit(item.get("url",""))
        title = item.get("title","")
        if (url.scheme!="https" or url.netloc not in (host,"www."+host)
                or not re.fullmatch(pattern,url.path)
                or not isinstance(title,str) or not identity_match(title,*identity)):
            continue
        evidence = {k:item[k][:800] for k in ("mileage_text","price_text","transmission_text","exterior_color_text")
                    if isinstance(item.get(k),str) and item[k].strip()}
        mileage = re.search(r"([\d,]+(?:\.\d+)?)\s*(k)?\s*(?:miles|mi)\b",
                            evidence.get("mileage_text",""),re.I)
        miles = "Not specified"
        if mileage:
            number=float(mileage[1].replace(",",""))*(1000 if mileage[2] else 1)
            miles=("~ " if mileage[2] else "")+format(int(number),",")
        price = None
        price_type = item.get("price_type","unknown")
        text=evidence.get("price_text","")
        amount = re.search(r"\$\s*([\d,]+(?:\.\d{2})?)",text)
        supported = {"bid":r"current bid|high bid","sold":r"sold for|sold to|sold after",
                     "unsold":r"bid to|reserve not met","asking":r"asking|price"}
        status={"bid":"Auction · Last observed bid","sold":"Sold","unsold":"Unsold · High bid","asking":"Asking price"}
        if (amount and price_type in supported and re.search(supported[price_type],text,re.I)
                and not re.search(r"/mo|per month|monthly|payment|fee",text,re.I)):
            price=float(amount[1].replace(",",""))
            if not math.isfinite(price) or price<0:price=None
        gearbox="Not specified"
        transmission=evidence.get("transmission_text","").lower()
        for word,label in (("cvt","CVT"),("automated manual","AMT"),("automatic","AT"),("manual","MT")):
            if word in transmission:
                gearbox=label
                break
        canonical=urlunsplit(("https",url.netloc,url.path,"",""))
        rows[canonical]=dict(url=canonical,source=source,miles=miles,gearbox=gearbox,price=price,
            status=status.get(price_type,"Status unverified") if price is not None else "Status unverified",
            exterior_color=evidence.get("exterior_color_text",""),date="Agent observed · "+stamp,
            evidence=evidence,verification="agent-observed")
    return list(rows.values())

def start(model, source, identity, url, db_path):
    if source not in SOURCES:raise ValueError("Unknown source.")
    config=configuration()
    if not config["ready"]:raise ValueError(config["note"])
    with guard:
        if any(j["status"] in ("queued","running") for j in jobs.values()):
            raise ValueError("A local browser task is already running.")
        for key in list(jobs):
            if time.time()-jobs[key]["created"]>3600:del jobs[key]
        job_id=uuid.uuid4().hex
        jobs[job_id]=dict(id=job_id,status="queued",created=time.time(),source=source,model=model,note="Opening local browser.",rows=[])
    threading.Thread(target=execute,args=(job_id,identity,url,db_path,config),daemon=True).start()
    return get(job_id)

def get(job_id):
    with guard:
        value=jobs.get(job_id)
        return dict(value) if value else None

def execute(job_id, identity, url, db_path, config):
    with guard:jobs[job_id]["status"]="running"
    source=jobs[job_id]["source"]
    request=dict(identity=identity,url=url,domain=SOURCES[source][0],config=config)
    try:
        completed=subprocess.run([config["python"],str(ROOT/"agent_worker.py")],input=json.dumps(request),
            text=True,capture_output=True,timeout=240,cwd=ROOT)
        if completed.returncode:raise ValueError("Browser task failed. Check the model configuration or site access.")
        findings=json.loads(completed.stdout)
        rows=normalize(findings,source,identity)
        import sqlite3
        report=dict(ok=True,rows=rows,note="Browser Agent observations. Check field excerpts before relying on them.",
                    source=source,url=url,checked=datetime.now(timezone.utc).isoformat(timespec="minutes"))
        if rows:
            with sqlite3.connect(db_path,timeout=10) as db:
                db.execute("INSERT OR REPLACE INTO cache_en VALUES(?,?,?,?)",
                    (jobs[job_id]["model"],source,time.time(),json.dumps(report)))
        with guard:jobs[job_id].update(status="completed",rows=rows,note=findings.get("note","Task complete.")[:600],report=report)
    except (ValueError,OSError,subprocess.SubprocessError):
        with guard:jobs[job_id].update(status="failed",note="Browser task failed or timed out. Existing listings are retained.")
