# How much of a stock correlation matrix is noise? A replication of Laloux, Cizeau, Bouchaud & Potters (1999)

<!-- README.md is generated from README.template.md by tools/render.py. Edit the template, not README.md. -->

A replication of Laloux, Cizeau, Bouchaud and Potters (1999), "Noise Dressing of Financial Correlation Matrices"
(Physical Review Letters 83(7), 1467-1470), with the portfolio test from the same group's 2005 review, done as an
independent project for my portfolio. The idea came from an Instagram post of quant project ideas (Marchenko-Pastur
cleaning of correlation matrices); no code was taken from it.

The paper compares the eigenvalues of the correlation matrix of 406 S&P 500 stocks with what pure
noise would give and finds that 94% of them could be noise. I rebuilt that comparison on
today's index members for a 1990s window (1991-10-29 to 1996-12-31)
and the latest 1,309 trading days (2021-09-14 to
2026-11-30), checked the eigenvector test and the review's eq. (13), and tested whether
cleaning the matrix lowers the risk a minimum-variance portfolio delivers (2005-01-03 to
2026-11-13).

Start with the notebook: [`notebooks/RMT_Correlation_Cleaning_Replication.ipynb`](notebooks/RMT_Correlation_Cleaning_Replication.ipynb). Every number here and there is read
from `reports/results.json`; the tests fail if either document falls out of date.

## Results in one table

7 of 11 pre-registered claims hold.

| Claim | Result |
|---|---|
| At least 90% of eigenvalues inside the fitted noise band, both periods (paper 94%) | fails |
| Top eigenvalue at least 15 times the noise edge, both periods (paper 25) | fails |
| Best-fit sigma^2 within 0.1 of the paper's 0.74 (1990s) | holds |
| Eigenvalues above the edge carry 26% of variance, within 0.1 (1990s) | holds |
| At least 4 of 5 bulk eigenvectors look Gaussian and the top one does not, both periods | holds |
| Simulated in/true and in/out risk ratios within 2% of eq. (13) | fails |
| Top eigenvector portfolio correlates at least 0.95 with 1/N, both periods | holds |
| At least half of eigenvectors 2..k led by one sector, both periods | fails |
| Raw minimum variance: realized variance at least 1.2 times predicted | holds |
| RMT clipping predicts its own risk better than raw | holds |
| RMT clipping has lower realized risk than raw, HAC test p < 0.05 | holds |

## The spectrum against the paper (Fig. 1, p.2)

| Quantity | Paper | 1990s (mine) | Latest (mine) |
|---|---|---|---|
| Stocks N | 406 | 239 | 406 |
| Days T | 1,309 | 1,309 | 1,309 |
| Q = T/N | 3.22 | 5.48 | 3.22 |
| Top eigenvalue | 60.0 | 29.2 | 114.9 |
| Top / edge (sigma^2 = 1) | 25.0 | 14.3 | 47.4 |
| Top / edge (sigma^2 = 1 - lambda_1/N) | 30.0 | 16.3 | 66.1 |
| sigma^2 = 1 - lambda_1/N | 0.85 | 0.88 | 0.72 |
| Best-fit sigma^2 | 0.740 | 0.755 | 0.345 |
| Share inside the band | 94.0% | 92.1% | 80.5% |
| Variance above the edge | 26.0% | 31.4% | 75.1% |
| Eigenvalues above the edge |  | 19 | 79 |
| Average pairwise correlation |  | 0.106 | 0.266 |

## Out-of-sample minimum variance

Every 21 trading days, 250 stocks, the covariance estimated on the last
500 days, 262 rebalances.

| Estimate | Predicted vol | Realized vol | Realized / predicted variance | Median largest |weight| | p vs raw |
|---|---|---|---|---|---|
| raw sample | 5.6% | 14.8% | 6.92 | 18.2% |  |
| RMT clipping | 7.2% | 12.6% | 3.05 | 10.0% | 0.000 |
| Ledoit-Wolf | 6.2% | 13.1% | 4.43 | 13.5% | 0.000 |
| PCA factors | 6.7% | 11.9% | 3.21 | 10.3% | 0.000 |
| 1/N | 19.7% | 19.7% | 1.00 | 0.4% | 1.000 |

## What matched and what did not

- On the 1990s window the best-fit noise variance is 0.755 (paper
  0.74), 92.1% of eigenvalues sit inside the band (paper
  94%), and the eigenvalues above it carry 31%
  of the variance (paper 26%). Bulk eigenvectors pass the Gaussian test and the
  top one is the market in both windows.
- Today's stocks are more correlated (average 0.27 against
  0.11), and only 81% of eigenvalues fit the
  noise band, so that claim fails in the latest window.
- The paper's "25 times" (text) and "30 times" (caption) for the top eigenvalue are the same eigenvalue against two
  noise edges. My 1990s ratio is 14.3, under my bar of 15,
  with 239 survivors instead of 406 stocks.
- Eq. (13) of the 2005 review fails as printed for squared risks and holds within
  0.14% for risks, which is how the authors' 2009 review writes it.
- The leading eigenvectors after the market are sectors, but my registered sector claim counted every eigenvector
  above the edge and fails.
- Out of sample, raw minimum variance delivers 14.8% after promising
  5.6%. Clipping the noise eigenvalues lowers the delivered risk to
  12.6% (one-sided HAC p = 6.5e-14); the PCA factor
  model gets 11.9%.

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
PYTHONPATH=src python -m rmt.run_all      # about 0.9 minutes after the price download
python tools/render.py                    # README.md, MODEL_CARD.md and docs/index.html
python tools/make_notebook.py && jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
pytest -q
```

## Data

Today's S&P 500 list (503 members, from a public constituents CSV; SHA-256 in
`reports/results.json`) and daily adjusted closes from yfinance, 1990-01-02 to
2026-12-30, downloaded 2026-12-31. Prices are cached in `data/` and not committed.

## Limitations

- Today's members only: the 1990s window has survivors and 239 stocks.
- One random draw of stocks per window; yfinance prices can contain errors (a daily log move above
  0.5 drops the stock).
- The out-of-sample test is long-short minimum variance only, with no transaction costs.

Paper DOI: 10.1103/PhysRevLett.83.1467. Project page: https://shubhamozza.github.io/random-matrix-correlations-laloux-cizeau-bouchaud-potters-1999/. Portfolio:
https://shubhamozza.github.io/shubhamoza.github.io/.
