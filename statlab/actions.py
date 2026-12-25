"""Price-jump review. Nothing is adjusted until the user confirms a factor (stored in data/actions.csv)."""
import pandas as pd
from . import data
RATIOS = [1/10, 1/5, 1/4, 1/3, 2/5, 1/2, 3/5, 2/3, 3/4, 2, 5, 10]

def read():
    p = data.ROOT/"actions.csv"
    return pd.read_csv(p, parse_dates=["ex_date"]) if p.exists() else pd.DataFrame(columns=["symbol","ex_date","factor"])

def add(symbol, ex_date, factor):
    if not 0 < factor <= 20: raise ValueError("factor must be above 0 and at most 20")
    a = read(); ex = pd.Timestamp(ex_date)
    a = a[~((a.symbol == symbol) & (a.ex_date == ex))]
    a.loc[len(a)] = [symbol, ex, factor]
    a.to_csv(data.ROOT/"actions.csv", index=False)

def adjust(p):
    p = p.copy()
    for r in read().itertuples():
        if r.symbol in p: p.loc[p.index < r.ex_date, r.symbol] *= r.factor
    return p

def reviewed():
    return {(r.symbol, r.ex_date) for r in read().itertuples()}

def jumps(p):
    """Unreviewed daily moves above 20%. p must be raw prices."""
    done, out = reviewed(), []
    for s in p:
        x = p[s].dropna(); r = x/x.shift()
        for d, v in r[(r-1).abs() > 0.2].items():
            if (s, d) in done: continue
            best = min(RATIOS, key=lambda k: abs(v/k-1))
            out.append(dict(symbol=s, ex_date=str(d.date()), price_ratio=float(v),
                            suggested=round(best, 4) if abs(v/best-1) < 0.06 else None))
    return out
