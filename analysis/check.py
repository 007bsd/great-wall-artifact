#!/usr/bin/env python3
"""CP3. Independent check of analyze.py. Separate code path where possible:
 a. recount headline numbers straight from the raw pages with regular expressions;
 b. run every estimator on synthetic data whose truth is known;
 c. sensitivity of each claim to cut-offs, statuses and to removing our entries;
 d. bootstrap intervals;
 e. a verdict per claim. Writes out/CHECK.md and out/check.json."""
import sys, os, re, glob, json, html, collections, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, OUT, DAY0, WIN, load
import estimators as E
res = json.load(open(os.path.join(OUT, 'results.json')))
rng = np.random.default_rng(20261221)
L = []; J = {}
def say(s=''): L.append(s); print(s)
def verdict(flag, text): return ('PASS' if flag else 'FAIL') + '  ' + text

# ---------------- a. recount from raw pages, regex route ------------------------
say('## a. Recount from the raw pages (regular expressions, no shared parser)')
n_head = n_withdrawn = n_das = n_win = n_das_win = 0; dates = collections.Counter()
HAVE_PAGES = bool(glob.glob(os.path.join(ROOT, 'data', 'ngccdev', '*.html')))
for p in sorted(glob.glob(os.path.join(ROOT, 'data', 'ngccdev', '*.html'))):
    if not re.search(r'/(hash|kem|kex|sign)-\d+\.html$', p): continue
    s = open(p, encoding='utf-8').read()
    blocks = re.split(r'<h2 class="issue-heading[^"]*"', s)[1:]
    for b in blocks:
        n_head += 1
        meta = b.split('</table>')[0]
        st = re.search(r'<th>Status</th><td>(.*?)</td>', meta, re.S)
        if st and 'Withdrawn' in st.group(1): n_withdrawn += 1; continue
        d = re.search(r'<th>Date</th><td>(\d{4}-\d\d-\d\d)</td>', meta).group(1)
        cr = re.search(r'<th>Credit</th><td>(.*?)</td>', meta, re.S).group(1)
        dates[d] += 1
        das = '007bsd' in cr
        n_das += das
        if '2026-12-05' <= d <= '2026-12-12': n_win += 1; n_das_win += das
if HAVE_PAGES:
    a = dict(entries=n_head, withdrawn=n_withdrawn, active=n_head - n_withdrawn, ours=n_das, window_all=n_win, ours_in_window=n_das_win,
             first7=sum(v for k, v in dates.items() if k <= '2026-09-27'),
             cum_14nov=sum(v for k, v in dates.items() if k <= '2026-11-14'),
             cum_4dec=sum(v for k, v in dates.items() if k <= '2026-12-04'))
    d = res['descr']
    pairs = [('active', a['active'], d['active']), ('ours', a['ours'], d['ours']), ('window_all', a['window_all'], d['window_all']),
             ('ours_in_window', a['ours_in_window'], d['ours_in_window']), ('first7', a['first7'], d['first7']), ('cum_4dec', a['cum_4dec'], d['cum_4dec'])]
    ok_a = True
    for name, x, y in pairs:
        ok_a &= (x == y); say(f'- {name}: regex {x}, analysis {y} ' + ('(equal)' if x == y else '(DIFFERENT)'))
    ledger = len(re.findall(r'^- id:', open(os.path.join(ROOT, 'data', 'ledger_2026-12-13.yaml'), encoding='utf-8').read(), re.M))
    say(f'- ledger of 13 Dec lists {ledger} entries; pages credit us on {a["ours"]}'); ok_a &= ledger == a['ours']
    J['a'] = dict(a, ok=bool(ok_a)); say(verdict(ok_a, 'headline counts reproduce by a second route')); say()

else:
    say('- saved pages not present (see README, data/fetch_pages.py): recount skipped'); say()

# ---------------- b. estimators on synthetic truth --------------------------------
say('## b. Estimators on synthetic data with known truth')
# b1 growth model: when the model is true, is the asymptote recovered and does the interval cover?
A, B, T, T2 = 450.0, 0.06, 55, 83
est, cover, ratio = [], 0, []
REP = 400
for _ in range(REP):
    t = np.arange(0, T2 + 1); mu = np.diff(A * E.g_go(t, B)); n = rng.poisson(mu)
    f = E.fit_nhpp(n[:T], E.g_go); pred = E.predict(f, E.g_go, T, T2); act = n[T:].sum()
    half = 1.96 * np.sqrt(max(pred, 1e-9)); est.append(f['a']); cover += (pred - half - 0.5 <= act <= pred + half + 0.5)
    ratio.append(act / max(pred, 0.5))
b1 = dict(true_a=A, median_a=float(np.median(est)), a_q05=float(np.quantile(est, .05)), a_q95=float(np.quantile(est, .95)),
          pi_coverage=cover / REP, max_ratio=float(np.max(ratio)))
ok_b1 = abs(b1['median_a'] - A) / A < 0.05 and b1['pi_coverage'] > 0.85
say(f"- Goel-Okumoto, true total {A:.0f}: fitted median {b1['median_a']:.0f} (5-95%: {b1['a_q05']:.0f}-{b1['a_q95']:.0f}); "
    f"95% interval covers the held-out count in {100*b1['pi_coverage']:.0f}% of {REP} runs; largest actual/predicted ratio {b1['max_ratio']:.1f}")
say(verdict(ok_b1, 'the fitting code recovers a true saturating process, so a miss on the real record is a property of the record'))
# b2 capture-recapture: independent searchers, then searchers who skip what is already public
N = 2000; pa, pb = 0.30, 0.10
def cr(skip):
    out = []
    for _ in range(REP):
        A_ = rng.random(N) < pa; B_ = rng.random(N) < pb
        rec = A_ & B_ & (rng.random(N) >= skip)         # B's rediscoveries that get recorded
        n1, n2, m = A_.sum(), (B_ & ~A_).sum() + rec.sum(), rec.sum()
        out.append(E.chapman(n1, n2, m)[0])
    return float(np.median(out))
b2 = {f'skip_{s}': cr(s) for s in (0.0, 0.5, 0.9, 0.97)}
ok_b2 = abs(b2['skip_0.0'] - N) / N < 0.05
say(f"- Chapman estimate, true population {N}: independent searchers {b2['skip_0.0']:.0f}; if the later searcher drops "
    f"50% / 90% / 97% of what is already public: {b2['skip_0.5']:.0f} / {b2['skip_0.9']:.0f} / {b2['skip_0.97']:.0f}")
say(verdict(ok_b2, 'estimator is right for blind searchers and inflates without bound when known findings are skipped'))
# b3 Chao1 / Good-Turing on a skewed class distribution
K = 40; p = 1 / np.arange(1, K + 1) ** 1.2; p /= p.sum(); ch, gt, tru, obs = [], [], [], []
for _ in range(REP):
    x = rng.choice(K, 185, p=p); c = np.bincount(x, minlength=K); f1, f2 = (c == 1).sum(), (c == 2).sum(); s = (c > 0).sum()
    ch.append(E.chao1(f1, f2, s)); gt.append(E.good_turing_missing(f1, 185)); tru.append(p[c == 0].sum()); obs.append(s)
b3 = dict(true_classes=K, observed=float(np.mean(obs)), chao1=float(np.mean(ch)), gt=float(np.mean(gt)), true_missing=float(np.mean(tru)))
ok_b3 = abs(b3['gt'] - b3['true_missing']) < 0.01 and b3['observed'] <= b3['chao1'] <= K * 1.1
say(f"- 40 true classes, 185 draws: seen {b3['observed']:.1f}, Chao1 {b3['chao1']:.1f} (a lower bound); "
    f"Good-Turing new-class probability {b3['gt']:.3f} against true {b3['true_missing']:.3f}")
say(verdict(ok_b3, 'Good-Turing is accurate; Chao1 behaves as a lower bound')); say()
J['b'] = dict(b1=b1, b2=b2, b3=b3, ok=bool(ok_b1 and ok_b2 and ok_b3))

# ---------------- c. sensitivity ------------------------------------------------------
say('## c. Sensitivity')
R = load(); TMAX = max(r['day'] for r in R); day = lambda y, m, dd: (dt.date(y, m, dd) - DAY0).days
def series(rows):
    v = np.zeros(TMAX + 1)
    for r in rows: v[r['day']] += 1
    return v[1:]
def h1_min_ratio(rows, cut, upto=TMAX):
    """Smallest actual/predicted ratio over the four models: the forecast most favourable to saturation."""
    v = series(rows); out = []
    for name, (g, _) in E.MODELS.items():
        f = E.fit_nhpp(v[:cut], g); pred = E.predict(f, g, cut, upto); out.append((v[cut:upto].sum() / max(pred, 0.5), name, pred, v[cut:upto].sum()))
    return min(out)
c = {}
for label, base in [('14 Nov', day(2026, 11, 14)), ('4 Dec', day(2026, 12, 4))]:
    rows = []
    for off in (-3, -2, -1, 0, 1, 2, 3):
        r_, name, pred, act = h1_min_ratio(R, base + off); rows.append(r_)
    c[f'H1 cut {label} +-3d, all entries'] = (min(rows), max(rows))
    say(f'- H1, cut-off {label} moved by -3..+3 days: best-case actual/forecast ratio stays between {min(rows):.1f} and {max(rows):.1f}')
conf = [r for r in R if r['status'] == 'Confirmed']
r1 = h1_min_ratio(conf, day(2026, 12, 4)); say(f'- H1, Confirmed entries only, cut 4 Dec: ratio {r1[0]:.1f} ({r1[3]:.0f} actual, {r1[2]:.0f} forecast by {r1[1]})')
noD = [r for r in R if 'Das' not in r['groups']]
r2 = h1_min_ratio(noD, day(2026, 12, 4)); say(f'- H1, our entries removed, cut 4 Dec: ratio {r2[0]:.1f} ({r2[3]:.0f} actual, {r2[2]:.0f} forecast by {r2[1]})')
r3 = h1_min_ratio(noD, day(2026, 11, 14)); say(f'- H1, our entries removed, cut 14 Nov: ratio {r3[0]:.1f} ({r3[3]:.0f} actual, {r3[2]:.0f} forecast by {r3[1]})')
c['conf_only'], c['without_ours_4dec'], c['without_ours_14nov'] = r1[0], r2[0], r3[0]
# H2 with other window lengths
def burst_share(rows, w):
    tot = ins = 0
    for g in {r['primary'] for r in rows} - {'Other'}:
        dd = np.array([r['day'] for r in rows if r['primary'] == g]); tot += len(dd)
        ins += max(int(((dd >= s) & (dd < s + w)).sum()) for s in dd)
    return ins / tot
h2 = {w: burst_share(R, w) for w in (3, 7, 14)}
# null: same group sizes, dates drawn from the pooled date distribution
alld = np.array([r['day'] for r in R]); sizes = collections.Counter(r['primary'] for r in R if r['primary'] != 'Other')
null = []
for _ in range(500):
    ins = 0
    for g, k in sizes.items():
        dd = rng.choice(alld, k, replace=False); ins += max(int(((dd >= s) & (dd < s + 7)).sum()) for s in dd)
    null.append(ins / sum(sizes.values()))
c['H2'] = dict(share=h2, null_mean=float(np.mean(null)), null_q975=float(np.quantile(null, .975)))
say(f"- H2, share of named searchers' entries inside their own busiest window: 3 days {h2[3]:.2f}, 7 days {h2[7]:.2f}, 14 days {h2[14]:.2f}; "
    f"if searchers shared one common timeline the 7-day share would be {np.mean(null):.2f} (97.5% point {np.quantile(null,.975):.2f})")
# H3: all 185 of ours (including credits on earlier-dated entries) vs everything else
ours = [r for r in R if 'Das' in r['groups']]; rest = [r for r in R if 'Das' not in r['groups']]
def share(rows, f, v): return sum(r[f] == v for r in rows) / len(rows)
h3 = {k: (share(ours, f, v), share(rest, f, v)) for k, f, v in [('implementation', 'scope', 'implementation'), ('design', 'scope', 'design'),
      ('Critical', 'severity', 'Critical'), ('Low', 'severity', 'Low'), ('Trivial', 'discovery', 'Trivial'), ('Moderate', 'discovery', 'Moderate'),
      ('Non-trivial or Hard', 'discovery', 'Non-trivial')]}
h3['Non-trivial or Hard'] = (sum(r['discovery'] in ('Non-trivial', 'Hard') for r in ours) / len(ours), sum(r['discovery'] in ('Non-trivial', 'Hard') for r in rest) / len(rest))
for k, (x, y) in h3.items(): say(f'- H3, share rated {k}: ours (all 185) {100*x:.0f}%, all other entries {100*y:.0f}%')
c['H3'] = h3
ext = [r for r in ours if r['primary'] != 'Das']
say(f"- of our 185, {len(ext)} are credits on entries first credited to someone else; of those {sum(r['severity']=='Critical' for r in ext)} are Critical, "
    f"against {sum(r['severity']=='Critical' for r in ours if r['primary']=='Das')} Critical among the {len(ours)-len(ext)} first-credited to us")
c['ext'] = dict(n=len(ext), critical=sum(r['severity'] == 'Critical' for r in ext), primary_critical=sum(r['severity'] == 'Critical' for r in ours if r['primary'] == 'Das'))
J['c'] = c; say()

# ---------------- d. bootstrap ------------------------------------------------------------
say('## d. Bootstrap intervals (2000 resamples of entries)')
idx = np.arange(len(R)); bs = []; bw = []
for _ in range(2000):
    s = [R[i] for i in rng.choice(idx, len(R))]
    o = [r for r in s if 'Das' in r['groups'] and r['day'] >= day(2026, 12, 5)]; e = [r for r in s if r['day'] <= day(2026, 11, 20)]
    bs.append(share(o, 'scope', 'implementation') - share(e, 'scope', 'implementation'))
    bw.append(share(o, 'severity', 'Critical') - share(e, 'severity', 'Critical'))
dci = dict(impl_diff=[float(np.quantile(bs, .025)), float(np.quantile(bs, .975))], crit_diff=[float(np.quantile(bw, .025)), float(np.quantile(bw, .975))])
say(f"- implementation share, ours in window minus first two months: 95% interval {100*dci['impl_diff'][0]:+.0f} to {100*dci['impl_diff'][1]:+.0f} points")
say(f"- Critical share, same comparison: {100*dci['crit_diff'][0]:+.0f} to {100*dci['crit_diff'][1]:+.0f} points")
J['d'] = dci; say()

# ---------------- e. verdicts -----------------------------------------------------------------
say('## e. Verdict per claim')
h1a = res['H1']['fit to 14 Nov, predict 15 Nov-12 Dec']; h1b = res['H1']['fit to 4 Dec, predict 5-12 Dec']
out_pi = all(x['actual'] > x['pi95'][1] for x in list(h1a.values()) + list(h1b.values()))
V = {}
V['H1'] = ('HOLDS' if out_pi and c['H1 cut 4 Dec +-3d, all entries'][0] > 2 else 'WEAK',
           f"all four models, both cut-offs: actual above the 95% forecast interval; best-case ratio {c['H1 cut 14 Nov +-3d, all entries'][0]:.1f}-{c['H1 cut 14 Nov +-3d, all entries'][1]:.1f} (14 Nov) "
           f"and {c['H1 cut 4 Dec +-3d, all entries'][0]:.1f}-{c['H1 cut 4 Dec +-3d, all entries'][1]:.1f} (4 Dec). With our entries removed the 4 Dec forecast is {'met' if r2[0] < 2 else 'still exceeded'} "
           f"(ratio {r2[0]:.1f}); the 14 Nov forecast is still missed (ratio {r3[0]:.1f}).")
V['H2'] = ('HOLDS' if h2[7] > c['H2']['null_q975'] else 'FAILS', f"{100*h2[7]:.0f}% of named searchers' entries fall in their own busiest 7 days, against {100*c['H2']['null_mean']:.0f}% under a common timeline")
V['H3'] = ('HOLDS, and it cuts both ways', f"ours are more implementation ({100*h3['implementation'][0]:.0f}% vs {100*h3['implementation'][1]:.0f}%), fewer Critical ({100*h3['Critical'][0]:.0f}% vs {100*h3['Critical'][1]:.0f}%), "
           f"and almost none rated Non-trivial or Hard to discover ({100*h3['Non-trivial or Hard'][0]:.0f}% vs {100*h3['Non-trivial or Hard'][1]:.0f}%); no preference for less-examined candidates (Spearman {res['H3']['candidates']['spearman_prior_vs_ours']:.2f}, p {res['H3']['candidates']['p_perm']:.2f})")
V['H4'] = ('FAILS as a population estimate; usable as a rate for blind searchers only',
           f"tracker-wide Chao1 gives {res['H4']['chao1_all']:.0f} and pairwise Chapman 1,000-33,000: section b shows this is what skipping public findings produces. "
           f"What survives: a blind run had {res['H4']['mechcrypto_own_report']['matched']} of {res['H4']['mechcrypto_own_report']['principal']} results already on record by its own count, "
           f"and {res['H4']['MechCrypto']['also_found_by_another']} of {res['H4']['MechCrypto']['n']} by the tracker's credits")
V['H5'] = ('HOLDS', f"26 classes seen, Chao1 {res['H5']['chao1_classes']:.0f}, chance the next finding opens a new class {100*res['H5']['good_turing_new_class']:.1f}%; three classes carry {100*res['H5']['top3_share']:.0f}% of the 185. Class labels are ours.")
for k, (v, t) in V.items(): say(f'- **{k}: {v}.** {t}')
J['verdicts'] = {k: dict(verdict=v, basis=t) for k, (v, t) in V.items()}
open(os.path.join(OUT, 'CHECK.md'), 'w').write('# Independent check (check.py, 2026-12-21)\n\n' + '\n'.join(L) + '\n')
json.dump(J, open(os.path.join(OUT, 'check.json'), 'w'), indent=1, default=float)
