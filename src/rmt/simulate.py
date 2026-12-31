"""Eq. (13) of Potters, Bouchaud and Laloux (2005): with a true correlation matrix equal to the identity,

    R2_in = R2_true * sqrt(1 - q) = R2_out * (1 - q),   q = N / T,

for the Markowitz portfolio w = G E^-1 g / (g' E^-1 g) built from the empirical matrix E (eqs. 6 to 9).
"""
from __future__ import annotations

import numpy as np


def risks(E: np.ndarray, C: np.ndarray, g: np.ndarray, G: float = 1.0) -> tuple[float, float, float]:
    """Eqs. (7), (8), (9): in-sample, true and out-of-sample variance of the optimized portfolio."""
    Ei_g = np.linalg.solve(E, g)
    Ci_g = np.linalg.solve(C, g)
    r_in = G ** 2 / (g @ Ei_g)
    r_true = G ** 2 / (g @ Ci_g)
    r_out = G ** 2 * (Ei_g @ C @ Ei_g) / (g @ Ei_g) ** 2
    return float(r_in), float(r_true), float(r_out)


def eq13(cfg: dict) -> dict:
    sc = cfg["simulation"]
    N, T = sc["N"], sc["T"]
    q = N / T
    rng = np.random.default_rng(sc["seed"])
    C = np.eye(N)
    rows = []
    for _ in range(sc["draws"]):
        x = rng.standard_normal((T, N))
        E = x.T @ x / T
        g = rng.standard_normal(N)
        r_in, r_true, r_out = risks(E, C, g)
        rows.append((r_in / r_true, r_in / r_out))
    a = np.array(rows)
    return {"q": q, "in_over_true": float(a[:, 0].mean()), "in_over_out": float(a[:, 1].mean()),
            "theory_in_over_true": float(np.sqrt(1 - q)), "theory_in_over_out": float(1 - q),
            "err_in_over_true": float(a[:, 0].mean() / np.sqrt(1 - q) - 1),
            "err_in_over_out": float(a[:, 1].mean() / (1 - q) - 1),
            # post hoc: the same relation read for risks R rather than squared risks (as the 2009 review prints it)
            "R_in_over_true": float(np.sqrt(a[:, 0]).mean()), "R_in_over_out": float(np.sqrt(a[:, 1]).mean()),
            "err_R_in_over_true": float(np.sqrt(a[:, 0]).mean() / np.sqrt(1 - q) - 1),
            "err_R_in_over_out": float(np.sqrt(a[:, 1]).mean() / (1 - q) - 1),
            "draws": a.tolist()}
