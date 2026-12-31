"""Out-of-sample risk of minimum-variance portfolios built from five covariance estimates.

Every `holding_days` trading days: estimate on the last `estimation_days`, build the global minimum-variance
portfolio, hold the weights fixed for the next `holding_days` days. The estimate's own variance of the portfolio is
the prediction; the variance of the days that follow is the realisation.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.covariance import LedoitWolf

from .spectrum import mp_edges


def _corr_parts(x: np.ndarray):
    sd = x.std(axis=0, ddof=1)
    z = (x - x.mean(axis=0)) / sd
    E = z.T @ z / (len(z) - 1)
    return sd, z, E


def _edge(eigs: np.ndarray, T: int, N: int) -> float:
    """MP upper edge with the paper's market-removed sigma^2 = 1 - lambda_1 / N."""
    return mp_edges(T / N, 1 - eigs.max() / N)[1]


def _to_unit_diag(E: np.ndarray) -> np.ndarray:
    d = np.sqrt(np.diag(E))
    return E / np.outer(d, d)


def estimate(x: np.ndarray, rule: str) -> tuple[np.ndarray, int]:
    """Covariance estimate (N x N) and the number of eigenvalues kept as signal (0 where it does not apply)."""
    T, N = x.shape
    sd, z, E = _corr_parts(x)
    D = np.outer(sd, sd)
    if rule in ("raw", "ew"):
        return E * D, 0
    if rule == "shrunk":
        S = LedoitWolf().fit(z).covariance_
        return _to_unit_diag(S) * D, 0
    eigs, vecs = np.linalg.eigh(E)
    keep = eigs > _edge(eigs, T, N)
    k = int(keep.sum())
    if rule == "clipped":                          # eq. (17): noise eigenvalues replaced by their mean, trace kept
        lam = eigs.copy()
        lam[~keep] = eigs[~keep].mean()
        Ec = (vecs * lam) @ vecs.T
        return _to_unit_diag(Ec) * D, k
    if rule == "pca":                              # k factors plus a diagonal residual
        V, L = vecs[:, keep], eigs[keep]
        F = (V * L) @ V.T
        Ep = F + np.diag(1 - np.diag(F))
        return Ep * D, k
    raise ValueError(rule)


def gmv(S: np.ndarray) -> np.ndarray:
    w = np.linalg.solve(S, np.ones(len(S)))
    return w / w.sum()


def run(r: pd.DataFrame, cfg: dict) -> dict:
    """r: simple daily returns, complete columns. Returns realized daily returns, predictions and summaries."""
    oc = cfg["oos"]
    est, hold = oc["estimation_days"], oc["holding_days"]
    X = r.to_numpy()
    N = X.shape[1]
    starts = list(range(est, len(X) - hold + 1, hold))
    real = {k: [] for k in oc["rules"]}
    pred = {k: [] for k in oc["rules"]}
    kept, dates, wmax = [], [], {k: [] for k in oc["rules"]}
    for t in starts:
        x = X[t - est:t]
        fut = X[t:t + hold]
        raw_S = None
        for rule in oc["rules"]:
            S, k = estimate(x, rule)
            if rule == "raw":
                raw_S = S
            if rule == "ew":
                w = np.full(N, 1.0 / N)
                S = raw_S if raw_S is not None else estimate(x, "raw")[0]
            else:
                w = gmv(S)
            if rule == "clipped":
                kept.append(k)
            pred[rule].append(float(w @ S @ w))
            real[rule].extend((fut @ w).tolist())
            wmax[rule].append(float(np.abs(w).max()))
        dates.append(r.index[t])
    days = r.index[starts[0]:starts[-1] + hold]
    out = {"returns": pd.DataFrame(real, index=days), "pred": pd.DataFrame(pred, index=dates),
           "kept": pd.Series(kept, index=dates), "wmax": pd.DataFrame(wmax, index=dates)}
    out["summary"] = summarize(out, cfg)
    return out


def hac_mean_test(d: np.ndarray, lags: int) -> tuple[float, float]:
    """Newey-West t statistic for mean(d) > 0 and its one-sided p-value."""
    n = len(d)
    m = d.mean()
    e = d - m
    s = e @ e / n
    for L in range(1, lags + 1):
        s += 2 * (1 - L / (lags + 1)) * (e[L:] @ e[:-L]) / n
    t = m / np.sqrt(s / n)
    return float(t), float(1 - stats.norm.cdf(t))


def summarize(o: dict, cfg: dict) -> dict:
    oc = cfg["oos"]
    ann = oc["annualize"]
    rows = {}
    for rule in oc["rules"]:
        realized_var = float(o["returns"][rule].var(ddof=1))
        predicted_var = float(o["pred"][rule].mean())
        rows[rule] = {"realized_vol": float(np.sqrt(realized_var * ann)),
                      "predicted_vol": float(np.sqrt(predicted_var * ann)),
                      "ratio": realized_var / predicted_var,
                      "max_abs_weight_median": float(o["wmax"][rule].median())}
    rr = o["returns"]
    tests = {}
    for rule in oc["rules"]:
        if rule == "raw":
            continue
        t, p = hac_mean_test((rr["raw"] ** 2 - rr[rule] ** 2).to_numpy(), oc["holding_days"])
        tests[rule] = {"t": t, "p": p}
    return {"rules": rows, "vs_raw": tests, "n_rebalances": len(o["pred"]), "first": str(o["pred"].index[0].date()),
            "last_day": str(rr.index[-1].date()), "n_days": len(rr),
            "kept_median": float(o["kept"].median()), "kept_min": int(o["kept"].min()), "kept_max": int(o["kept"].max())}


def frontier(x_in: np.ndarray, x_out: np.ndarray, cfg: dict) -> dict:
    """Fig. 1 of the 2005 review: risk along the optimal curve, in sample against out of sample, raw and clipped.
    Gains g are the in-sample mean returns; w = G E^-1 g / (g' E^-1 g) (eq. 6, no budget constraint)."""
    g = x_in.mean(axis=0)
    S_out = np.cov(x_out, rowvar=False, ddof=1)
    Gs = np.linspace(0, 1, cfg["oos"]["frontier_points"] + 1)[1:] * float(np.abs(g).max())
    res = {"G": Gs.tolist()}
    for rule in ("raw", "clipped"):
        S, _ = estimate(x_in, rule)
        a = np.linalg.solve(S, g)
        base = a / (g @ a)
        res[rule] = {"in": [float(G * np.sqrt(base @ S @ base)) for G in Gs],
                     "out": [float(G * np.sqrt(base @ S_out @ base)) for G in Gs],
                     "ratio": float(np.sqrt((base @ S_out @ base) / (base @ S @ base)))}
    return res
