# Proposal: how much of a stock correlation matrix is noise?

Written before downloading any price data.

## Question

Laloux, Cizeau, Bouchaud and Potters (1999) compared the eigenvalues of the correlation matrix of 406 S&P 500
stocks (1,309 trading days, 1991 to 1996) with what pure noise would give, the Marchenko-Pastur law. They found that
94% of the eigenvalues sit inside the noise band, and concluded that a Markowitz optimizer fed the raw matrix is
mostly optimizing noise. I want to know whether that still holds on today's stocks, and whether cleaning the matrix
the way the authors later proposed actually lowers the risk of a minimum-variance portfolio out of sample.

## What I will replicate

1. The eigenvalue density against Marchenko-Pastur (Fig. 1): the share of eigenvalues inside the band, the size of
   the top eigenvalue against the band edge, the best-fit noise variance sigma^2, and the variance carried by the
   eigenvalues above the edge.
2. The eigenvector components against the Porter-Thomas (Gaussian) law for bulk eigenvectors, and the top
   eigenvector as the market mode (Fig. 2).
3. Equation (13) of the 2005 review, which says how much in-sample risk understates true and out-of-sample risk when
   the true correlation matrix is the identity. I check it by simulation.

Both on the paper's period (the 1,309 trading days ending in 1996, using today's index members, so survivors only)
and on the latest 1,309 trading days with 406 stocks drawn at random, which keeps Q = 3.22.

## What I will add

- PCA reading of the outlier eigenvectors: the first should be the market, the next ones sectors (GICS sectors from
  the constituent list).
- An out-of-sample test of the 2005 review's Fig. 1: every 21 trading days from 2005, estimate the covariance of 250
  stocks from the last 500 days and build the minimum-variance portfolio from five estimates (raw, eigenvalue
  clipping, Ledoit-Wolf shrinkage, a PCA factor model, and 1/N). Compare predicted with realized risk.

## Data

Today's S&P 500 list (a public CSV of constituents with GICS sectors), daily adjusted closes from yfinance from
1990. Log returns, standardized per stock as in the paper's footnote. Stocks with missing days in a window are left
out of that window.

## Known weaknesses

- Survivorship: the 1990s sample uses only firms still in the index today. Correlation spectra should be less
  sensitive to this than average returns, but it is a difference from the paper.
- The paper does not define "smoothed density" or how sigma^2 was fitted; config.yaml fixes my choices.
- yfinance prices can contain errors; a daily log move above 50% drops the stock.

## Pass bars

All fixed in config.yaml under claims before any data was downloaded.
