"""Write notebooks/RMT_Correlation_Cleaning_Replication.ipynb (executed afterwards with nbconvert).

The data profile and one correlation matrix are computed live in the notebook. The full analysis is read from
reports/, written by `python -m rmt.run_all`. Numbers in the prose are {{tokens}} filled from reports/results.json,
paper/targets.json and config.yaml by tools/render.py.

    python tools/make_notebook.py           write the notebook
    python tools/make_notebook.py --check   exit 1 if the notebook's text is out of date (used by the tests)
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from render import load_context, render_text  # noqa: E402

OUT = ROOT / "notebooks" / "RMT_Correlation_Cleaning_Replication.ipynb"
S = "{{results.spectrum."
O = "{{results.oos.rules."
P = "{{results.prose."

CELLS = [
("md", """# How much of a stock correlation matrix is noise? Replicating Laloux, Cizeau, Bouchaud & Potters (1999)

Replication of Laloux, L., Cizeau, P., Bouchaud, J.-P. and Potters, M. (1999), "Noise Dressing of Financial
Correlation Matrices", Physical Review Letters 83(7), 1467-1470, with the portfolio test from the same group's 2005
review (Potters, Bouchaud and Laloux, "Financial Applications of Random Matrix Theory: Old Laces and New Pieces").
An independent project for my portfolio; the idea came from a post of quant project ideas that listed
Marchenko-Pastur cleaning of correlation matrices.

Short version. A Markowitz optimizer needs a correlation matrix, and with N stocks that matrix has N(N-1)/2
entries estimated from T days. The paper compares its eigenvalues with what pure noise would produce and finds that
almost all of them could be noise. I rebuilt that comparison on today's S&P 500 members for a 1990s window and for
the latest {{config.spectrum.T:,}} trading days, checked the paper's eigenvector test and the review's formula for how
much an optimized portfolio understates its own risk, and then tested whether cleaning the matrix lowers the risk a
minimum-variance portfolio actually delivers, every month from {{results.oos.first}} to {{results.oos.last_day}}.

Main results. On the 1990s window the paper's numbers come back: a best-fit noise variance of
{{results.spectrum.paper.sigma2_fit:.3f}} against {{targets.sigma2_fit.value}}, and {{results.spectrum.paper.bulk_share:.0%}}
of eigenvalues inside the noise band against {{targets.bulk_share.value:.0%}}. Today's market is more tightly
correlated, and only {{results.spectrum.recent.bulk_share:.0%}} of eigenvalues sit in the band. Out of sample, raw
minimum variance delivers {{results.oos.rules.raw.realized_vol:.1%}} volatility after predicting
{{results.oos.rules.raw.predicted_vol:.1%}}; clipping the noise eigenvalues brings the delivered risk down to
{{results.oos.rules.clipped.realized_vol:.1%}}. {{results.prose.claims_held}} of my {{results.prose.claims_total}}
pre-registered claims hold, and section 9 explains the ones that do not."""),

("md", """## 0. Setup

The package `rmt` in `src/` holds the code. `config.yaml` holds every setting (committed before any price was
downloaded), `paper/targets.json` the numbers I took from the paper with page references, and
`reports/results.json` what the run produced. Prices come from yfinance and are cached in `data/`, which is not
committed; `python -m rmt.run_all` downloads them on first use."""),

("code", """import json, sys
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
from IPython.display import Image, display
from rmt import data, spectrum
from rmt.config import load_config, load_targets
cfg, tg = load_config(), load_targets()
res = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
tab = lambda name: pd.DataFrame(res["tables"][name]["rows"])
fig = lambda name: display(Image(str(ROOT / "figures" / name)))
pd.set_option("display.width", 200, "display.max_columns", 20)"""),

("md", """## 1. The paper in one page

Take N stocks and T days of returns, standardize each stock and form the correlation matrix C = M M' / T. If the
stocks were truly uncorrelated, C would still not be the identity: finite data gives it a spread of eigenvalues, and
random-matrix theory says exactly what that spread looks like when N and T are large with Q = T/N fixed. It is the
Marchenko-Pastur law, with all eigenvalues between lambda_min = sigma^2 (1 - 1/sqrt(Q))^2 and
lambda_max = sigma^2 (1 + 1/sqrt(Q))^2. Any eigenvalue inside that band is indistinguishable from noise.

The paper's test, step by step:

```
returns: N = {{targets.sample.N}} S&P 500 stocks, T = {{targets.sample.T}} days ({{targets.sample.years}}), each stock demeaned and scaled to unit variance
C = M M' / T                                  # eq. (1)
eigenvalues of C  ->  smoothed density
compare with Marchenko-Pastur for Q = T/N     # eq. (3)
    sigma^2 = 1:            the top eigenvalue (the market) is {{targets.top_ratio_text.value}} times the edge
    sigma^2 = 1 - lambda_1/N: remove the market's share of the variance
    sigma^2 free:           best fit {{targets.sigma2_fit.value}}; {{targets.bulk_share.value:.0%}} of eigenvalues inside, the rest carry {{targets.outlier_variance_share.value:.0%}} of the variance
eigenvectors: components of bulk eigenvectors should be N(0, 1) (Porter-Thomas, eq. 4); the top one is the market
conclusion: the small eigenvalues, which Markowitz relies on for the least risky portfolios, are mostly noise
```

The 2005 review adds two things I use. Equation (13) says how much the in-sample risk of an optimized portfolio
understates the true and the out-of-sample risk when the true matrix is the identity, and equation (17) is the
cleaning recipe: keep the eigenvalues above the band, replace the rest by their average.

Paper against this replication:

| | Paper | This replication |
|---|---|---|
| Stocks | 406 S&P 500 members, 1991-96 | Today's members: all {{results.spectrum.paper.N}} with clean data in the 1990s window; {{results.spectrum.recent.N}} drawn at random in the latest window |
| Days | {{targets.sample.T:,}} | {{config.spectrum.T:,}} in both windows ({{results.spectrum.paper.first_day}} to {{results.spectrum.paper.last_day}}; {{results.spectrum.recent.first_day}} to {{results.spectrum.recent.last_day}}) |
| Q = T/N | {{targets.sample.Q}} | {{results.spectrum.paper.Q:.2f}} and {{results.spectrum.recent.Q:.2f}} |
| Density and fit | "Smoothed density", fitting method not given | Gaussian kernel, sigma^2 by least squares on a grid (config.yaml) |
| Eigenvectors | Fig. 2, by eye | Kolmogorov-Smirnov test against N(0, 1) |
| Eq. (13) | Stated | Checked by simulation |
| Portfolio test | Fig. 1 of the 2005 review, no numbers | Frontier on today's data, and a rolling minimum-variance test of five estimates |

Design choices that are mine, with the reason:

| Choice | What I did | Why |
|---|---|---|
| Universe | Today's S&P 500 list and yfinance prices | Free and reproducible; historical membership is not public, so the 1990s window has survivors only |
| Returns | Log price changes, standardized | The paper uses price changes rescaled to unit volatility |
| Bad data | Drop a stock with any missing day or a daily log move above {{config.data.max_daily_abs_return}} | yfinance has occasional bad prints; a correlation matrix needs complete columns |
| sigma^2 fit | Least squares between the smoothed density and the MP density weighted by the share inside the band | The paper does not say how it fitted; this keeps the curve's mass equal to the bulk's |
| Cleaning edge | MP edge with sigma^2 = 1 - lambda_1/N | The paper's own market-removed value; no fitting inside the rolling test |
| Out-of-sample test | {{config.oos.N}} stocks, {{config.oos.estimation_days}}-day estimate, {{config.oos.holding_days}}-day hold, from {{config.oos.span_start}} | q = N/T = {{results.prose.q_oos}}, the value the authors' 2009 review uses |"""),

("md", """## 2. The data

The constituent list is a public CSV of today's S&P 500 members with their GICS sectors. Prices are daily closes
adjusted for splits and dividends. The cell below shows what came down and how many stocks have complete data in
each window."""),

("code", """r = data.log_returns(data.prices(cfg))
print(res["data"])
stop = data.last_full_month_end(r.index)
rows = {}
for name, end in [("1990s window", "1996-12-31"), ("latest window", str(stop.date()))]:
    block = r.loc[:end].iloc[-cfg["spectrum"]["T"]:]
    rows[name] = {"first day": block.index[0].date(), "last day": block.index[-1].date(),
                  "stocks with no missing day": int(block.notna().all().sum()),
                  "after the bad-print filter": data.clean_columns(block, cfg).shape[1]}
pd.DataFrame(rows).T"""),

("md", f"""The 1990s window has only {S}paper.N}}}} usable stocks, because many of today's members were not listed then
(and the firms that left the index since are missing altogether). With all of them Q is {S}paper.Q:.2f}}}}, not
{{{{targets.sample.Q}}}}, so the noise band is narrower than in the paper. The latest window has enough stocks to draw
{S}recent.N}}}} and keep the paper's Q exactly."""),

("md", """## 3. One correlation matrix by hand

Before the figures, the cell below builds the latest window's matrix directly and prints the quantities the paper
reads off its Fig. 1: the top eigenvalue, the noise edge for sigma^2 = 1 and for the market-removed sigma^2, and how
many eigenvalues lie above each."""),

("code", """rng = np.random.default_rng(cfg["data"]["seed"])
_ = data.window(r, "1996-12-31", cfg["spectrum"]["T"], cfg["spectrum"]["N"], cfg, rng)   # same draw order as run_all
w = data.window(r, "latest", cfg["spectrum"]["T"], cfg["spectrum"]["N"], cfg, rng)
eigs = np.sort(np.linalg.eigvalsh(spectrum.correlation(w.to_numpy())))[::-1]
T, N = w.shape
Q = T / N
s2m = 1 - eigs[0] / N
print(f"N = {N}, T = {T}, Q = {Q:.2f}")
print(f"top eigenvalue {eigs[0]:.1f}; next four {np.round(eigs[1:5], 2)}")
for label, s2 in [("sigma^2 = 1", 1.0), (f"sigma^2 = 1 - lambda_1/N = {s2m:.2f}", s2m)]:
    lo, hi = spectrum.mp_edges(Q, s2)
    print(f"{label}: band {lo:.3f} to {hi:.3f}, eigenvalues above it: {(eigs > hi).sum()}")"""),

("md", f"""This matches the stored run ({S}recent.lambda1:.1f}}}} for the top eigenvalue). The market eigenvalue alone is
{S}recent.top_variance_share:.0%}}}} of the total variance (the trace is N), against roughly
{{{{targets.implied_lambda1.value}}}} / {{{{targets.sample.N}}}} in the paper's sample. Even against the market-removed edge,
{S}recent.n_above_market_edge}}}} eigenvalues sit above it."""),

("md", """## 4. The eigenvalue density (Fig. 1 of the paper)

The figure puts the smoothed density of my eigenvalues next to the Marchenko-Pastur density for two values of
sigma^2: the market-removed one and the best fit. The table lists every number the paper quotes next to mine."""),

("code", """fig("fig1_eigen_density.png")"""),

("code", """tab("spectrum")"""),

("md", f"""On the 1990s window the picture is the paper's: the best-fit sigma^2 is {S}paper.sigma2_fit:.3f}}}} against
{{{{targets.sigma2_fit.value}}}}, {S}paper.bulk_share:.1%}}}} of the eigenvalues fall inside the band against
{{{{targets.bulk_share.value:.0%}}}}, and the {S}paper.n_outliers}}}} outside carry {S}paper.outlier_variance_share:.0%}}}} of
the variance against the paper's {{{{targets.outlier_variance_share.value:.0%}}}}. The top eigenvalue is
{S}paper.top_ratio:.1f}}}} times the sigma^2 = 1 edge, below the paper's {{{{targets.top_ratio_text.value}}}} and just under my
bar of {{{{config.claims.top_ratio_min}}}}. The market eigenvalue grows with the number of stocks, and I have
{S}paper.N}}}} rather than {{{{targets.sample.N}}}}, so the ratio is not like for like.

The latest window is different. The average pairwise correlation is {S}recent.mean_corr:.2f}}}} against
{S}paper.mean_corr:.2f}}}} in the 1990s, the top eigenvalue is {S}recent.lambda1:.0f}}}}, and the best-fit sigma^2 drops to
{S}recent.sigma2_fit:.2f}}}}. Even that fit leaves {{{{results.spectrum.recent.n_outliers}}}} eigenvalues above the edge and a
shoulder of the density just above the edge that the fitted curve does not cover. Today's correlation
matrix has more structure than the 1990s one, so less of it is pure noise.

A note on the paper's own numbers: the text says the top eigenvalue is {{{{targets.top_ratio_text.value}}}} times the edge
and the caption says {{{{targets.top_ratio_caption.value}}}} times. Both describe one eigenvalue of about
{{{{targets.implied_lambda1.value}}}}, measured against the sigma^2 = 1 edge and against the sigma^2 =
{{{{targets.sigma2_market.value}}}} edge, and {{{{targets.sigma2_market.value}}}} is what 1 - {{{{targets.implied_lambda1.value}}}} /
{{{{targets.sample.N}}}} gives. My table has both
rows for that reason."""),

("md", """## 5. The eigenvectors (Fig. 2 of the paper)

If an eigenvector carries no information, its N components, scaled so their squares sum to N, should look like
draws from a standard normal (the Porter-Thomas law). I take five eigenvectors evenly spaced inside the band and
test each with Kolmogorov-Smirnov, and do the same for the top eigenvector."""),

("code", """fig("fig2_porter_thomas.png")"""),

("code", """tab("porter_thomas")"""),

("md", f"""All of the bulk eigenvectors pass ({{{{results.spectrum.paper.porter_thomas.n_pass}}}} of 5 in the 1990s,
{{{{results.spectrum.recent.porter_thomas.n_pass}}}} of 5 in the latest window), so they look like noise, as in the paper's
Fig. 2. The top eigenvector is nothing like a normal draw: {S}recent.top_same_sign_share:.0%}}}} of its components have
the same sign in the latest window ({S}paper.top_same_sign_share:.0%}}}} in the 1990s), which is the paper's "market"
mode. A portfolio weighted by it correlates {S}recent.market_corr:.3f}}}} with the equally weighted portfolio
({S}paper.market_corr:.3f}}}} in the 1990s)."""),

("md", """## 6. Reading the eigenvectors above the band (PCA)

The paper stops at the market. The next eigenvectors above the edge are the obvious place to look for sectors, so for
each of them I take the 20 stocks with the largest absolute components and count how many share a GICS sector."""),

("code", """fig("fig3_sectors.png")"""),

("code", """tab("sectors").groupby("Period").head(8)"""),

("md", f"""The leading eigenvectors are sectors: {P}sec_first6_paper}}}} of the first 6 after the market in the 1990s
window and {P}sec_first12_recent}}}} of the first {P}sec_first12_n_recent}}}} in the latest window have at least
{{{{config.spectrum.sectors.dominance_share:.0%}}}} of their largest components in one sector (utilities, energy, health
care, technology, financials). Beyond the twelfth, fewer are: {P}sec_rest_paper:.0%}}}} of the rest in the 1990s and
{P}sec_rest_recent:.0%}}}} in the latest window. My registered claim counted every eigenvector above the edge, so it
fails in both windows, while the pattern the claim was after, sectors right after the market, is there."""),

("md", """## 7. How much optimization flatters itself: eq. (13)

The 2005 review defines three risks for a Markowitz portfolio built from the empirical matrix E: in sample (measured
with E), true (the best portfolio if C were known) and out of sample (the portfolio built from E, measured with C).
When C is the identity it states R2_in = R2_true sqrt(1 - q) = R2_out (1 - q), with q = N/T. I simulate that case
{{config.simulation.draws}} times with the paper's N and T."""),

("code", """fig("fig4_eq13.png")
pd.Series({k: v for k, v in res["simulation"].items()}).round(4)"""),

("md", f"""The equation as printed does not hold for squared risks: the simulated R2_in / R2_true averages
{{{{results.simulation.in_over_true:.3f}}}} against sqrt(1 - q) = {{{{results.simulation.theory_in_over_true:.3f}}}}. It holds,
to within {P}eq13_R_err_max:.2%}}}} for both ratios, when it is read for risks R instead. The authors' 2009 review prints the same relation for R and says it holds for IID returns with
any true C, so the squares in the 2005 version are a slip. I found the 2009 version after my run; the registered
claim used the printed form and is recorded as failed."""),

("md", """## 8. Does cleaning help out of sample?

Two tests. The first is the review's Fig. 1 on today's data: estimate on 500 days, trace the optimal risk-return
curve with the in-sample mean returns as the expected gains, and measure the same portfolios on the next 500 days.
The second is the one an investor cares about: every 21 trading days, estimate the covariance of 250 stocks five
ways, build the minimum-variance portfolio, and record the risk it promised and the risk it delivered."""),

("code", """fig("fig5_frontier.png")"""),

("md", f"""The out-of-sample curves sit far to the right of the in-sample ones. For the raw matrix the delivered risk is
{{{{results.frontier.raw.ratio:.2f}}}} times the promised risk; with clipping it is {{{{results.frontier.clipped.ratio:.2f}}}}
times. At q = {P}q_oos}}}}, eq. (13) read for risks predicts a factor of {P}vol_ratio_theory:.0f}}}} from noise alone,
and the authors' 2009 review reports {{{{targets.posthoc.raw_out_in_ratio.value}}}} for its raw test. Mine is in the same
range."""),

("code", """fig("fig6_oos_risk.png")"""),

("code", """tab("oos")"""),

("md", f"""Over {{{{results.oos.n_rebalances}}}} rebalances from {{{{results.oos.first}}}} to {{{{results.oos.last_day}}}}, every
optimized estimate promises less risk than it delivers. Raw minimum variance is the worst: its realized variance is
{O}raw.ratio:.1f}}}} times its prediction (volatility {O}raw.realized_vol:.1%}}}} against {O}raw.predicted_vol:.1%}}}}).
Clipping the noise eigenvalues lowers the delivered volatility to {O}clipped.realized_vol:.1%}}}}, a cut of
{P}clipped_vs_raw_vol_cut:.0%}}}}, with a one-sided HAC p-value of {{{{results.oos.vs_raw.clipped.p:.1e}}}} on the daily
gap in squared returns. It also predicts its own risk better (ratio {O}clipped.ratio:.1f}}}}). Ledoit-Wolf shrinkage
delivers {O}shrunk.realized_vol:.1%}}}}, so clipping {P}clipped_beats_shrunk?beats shrinkage, as in the 2009 review's ranking|does not beat shrinkage, unlike the 2009 review's ranking}}}}.
The PCA factor model, which keeps the same eigenvalues as clipping but treats everything else as stock-specific
risk, delivers {O}pca.realized_vol:.1%}}}}; the lowest realized risk of the five belongs to {P}best_rule}}}}. 1/N needs no estimate and predicts its risk almost exactly
(ratio {O}ew.ratio:.2f}}}}), but as an unoptimized portfolio it runs at {O}ew.realized_vol:.1%}}}}.

Clipping kept a median of {{{{results.oos.kept_median:.0f}}}} eigenvalues out of {{{{config.oos.N}}}} (between
{{{{results.oos.kept_min}}}} and {{{{results.oos.kept_max}}}}), and its median largest position was
{O}clipped.max_abs_weight_median:.1%}}}} against {O}raw.max_abs_weight_median:.1%}}}} for the raw matrix. Volatility changes a
lot over the sample (fig. 6, right), but that alone does not explain the gap: 1/N's prediction comes from the same
raw matrix and is right on average, because 1/N was not chosen using that matrix. The optimized portfolios are biased
because the optimizer picks the directions in which the estimate happens to show the least risk."""),

("md", """## 9. Re-evaluation

### Claims"""),

("code", """tab("claims")"""),

("md", f"""### What replicates

The 1990s spectrum (best-fit sigma^2, the share of eigenvalues in the band, the variance above the edge), the
Gaussian bulk eigenvectors and the market mode in both windows, and the out-of-sample direction the 2005 review
shows: optimized portfolios understate their risk, and clipping the noise eigenvalues helps.

### What does not, and why, most likely cause first

1. Bulk share in the latest window ({S}recent.bulk_share:.0%}}}} against a bar of {{{{config.claims.bulk_share_min:.0%}}}}).
   Today's stocks are more correlated and the spectrum has more structure than a market mode plus noise. This is a
   change in the market, not a failure of the method.
2. Eq. (13). The printed version uses squared risks; the relation holds for risks (section 7).
3. Top eigenvalue in the 1990s ({S}paper.top_ratio:.1f}}}} against a bar of {{{{config.claims.top_ratio_min}}}}). Survivorship
   left {S}paper.N}}}} stocks instead of {{{{targets.sample.N}}}}, and the market eigenvalue scales with N. In the latest
   window, with the paper's N, the ratio is {S}recent.top_ratio:.0f}}}}.
4. Sectors. The leading eigenvectors are sectors, but my bar counted every eigenvector above the edge, including the
   many weak ones in the latest window.

### What I got wrong

I wrote the sector claim over all eigenvectors above the edge without thinking about how many there would be; a rule
over the first few would have tested what I meant. I also took eq. (13) on trust from the 2005 review instead of
checking it against the later version before registering it.

### Against my proposal

Everything in the plan was done. The 1990s window has fewer stocks than planned because of survivorship, which the
proposal named as a risk.

### Changes after pre-registration

None to the data, the windows or the claims. Choices the config did not fix were made before the first run (unit
diagonal after clipping and shrinkage, weights held for the 21 days, 1/N's prediction from the raw covariance, a
one-sided HAC test). The 2009 review was added after the run, only as a comparison and labelled post hoc.

### If I took this further

Use point-in-time index membership (CRSP) for the 1990s window; compare clipping with the rotation-invariant
estimators the same group proposed later; add a volatility model so the out-of-sample prediction can follow
crises.

### Limitations

Survivors only in the 1990s; one random draw of stocks per window; yfinance prices; the out-of-sample test uses
long-short minimum variance only."""),

("md", f"""## 10. Wrap up

How much of a stock correlation matrix is noise? In the 1990s, most of it: {S}paper.bulk_share:.0%}}}} of the eigenvalues
are where pure noise would put them, as the paper found. Today less so, because stocks move together more and the
matrix has more sector structure, but the bulk eigenvectors are still indistinguishable from noise. The practical
point survives: a minimum-variance portfolio built from the raw matrix delivers {O}raw.realized_vol:.1%}}}} after
promising {O}raw.predicted_vol:.1%}}}}, and treating the noise band as noise brings the delivered risk down to
{O}clipped.realized_vol:.1%}}}}, or {O}pca.realized_vol:.1%}}}} with a factor model built from the same eigenvalues.

## References

- Laloux, L., Cizeau, P., Bouchaud, J.-P. and Potters, M. (1999). Noise Dressing of Financial Correlation Matrices.
  Physical Review Letters 83(7), 1467-1470.
- Laloux, L., Cizeau, P., Potters, M. and Bouchaud, J.-P. (2000). Random Matrix Theory and Financial Correlations.
  International Journal of Theoretical and Applied Finance 3(3), 391-397.
- Potters, M., Bouchaud, J.-P. and Laloux, L. (2005). Financial Applications of Random Matrix Theory: Old Laces and
  New Pieces. Acta Physica Polonica B 36(9), 2767-2784.
- Bouchaud, J.-P. and Potters, M. (2009). Financial Applications of Random Matrix Theory: a short review.
  arXiv:0910.1205.
- Marchenko, V. A. and Pastur, L. A. (1967). Distribution of Eigenvalues for Some Sets of Random Matrices. Mathematics
  of the USSR-Sbornik 1(4), 457-483.
- Ledoit, O. and Wolf, M. (2004). A Well-Conditioned Estimator for Large-Dimensional Covariance Matrices. Journal of
  Multivariate Analysis 88(2), 365-411.
- Newey, W. K. and West, K. D. (1987). A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation
  Consistent Covariance Matrix. Econometrica 55(3), 703-708."""),
]

CURRENCY = re.compile(r"(?<![\\$])\$(?=\d[\d,]*(?:\.\d+)?(?![\d\\^_{}]))")


def escape_dollars(md: str) -> str:
    """Write "$5" as "\\$5" so Jupyter and GitHub do not read two amounts as one formula.

    Code and any paragraph with real math (a backslash, ^, _ or braces between dollar signs) are left as they are.
    """
    chunks = re.split(r"(```.*?```)", md, flags=re.S)
    for i, chunk in enumerate(chunks):
        if chunk.startswith("```"):
            continue
        paras = re.split(r"(\n\s*\n)", chunk)
        for j, para in enumerate(paras):
            if re.search(r"\$[^$\n]*[\\^_{}][^$\n]*\$", re.sub(r"`[^`\n]*`", "", para)):
                continue
            bits = re.split(r"(`[^`\n]*`)", para)
            paras[j] = "".join(b if b.startswith("`") else CURRENCY.sub(r"\\$", b) for b in bits)
        chunks[i] = "".join(paras)
    return "".join(chunks)


def build(ctx: dict) -> nbf.NotebookNode:
    cells = []
    for kind, text in CELLS:
        if kind == "md":
            cells.append(nbf.v4.new_markdown_cell(escape_dollars(render_text(text, ctx))))
        else:
            cells.append(nbf.v4.new_code_cell(text))
    nb = nbf.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    return nb


def markdown_of(nb) -> list[str]:
    return [c["source"] for c in nb["cells"] if c["cell_type"] == "markdown"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    nb = build(load_context(ROOT))
    if args.check:
        current = nbf.read(OUT, as_version=4) if OUT.exists() else None
        if current is None or markdown_of(current) != markdown_of(nb):
            print("out of date:", OUT.relative_to(ROOT))
            sys.exit(1)
        print("up to date")
    else:
        OUT.parent.mkdir(exist_ok=True)
        nbf.write(nb, OUT)
        print(OUT.relative_to(ROOT))
