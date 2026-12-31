"""Eigenvalues and eigenvectors of an empirical correlation matrix against random-matrix theory.

Notation follows Laloux et al. (1999): N stocks, T days, Q = T/N, sigma^2 the variance of the random part.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def standardize(x: np.ndarray) -> np.ndarray:
    """Demean each column and scale it to unit variance (the paper's footnote)."""
    x = x - x.mean(axis=0)
    return x / x.std(axis=0)


def correlation(x: np.ndarray) -> np.ndarray:
    """Eq. (1): C = M M' / T with M the standardized returns."""
    z = standardize(x)
    return z.T @ z / len(z)


def mp_edges(Q: float, sigma2: float = 1.0) -> tuple[float, float]:
    """Eq. (3): lambda_min and lambda_max of the Marchenko-Pastur law."""
    r = np.sqrt(1.0 / Q)
    return sigma2 * (1 - r) ** 2, sigma2 * (1 + r) ** 2


def mp_density(lam: np.ndarray, Q: float, sigma2: float = 1.0) -> np.ndarray:
    """Eq. (3): rho(lambda) = Q / (2 pi sigma^2) sqrt((lmax - l)(l - lmin)) / l inside the edges, 0 outside."""
    lo, hi = mp_edges(Q, sigma2)
    lam = np.asarray(lam, dtype=float)
    out = np.zeros_like(lam)
    inside = (lam > lo) & (lam < hi)
    l = lam[inside]
    out[inside] = Q / (2 * np.pi * sigma2) * np.sqrt((hi - l) * (l - lo)) / l
    return out


def smoothed_density(eigs: np.ndarray, grid: np.ndarray, bandwidth: float) -> np.ndarray:
    """Gaussian-kernel density of the eigenvalues, normalised over all N of them."""
    d = (grid[:, None] - eigs[None, :]) / bandwidth
    return np.exp(-0.5 * d ** 2).sum(axis=1) / (len(eigs) * bandwidth * np.sqrt(2 * np.pi))


def fit_sigma2(eigs: np.ndarray, Q: float, fit_cfg: dict) -> dict:
    """Best sigma^2 by least squares between the smoothed density and w * rho_MP, where w is the share of
    eigenvalues inside the fitted band (so the curve carries the bulk's mass, not all N)."""
    a, b, step = fit_cfg["sigma2_grid"]
    s2s = np.arange(a, b + step / 2, step)
    lo_g, hi_g, n_g = fit_cfg["lambda_grid"]
    grid = np.linspace(lo_g, hi_g, int(n_g))
    emp = smoothed_density(eigs, grid, fit_cfg["kde_bandwidth"])
    errs = []
    for s2 in s2s:
        w = np.mean(eigs <= mp_edges(Q, s2)[1])
        errs.append(np.sum((emp - w * mp_density(grid, Q, s2)) ** 2))
    best = float(s2s[int(np.argmin(errs))])
    return {"sigma2": best, "grid": grid, "density": emp, "errors": np.array(errs), "sigma2_grid": s2s}


def analyse(x: np.ndarray, cfg: dict, sectors: list[str] | None = None) -> dict:
    """Everything Figs. 1 and 2 report, for one window of returns (T x N)."""
    T, N = x.shape
    Q = T / N
    C = correlation(x)
    eigs, vecs = np.linalg.eigh(C)
    order = np.argsort(eigs)[::-1]
    eigs, vecs = eigs[order], vecs[:, order]
    lam1 = float(eigs[0])
    s2_market = 1 - lam1 / N
    fit = fit_sigma2(eigs, Q, cfg["spectrum"]["fit"])
    edge_fit = mp_edges(Q, fit["sigma2"])[1]
    outliers = eigs > edge_fit
    k = int(outliers.sum())
    pt = porter_thomas(eigs, vecs, edge_fit, cfg)
    z = standardize(x)
    pc1 = z @ vecs[:, 0]
    ew = x.mean(axis=1)
    res = {
        "N": N, "T": T, "Q": Q,
        "lambda1": lam1,
        "edge_sigma2_1": mp_edges(Q, 1.0)[1],
        "top_ratio": lam1 / mp_edges(Q, 1.0)[1],
        "sigma2_market": s2_market,
        "edge_market": mp_edges(Q, s2_market)[1],
        "top_ratio_market": lam1 / mp_edges(Q, s2_market)[1],
        "sigma2_fit": fit["sigma2"],
        "edge_fit": edge_fit,
        "n_outliers": k,
        "n_above_market_edge": int((eigs > mp_edges(Q, s2_market)[1]).sum()),
        "bulk_share": float(1 - outliers.mean()),
        "outlier_variance_share": float(eigs[outliers].sum() / N),
        "top_variance_share": lam1 / N,
        "mean_corr": float((C.sum() - N) / (N * (N - 1))),
        "market_corr": float(abs(np.corrcoef(pc1, ew)[0, 1])),
        "top_same_sign_share": float(max((vecs[:, 0] > 0).mean(), (vecs[:, 0] < 0).mean())),
        "porter_thomas": pt,
    }
    if sectors is not None:
        res["sectors"] = sector_reading(vecs, k, sectors, cfg)
    res["_eigs"] = eigs
    res["_vecs"] = vecs
    res["_fit"] = fit
    return res


def porter_thomas(eigs: np.ndarray, vecs: np.ndarray, edge: float, cfg: dict) -> dict:
    """Eq. (4): components u = sqrt(N) v of bulk eigenvectors should be N(0, 1); the top one should not be."""
    N = len(eigs)
    pc = cfg["spectrum"]["porter_thomas"]
    bulk = np.where(eigs <= edge)[0]
    picks = bulk[np.linspace(0, len(bulk) - 1, pc["n_bulk_vectors"] + 2).round().astype(int)[1:-1]]
    rows = []
    for j in picks:
        u = vecs[:, j] * np.sqrt(N)
        rows.append({"rank": int(j + 1), "eigenvalue": float(eigs[j]), "ks_p": float(stats.kstest(u, "norm").pvalue)})
    u1 = vecs[:, 0] * np.sqrt(N)
    return {"bulk": rows, "n_pass": sum(r["ks_p"] > pc["ks_alpha"] for r in rows),
            "top_ks_p": float(stats.kstest(u1, "norm").pvalue)}


def sector_reading(vecs: np.ndarray, k: int, sectors: list[str], cfg: dict) -> list[dict]:
    """For eigenvectors 2..k: which GICS sector holds the most of the stocks with the largest |component|."""
    sc = cfg["spectrum"]["sectors"]
    s = pd.Series(sectors)
    rows = []
    for j in range(1, k):
        top = np.argsort(-np.abs(vecs[:, j]))[: sc["top_loadings"]]
        counts = s.iloc[top].value_counts()
        share = float(counts.iloc[0] / len(top))
        rows.append({"rank": j + 1, "sector": counts.index[0], "share": share,
                     "dominated": share >= sc["dominance_share"]})
    return rows
