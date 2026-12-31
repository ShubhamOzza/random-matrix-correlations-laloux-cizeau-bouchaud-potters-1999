# Research log

One entry per commit, mistakes included.

## 1. Pre-registration (config.yaml, targets and the proposal)

Wrote docs/proposal.md, config.yaml and paper/targets.json before downloading any prices. The universe, the two
1,309-day windows, the sigma^2 fitting rule, the out-of-sample design and every pass bar are fixed here.

Reading the paper closely: the text says the top eigenvalue is 25 times the noise edge and the Fig. 1 caption says 30
times. Both fit one eigenvalue of about 60, measured against two different edges (sigma^2 = 1 and sigma^2 = 0.85),
and 1 - 60/406 = 0.85 is the paper's market-removed sigma^2. So they agree; my claim uses the text's version. The
text also writes "subtracting the contribution of lambda_max" where the formula uses the top eigenvalue lambda_1.

The out-of-sample test is my addition. The 2005 review shows it as a figure with no numbers, so its claims are about
direction only.

## 2. Data, both spectra, the eq. (13) simulation and the out-of-sample test

Built `src/rmt`: the constituent list and yfinance prices (`data.py`), the eigenvalue analysis (`spectrum.py`), the
simulation of eq. (13) (`simulate.py`), the five covariance estimates and the rolling minimum-variance test
(`oos.py`), figures and the runner. One run of `python -m rmt.run_all` takes under a minute after the download.

- Only 239 of today's members have complete, clean data in the 1,309 days ending in 1996, so the registered rule
  uses all of them and Q is 5.48, not 3.22. The latest window has enough stocks to draw 406 and keep Q = 3.22.
- 7 of 11 registered claims hold. On the 1990s window my numbers land close to the paper: best-fit sigma^2 0.755
  against 0.74, 92% of eigenvalues inside the band against 94%, and bulk eigenvectors indistinguishable from
  Gaussian. The top eigenvalue is 14.3 times the sigma^2 = 1 edge, just under my bar of 15 (the paper's 25 is for
  N = 406; with 239 stocks the market eigenvalue is smaller).
- The latest window looks different: the average correlation is 0.27 against 0.11 in the 1990s, the top eigenvalue
  is 115, and only 80% of eigenvalues sit inside the fitted band, so the bulk-share claim fails there.
- The sector claim fails in both windows as registered (44% and 28% of eigenvectors 2..k led by one sector), but the
  leading ones are sectors: all of the first six in the 1990s, 11 of the first 12 in the latest window. My bar
  counted every eigenvector above the edge, and the latest window has 79 of them.
- Eq. (13) fails as printed. The simulation gives R2_in / R2_true = 0.690, which is 1 - q, not sqrt(1 - q) = 0.831.
  Read for risks rather than squared risks, both ratios match to 0.1%. After the run I found the authors' 2009
  review (arXiv 0910.1205), which prints the same relation for R and says it holds for IID returns with any true C.
  I added it to targets.json under "posthoc" with its out-of-sample ratio (about 2.51 against the theoretical 2 at
  q = 0.5); no registered claim uses it.
- Out of sample (2005 to 2026-11, 262 rebalances), every optimized estimate under-predicts its risk. Raw
  minimum variance realizes 14.8% a year against a prediction of 5.6%; clipping cuts realized risk to 12.6% (HAC
  p < 0.001), the PCA factor model to 11.9%, and 1/N runs at 19.7%.
- Choices the config did not fix, made before the first run: the clipped and shrunk correlation matrices are
  rescaled to a unit diagonal; weights are held at their rebalancing values for 21 days; 1/N's prediction uses the
  raw covariance; the HAC test is one-sided in the direction of the claim.
- Mistakes fixed before this commit: two figure titles claimed more than the data shows (fig. 6 said every estimate
  under-predicts risk, but 1/N's ratio is 1.00; fig. 3 said the sector signal "fades" before I had checked it by
  rank), and fig. 5's title overflowed.

## 3. Notebook, README, method card, project page, tests and portfolio card

Wrote the notebook (`tools/make_notebook.py` builds it from text with tokens, then it is executed), the README,
MODEL_CARD and docs page from templates (`tools/render.py`), the tests, and `tools/make_card.py` for the portfolio
card. Every number in the prose is a token; the sync tests fail if a document falls behind the results.

- Checking the draft against the results changed three sentences. I had explained the remaining out-of-sample gap
  by volatility changing over time, but 1/N's prediction from the same raw matrix is right on average (ratio 1.00),
  so the gap comes from optimizing on the estimate; the notebook now says that. A signed simulation error read as
  "within -0.01%"; it is now the largest absolute error. The sector sentence compared the first six eigenvectors
  with the ones beyond the twelfth without saying so.
- Added two result fields for the prose: the number of eigenvalues above the market-removed edge and the largest
  absolute eq. (13) error for risks. No other result changed.
