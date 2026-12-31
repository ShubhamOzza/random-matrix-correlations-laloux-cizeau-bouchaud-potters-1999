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

Today's S&P 500 members and yfinance daily prices, {{results.data.first_price}} to {{results.data.last_price}}; a 1990s
window of {{results.spectrum.paper.N}} survivors and a latest window of {{results.spectrum.recent.N}} stocks, each
{{config.spectrum.T:,}} trading days; {{config.oos.N}} stocks for the out-of-sample test.

## Evaluation

All pass bars were fixed in config.yaml before any price was downloaded. {{results.prose.claims_held}} of
{{results.prose.claims_total}} claims hold. Out of sample, clipping lowers the delivered volatility of minimum variance
from {{results.oos.rules.raw.realized_vol:.1%}} to {{results.oos.rules.clipped.realized_vol:.1%}}. The failures and
their causes are in README.md and the notebook.

## Limitations

Survivorship in the 1990s window; one random draw of stocks; long-short minimum variance only; every optimized
estimate still under-predicts its own risk.
