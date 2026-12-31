# How much of a stock correlation matrix is noise? A replication of Laloux, Cizeau, Bouchaud & Potters (1999)

<!-- README.md is generated from README.template.md by tools/render.py. Edit the template, not README.md. -->

A replication of Laloux, Cizeau, Bouchaud and Potters (1999), "Noise Dressing of Financial Correlation Matrices"
(Physical Review Letters 83(7), 1467-1470), with the portfolio test from the same group's 2005 review, done as an
independent project for my portfolio. The idea came from an Instagram post of quant project ideas (Marchenko-Pastur
cleaning of correlation matrices); no code was taken from it.

The paper compares the eigenvalues of the correlation matrix of {{targets.sample.N}} S&P 500 stocks with what pure
noise would give and finds that {{targets.bulk_share.value:.0%}} of them could be noise. I rebuilt that comparison on
today's index members for a 1990s window ({{results.spectrum.paper.first_day}} to {{results.spectrum.paper.last_day}})
and the latest {{config.spectrum.T:,}} trading days ({{results.spectrum.recent.first_day}} to
{{results.spectrum.recent.last_day}}), checked the eigenvector test and the review's eq. (13), and tested whether
cleaning the matrix lowers the risk a minimum-variance portfolio delivers ({{results.oos.first}} to
{{results.oos.last_day}}).

Start with the notebook: [`notebooks/RMT_Correlation_Cleaning_Replication.ipynb`](notebooks/RMT_Correlation_Cleaning_Replication.ipynb). Every number here and there is read
from `reports/results.json`; the tests fail if either document falls out of date.

## Results in one table

{{results.prose.claims_held}} of {{results.prose.claims_total}} pre-registered claims hold.

{{table:claims}}

## The spectrum against the paper (Fig. 1, p.2)

{{table:spectrum}}

## Out-of-sample minimum variance

Every {{config.oos.holding_days}} trading days, {{config.oos.N}} stocks, the covariance estimated on the last
{{config.oos.estimation_days}} days, {{results.oos.n_rebalances}} rebalances.

{{table:oos}}

## What matched and what did not

- On the 1990s window the best-fit noise variance is {{results.spectrum.paper.sigma2_fit:.3f}} (paper
  {{targets.sigma2_fit.value}}), {{results.spectrum.paper.bulk_share:.1%}} of eigenvalues sit inside the band (paper
  {{targets.bulk_share.value:.0%}}), and the eigenvalues above it carry {{results.spectrum.paper.outlier_variance_share:.0%}}
  of the variance (paper {{targets.outlier_variance_share.value:.0%}}). Bulk eigenvectors pass the Gaussian test and the
  top one is the market in both windows.
- Today's stocks are more correlated (average {{results.spectrum.recent.mean_corr:.2f}} against
  {{results.spectrum.paper.mean_corr:.2f}}), and only {{results.spectrum.recent.bulk_share:.0%}} of eigenvalues fit the
  noise band, so that claim fails in the latest window.
- The paper's "25 times" (text) and "30 times" (caption) for the top eigenvalue are the same eigenvalue against two
  noise edges. My 1990s ratio is {{results.spectrum.paper.top_ratio:.1f}}, under my bar of {{config.claims.top_ratio_min}},
  with {{results.spectrum.paper.N}} survivors instead of {{targets.sample.N}} stocks.
- Eq. (13) of the 2005 review fails as printed for squared risks and holds within
  {{results.prose.eq13_R_err_max:.2%}} for risks, which is how the authors' 2009 review writes it.
- The leading eigenvectors after the market are sectors, but my registered sector claim counted every eigenvector
  above the edge and fails.
- Out of sample, raw minimum variance delivers {{results.oos.rules.raw.realized_vol:.1%}} after promising
  {{results.oos.rules.raw.predicted_vol:.1%}}. Clipping the noise eigenvalues lowers the delivered risk to
  {{results.oos.rules.clipped.realized_vol:.1%}} (one-sided HAC p = {{results.oos.vs_raw.clipped.p:.1e}}); the PCA factor
  model gets {{results.oos.rules.pca.realized_vol:.1%}}.

## Changes after pre-registration

None to the data, windows or claims. The authors' 2009 review was added after the run as a post hoc comparison.

## What is in the repo

| Path | What it is |
|---|---|
| `notebooks/RMT_Correlation_Cleaning_Replication.ipynb` | the write-up, executed, every step explained |
| `src/rmt/` | data (`data.py`), the spectrum (`spectrum.py`), eq. (13) (`simulate.py`), the estimates and the rolling test (`oos.py`), figures, runner |
| `config.yaml` | every setting, committed before any price was downloaded |
| `paper/targets.json` | the paper's numbers with page references, and the post hoc 2009 numbers |
| `reports/results.json` | every result |
| `figures/` | the six figures |
| `docs/proposal.md`, `docs/index.html` | the plan written first; the project page |
| `HISTORY.md`, `MODEL_CARD.md` | research log with mistakes; what the method is for and not for |
| `tests/` | formula checks, a look-ahead guard, stored results, README and notebook sync tests |

## How to run it

```
pip install -r requirements.txt
PYTHONPATH=src python -m rmt.run_all      # about {{results.prose.runtime_min}} minutes after the price download
python tools/render.py                    # README.md, MODEL_CARD.md and docs/index.html
python tools/make_notebook.py && jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
pytest -q
```

## Data

Today's S&P 500 list ({{results.data.n_constituents}} members, from a public constituents CSV; SHA-256 in
`reports/results.json`) and daily adjusted closes from yfinance, {{results.data.first_price}} to
{{results.data.last_price}}, downloaded {{results.data.downloaded}}. Prices are cached in `data/` and not committed.

## Limitations

- Today's members only: the 1990s window has survivors and {{results.spectrum.paper.N}} stocks.
- One random draw of stocks per window; yfinance prices can contain errors (a daily log move above
  {{config.data.max_daily_abs_return}} drops the stock).
- The out-of-sample test is long-short minimum variance only, with no transaction costs.

Paper DOI: {{config.paper.doi}}. Project page: https://shubhamozza.github.io/random-matrix-correlations-laloux-cizeau-bouchaud-potters-1999/. Portfolio:
https://shubhamozza.github.io/shubhamoza.github.io/.
