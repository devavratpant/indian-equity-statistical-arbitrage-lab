import threading, datetime as dt
from pathlib import Path
from fastapi import FastAPI, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, Response
from plotly.offline import get_plotlyjs
from . import data, research, actions

app = FastAPI(); state = dict(running=False, done=0, total=0, message="")

@app.get("/", response_class=HTMLResponse)
def home(): return (Path(__file__).parent/"index.html").read_text(encoding="utf-8")

@app.get("/plotly.js")
def plotly(): return Response(get_plotlyjs(), media_type="application/javascript")

@app.post("/api/fetch")
def fetch(start: dt.date, end: dt.date, segments: str = "cm,fo"):
    if state["running"]: raise HTTPException(409, "A fetch is already running")
    state["running"] = True
    threading.Thread(target=data.fetch, args=(start,end,segments.split(","),state), daemon=True).start()
    return state

@app.post("/api/import")
async def imp(file: UploadFile):
    try: data.save(await file.read(), "manual:"+file.filename)
    except Exception as e: raise HTTPException(400, f"Could not parse: {e}")
    return {"ok":True}

@app.get("/api/status")
def status():
    h = data.history(); ok = [r for r in h if r["status"]=="ok"]
    days = sorted({r["date"] for r in ok if r["segment"]=="cm"})
    fo = sorted((data.ROOT/"fo").glob("*.parquet"))
    universe = sorted(data.pd.read_parquet(fo[-1]).symbol.unique()) if fo else []
    return dict(job=state, days=len(days), latest=days[-1] if days else None, history=h[-100:][::-1], fo_universe=universe)

@app.get("/api/discover")
def discover(symbols: str):
    s = [x.strip().upper() for x in symbols.split(",") if x.strip()]
    if len(s) > 60: raise HTTPException(400, "Use at most 60 symbols per run")
    return research.discover(s)

@app.get("/api/pair")
def pair(a: str, b: str, entry: float=2, exit: float=.5, stop: float=4, cost_bps: float=10):
    if len(research.panel([a,b]).dropna()) < 250: raise HTTPException(400, "Need at least 250 common dates")
    return research.analyse(a,b,entry,exit,stop,cost_bps)

@app.get("/api/review")
def review(symbols: str):
    s = [x.strip().upper() for x in symbols.split(",") if x.strip()]
    p = research.raw_panel(s)
    d = data.pd.Series(p.index)
    gaps = [dict(after=str(d[i-1].date()), before=str(d[i].date())) for i in d.index[d.diff().dt.days > 5]]
    return dict(jumps=actions.jumps(p), gaps=gaps)

@app.post("/api/action")
def action(symbol: str, ex_date: str, factor: float):
    try: actions.add(symbol.upper(), ex_date, factor)
    except ValueError as e: raise HTTPException(400, str(e))
    return {"ok": True}

@app.get("/api/walkforward")
def walk(a: str, b: str, entry: float=2, exit: float=.5, stop: float=4, cost_bps: float=10):
    if len(research.panel([a,b]).dropna()) < 280: raise HTTPException(400, "Need at least 280 common dates")
    return research.walkforward(a,b,252,126,entry,exit,stop,cost_bps)

from . import study
job = dict(running=False, message="")

@app.post("/api/study")
def start_study():
    if job["running"]: raise HTTPException(409, "Study already running")
    job.update(running=True, message="Starting")
    threading.Thread(target=study.run, args=(job,), daemon=True).start()
    return job

@app.get("/api/study")
def get_study(): return dict(job=job, result=study.latest())

@app.get("/api/universe")
def universe(): return sorted(study.SECTOR)
