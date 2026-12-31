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
