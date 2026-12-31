import json
import subprocess
import sys

import numpy as np
import pytest

from conftest import ROOT
from rmt import oos, simulate, spectrum
from rmt.config import load_config, load_targets

PY = sys.executable
CFG = load_config()


def test_mp_density_integrates_to_one():
    for Q in (1.5, 3.22, 10.0):
        for s2 in (0.5, 1.0):
            lo, hi = spectrum.mp_edges(Q, s2)
            x = np.linspace(lo, hi, 200001)
            assert np.trapezoid(spectrum.mp_density(x, Q, s2), x) == pytest.approx(1.0, abs=2e-3)


def test_mp_edges_match_the_paper():
    # Q = 3.22: lambda_max = (1 + 1/sqrt(Q))^2 = 2.43 with sigma^2 = 1 and 2.06 with sigma^2 = 0.85
    assert spectrum.mp_edges(3.22, 1.0)[1] == pytest.approx(2.426, abs=1e-3)
    assert spectrum.mp_edges(3.22, 0.85)[1] == pytest.approx(2.062, abs=1e-3)


def test_white_noise_spectrum_sits_in_the_band():
    rng = np.random.default_rng(0)
    x = rng.standard_normal((1309, 406))
    eigs = np.linalg.eigvalsh(spectrum.correlation(x))
    lo, hi = spectrum.mp_edges(1309 / 406)
    assert eigs.max() < hi * 1.05 and eigs.min() > lo * 0.9


def test_fit_recovers_sigma2_on_noise():
    rng = np.random.default_rng(1)
    x = rng.standard_normal((1309, 406))
    eigs = np.linalg.eigvalsh(spectrum.correlation(x))
    assert spectrum.fit_sigma2(eigs, 1309 / 406, CFG["spectrum"]["fit"])["sigma2"] == pytest.approx(1.0, abs=0.05)


def test_one_factor_market_gives_a_top_outlier():
    rng = np.random.default_rng(2)
    m = rng.standard_normal((1309, 1))
    x = 0.6 * m + rng.standard_normal((1309, 200))
    a = spectrum.analyse(x, CFG, ["s"] * 200)
    assert a["top_ratio"] > 10 and a["market_corr"] > 0.99 and a["top_same_sign_share"] == 1.0


def test_clipping_keeps_trace_and_unit_diagonal():
    rng = np.random.default_rng(3)
    x = rng.standard_normal((500, 100)) * rng.uniform(0.01, 0.03, 100) + 0.01 * rng.standard_normal((500, 1))
    S, k = oos.estimate(x, "clipped")
    sd = x.std(axis=0, ddof=1)
    assert np.allclose(np.diag(S), sd ** 2)
    assert np.all(np.linalg.eigvalsh(S) > 0)


def test_gmv_weights_sum_to_one_and_minimize_in_sample():
    rng = np.random.default_rng(4)
    x = rng.standard_normal((300, 20)) * 0.02
    S = np.cov(x, rowvar=False)
    w = oos.gmv(S)
    assert w.sum() == pytest.approx(1.0)
    for _ in range(50):
        v = w + rng.normal(0, 0.01, 20)
        v /= v.sum()
        assert v @ S @ v >= w @ S @ w - 1e-15


def test_eq13_simulation_small():
    cfg = {"simulation": {"N": 100, "T": 400, "draws": 30, "seed": 5}}
    s = simulate.eq13(cfg)
    assert s["R_in_over_true"] == pytest.approx(np.sqrt(1 - 0.25), rel=0.03)


def test_hac_test_has_right_sign():
    rng = np.random.default_rng(6)
    t, p = oos.hac_mean_test(rng.normal(0.5, 1, 2000), 5)
    assert t > 0 and p < 0.01


def test_no_look_ahead_in_oos():
    """Changing returns after an estimation window must not change that window's weights."""
    rng = np.random.default_rng(7)
    import pandas as pd
    idx = pd.bdate_range("2010-01-01", periods=700)
    a = pd.DataFrame(rng.standard_normal((700, 30)) * 0.01, index=idx)
    b = a.copy()
    b.iloc[600:] *= 5
    cfg = {"oos": {**CFG["oos"], "estimation_days": 500, "holding_days": 21, "rules": ["raw", "clipped"]}}
    ra, rb = oos.run(a, cfg), oos.run(b, cfg)
    assert np.allclose(ra["pred"].iloc[:4], rb["pred"].iloc[:4])


def test_stored_results():
    r = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
    t = load_targets()
    assert r["spectrum"]["recent"]["N"] == CFG["spectrum"]["N"]
    assert r["spectrum"]["recent"]["T"] == t["sample"]["T"]
    assert r["prose"]["claims_total"] == len(r["claims"])
    assert set(r["oos"]["rules"]) == set(CFG["oos"]["rules"])


def test_readme_and_page_in_sync():
    out = subprocess.run([PY, str(ROOT / "tools" / "render.py"), "--check"], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout


def test_notebook_in_sync():
    out = subprocess.run([PY, str(ROOT / "tools" / "make_notebook.py"), "--check"], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout
