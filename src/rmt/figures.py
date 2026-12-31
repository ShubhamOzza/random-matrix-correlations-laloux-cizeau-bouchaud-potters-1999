"""The six figures, written to figures/ and copied to docs/figures/ for the project page."""
from __future__ import annotations

import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from . import spectrum  # noqa: E402
from . import vizstyle as V  # noqa: E402
from .config import ROOT  # noqa: E402

FIG = ROOT / "figures"
PERIODS = ("paper", "recent")
TITLE = {"paper": "1990s window (today's survivors)", "recent": "Latest 1,309 trading days"}
RULE = {"raw": "raw sample", "clipped": "RMT clipping", "shrunk": "Ledoit-Wolf", "pca": "PCA factors", "ew": "1/N"}


def _style():
    V.apply()
    matplotlib.rcParams["axes.axisbelow"] = True


def _save(fig, name):
    FIG.mkdir(exist_ok=True)
    fig.savefig(FIG / name)
    plt.close(fig)


def eigen_density(res: dict, raw: dict, cfg: dict):
    """Fig 1: smoothed eigenvalue density against Marchenko-Pastur, as in the paper's Fig. 1."""
    _style()
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.9), sharey=True)
    for ax, p in zip(axes, PERIODS):
        s = res["spectrum"][p]
        eigs, fit = raw[p]["eigs"], raw[p]["fit"]
        grid = fit["grid"]
        ax.fill_between(grid, fit["density"], color=V.NEUTRAL, alpha=0.35, lw=0, label="my eigenvalues (smoothed)")
        for s2, style, col, lab in ((s["sigma2_market"], ":", V.SERIES[1], "noise, sigma^2 = 1 - lambda_1/N"),
                                    (s["sigma2_fit"], "-", V.SERIES[0], "noise, best-fit sigma^2")):
            w = np.mean(eigs <= spectrum.mp_edges(s["Q"], s2)[1])
            ax.plot(grid, w * spectrum.mp_density(grid, s["Q"], s2), style, color=col, lw=2,
                    label=f"{lab} = {s2:.2f}")
        ax.axvline(s["edge_fit"], color=V.SERIES[0], lw=0.8, alpha=0.6)
        ax.set_xlim(0, 4)
        ax.set_title(f"{TITLE[p]}: N = {s['N']}, Q = {s['Q']:.2f}", fontsize=10)
        ax.set_xlabel("eigenvalue")
        ax.text(0.97, 0.96, f"top eigenvalue {s['lambda1']:.0f}\n(off the chart)\n"
                f"{s['n_outliers']} above the band edge", transform=ax.transAxes, ha="right", va="top",
                fontsize=8.5, color=V.INK_2)
    axes[0].set_ylabel("density")
    h, l = axes[1].get_legend_handles_labels()
    fig.legend(h[:1], l[:1], loc="lower center", ncol=1, bbox_to_anchor=(0.5, -0.06))
    for ax in axes:
        hh, ll = ax.get_legend_handles_labels()
        ax.legend(hh[1:], ll[1:], loc="center right", fontsize=7.8)
    fig.suptitle("Most eigenvalues of the correlation matrix sit where pure noise would put them",
                 fontsize=11, fontweight="semibold", color=V.INK)
    _save(fig, "fig1_eigen_density.png")


def porter_thomas(res: dict, raw: dict, cfg: dict):
    """Fig 2: components of bulk eigenvectors against N(0, 1); the top eigenvector against the same curve."""
    _style()
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.6))
    u = np.linspace(-4.5, 4.5, 300)
    for i, p in enumerate(PERIODS):
        vecs = raw[p]["vecs"]
        N = vecs.shape[0]
        ranks = [r["rank"] for r in res["spectrum"][p]["porter_thomas"]["bulk"]]
        comp = np.concatenate([vecs[:, k - 1] * np.sqrt(N) for k in ranks])
        axes[0].hist(comp, bins=np.linspace(-4.5, 4.5, 37), density=True, histtype="step", lw=2,
                     color=V.SERIES[i], label=TITLE[p])
        top = vecs[:, 0] * np.sqrt(N)
        top = top * np.sign(top.sum())
        axes[1].hist(top, bins=np.linspace(-1, 3, 33), density=True, histtype="step", lw=2, color=V.SERIES[i],
                     label=TITLE[p])
    for ax in axes:
        ax.plot(u, stats.norm.pdf(u), "--", color=V.INK, lw=1.2, label="N(0, 1): no information")
        ax.set_xlabel("component u = sqrt(N) v")
    axes[1].set_xlim(-1.5, 3.2)
    axes[0].set_title("Five bulk eigenvectors", fontsize=10)
    axes[1].set_title("Top eigenvector: every stock on the same side", fontsize=10)
    axes[0].set_ylabel("density")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.1))
    _save(fig, "fig2_porter_thomas.png")


def sectors(res: dict, cfg: dict, show: int = 12):
    """Fig 3: for eigenvectors 2.., the share of the 20 largest components held by the leading sector."""
    _style()
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.4))
    bar = cfg["spectrum"]["sectors"]["dominance_share"]
    for ax, p in zip(axes, PERIODS):
        rows = res["spectrum"][p]["sectors"][:show]
        y = np.arange(len(rows))
        cols = [V.SERIES[0] if r["dominated"] else V.NEUTRAL for r in rows]
        ax.barh(y, [r["share"] for r in rows], color=cols, height=0.7)
        for yi, r in zip(y, rows):
            ax.text(r["share"] + 0.01, yi, r["sector"], va="center", fontsize=7.8, color=V.INK)
        ax.set_yticks(y, [f"#{r['rank']}" for r in rows])
        ax.invert_yaxis()
        ax.axvline(bar, color=V.INK_2, ls="--", lw=1)
        ax.set_xlim(0, 1.25)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0], ["0%", "25%", "50%", "75%", "100%"])
        n_all = len(res["spectrum"][p]["sectors"])
        ax.set_title(f"{TITLE[p]} (first {len(rows)} of {n_all})", fontsize=10)
        ax.set_xlabel("share of the 20 largest components in one GICS sector")
    axes[0].set_ylabel("eigenvector")
    fig.suptitle("The leading eigenvectors above the noise band are sectors; further down, fewer are",
                 fontsize=11, fontweight="semibold", color=V.INK)
    _save(fig, "fig3_sectors.png")


def eq13(sim: dict):
    """Fig 4: simulated risk ratios with C = identity against eq. (13) as printed and read as risks."""
    _style()
    d = np.array(sim["draws"])
    q = sim["q"]
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 3.4))
    specs = [(d[:, 0], "R2_in / R2_true", np.sqrt(1 - q), 1 - q),
             (d[:, 1], "R2_in / R2_out", 1 - q, (1 - q) ** 2)]
    for ax, (x, lab, printed, as_risk) in zip(axes, specs):
        ax.hist(x, bins=25, color=V.NEUTRAL, alpha=0.6)
        ax.axvline(printed, color=V.SERIES[1], lw=2, label=f"eq. (13) as printed: {printed:.3f}")
        ax.axvline(as_risk, color=V.SERIES[0], lw=2, ls="--", label=f"eq. (13) for R, squared: {as_risk:.3f}")
        ax.set_xlabel(f"{lab} over {len(x)} simulated samples")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=1)
    axes[0].set_ylabel("samples")
    fig.suptitle(f"With no true correlation, in-sample risk understates the truth (q = N/T = {q:.2f})",
                 fontsize=11, fontweight="semibold", color=V.INK)
    _save(fig, "fig4_eq13.png")


def frontier(res: dict, cfg: dict):
    """Fig 5: the 2005 review's Fig. 1 on today's data."""
    _style()
    fr = res["frontier"]
    ann = cfg["oos"]["annualize"]
    G = np.array(fr["G"]) * ann
    fig, ax = plt.subplots(figsize=(6.6, 4.2))
    for rule, col in (("raw", V.SERIES[1]), ("clipped", V.SERIES[0])):
        ax.plot(np.array(fr[rule]["in"]) * np.sqrt(ann), G, "--", color=col, lw=1.8, label=f"{RULE[rule]}, in sample")
        ax.plot(np.array(fr[rule]["out"]) * np.sqrt(ann), G, "-", color=col, lw=2.2, label=f"{RULE[rule]}, out of sample")
    ax.set_xlabel("annualized risk of the optimized portfolio")
    ax.set_ylabel("target annual return G (eq. 6)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.legend(loc="lower right")
    ax.set_title(f"Promised and delivered risk\nestimated {fr['in_first'][:7]} to {fr['in_last'][:7]}, "
                 f"tested {fr['out_first'][:7]} to {fr['out_last'][:7]}", fontsize=10)
    _save(fig, "fig5_frontier.png")


def oos_risk(res: dict, o: dict, cfg: dict):
    """Fig 6: predicted against realized volatility of minimum variance, and its rolling one-year realized volatility."""
    _style()
    rules = cfg["oos"]["rules"]
    s = res["oos"]["rules"]
    ann = cfg["oos"]["annualize"]
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 3.9), gridspec_kw={"width_ratios": [1, 1.5]})
    y = np.arange(len(rules))
    axes[0].barh(y - 0.18, [s[r]["predicted_vol"] for r in rules], height=0.34, color=V.NEUTRAL, label="predicted")
    axes[0].barh(y + 0.18, [s[r]["realized_vol"] for r in rules], height=0.34, color=V.SERIES[0], label="realized")
    axes[0].set_yticks(y, [RULE[r] for r in rules])
    axes[0].invert_yaxis()
    axes[0].xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    axes[0].set_xlabel("annualized volatility, all out-of-sample days")
    axes[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    roll = o["returns"].rolling(ann).std() * np.sqrt(ann)
    for r, col in zip(("raw", "clipped", "pca", "ew"), (V.SERIES[1], V.SERIES[0], V.SERIES[2], V.INK_2)):
        axes[1].plot(roll.index, roll[r], color=col, lw=1.4, label=RULE[r])
    axes[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    axes[1].set_ylabel("rolling one-year realized volatility")
    axes[1].legend(loc="upper left", ncol=2)
    fig.suptitle("Minimum variance out of sample: every optimized estimate promises less risk than it delivers",
                 fontsize=11, fontweight="semibold", color=V.INK)
    _save(fig, "fig6_oos_risk.png")


def make_all(res: dict, raw: dict, sim: dict, o: dict, cfg: dict, targets: dict):
    eigen_density(res, raw, cfg)
    porter_thomas(res, raw, cfg)
    sectors(res, cfg)
    eq13(sim)
    frontier(res, cfg)
    oos_risk(res, o, cfg)
    docs = ROOT / "docs" / "figures"
    docs.mkdir(parents=True, exist_ok=True)
    for f in FIG.glob("fig*.png"):
        shutil.copy(f, docs / f.name)
