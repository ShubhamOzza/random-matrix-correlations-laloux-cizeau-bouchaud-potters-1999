"""One run: data, both spectra, the eq. (13) simulation, the out-of-sample test, claims, results.json and figures.

    PYTHONPATH=src python -m rmt.run_all
"""
from __future__ import annotations

import datetime as dt
import json
import time

import numpy as np
import pandas as pd

from . import data, oos, simulate, spectrum
from .config import ROOT, load_config, load_targets

REPORTS = ROOT / "reports"
PERIODS = ("paper", "recent")
LABEL = {"paper": "1990s (paper period)", "recent": "latest 1,309 days"}
RULE = {"raw": "raw sample", "clipped": "RMT clipping", "shrunk": "Ledoit-Wolf", "pca": "PCA factors", "ew": "1/N"}


def _r(x):
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    if isinstance(x, np.bool_):
        return bool(x)
    if isinstance(x, pd.Timestamp):
        return str(x.date())
    raise TypeError(type(x))


def spectra(r: pd.DataFrame, cfg: dict, sectors: dict, rng: np.random.Generator) -> tuple[dict, dict]:
    sc = cfg["spectrum"]
    out, raw = {}, {}
    for p in PERIODS:
        w = data.window(r, sc["periods"][p]["end"], sc["T"], sc["N"], cfg, rng)
        a = spectrum.analyse(w.to_numpy(), cfg, [sectors.get(c, "unknown") for c in w.columns])
        a["first_day"], a["last_day"] = str(w.index[0].date()), str(w.index[-1].date())
        raw[p] = {"eigs": a.pop("_eigs"), "vecs": a.pop("_vecs"), "fit": a.pop("_fit"), "tickers": list(w.columns)}
        a["eigs"] = raw[p]["eigs"].tolist()
        a["sectors_dominated_share"] = (float(np.mean([s["dominated"] for s in a["sectors"]]))
                                        if a["sectors"] else float("nan"))
        out[p] = a
    return out, raw


def claims(spec: dict, sim: dict, o: dict, targets: dict, cfg: dict) -> dict:
    c = cfg["claims"]
    ks = cfg["spectrum"]["porter_thomas"]["ks_alpha"]
    pp = spec["paper"]
    oo = o["summary"]["rules"]
    out = {
        "bulk_share": all(spec[p]["bulk_share"] >= c["bulk_share_min"] for p in PERIODS),
        "top_ratio": all(spec[p]["top_ratio"] >= c["top_ratio_min"] for p in PERIODS),
        "sigma2_fit": abs(pp["sigma2_fit"] - targets["sigma2_fit"]["value"]) <= c["sigma2_tol"],
        "outlier_variance": abs(pp["outlier_variance_share"] - targets["outlier_variance_share"]["value"]) <= c["outlier_var_tol"],
        "porter_thomas": all(spec[p]["porter_thomas"]["n_pass"] >= c["pt_min_pass"]
                             and spec[p]["porter_thomas"]["top_ks_p"] < ks for p in PERIODS),
        "eq13": abs(sim["err_in_over_true"]) <= c["sim_rel_tol"] and abs(sim["err_in_over_out"]) <= c["sim_rel_tol"],
        "market_mode": all(spec[p]["market_corr"] >= c["market_corr_min"] for p in PERIODS),
        "sectors": all(spec[p]["sectors_dominated_share"] >= c["sector_min_share"] for p in PERIODS),
        "raw_underestimates": oo["raw"]["ratio"] >= c["raw_ratio_min"],
        "cleaning_helps": abs(oo["clipped"]["ratio"] - 1) < abs(oo["raw"]["ratio"] - 1),
        "clipped_beats_raw": o["summary"]["vs_raw"]["clipped"]["p"] < c["alpha"]
                             and oo["clipped"]["realized_vol"] < oo["raw"]["realized_vol"],
    }
    return out


CLAIM_TEXT = {
    "bulk_share": "At least {bulk_share_min:.0%} of eigenvalues inside the fitted noise band, both periods (paper 94%)",
    "top_ratio": "Top eigenvalue at least {top_ratio_min} times the noise edge, both periods (paper 25)",
    "sigma2_fit": "Best-fit sigma^2 within {sigma2_tol} of the paper's 0.74 (1990s)",
    "outlier_variance": "Eigenvalues above the edge carry 26% of variance, within {outlier_var_tol} (1990s)",
    "porter_thomas": "At least {pt_min_pass} of 5 bulk eigenvectors look Gaussian and the top one does not, both periods",
    "eq13": "Simulated in/true and in/out risk ratios within {sim_rel_tol:.0%} of eq. (13)",
    "market_mode": "Top eigenvector portfolio correlates at least {market_corr_min} with 1/N, both periods",
    "sectors": "At least half of eigenvectors 2..k led by one sector, both periods",
    "raw_underestimates": "Raw minimum variance: realized variance at least {raw_ratio_min} times predicted",
    "cleaning_helps": "RMT clipping predicts its own risk better than raw",
    "clipped_beats_raw": "RMT clipping has lower realized risk than raw, HAC test p < {alpha}",
}


def tables(spec: dict, sim: dict, o: dict, fr: dict, targets: dict, cl: dict, cfg: dict) -> dict:
    t = {}
    pp, rc = spec["paper"], spec["recent"]
    rows = [
        ("Stocks N", targets["sample"]["N"], pp["N"], rc["N"], "{:d}"),
        ("Days T", targets["sample"]["T"], pp["T"], rc["T"], "{:,d}"),
        ("Q = T/N", targets["sample"]["Q"], pp["Q"], rc["Q"], "{:.2f}"),
        ("Top eigenvalue", targets["implied_lambda1"]["value"], pp["lambda1"], rc["lambda1"], "{:.1f}"),
        ("Top / edge (sigma^2 = 1)", targets["top_ratio_text"]["value"], pp["top_ratio"], rc["top_ratio"], "{:.1f}"),
        ("Top / edge (sigma^2 = 1 - lambda_1/N)", targets["top_ratio_caption"]["value"], pp["top_ratio_market"],
         rc["top_ratio_market"], "{:.1f}"),
        ("sigma^2 = 1 - lambda_1/N", targets["sigma2_market"]["value"], pp["sigma2_market"], rc["sigma2_market"], "{:.2f}"),
        ("Best-fit sigma^2", targets["sigma2_fit"]["value"], pp["sigma2_fit"], rc["sigma2_fit"], "{:.3f}"),
        ("Share inside the band", targets["bulk_share"]["value"], pp["bulk_share"], rc["bulk_share"], "{:.1%}"),
        ("Variance above the edge", targets["outlier_variance_share"]["value"], pp["outlier_variance_share"],
         rc["outlier_variance_share"], "{:.1%}"),
        ("Eigenvalues above the edge", None, pp["n_outliers"], rc["n_outliers"], "{:d}"),
        ("Average pairwise correlation", None, pp["mean_corr"], rc["mean_corr"], "{:.3f}"),
    ]
    fmt = lambda v, f: "" if v is None else (f.format(int(v)) if "d}" in f else f.format(v))  # noqa: E731
    t["spectrum"] = {"columns": ["Quantity", "Paper", "1990s (mine)", "Latest (mine)"],
                     "rows": [{"Quantity": a, "Paper": fmt(b, f), "1990s (mine)": fmt(c, f), "Latest (mine)": fmt(d, f)}
                              for a, b, c, d, f in rows]}
    pt_rows = []
    for p in PERIODS:
        for r in spec[p]["porter_thomas"]["bulk"]:
            pt_rows.append({"Period": LABEL[p], "Eigenvector": f"#{r['rank']}", "Eigenvalue": f"{r['eigenvalue']:.3f}",
                            "KS p-value": f"{r['ks_p']:.3f}"})
        pt_rows.append({"Period": LABEL[p], "Eigenvector": "#1 (market)", "Eigenvalue": f"{spec[p]['lambda1']:.1f}",
                        "KS p-value": f"{spec[p]['porter_thomas']['top_ks_p']:.1e}"})
    t["porter_thomas"] = {"columns": ["Period", "Eigenvector", "Eigenvalue", "KS p-value"], "rows": pt_rows}
    sec_rows = []
    for p in PERIODS:
        for r in spec[p]["sectors"]:
            sec_rows.append({"Period": LABEL[p], "Eigenvector": f"#{r['rank']}", "Leading sector": r["sector"],
                             "Share of top 20": f"{r['share']:.0%}"})
    t["sectors"] = {"columns": ["Period", "Eigenvector", "Leading sector", "Share of top 20"], "rows": sec_rows}
    s = o["summary"]
    t["oos"] = {"columns": ["Estimate", "Predicted vol", "Realized vol", "Realized / predicted variance",
                            "Median largest |weight|", "p vs raw"],
                "rows": [{"Estimate": RULE[k], "Predicted vol": f"{v['predicted_vol']:.1%}",
                          "Realized vol": f"{v['realized_vol']:.1%}", "Realized / predicted variance": f"{v['ratio']:.2f}",
                          "Median largest |weight|": f"{v['max_abs_weight_median']:.1%}",
                          "p vs raw": "" if k == "raw" else f"{s['vs_raw'][k]['p']:.3f}"}
                         for k, v in s["rules"].items()]}
    c = cfg["claims"]
    t["claims"] = {"columns": ["Claim", "Result"],
                   "rows": [{"Claim": CLAIM_TEXT[k].format(**c), "Result": "holds" if v else "fails"} for k, v in cl.items()]}
    return t


def main() -> None:
    t0 = time.time()
    cfg, targets = load_config(), load_targets()
    rng = np.random.default_rng(cfg["data"]["seed"])
    const = data.constituents(cfg)
    sectors = dict(zip(const["ticker"], const["sector"]))
    px = data.prices(cfg)
    r = data.log_returns(px)
    spec, raw = spectra(r, cfg, sectors, rng)
    sim = simulate.eq13(cfg)

    oc = cfg["oos"]
    stop = data.last_full_month_end(r.index)
    first = r.index.searchsorted(pd.Timestamp(oc["span_start"]))
    span = data.clean_columns(r.iloc[first - oc["estimation_days"]:].loc[:stop], cfg)
    cols = sorted(rng.choice(sorted(span.columns), size=oc["N"], replace=False).tolist())
    simple = np.expm1(span[cols])
    o = oos.run(simple, cfg)
    est = oc["estimation_days"]
    fr = oos.frontier(simple.iloc[-2 * est:-est].to_numpy(), simple.iloc[-est:].to_numpy(), cfg)
    fr["in_first"], fr["in_last"] = str(simple.index[-2 * est].date()), str(simple.index[-est - 1].date())
    fr["out_first"], fr["out_last"] = str(simple.index[-est].date()), str(simple.index[-1].date())

    cl = claims(spec, sim, o, targets, cfg)
    s = o["summary"]["rules"]
    best = min(s, key=lambda k: s[k]["realized_vol"])
    results = {
        "generated": dt.date.today().isoformat(),
        "data": {**data.info(cfg), "first_price": str(px.index[0].date()), "last_price": str(px.index[-1].date()),
                 "n_tickers": px.shape[1], "oos_universe": len(span.columns)},
        "spectrum": spec,
        "simulation": {k: v for k, v in sim.items() if k != "draws"},
        "oos": o["summary"], "frontier": fr,
        "claims": cl,
        "prose": {
            "claims_held": sum(cl.values()), "claims_total": len(cl),
            "runtime_min": round((time.time() - t0) / 60, 1),
            "best_rule": RULE[best],
            "clipped_vs_raw_vol_cut": 1 - s["clipped"]["realized_vol"] / s["raw"]["realized_vol"],
            "ew_vs_clipped": s["ew"]["realized_vol"] / s["clipped"]["realized_vol"],
            "raw_ratio_theory": 1 / (1 - oc["N"] / oc["estimation_days"]),
            "q_oos": oc["N"] / oc["estimation_days"],
            "recent_sigma2_lower": spec["recent"]["sigma2_fit"] < spec["paper"]["sigma2_fit"],
            "recent_corr_higher": spec["recent"]["mean_corr"] > spec["paper"]["mean_corr"],
            "raw_vol_ratio": float(np.sqrt(s["raw"]["ratio"])),
            "clipped_vol_ratio": float(np.sqrt(s["clipped"]["ratio"])),
            "vol_ratio_theory": 1 / (1 - oc["N"] / oc["estimation_days"]),
            "eq13_R_err_max": max(abs(sim["err_R_in_over_true"]), abs(sim["err_R_in_over_out"])),
            "eq13_R_holds": abs(sim["err_R_in_over_true"]) <= cfg["claims"]["sim_rel_tol"]
                            and abs(sim["err_R_in_over_out"]) <= cfg["claims"]["sim_rel_tol"],
            "clipped_beats_shrunk": s["clipped"]["realized_vol"] < s["shrunk"]["realized_vol"],
            "pca_beats_clipped": s["pca"]["realized_vol"] < s["clipped"]["realized_vol"],
            **{f"sec_first12_{p}": sum(x["dominated"] for x in spec[p]["sectors"][:12]) for p in PERIODS},
            **{f"sec_first12_n_{p}": len(spec[p]["sectors"][:12]) for p in PERIODS},
            **{f"sec_rest_{p}": (float(np.mean([x["dominated"] for x in spec[p]["sectors"][12:]]))
                                 if len(spec[p]["sectors"]) > 12 else float("nan")) for p in PERIODS},
            **{f"sec_first6_{p}": sum(x["dominated"] for x in spec[p]["sectors"][:6]) for p in PERIODS},
            "paper_q_differs": abs(spec["paper"]["Q"] - targets["sample"]["Q"]) > 0.05,
        },
    }
    results["tables"] = tables(spec, sim, o, fr, targets, cl, cfg)
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "results.json").write_text(json.dumps(results, indent=1, default=_r), encoding="utf-8")
    from . import figures
    figures.make_all(results, raw, sim, o, cfg, targets)
    print(json.dumps(cl, indent=1))
    print(f"done in {results['prose']['runtime_min']} min")


if __name__ == "__main__":
    main()
