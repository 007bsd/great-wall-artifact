#!/usr/bin/env python3
"""Rolling-origin forecast test and the concentration share without our entries.
Reads out/record.csv; writes out/rolling.json and gen/tab_rolling.tex. numpy only."""
import sys, os, json, collections, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, OUT, DAY0, load
import estimators as E
R = load()
TMAX = (dt.date(2026, 12, 12) - DAY0).days
H = 28                                               # forecast horizon in days

def series(rows):
    d = np.zeros(TMAX + 1)
    for r in rows: d[r['day']] += 1
    return d[1:]

def forecasts(daily, T, T2):
    """Point forecast and 95% upper limit of each model fitted to days 1..T, for days T+1..T2."""
    out = {}
    for name, (g, _) in E.MODELS.items():
        f = E.fit_nhpp(daily[:T], g); pred = E.predict(f, g, T, T2)
        wk = daily[:T][:T // 7 * 7].reshape(-1, 7).sum(1)
        ew = np.array([E.predict(f, g, 7 * i, 7 * i + 7) for i in range(len(wk))])
        phi = float(((wk - ew) ** 2 / ew).sum() / max(len(wk) - 2, 1))
        out[name] = (float(pred), float(pred + 1.96 * np.sqrt(max(phi, 1.0) * pred)))
    return out

def rolling(rows):
    daily = series(rows); cum = np.cumsum(daily); res = []
    for T in range(14, TMAX - 6):                    # at least two weeks of data, one week ahead
        T2 = min(T + H, TMAX); fc = forecasts(daily, T, T2)
        best = max(fc, key=lambda k: fc[k][0])
        res.append(dict(day=T, date=str(DAY0 + dt.timedelta(days=T)), held=int(cum[T - 1]), horizon=T2 - T,
                        top_model=best, top_forecast=fc[best][0], top_upper=max(v[1] for v in fc.values()),
                        actual=int(cum[T2 - 1] - cum[T - 1])))
    return res

def summary(res):
    n = len(res)
    return dict(origins=n,
                above_top_forecast=sum(r['actual'] > r['top_forecast'] for r in res),
                above_every_interval=sum(r['actual'] > r['top_upper'] for r in res),
                below_half_top_forecast=sum(r['actual'] < r['top_forecast'] / 2 for r in res),
                inside=sum(r['top_forecast'] / 2 <= r['actual'] <= r['top_upper'] for r in res))

out = {}
allr = rolling(R); out['all'] = dict(rows=allr, summary=summary(allr))
noours = [r for r in R if 'Das' not in r['groups']]
nr = rolling(noours); out['without_ours'] = dict(rows=nr, summary=summary(nr))

# concentration by contributor, with and without the entries first-credited to us
def burst(rows, w=7, drop=()):
    tot = ins = 0
    for g in {r['primary'] for r in rows} - {'Other'} - set(drop):
        dd = np.array([r['day'] for r in rows if r['primary'] == g]); tot += len(dd)
        ins += max(int(((dd >= s) & (dd < s + w)).sum()) for s in dd)
    return ins, tot
def null(rows, drop=(), n=500, seed=1):
    rng = np.random.default_rng(seed)
    alld = np.array([r['day'] for r in rows])
    sizes = collections.Counter(r['primary'] for r in rows if r['primary'] not in ('Other',) + tuple(drop))
    v = []
    for _ in range(n):
        ins = 0
        for g, k in sizes.items():
            dd = rng.choice(alld, k, replace=False); ins += max(int(((dd >= s) & (dd < s + 7)).sum()) for s in dd)
        v.append(ins / sum(sizes.values()))
    return float(np.mean(v)), float(np.quantile(v, .975))
conc = {}
for label, rows, drop in [('all', R, ()), ('without_ours', [r for r in R if r['primary'] != 'Das'], ('Das',)),
                          ('without_ours_and_single_day', [r for r in R if r['primary'] != 'Das'], ('Das', 'MechCrypto'))]:
    rows = [r for r in rows if r['primary'] not in drop[1:]]
    i, t = burst(rows, drop=drop); m, q = null(rows, drop=drop)
    conc[label] = dict(inside=i, total=t, share=i / t, null_mean=m, null_q975=q)
out['concentration'] = conc
json.dump(out, open(os.path.join(OUT, 'rolling.json'), 'w'), indent=1)

# table: one origin per week, up to the last origin before our reports enter the record
def table(rows):
    L = [r'\begin{tabular}{@{}lrrrrr@{}}', r'\toprule',
         r'Fitted to & Entries held & Days ahead & Highest forecast & 95\% upper & Recorded \\', r'\midrule']
    for r in rows:
        if (r['day'] - 55) % 7 or r['day'] > 69: continue
        d = dt.date.fromisoformat(r['date'])
        L.append(f"{d.day} {d.strftime('%b')} & {r['held']} & {r['horizon']} & {r['top_forecast']:.0f} & {r['top_upper']:.0f} & {r['actual']} \\\\")
    return '\n'.join(L + [r'\bottomrule', r'\end{tabular}']) + '\n'
os.makedirs(os.path.join(ROOT, 'gen'), exist_ok=True)
open(os.path.join(ROOT, 'gen', 'tab_rolling.tex'), 'w').write(table(allr))
print(json.dumps(dict(all=out['all']['summary'], without_ours=out['without_ours']['summary'], conc=conc), indent=1))
