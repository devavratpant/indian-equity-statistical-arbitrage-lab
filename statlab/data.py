"""NSE bhavcopy ingestion. Raw files are kept; one normalised parquet per segment and date."""
import io, json, time, zipfile, datetime as dt
from pathlib import Path
import pandas as pd, requests

ROOT = Path("data"); BASE = "https://nsearchives.nseindia.com/content/"
COLS = ["date","symbol","expiry","open","high","low","close","settle","volume","oi","lot"]

def url(seg, d):
    if d >= dt.date(2024, 7, 8):
        return f"{BASE}{seg}/BhavCopy_NSE_{seg.upper()}_0_0_0_{d:%Y%m%d}_F_0000.csv.zip"
    m = d.strftime("%b").upper()
    folder = "EQUITIES" if seg == "cm" else "DERIVATIVES"
    return f"{BASE}historical/{folder}/{d.year}/{m}/{seg}{d:%d}{m}{d.year}bhav.csv.zip"

def parse(raw):
    if raw[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(raw)); raw = z.read(z.namelist()[0])
    f = pd.read_csv(io.BytesIO(raw)); f.columns = f.columns.str.strip()
    if "TckrSymb" in f:
        fo = f.FinInstrmTp.isin(["STF"]).any()
        f = f[f.FinInstrmTp == "STF"] if fo else f[f.SctySrs == "EQ"]
        m = dict(TradDt="date",TckrSymb="symbol",XpryDt="expiry",OpnPric="open",HghPric="high",LwPric="low",
                 ClsPric="close",SttlmPric="settle",TtlTradgVol="volume",OpnIntrst="oi",NewBrdLotQty="lot")
    elif "INSTRUMENT" in f:
        fo = True; f = f[f.INSTRUMENT == "FUTSTK"]
        m = dict(TIMESTAMP="date",SYMBOL="symbol",EXPIRY_DT="expiry",OPEN="open",HIGH="high",LOW="low",
                 CLOSE="close",SETTLE_PR="settle",CONTRACTS="volume",OPEN_INT="oi")
    else:
        fo = False; f = f[f.SERIES == "EQ"]
        m = dict(TIMESTAMP="date",SYMBOL="symbol",OPEN="open",HIGH="high",LOW="low",CLOSE="close",TOTTRDQTY="volume")
    f = f.rename(columns=m).reindex(columns=COLS)
    for c in ("date","expiry"):
        f[c] = pd.to_datetime(f[c], format="mixed", errors="coerce")
    if f.empty or f.date.isna().any(): raise ValueError("no usable rows or unreadable dates")
    return ("fo" if fo else "cm"), f

def save(raw, source):
    seg, f = parse(raw); day = f.date.iloc[0].date()
    for sub in ("raw", seg): (ROOT/sub).mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%dT%H%M%S%f")
    (ROOT/"raw"/f"{seg}_{day}_{stamp}").write_bytes(raw)   # every version retained
    f.to_parquet(ROOT/seg/f"{day}.parquet", index=False)   # repeat fetch cannot duplicate
    log(dict(segment=seg, date=str(day), rows=len(f), source=source, status="ok"))

def log(rec):
    ROOT.mkdir(exist_ok=True)
    rec["retrieved"] = dt.datetime.now().isoformat(timespec="seconds")
    with open(ROOT/"fetch_log.jsonl","a") as h: h.write(json.dumps(rec)+"\n")

def history():
    p = ROOT/"fetch_log.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []

def fetch(start, end, segments, state):
    days = [d.date() for d in pd.bdate_range(start, end)]
    s = requests.Session(); s.headers.update({"User-Agent":"Mozilla/5.0 stat-arb-research"})
    state.update(running=True, done=0, total=len(days)*len(segments), message="")
    try:
        for d in days:
            for seg in segments:
                if not (ROOT/seg/f"{d}.parquet").exists():
                    try:
                        r = s.get(url(seg,d), timeout=30)
                        if r.status_code in (403, 429):
                            state["message"] = f"NSE refused the request (HTTP {r.status_code}). Stopped. Use file import."
                            log(dict(segment=seg,date=str(d),status=state["message"])); return
                        r.raise_for_status(); save(r.content, url(seg,d))
                    except Exception as e:
                        state["message"] = f"{seg} {d}: {e}"
                        log(dict(segment=seg,date=str(d),status=str(e)[:200]))
                    time.sleep(1.5)
                state["done"] += 1
    finally: state["running"] = False

def load(seg):
    files = sorted((ROOT/seg).glob("*.parquet"))
    return pd.concat(map(pd.read_parquet, files)) if files else pd.DataFrame(columns=COLS)
