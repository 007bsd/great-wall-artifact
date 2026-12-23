#!/usr/bin/env python3
"""CP4. Figures from out/results.json, out/check.json and out/record.csv only.
House style (v2): drawn at final size (text width 5.37in) in Computer Modern so
type matches the paper; ink and greys for the record, one hue (teal) for this
work, tracker hues for severity only; no titles inside figures."""
import sys, os, json, datetime as dt, collections, csv, re
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, OUT, DAY0, WIN, load
import estimators as E
FIG = os.path.join(ROOT, 'analysis', 'fig')
res = json.load(open(os.path.join(OUT, 'results.json'))); chk = json.load(open(os.path.join(OUT, 'check.json')))
daily = np.load(os.path.join(OUT, 'daily.npy')); cum = np.cumsum(daily); T = len(daily)
W = 5.37
INK, INK2, GRID, AXIS = '#1a1a1a', '#5a5a5a', '#E8E6DF', '#9a9a9a'
OURS, OURS_BG, OTHER, FILL = '#B5532F', '#F6E6DD', '#B4B4B4', '#F1EFE8'
SEV = {'Low': '#BFCDD9', 'Medium': '#8AA1B6', 'High': '#4E6A85', 'Critical': '#1E3148'}
GREY = ['#3c3c3c', '#7d7d7d', '#b4b4b4', '#dcdcdc']
plt.rcParams.update({'font.family': 'cmr10', 'font.size': 8.5, 'mathtext.fontset': 'cm', 'axes.unicode_minus': False,
                     'axes.formatter.use_mathtext': True, 'axes.edgecolor': AXIS, 'axes.linewidth': .5,
                     'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'text.color': INK,
                     'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42,
                     'xtick.major.size': 2.5, 'ytick.major.size': 0, 'xtick.major.width': .5, 'axes.axisbelow': True,
                     'xtick.labelsize': 8, 'ytick.labelsize': 8})
date = lambda d: DAY0 + dt.timedelta(days=int(d))
dates = [date(i + 1) for i in range(T)]
def day(y, m, d): return (dt.date(y, m, d) - DAY0).days
W0, W1 = day(2026, 12, 5), day(2026, 12, 12)
def months(ax):
    ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15])); ax.xaxis.set_major_formatter(mdates.DateFormatter('%-d %b'))
def save(fig, name):
    fig.savefig(os.path.join(FIG, name + '.pdf'), bbox_inches='tight', pad_inches=.02)
    fig.savefig(os.path.join(FIG, name + '.png'), dpi=200, bbox_inches='tight', pad_inches=.02); plt.close(fig)
R = load()

# ---- Figure: the record, its forecasts, and who arrived -----------------------------------
fig, ax = plt.subplots(figsize=(W, 2.75))
ax.axvspan(date(W0) - dt.timedelta(hours=12), date(W1) + dt.timedelta(hours=12), color=OURS_BG, lw=0)
ax.fill_between(dates, cum, step='post', color=FILL, lw=0)
for label, cut, model in [('14 Nov', day(2026, 11, 14), 'Goel-Okumoto'), ('4 Dec', W0 - 1, 'Power law')]:
    g = E.MODELS[model][0]; f = E.fit_nhpp(daily[:cut], g)
    tt = np.arange(cut, T + 1); mean = cum[cut - 1] + np.array([E.predict(f, g, cut, t) for t in tt])
    key = 'fit to 14 Nov, predict 15 Nov-12 Dec' if label == '14 Nov' else 'fit to 4 Dec, predict 5-12 Dec'
    phi = max(res['H1'][key][model]['dispersion'], 1.0); half = 1.96 * np.sqrt(phi * (mean - cum[cut - 1]))
    xs = [date(t) for t in tt]
    ax.fill_between(xs, mean - half, mean + half, color=INK2, alpha=.13, lw=0)
    ax.plot(xs, mean, color=INK2, lw=1, ls=(0, (4, 2.5)))
    ax.plot([date(cut)], [cum[cut - 1]], 'o', ms=3.6, color='white', mec=INK2, mew=1)
    ax.annotate(f'forecast: {mean[-1]:.0f}', (xs[-1], mean[-1]), xytext=(5, 0), textcoords='offset points', va='center', fontsize=8, color=INK2, annotation_clip=False)
ax.step(dates, cum, where='post', color=INK, lw=1.2)
ax.annotate(f'recorded: {int(cum[-1])}', (dates[-1], cum[-1]), xytext=(5, 0), textcoords='offset points', va='center', fontsize=8.5, annotation_clip=False)
for d_, txt, h in [(day(2026, 9, 21), '21 Sep\nevaluation opens', 940), (day(2026, 11, 14), '14 Nov\nquiet weeks end', 940),
                   (day(2026, 11, 28), '28 Nov\nMechCrypto', 800), (day(2026, 12, 5), '5 Dec\nthis work', 940)]:
    ax.plot([date(d_), date(d_)], [cum[max(d_ - 1, 0)], h - 70], color=AXIS, lw=.5, ls=(0, (2, 2)))
    a, b = txt.split('\n'); col = OURS if 'this work' in txt else INK2
    ha = 'right' if 'MechCrypto' in txt else 'left'; xo = dt.timedelta(days=-1 if ha == 'right' else 0.6)
    ax.text(date(d_) + xo, h, a, fontsize=7.5, color=col, ha=ha, va='bottom'); ax.text(date(d_) + xo, h - 62, b, fontsize=7.5, color=INK, ha=ha, va='bottom')
ax.set_ylim(0, 1000); ax.set_yticks([0, 200, 400, 600, 800]); ax.grid(axis='y', color=GRID, lw=.5); months(ax)
ax.set_xlim(dates[0] - dt.timedelta(days=1), date(T + 1)); ax.set_ylabel('entries on the tracker')
fig.subplots_adjust(left=.085, right=.835, top=.985, bottom=.1)
fig.savefig(os.path.join(FIG, 'fig_forecast.pdf')); fig.savefig(os.path.join(FIG, 'fig_forecast.png'), dpi=200); plt.close(fig)

# ---- Figure: all eight forecasts ---------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(W, 1.55), gridspec_kw={'wspace': .55})
for ax, key, ttl in zip(axes, ['fit to 14 Nov, predict 15 Nov-12 Dec', 'fit to 4 Dec, predict 5-12 Dec'],
                        ['fitted to 14 Nov, for 15 Nov to 12 Dec', 'fitted to 4 Dec, for 5 to 12 Dec']):
    ms = ['Goel-Okumoto', 'Delayed S-shaped', 'Musa-Okumoto', 'Power law']; y = np.arange(4)[::-1]
    pred = [res['H1'][key][m]['predicted'] for m in ms]; hi = [res['H1'][key][m]['pi95'][1] for m in ms]; act = res['H1'][key][ms[0]]['actual']
    ax.barh(y, pred, height=.55, color=OTHER, lw=0)
    for yy, p, h in zip(y, pred, hi):
        ax.plot([p, h], [yy, yy], color=INK2, lw=.7); ax.plot([h, h], [yy - .14, yy + .14], color=INK2, lw=.7)
        ax.text(h + act * .025, yy, f'{p:.0f}', va='center', fontsize=8, color=INK2)
    ax.axvline(act, color=INK, lw=1.2); ax.text(act, 3.62, f'recorded {act:.0f}', ha='right', va='bottom', fontsize=8)
    ax.set_yticks(y); ax.set_yticklabels(ms); ax.set_xlim(0, act * 1.04); ax.set_ylim(-.6, 3.6)
    ax.spines['left'].set_visible(False); ax.grid(axis='x', color=GRID, lw=.5); ax.set_xlabel('new entries, ' + ttl, fontsize=8)
save(fig, 'fig_forecast_models')

# ---- Figure: contributors by week ---------------------------------------------------------------
info = {g['group']: g for g in res['H2']['groups']}
names = {'Das': 'this work', 'Saarinen': 'Saarinen', 'LK-Hunter': 'LK-PQC-Hunter', 'Xiong-Wang': 'Xiong, Wang', 'Kr0emer-Peng': 'Kr0emer, Peng',
         'Sun': 'Sun', 'Feussner': 'Feussner', 'MechCrypto': 'MechCrypto', 'ShanghaiAI': 'Shanghai AI Lab', 'PQC-X': 'PQC-X', 'Other': 'all others'}
grp = [g for g in names if g != 'Other']
order = sorted(grp, key=lambda g: np.median([r['day'] for r in R if r['primary'] == g])) + ['Other']
NW = 12
def shade(base, t):                      # white -> base colour
    c = np.array(matplotlib.colors.to_rgb(base)); return tuple(1 - (1 - c) * (0.10 + 0.90 * t))
fig, ax = plt.subplots(figsize=(W, 3.05))
for row, g in enumerate(order):
    y = len(order) - 1 - row
    wk = np.zeros(NW)
    for r in R:
        if r['primary'] == g: wk[min((r['day'] - 1) // 7, NW - 1)] += 1
    base = OURS if g == 'Das' else '#2a2a2a'
    for w in range(NW):
        n = int(wk[w]); t = min(np.sqrt(n / 110.0), 1.0)
        ax.add_patch(plt.Rectangle((w + .04, y + .07), .92, .86, color=shade(base, t) if n else '#F5F3EE', lw=0))
        if n: ax.text(w + .5, y + .47, str(n), ha='center', va='center', fontsize=8, color='white' if t > .5 else INK)
    ax.text(-.2, y + .47, names[g], ha='right', va='center', fontsize=8.5, color=INK)
    ax.text(NW + .95, y + .47, f"{info[g]['n']}", ha='right', va='center', fontsize=8.5)
    if g != 'Other': ax.text(NW + 2.05, y + .47, f"{100*info[g]['share']:.0f}%", ha='right', va='center', fontsize=8.5, color=INK2)
for w in range(NW):
    d0 = date(7 * w + 1); ax.text(w + .5, len(order) + .12, f'{d0.day}\n{d0.strftime("%b")}', ha='center', va='bottom', fontsize=7.2, color=INK2, linespacing=1.0)
ax.text(-.2, len(order) + .12, 'week\nbeginning', ha='right', va='bottom', fontsize=7.2, color=INK2, linespacing=1.0)
ax.text(NW + .95, len(order) + .12, 'entries', ha='right', va='bottom', fontsize=7.2, color=INK2)
ax.text(NW + 2.05, len(order) + .12, 'busiest\n7 days', ha='right', va='bottom', fontsize=7.2, color=INK2, linespacing=1.0)
ax.set_xlim(-3.3, NW + 2.15); ax.set_ylim(-.05, len(order) + 1.0); ax.axis('off')
fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
fig.savefig(os.path.join(FIG, 'fig_bursts.pdf')); fig.savefig(os.path.join(FIG, 'fig_bursts.png'), dpi=200); plt.close(fig)

# ---- Figure: composition ------------------------------------------------------------------------------
ours = [r for r in R if 'Das' in r['groups']]; rest = [r for r in R if 'Das' not in r['groups']]
panels = [('Scope', 'scope', ['design', 'implementation', 'side-channel'], [GREY[0], GREY[2], GREY[3]]),
          ('Severity', 'severity', ['Critical', 'High', 'Medium', 'Low'], [SEV[k] for k in ['Critical', 'High', 'Medium', 'Low']]),
          ('Discovery', 'discovery', ['Hard', 'Non-trivial', 'Moderate', 'Trivial'], GREY)]
fig, axes = plt.subplots(3, 1, figsize=(W, 2.75), gridspec_kw={'hspace': .85})
for ax, (title, f, cats, cols) in zip(axes, panels):
    for yy, (lab, rows) in enumerate([(f'other entries ({len(rest)})', rest), (f'this work ({len(ours)})', ours)]):
        c = collections.Counter(r[f] for r in rows); tot = sum(c[k] for k in cats); left = 0
        for k, col in zip(cats, cols):
            w = 100 * c[k] / tot
            ax.barh(yy, w, left=left, height=.66, color=col, edgecolor='white', lw=1)
            if w >= 5:
                dark = col in (GREY[0], GREY[1], SEV['Critical'], SEV['High'])
                ax.text(left + w / 2, yy, f'{w:.0f}%', ha='center', va='center', fontsize=8, color='white' if dark else INK)
            left += w
        ax.text(-1.5, yy, lab, ha='right', va='center', fontsize=8.5, color=INK)
    ax.set_xlim(0, 100); ax.set_ylim(-.5, 1.5); ax.axis('off')
    ax.text(-30, 2.1, title, fontsize=8.5, va='center', color=INK2)
    x = 0
    for k, col in zip(cats, cols):
        ax.add_patch(plt.Rectangle((x, 1.92), 1.8, .36, color=col, clip_on=False)); ax.text(x + 2.6, 2.1, k, fontsize=8, va='center', color=INK2); x += 6 + 1.75 * len(k)
save(fig, 'fig_composition')

# ---- Figure: defect classes -----------------------------------------------------------------------------
ab = res['H5']['abundances']; ks = list(ab)[::-1]; cpc = res['H5']['candidates_per_class']
fig, ax = plt.subplots(figsize=(W, 4.7))
ax.barh(range(len(ks)), [ab[k] for k in ks], height=.62, color=OURS, lw=0)
for i, k in enumerate(ks):
    ax.text(ab[k] + .7, i, f'{ab[k]}' + (f'   in {cpc[k]} candidates' if k in cpc and ab[k] >= 18 else ''), va='center', fontsize=8, color=INK2)
ax.set_yticks(range(len(ks))); ax.set_yticklabels(ks, fontsize=8, color=INK); ax.set_ylim(-.7, len(ks) - .3)
ax.grid(axis='x', color=GRID, lw=.5); ax.spines['left'].set_visible(False); ax.set_xlabel('findings'); ax.set_xlim(0, 70)
save(fig, 'fig_classes')

# ---- Figure: simulated capture-recapture --------------------------------------------------------------------
b2 = chk['b']['b2']; xs = [0, 50, 90, 97]; ys = [b2['skip_0.0'], b2['skip_0.5'], b2['skip_0.9'], b2['skip_0.97']]
fig, ax = plt.subplots(figsize=(W * .56, 1.9))
ax.bar(range(4), ys, width=.55, color=OTHER, lw=0); ax.axhline(2000, color=INK, lw=.9, ls=(0, (4, 2.5)))
ax.text(3.4, 2600, 'true size\n2,000', va='bottom', ha='left', fontsize=8, linespacing=1.0); ax.set_xlim(-.55, 4.35)
for i, yv in enumerate(ys): ax.text(i, yv + 700, f'{yv:,.0f}', ha='center', fontsize=8, color=INK2)
ax.set_xticks(range(4)); ax.set_xticklabels([f'{x}%' for x in xs]); ax.set_xlabel('share of public findings not re-reported (simulated)')
ax.set_ylabel('estimated size'); ax.set_yticks([0, 10000, 20000, 30000]); ax.set_yticklabels(['0', '10,000', '20,000', '30,000']); ax.grid(axis='y', color=GRID, lw=.5); ax.set_ylim(0, 36000)
save(fig, 'fig_recapture_sim')

# ---- Figure: all 119 candidates -------------------------------------------------------------------------------
ourc = collections.defaultdict(list)
for r in ours: ourc[r['cand']].append(r['severity'])
rank = ['Low', 'Medium', 'High', 'Critical']
fams = [('sign', 'Signatures', 34), ('kem', 'KEMs', 41), ('kex', 'Key exchange', 9), ('hash', 'Hash functions', 35)]
PER = 21; EMPTY = '#F1EFE8'
fig, ax = plt.subplots(figsize=(W, 3.42)); y = 0.0
for fam, lab, n in fams:
    nrows = (n + PER - 1) // PER
    for rr in range(nrows):
        lo, hi = rr * PER + 1, min((rr + 1) * PER, n)
        if rr == 0: ax.text(-1.9, y, lab, ha='right', va='center', fontsize=8.5)
        ax.text(-.25, y, f'{lo}' if lo == hi else f'{lo}-{hi}', ha='right', va='center', fontsize=6.8, color=INK2)
        for i in range(lo, hi + 1):
            c = f'{fam}-{i:02d}'; sv = ourc.get(c); col = SEV[max(sv, key=rank.index)] if sv else EMPTY
            x = i - lo
            ax.add_patch(plt.Rectangle((x + .05, y - .45), .9, .9, color=col, lw=0))
            if sv: ax.text(x + .5, y - .03, str(len(sv)), ha='center', va='center', fontsize=8, color=INK if col in (SEV['Medium'], SEV['Low']) else 'white')
        y -= 1.0
    y -= .38
x = 0; yl = 1.05
for k in ['Critical', 'High', 'Medium', 'Low']:
    ax.add_patch(plt.Rectangle((x, yl - .28), .56, .56, color=SEV[k], lw=0)); ax.text(x + .8, yl - .02, k, fontsize=8, va='center', color=INK2); x += 1.7 + .42 * len(k)
ax.add_patch(plt.Rectangle((x, yl - .28), .56, .56, color=EMPTY, lw=0)); ax.text(x + .8, yl - .02, 'no finding of this work', fontsize=8, va='center', color=INK2)
nC = sum(r['severity'] == 'Critical' for r in ours)
for i, (big, small) in enumerate([(str(len(ours)), 'findings credited'), (f'{len(ourc)} of 119', 'candidates'), (str(nC), 'rated Critical'), ('8', 'days')]):
    xc = -7.1 + (PER + 7.15) * (i + .5) / 4
    ax.text(xc, 4.25, big, ha='center', va='center', fontsize=19, color=INK)
    ax.text(xc, 3.2, small, ha='center', va='center', fontsize=8, color=INK2)
ax.plot([-7.1, PER + .05], [2.35, 2.35], color=GRID, lw=.6)
ax.set_xlim(-7.1, PER + .05); ax.set_ylim(y + .75, 5.1); ax.axis('off'); ax.set_aspect('equal')
fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
save(fig, 'fig_map')

# ---- Figure: signatures needed against the query budget ----------------------------------------------------------
rows = [('Rhyme-256, -384, -512', 16.6, 16.9, True), ('BiT-256, -512', 22.2, 22.8, True), ('DARTS-256, -512', 24.8, 26.7, True),
        ('CS-256, -512', 31.5, 32.1, True), ('ATLAS-256, -512', 31.0, 51.1, False), ('CEDRUS+C-256 to -512', 64.03, 64.11, False)]
fig, ax = plt.subplots(figsize=(W, 2.3))
ax.axvspan(80, 88, color='#F1EFE8', lw=0)
for xv, lab in [(64, r'$2^{64}$ messages'), (80, r'$2^{80}$ queries')]:
    ax.axvline(xv, color=INK2, lw=.8, ls=(0, (4, 2.5))); ax.text(xv - .8, len(rows) - .35, lab, ha='right', va='center', fontsize=8, color=INK)
ax.text(84, len(rows) - .35, 'outside\nbudget', ha='center', va='center', fontsize=7.2, color=INK2, linespacing=1.0)
for i, (lab, lo, hi, meas) in enumerate(rows):
    y = len(rows) - 1.25 - i
    ax.plot([lo, hi], [y, y], color=OURS, lw=3.2, alpha=.35, solid_capstyle='round')
    ax.plot([lo, hi], [y, y], 'o', ms=5.2, color=OURS if meas else 'white', mec=OURS, mew=1.3)
    txt = (r'$2^{%.1f}$' % lo) if hi - lo < .5 and lab.startswith('CEDRUS') else (r'$2^{%.1f}$ to $2^{%.1f}$' % (lo, hi))
    if lab.startswith('CEDRUS'): ax.text(lo - 1.6, y, 'below its claimed level from ' + r'$2^{64.03}$', ha='right', va='center', fontsize=8, color=INK2)
    else: ax.text(hi + 1.6, y, txt, ha='left', va='center', fontsize=8, color=INK2)
ax.set_yticks([len(rows) - 1.25 - i for i in range(len(rows))]); ax.set_yticklabels([r[0] for r in rows], color=INK, fontsize=8.5)
ax.set_xlim(10, 88); ax.set_ylim(-.9, len(rows) + .1); ax.set_xticks(range(16, 81, 8)); ax.set_xticklabels([r'$2^{%d}$' % v for v in range(16, 81, 8)])
ax.grid(axis='x', color=GRID, lw=.5); ax.spines['left'].set_visible(False); ax.set_xlabel('signatures needed')
ax.plot([], [], 'o', ms=5.2, color=OURS, mec=OURS, mew=1.3, label='measured'); ax.plot([], [], 'o', ms=5.2, color='white', mec=OURS, mew=1.3, label='analytic estimate')
ax.legend(loc='center left', bbox_to_anchor=(.385, .60), frameon=False, fontsize=8, handletextpad=.3, labelcolor=INK2, ncol=1, borderaxespad=.2)
save(fig, 'fig_budget')
print('figures written to', FIG, '| candidates with a finding of ours:', len(ourc))
