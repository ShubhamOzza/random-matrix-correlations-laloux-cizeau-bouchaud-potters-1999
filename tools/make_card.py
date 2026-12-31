"""Write reports/card.json, the portfolio card, from results.json.

The text comes from tokens. The thumbnail is a histogram of the 1990s window's eigenvalues stored in results.json,
with the Marchenko-Pastur density at the best-fit sigma^2 and its upper edge, so the card carries no typed number.

    python tools/make_card.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))
from render import load_context, render_text  # noqa: E402
from rmt.spectrum import mp_density  # noqa: E402

DESC = ("Rebuilt the paper's eigenvalue test on today's S&P 500 members. In a 1990s window "
        "{{results.spectrum.paper.bulk_share:.0%}} of eigenvalues sit inside the random-matrix noise band (paper "
        "{{targets.bulk_share.value:.0%}}) with a best-fit noise variance of {{results.spectrum.paper.sigma2_fit:.2f}} "
        "(paper {{targets.sigma2_fit.value}}); in the latest {{config.spectrum.T:,}} days only "
        "{{results.spectrum.recent.bulk_share:.0%}} do. A simulation shows the 2005 review's risk formula holds for risks, "
        "not the squared risks it is printed with. Out of sample, clipping the noise eigenvalues cut the delivered risk of minimum variance from "
        "{{results.oos.rules.raw.realized_vol:.1%}} to {{results.oos.rules.clipped.realized_vol:.1%}}. "
        "{{results.prose.claims_held}} of {{results.prose.claims_total}} pre-registered claims hold.")


def thumb(ctx: dict) -> str:
    s = ctx["results"]["spectrum"]["paper"]
    eigs = np.array(s["eigs"])
    hi = 2.0 * s["edge_fit"]
    counts, edges = np.histogram(eigs[eigs <= hi], bins=26, range=(0, hi))
    dens = counts / (len(eigs) * (edges[1] - edges[0]))
    grid = np.linspace(0, hi, 120)
    w = float(np.mean(eigs <= s["edge_fit"]))
    mp = w * mp_density(grid, s["Q"], s["sigma2_fit"])
    top = max(dens.max(), mp.max())
    x = lambda v: 20 + v / hi * 280  # noqa: E731
    h = lambda d: d / top * 100  # noqa: E731
    bars = "".join(f'<rect x="{x(a) + 1:.1f}" y="{140 - h(d):.1f}" width="{x(b) - x(a) - 2:.1f}" '
                   f'height="{h(d):.1f}" rx="1.5"/>' for a, b, d in zip(edges[:-1], edges[1:], dens) if d > 0)
    path = " ".join(f"{'M' if i == 0 else 'L'}{x(g):.1f},{140 - h(m):.1f}" for i, (g, m) in enumerate(zip(grid, mp)))
    xe = x(s["edge_fit"])
    return ('<svg viewBox="0 0 320 160" preserveAspectRatio="none">'
            '<text x="160" y="16" font-family="IBM Plex Mono,monospace" font-size="8.5" fill="rgba(20,30,20,.45)" '
            'text-anchor="middle">EIGENVALUES AGAINST THE NOISE BAND</text>'
            f'<g fill="#9aa5b1">{bars}</g>'
            f'<path d="{path}" fill="none" stroke="#257de0" stroke-width="2"/>'
            '<line x1="20" y1="140" x2="300" y2="140" stroke="rgba(20,30,20,.3)" stroke-width="1"/>'
            f'<line x1="{xe:.1f}" y1="30" x2="{xe:.1f}" y2="140" stroke="#B5432F" stroke-width="2" stroke-dasharray="5 3"/>'
            f'<text x="{xe + 4:.1f}" y="40" font-family="IBM Plex Mono,monospace" font-size="8" fill="#B5432F">'
            'noise edge</text>'
            f'<text x="296" y="128" font-family="IBM Plex Mono,monospace" font-size="7.5" fill="rgba(20,30,20,.55)" '
            f'text-anchor="end">market: {s["lambda1"]:.0f}, off scale</text></svg>')


if __name__ == "__main__":
    ctx = load_context(ROOT)
    card = {"tag": "Replication",
            "title": "How Much of a Correlation Matrix Is Noise? Replicating Laloux, Cizeau, Bouchaud & Potters (1999)",
            "desc": render_text(DESC, ctx),
            "stack": ["Python", "NumPy", "scikit-learn", "yfinance"],
            "page": "projects/random-matrix-correlations-laloux-cizeau-bouchaud-potters-1999.html",
            "thumb": thumb(ctx)}
    out = ROOT / "reports" / "card.json"
    out.write_text(json.dumps(card, indent=1, ensure_ascii=False), encoding="utf-8")
    print(out.relative_to(ROOT))
