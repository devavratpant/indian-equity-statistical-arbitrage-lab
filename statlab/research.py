"""Theoretical cash-price research. Parameters are frozen on the formation window (first 70%)."""
import itertools
import numpy as np, pandas as pd
from statsmodels.tsa.stattools import coint
from .data import load
from . import actions

def raw_panel(symbols):
    f = load("cm"); f = f[f.symbol.isin(symbols)]
    return f.pivot_table(index="date", columns="symbol", values="close").sort_index()

def panel(symbols):
    return actions.adjust(raw_panel(symbols))

def suspects(symbols):
    return sorted({j["symbol"] for j in actions.jumps(raw_panel(symbols))})

def fit(x):
    n = int(len(x)*0.7); tr = x.iloc[:n]
    a, b = x.columns
    beta, alpha = np.polyfit(tr[b], tr[a], 1)
    s = x[a] - alpha - beta*x[b]; st = s.iloc[:n]
    phi = np.polyfit(st.shift().iloc[1:], st.iloc[1:], 1)[0]
    hl = float(-np.log(2)/np.log(phi)) if 0 < phi < 1 else None
    return n, float(beta), s, (s-st.mean())/st.std(), hl

def discover(symbols):
    p = panel(symbols); bad = suspects(symbols); out = []
    for a,b in itertools.combinations(sorted(p.columns),2):
        x = np.log(p[[a,b]].dropna())
        if len(x) < 250: continue
        n,beta,s,z,hl = fit(x); tr = x.iloc[:n]
        out.append(dict(a=a,b=b,obs=len(x),corr=float(tr.diff().corr().iloc[0,1]),
            p=float(coint(tr[a],tr[b])[1]),beta=beta,half_life=hl,spread_vol=float(s.iloc[:n].std()),
            z=float(z.iloc[-1]),suspect=a in bad or b in bad))
    m = len(out); run = 1.0
    for rank,r in sorted(enumerate(sorted(out,key=lambda r:r["p"]),1), reverse=True):  # Benjamini-Hochberg
        run = min(run, r["p"]*m/rank); r["p_adj"] = run
        r["eligible"] = bool(run<0.05 and r["beta"]>0 and r["half_life"] and 2<=r["half_life"]<=60 and not r["suspect"])
    return out

def analyse(a,b,entry=2.0,exit=0.5,stop=4.0,cost_bps=10.0):
    a,b = sorted([a,b]); p = panel([a,b]).dropna(); x = np.log(p)
    n,beta,s,z,hl = fit(x[[a,b]]); max_hold = int(2*hl) if hl else 20
    wa, wb = 1/(1+abs(beta)), beta/(1+abs(beta))
    trades=[]; equity=[1.0]; pos=0; armed=True; i=n+1
    qa=qb=0.0; value=1.0
    for i in range(n+1,len(p)):
        sig = z.iloc[i-1]                      # yesterday's signal, today's fill
        if pos: value += qa*(p[a].iloc[i]-p[a].iloc[i-1]) - qb*(p[b].iloc[i]-p[b].iloc[i-1])
        if abs(sig) < entry: armed = True
        if pos:
            held = i-start
            why = "target" if -pos*sig <= exit else "stop" if abs(sig)>=stop else "time" if held>=max_hold else "end" if i==len(p)-1 else None
            if why:
                value -= (abs(qa)*p[a].iloc[i]+abs(qb)*p[b].iloc[i])*cost_bps/1e4
                trades.append(dict(entry=str(p.index[start].date()),exit=str(p.index[i].date()),
                    side=f"{'long' if pos>0 else 'short'} {a}",days=held,reason=why,ret=value/opened-1))
                pos=0; armed=False
        elif armed and entry<=abs(sig)<stop and i<len(p)-1 and beta>0:
            pos = -int(np.sign(sig)); start=i; opened=value
            qa = pos*value*wa/p[a].iloc[i]; qb = pos*value*wb/p[b].iloc[i]
            value -= value*(abs(wa)+abs(wb))*cost_bps/1e4
        equity.append(value)
    eq = np.array(equity); r = np.diff(eq)/eq[:-1]
    return dict(a=a,b=b,beta=beta,half_life=hl,split=str(p.index[n].date()),
        dates=[str(d.date()) for d in p.index], na=list(p[a]/p[a].iloc[0]), nb=list(p[b]/p[b].iloc[0]),
        z=list(z), equity=equity, eq_dates=[str(d.date()) for d in p.index[n:n+len(equity)]], trades=trades,
        stats=dict(total_return=eq[-1]-1, max_drawdown=float((eq/np.maximum.accumulate(eq)-1).min()),
            sharpe=float(r.mean()/r.std()*np.sqrt(252)) if r.std()>0 else None,
            trades=len(trades), win_rate=float(np.mean([t["ret"]>0 for t in trades])) if trades else None),
        suspects=suspects([a,b]))

def walkforward(a, b, train=252, test=126, entry=2.0, exit=0.5, stop=4.0, cost_bps=10.0):
    """Refit on each formation window; trade the next window only if the pair passed in formation."""
    a,b = sorted([a,b]); p = panel([a,b]).dropna(); x = np.log(p[[a,b]])
    value, curve, dates, folds = 1.0, [], [], []
    for start in range(0, len(p)-train-20, test):
        tr = x.iloc[start:start+train]; end = min(start+train+test, len(p))
        beta, alpha = np.polyfit(tr[b], tr[a], 1)
        s = x[a]-alpha-beta*x[b]; st = s.iloc[start:start+train]; z = (s-st.mean())/st.std()
        phi = np.polyfit(st.shift().iloc[1:], st.iloc[1:], 1)[0]
        hl = float(-np.log(2)/np.log(phi)) if 0 < phi < 1 else None
        pv = float(coint(tr[a], tr[b])[1])
        ok = bool(pv < 0.05 and beta > 0 and hl and 2 <= hl <= 60)
        v0, pos, armed, n_tr = value, 0, True, 0
        w = 1/(1+abs(beta)); c = cost_bps/1e4
        for i in range(start+train, end):
            if pos:
                value += qa*(p[a].iat[i]-p[a].iat[i-1]) - qb*(p[b].iat[i]-p[b].iat[i-1])
            sig = z.iat[i-1]                       # signal at previous close
            if abs(sig) < entry: armed = True
            if pos:
                if -pos*sig <= exit or abs(sig) >= stop or i-opened >= 2*hl or i == end-1:
                    value -= (abs(qa)*p[a].iat[i]+abs(qb)*p[b].iat[i])*c; pos = 0; armed = False
            elif ok and armed and entry <= abs(sig) < stop and i < end-1:
                pos = -int(np.sign(sig)); opened = i; n_tr += 1
                qa = pos*value*w/p[a].iat[i]; qb = pos*value*beta*w/p[b].iat[i]
                value -= value*c
            curve.append(value); dates.append(str(p.index[i].date()))
        folds.append(dict(formation_from=str(p.index[start].date()), test_from=str(p.index[start+train].date()),
            test_to=str(p.index[end-1].date()), p=pv, beta=float(beta), half_life=hl, passed=ok, trades=n_tr, ret=value/v0-1))
    return dict(folds=folds, dates=dates, equity=curve)
