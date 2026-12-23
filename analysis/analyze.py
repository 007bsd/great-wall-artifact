#!/usr/bin/env python3
"""CP2. Run the planned analyses on analysis/out/record.csv -> out/results.json."""
import sys, os, json, csv, collections, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import estimators as E
C = collections.Counter
R = load(); res = {}
day = lambda d: (d - DAY0).days
TMAX = day(dt.date(2026, 12, 12))                     # last entry date in the snapshot
daily = np.zeros(TMAX + 1); 
for r in R: daily[r['day']] += 1
daily = daily[1:]                                     # index 0 = day 1 = 21 Sep
cum = np.cumsum(daily)
D = lambda y, m, d: day(dt.date(y, m, d))
W0, W1 = day(WIN[0]), day(WIN[1])

# ---- descriptive --------------------------------------------------------------
inw = [r for r in R if W0 <= r['day'] <= W1]
ours = [r for r in R if 'Das' in r['groups']]
roll7 = np.convolve(daily, np.ones(7), 'valid')
res['descr'] = dict(
    active=len(R), ours=len(ours), ours_primary=sum(r['primary'] == 'Das' for r in ours),
    ours_in_window=sum(W0 <= r['day'] <= W1 for r in ours),
    ours_earlier_dated=sum(r['day'] < W0 for r in ours),
    window_all=len(inw), window_days=W1 - W0 + 1,
    window_rate=len(inw) / (W1 - W0 + 1),
    first7=int(daily[:7].sum()), first8=int(daily[:8].sum()),
    cum_20nov=int(cum[D(2026, 11, 20) - 1]), cum_4dec=int(cum[W0 - 2]),
    quiet_18oct_14nov=int(daily[D(2026, 10, 18) - 1:D(2026, 11, 14)].sum()),
    quiet_rate=float(daily[D(2026, 10, 18) - 1:D(2026, 11, 14)].sum() / 28),
    pre_21nov_4dec=int(daily[D(2026, 11, 21) - 1:D(2026, 12, 4)].sum()),
    pre_rate=float(daily[D(2026, 11, 21) - 1:D(2026, 12, 4)].sum() / 14),
    busiest7=[dict(start=str(DAY0 + dt.timedelta(days=int(i) + 1)), n=int(roll7[i]))
              for i in np.argsort(-roll7)[:1]],
    last7=int(daily[-7:].sum()),
    dispersion_daily=float(daily.var() / daily.mean()),
    candidates_ours=len({r['cand'] for r in ours}),
)

# ---- H1: reliability-growth models, out of sample ------------------------------
h1 = {}
for name, T, T2 in [('fit to 14 Nov, predict 15 Nov-12 Dec', D(2026, 11, 14), TMAX),
                    ('fit to 4 Dec, predict 5-12 Dec', W0 - 1, TMAX)]:
    rows = {}
    actual = float(cum[T2 - 1] - cum[T - 1])
    for mname, (g, finite) in E.MODELS.items():
        f = E.fit_nhpp(daily[:T], g)
        pred = E.predict(f, g, T, T2)
        wk = daily[:T][:T // 7 * 7].reshape(-1, 7).sum(1)
        ew = np.array([E.predict(f, g, 7 * i, 7 * i + 7) for i in range(len(wk))])
        phi = float(((wk - ew) ** 2 / ew).sum() / max(len(wk) - 2, 1))     # over-dispersion
        half = 1.96 * np.sqrt(max(phi, 1.0) * pred)
        rows[mname] = dict(a=f['a'], b=f['b'], aic=f['aic'], finite=finite, at_edge=f['at_edge'],
                           total_at_fit=float(cum[T - 1]),
                           asymptote=f['a'] if finite else None,
                           remaining_forecast=(f['a'] - cum[T - 1]) if finite else None,
                           predicted=pred, pi95=[max(pred - half, 0), pred + half],
                           dispersion=phi, actual=actual, ratio=actual / pred if pred > 0 else None)
    h1[name] = rows
# rolling Goel-Okumoto estimate of the final total
roll = []
for T in range(10, TMAX + 1):
    f = E.fit_nhpp(daily[:T], E.g_go)
    roll.append(dict(day=T, date=str(DAY0 + dt.timedelta(days=T)), total=float(cum[T - 1]),
                     asymptote=f['a'], at_edge=f['at_edge']))
h1['rolling_go'] = roll
res['H1'] = h1

# ---- H2: bursts by searcher ------------------------------------------------------
h2 = {}; inside = 0; rows = []
for g in sorted({r['primary'] for r in R}):
    days = np.array(sorted(r['day'] for r in R if r['primary'] == g))
    best, start = 0, None
    for s in days:
        k = int(((days >= s) & (days < s + 7)).sum())
        if k > best: best, start = k, s
    rows.append(dict(group=g, n=len(days), busiest7=best, share=best / len(days),
                     start=str(DAY0 + dt.timedelta(days=int(start))),
                     first=str(DAY0 + dt.timedelta(days=int(days[0]))), last=str(DAY0 + dt.timedelta(days=int(days[-1])))))
    if g != 'Other': inside += best
named = sum(x['n'] for x in rows if x['group'] != 'Other')
h2['groups'] = sorted(rows, key=lambda x: -x['n'])
h2['named_total'] = named; h2['named_in_own_busiest7'] = inside; h2['share'] = inside / named
weeks = []
for w in range((TMAX + 6) // 7):
    seg = [r for r in R if w * 7 < r['day'] <= w * 7 + 7]
    c = C(r['primary'] for r in seg)
    weeks.append(dict(week=w + 1, start=str(DAY0 + dt.timedelta(days=w * 7 + 1)), n=len(seg),
                      top=c.most_common(1)[0][0] if seg else None,
                      top_share=c.most_common(1)[0][1] / len(seg) if seg else None, by=dict(c)))
h2['weeks'] = weeks
res['H2'] = h2

# ---- H3: composition -------------------------------------------------------------
def period(r):
    if r['day'] <= D(2026, 11, 20): return 'A: 21 Sep-20 Nov'
    if r['day'] < W0: return 'B: 21 Nov-4 Dec'
    return 'C: 5-12 Dec, ours' if 'Das' in r['groups'] else 'D: 5-12 Dec, others'
h3 = {}
for field in ['scope', 'severity', 'discovery', 'family', 'status']:
    t = collections.defaultdict(C)
    for r in R: t[period(r)][r[field]] += 1
    h3[field] = {p: dict(c) for p, c in sorted(t.items())}
    sub = [r for r in R if period(r)[0] in 'AC']
    chi, v, p = E.perm_chi2([period(r)[0] for r in sub], [r[field] for r in sub], n_perm=5000)
    h3[field + '_test_A_vs_C'] = dict(chi2=chi, cramers_v=v, p_perm=p, n=len(sub))
prior = C(r['cand'] for r in R if r['day'] < W0)
mine = C(r['cand'] for r in R if r['day'] >= W0 and 'Das' in r['groups'])
cands = sorted({r['cand'] for r in load(active_only=False)})
rho, p = E.spearman([prior[c] for c in cands], [mine[c] for c in cands], n_perm=5000)
h3['candidates'] = dict(n=len(cands), touched_in_window=sum(mine[c] > 0 for c in cands),
                        prior_median=float(np.median([prior[c] for c in cands])),
                        prior_median_touched=float(np.median([prior[c] for c in cands if mine[c] > 0])),
                        prior_median_untouched=float(np.median([prior[c] for c in cands if mine[c] == 0])),
                        spearman_prior_vs_ours=rho, p_perm=p)
res['H3'] = h3

# ---- H4: recorded independent rediscovery -----------------------------------------
h4 = {}
for g in ['MechCrypto', 'LK-Hunter', 'CryptVerify', 'Xiong-Wang', 'Saarinen', 'Das']:
    mineg = [r for r in R if g in r['indep']]
    m = sum(len(r['indep']) >= 2 for r in mineg)
    rest = sum(1 for r in R if r['indep'] - {g})
    N, se = E.chapman(rest, len(mineg), m)
    h4[g] = dict(n=len(mineg), also_found_by_another=m, share=m / len(mineg),
                 wilson95=E.wilson(m, len(mineg)), others_n=rest, chapman_N=N, chapman_se=se)
k = C(len(r['indep']) for r in R)
h4['capture_counts'] = dict(k); h4['chao1_all'] = E.chao1(k[1], k[2], len(R))
h4['mechcrypto_own_report'] = dict(principal=115, no_matching_public_entry=57, matched=58, share_matched=58 / 115,
                                   wilson95=E.wilson(58, 115), source='ePrint 2026/3050 abstract, snapshot 24 Nov')
res['H4'] = h4

# ---- H5: defect classes within our 185 ---------------------------------------------
T = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'entries.csv'), encoding='utf-8')))
ab = C(r['type'] for r in T); f = C(ab.values()); n = sum(ab.values())
cl_c = collections.defaultdict(set)
for r in T: cl_c[r['type']].add(r['candidate'])
res['H5'] = dict(n=n, classes=len(ab), f1=f[1], f2=f[2], good_turing_new_class=E.good_turing_missing(f[1], n),
                 chao1_classes=E.chao1(f[1], f[2], len(ab)), abundances=dict(ab.most_common()),
                 candidates_per_class={k: len(v) for k, v in sorted(cl_c.items(), key=lambda x: -len(x[1]))[:6]},
                 top3_share=sum(v for _, v in ab.most_common(3)) / n)

json.dump(res, open(os.path.join(OUT, 'results.json'), 'w'), indent=1, default=float)
np.save(os.path.join(OUT, 'daily.npy'), daily)
print('wrote results.json')
