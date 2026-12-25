"""Universe walk-forward with rules fixed before results. Sector labels are CURRENT, not point-in-time."""
import itertools, json, datetime as dt
import numpy as np, pandas as pd
from statsmodels.tsa.stattools import coint
from . import data, actions, research

_S = dict(
 psu_bank="SBIN BANKBARODA PNB CANBK UNIONBANK INDIANB BANKINDIA",
 pvt_bank="HDFCBANK ICICIBANK AXISBANK KOTAKBANK INDUSINDBK FEDERALBNK IDFCFIRSTB BANDHANBNK RBLBANK AUBANK",
 nbfc="BAJFINANCE BAJAJFINSV CHOLAFIN SHRIRAMFIN MUTHOOTFIN MANAPPURAM LICHSGFIN PFC RECLTD IRFC",
 insure_amc="SBILIFE HDFCLIFE ICICIPRULI ICICIGI LICI HDFCAMC",
 it="TCS INFY HCLTECH WIPRO TECHM MPHASIS COFORGE PERSISTENT LTIM LTTS OFSS TATAELXSI KPITTECH",
 metals="TATASTEEL JSWSTEEL JINDALSTEL SAIL HINDALCO VEDL NMDC NATIONALUM HINDZINC",
 oil_gas="RELIANCE BPCL HINDPETRO IOC ONGC OIL GAIL PETRONET IGL MGL",
 power="NTPC POWERGRID TATAPOWER ADANIGREEN ADANIENSOL NHPC JSWENERGY TORNTPOWER SJVN",
 cement="ULTRACEMCO AMBUJACEM SHREECEM DALBHARAT ACC JKCEMENT RAMCOCEM GRASIM",
 auto="MARUTI M&M BAJAJ-AUTO HEROMOTOCO EICHERMOT TVSMOTOR ASHOKLEY MOTHERSON BOSCHLTD BHARATFORG EXIDEIND",
 pharma="SUNPHARMA DRREDDY CIPLA DIVISLAB LUPIN AUROPHARMA BIOCON ALKEM TORNTPHARM ZYDUSLIFE GLENMARK LAURUSLABS",
 consumer="HINDUNILVR ITC NESTLEIND BRITANNIA DABUR MARICO GODREJCP COLPAL TATACONSUM VBL",
 capgoods="LT SIEMENS ABB BHEL BEL HAL CUMMINSIND POLYCAB HAVELLS CGPOWER",
 realty="DLF GODREJPROP OBEROIRLTY PRESTIGE PHOENIXLTD LODHA")
SECTOR = {s: k for k, v in _S.items() for s in v.split()}
FORM, TEST = 252, 126

def futures_on(day):
    files = [f for f in sorted((data.ROOT/"fo").glob("*.parquet")) if f.stem <= str(day)]
    return set(pd.read_parquet(files[-1]).symbol) if files else set()

def trade(y, z, beta, hl, cost):
    """y: test prices (A,B). z: z-score aligned to y, starting one day earlier."""
    a, b = y.iloc[:,0].to_numpy(), y.iloc[:,1].to_numpy()
    value, pos, armed, n, w = 1.0, 0, True, 0, 1/(1+beta); path = [1.0]
    for i in range(1, len(a)):
        if pos: value += qa*(a[i]-a[i-1]) - qb*(b[i]-b[i-1])
        sig = z[i-1]
        if abs(sig) < 2: armed = True
        if pos:
            if -pos*sig <= .5 or abs(sig) >= 4 or i-opened >= 2*hl or i == len(a)-1:
                value -= (abs(qa)*a[i]+abs(qb)*b[i])*cost; pos = 0; armed = False
        elif armed and 2 <= abs(sig) < 4 and i < len(a)-1:
            pos = -int(np.sign(sig)); opened = i; n += 1
            qa = pos*value*w/a[i]; qb = pos*value*beta*w/b[i]; value -= value*cost
        path.append(value)
    return value-1, n

def run(state):
    try:
        syms = sorted(SECTOR)
        raw = research.raw_panel(syms)
        todo = actions.jumps(raw)
        if todo:
            state["message"] = f"Review {len(todo)} price jumps first (Data Terminal, universe review)."; return
        p = actions.adjust(raw); starts = list(range(0, len(p)-FORM-20, TEST)); windows = []; picks = []
        for k, s in enumerate(starts):
            form = p.iloc[s:s+FORM]; test = p.iloc[s+FORM-1:s+FORM+TEST]
            live = futures_on(form.index[-1].date())
            ok = [c for c in p.columns if c in live and form[c].notna().mean() > .95]
            cand = []
            pairs = [(a,b) for a,b in itertools.combinations(sorted(ok),2) if SECTOR[a] == SECTOR[b]]
            for j,(a,b) in enumerate(pairs):
                if j % 25 == 0: state["message"] = f"Window {k+1}/{len(starts)}: pair {j}/{len(pairs)}"
                x = np.log(form[[a,b]].dropna())
                cand.append((float(coint(x[a],x[b])[1]), a, b))
            cand.sort(); m = len(cand)
            cut = max([r for r,c in enumerate(cand,1) if c[0] <= .05*r/m], default=0)   # Benjamini-Hochberg
            res = {10: [], 20: []}
            for pv,a,b in cand[:cut]:
                x = np.log(form[[a,b]].dropna()); beta, alpha = np.polyfit(x[b], x[a], 1)
                st = x[a]-alpha-beta*x[b]; phi = np.polyfit(st.shift().iloc[1:], st.iloc[1:], 1)[0]
                hl = -np.log(2)/np.log(phi) if 0 < phi < 1 else None
                if not (beta > 0 and hl and 2 <= hl <= 60): continue
                y = test[[a,b]].ffill().dropna(); ly = np.log(y)
                z = ((ly[a]-alpha-beta*ly[b]-st.mean())/st.std()).to_numpy()
                row = dict(window=k+1, a=a, b=b, sector=SECTOR[a], p=pv, beta=float(beta), half_life=float(hl))
                for c in res:
                    r, n = trade(y, z, beta, hl, c/1e4); res[c].append(r); row[f"ret_{c}bps"] = r; row["trades"] = n
                picks.append(row)
            windows.append(dict(window=k+1, test_from=str(test.index[1].date()), test_to=str(test.index[-1].date()),
                tested=m, selected=len(res[10]), ret_10bps=float(np.mean(res[10])) if res[10] else 0.0,
                ret_20bps=float(np.mean(res[20])) if res[20] else 0.0))
        wins = {c: sum(w[f"ret_{c}bps"] > 0 for w in windows) for c in (10,20)}
        passed = all(v > len(windows)/2 for v in wins.values())
        out = dict(run=dt.datetime.now().isoformat(timespec="seconds"), data_to=str(p.index[-1].date()),
            verdict=f"{'PASS' if passed else 'FAIL'}: profitable windows {wins[10]}/{len(windows)} at 10 bps, {wins[20]}/{len(windows)} at 20 bps (theoretical)",
            windows=windows, pairs=picks)
        (data.ROOT/"runs").mkdir(exist_ok=True)
        (data.ROOT/"runs"/f"study_{dt.datetime.now():%Y%m%d_%H%M%S}.json").write_text(json.dumps(out))
        state["message"] = "Done."
    except Exception as e: state["message"] = f"Failed: {e}"
    finally: state["running"] = False

def latest():
    f = sorted((data.ROOT/"runs").glob("study_*.json"))
    return json.loads(f[-1].read_text()) if f else None
