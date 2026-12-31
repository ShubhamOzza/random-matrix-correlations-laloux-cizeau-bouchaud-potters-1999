# Method card: random-matrix cleaning of a stock correlation matrix

<!-- MODEL_CARD.md is generated from MODEL_CARD.template.md by tools/render.py. -->

A comparison of the eigenvalues and eigenvectors of an empirical stock correlation matrix with the Marchenko-Pastur
and Porter-Thomas laws, following Laloux, Cizeau, Bouchaud and Potters (1999), and four covariance estimates (raw,
eigenvalue clipping, Ledoit-Wolf shrinkage, a PCA factor model) tested against 1/N in a rolling minimum-variance
portfolio.

## Intended use

Deciding how many eigenvalues of a correlation matrix carry information before using it in a portfolio optimizer,
and checking how far an optimized portfolio's predicted risk understates its delivered risk.

## Out of scope

It is not an investment recommendation. The noise band assumes independent, identically distributed returns; daily
stock returns have fat tails and changing volatility, so the band is a guide, not a test with exact size.

## Data

Today's S&P 500 members and yfinance daily prices, 1990-01-02 to 2026-12-30; a 1990s
window of 239 survivors and a latest window of 406 stocks, each
1,309 trading days; 250 stocks for the out-of-sample test.

## Evaluation

All pass bars were fixed in config.yaml before any price was downloaded. 7 of
11 claims hold. Out of sample, clipping lowers the delivered volatility of minimum variance
from 14.8% to 12.6%. The failures and
their causes are in README.md and the notebook.

## Limitations

Survivorship in the 1990s window; one random draw of stocks; long-short minimum variance only; every optimized
estimate still under-predicts its own risk.
