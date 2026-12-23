"""Estimators used by analyze.py. numpy only."""
import numpy as np

# ---- reliability-growth models: mean function m(t) = a * g(t; b) -------------
def g_go(t, b):    return 1.0 - np.exp(-b * t)                     # Goel-Okumoto (finite a)
def g_dss(t, b):   return 1.0 - (1.0 + b * t) * np.exp(-b * t)     # delayed S-shaped (finite a)
def g_mo(t, b):    return np.log1p(b * t)                          # Musa-Okumoto (unbounded)
def g_pow(t, b):   return np.power(t, b)                           # power law / Duane (unbounded)
MODELS = {'Goel-Okumoto': (g_go, True), 'Delayed S-shaped': (g_dss, True),
          'Musa-Okumoto': (g_mo, False), 'Power law': (g_pow, False)}

def fit_nhpp(counts, g):
    """MLE for daily counts n_1..n_T under a Poisson process with mean a*g(t;b).
    a is profiled out (a = N / g(T)); b by log-grid then golden section."""
    n = np.asarray(counts, float); T = len(n); t = np.arange(0, T + 1, dtype=float)
    N = n.sum()
    def nll(logb):
        b = np.exp(logb); gg = g(t, b); d = np.diff(gg)
        if gg[-1] <= 0 or np.any(d <= 0): return np.inf
        a = N / gg[-1]
        return -(np.sum(n * np.log(a * d)) - a * gg[-1])
    grid = np.linspace(np.log(1e-6), np.log(50), 400)
    v = np.array([nll(x) for x in grid]); i = int(np.argmin(v))
    lo, hi = grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]
    phi = (np.sqrt(5) - 1) / 2
    for _ in range(80):
        c, d = hi - phi * (hi - lo), lo + phi * (hi - lo)
        if nll(c) < nll(d): hi = d
        else: lo = c
    logb = (lo + hi) / 2; b = float(np.exp(logb)); a = float(N / g(float(T), b))
    return dict(a=a, b=b, nll=float(nll(logb)), aic=float(2 * 2 + 2 * nll(logb)), at_edge=bool(i in (0, len(grid) - 1)))

def predict(fit, g, t0, t1):
    return float(fit['a'] * (g(float(t1), fit['b']) - g(float(t0), fit['b'])))

# ---- capture-recapture ---------------------------------------------------------
def chapman(n1, n2, m):
    """Chapman's bias-corrected Lincoln-Petersen estimate and its standard error."""
    N = (n1 + 1) * (n2 + 1) / (m + 1) - 1
    var = (n1 + 1) * (n2 + 1) * (n1 - m) * (n2 - m) / ((m + 1) ** 2 * (m + 2))
    return float(N), float(np.sqrt(var))

def chao1(f1, f2, s_obs):
    """Chao1 lower bound on richness from singletons f1 and doubletons f2."""
    return float(s_obs + (f1 * f1 / (2.0 * f2) if f2 > 0 else f1 * (f1 - 1) / 2.0))

def good_turing_missing(f1, n):
    """Good-Turing estimate of the probability that the next draw is a new class."""
    return float(f1) / float(n)

def wilson(k, n, z=1.96):
    if n == 0: return (0.0, 1.0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (float((c - h) / d), float((c + h) / d))

# ---- association -----------------------------------------------------------------
def chi2_stat(table):
    t = np.asarray(table, float); t = t[:, t.sum(0) > 0]
    e = np.outer(t.sum(1), t.sum(0)) / t.sum()
    chi = float(((t - e) ** 2 / e).sum()); k = min(t.shape) - 1
    return chi, float(np.sqrt(chi / (t.sum() * k))) if k > 0 else 0.0   # chi2, Cramer's V

def perm_chi2(labels_a, labels_b, n_perm=20000, seed=1):
    """Permutation p-value for independence of two categorical label vectors."""
    rng = np.random.default_rng(seed)
    a = np.asarray(labels_a); b = np.asarray(labels_b)
    ua, ia = np.unique(a, return_inverse=True); ub, ib = np.unique(b, return_inverse=True)
    def tab(x): 
        t = np.zeros((len(ua), len(ub))); np.add.at(t, (ia, x), 1); return t
    obs, v = chi2_stat(tab(ib)); ge = 0
    for _ in range(n_perm):
        if chi2_stat(tab(rng.permutation(ib)))[0] >= obs: ge += 1
    return obs, v, (ge + 1) / (n_perm + 1)

def spearman(x, y, n_perm=20000, seed=1):
    def rank(v):
        v = np.asarray(v, float); o = np.argsort(v, kind='mergesort'); r = np.empty(len(v)); r[o] = np.arange(len(v))
        for val in np.unique(v):
            m = v == val; r[m] = r[m].mean()
        return r
    rx, ry = rank(x), rank(y); rho = float(np.corrcoef(rx, ry)[0, 1])
    rng = np.random.default_rng(seed)
    ge = sum(abs(np.corrcoef(rx, rng.permutation(ry))[0, 1]) >= abs(rho) for _ in range(n_perm))
    return rho, (ge + 1) / (n_perm + 1)
