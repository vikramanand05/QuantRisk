# Model specifications and numerical conventions

## Binary probability

For training features standardized on the fit rows, $z=X\beta$, $p=\mathrm{expit}(z)$. Minimize $\sum_i\log(1+\exp((1-2y_i)z_i))$ with logaddexp. The gradient is $X^\top(p-y)$ and the Hessian is $X^\top\mathrm{diag}(p_i(1-p_i))X$. The SciPy L-BFGS-B fit is unconstrained, starts at zero, uses relative objective tolerance $10^{-14}$, projected gradient tolerance $10^{-7}$ and at most 500 iterations. Compare a centered objective scale via a finite-difference check on mean loss and an independent damped Newton loop on the same likelihood. Newton halves a step if likelihood worsens and stops at step norm below $10^{-8}$ within 80 iterations. Singular information or separation invalidates Wald inference. Report conditional Wald intervals from inverse observed information and exponentiate for odds ratios. These describe the unpenalized score. The separately calibrated regularized predictor has different parameters.

## Cash flows and dependence

Annual USD EAD equals drawn balance plus CCF times positive undrawn limit. Over-limit exposure retains the full drawn amount. EL is the sum of PD times LGD times EAD. This is one-period, undiscounted credit loss. It omits staging, lifetime risk and cash-flow discounting.

The portfolio generator samples segments, grades within segments, lognormal limits, beta utilization and logit-normal conditional annual PD. The configured PD is a segment central probability before grade and Gaussian offsets. LGD is a fixed borrower-level beta draw with shapes mean times precision and one minus mean times precision. Zero precision selects deterministic segment means. Set all means equal for a flat LGD. Sector labels are synthetic and independent. HHI sums squared shares of EAD, separately by name and bucket.

With independent standard normals $M,\epsilon_i$, define $Z_i=\sqrt{\rho_i}M+\sqrt{1-\rho_i}\epsilon_i$. Default is $Z_i<\Phi^{-1}(p_i)$. Asset correlation between names is $\sqrt{\rho_i\rho_j}$, distinct from indicator correlation. Conditional default probability is $\Phi((\Phi^{-1}(p_i)-\sqrt{\rho_i}m)/\sqrt{1-\rho_i})$. At unit loading use a deterministic comparison. At zero loading the common factor has no effect.

The audit integrates conditional means and variances by 80-point Gaussian quadrature. With fixed severity $c_i$ and conditional probability $q_i$, use $E[L^2|m]=(\sum c_i q_i)^2+\sum c_i^2 q_i(1-q_i)$. This provides a deterministic dispersion check without evaluating simulated loss paths.

## Tails

Sort losses ascending and take order statistic $\lceil N\alpha\rceil$ (one-based). ES is $v+\sum(L-v)_+/[N(1-\alpha)]$, using the exact fractional mass needed at VaR. For 0, 0, 2, 2, 7 at 60%, VaR is 2 and ES is 4.5. For 0, 1, 2, 10 at 62.5%, VaR is 2 and ES is 11/1.5. Unexpected loss uses population SD across simulated outcomes. The mean interval uses sample SD divided by square root of N and normal 1.96 bounds. VaR intervals invert a central binomial interval, with null for unsupported endpoints. Atoms can make coverage conservative. Exceedances are strict. Prefix plots reuse paths.

## Other optimization problems

* SLSQP allocates shares $w$ to minimize $r^\top w+\lambda w^\top w$ for fixed segment EL rates, full investment and bounds from zero to 60% by default. It starts equal-weighted with analytic objective and equality gradients, tolerance $10^{-10}$. Positive penalty makes the objective strictly convex. No return or funding constraints are modeled.
* Tree selection searches two depths and two class weights, starting fresh per candidate. Up to 320 rounds with 20-round patience maximize tuning AUC. This grid is finite and non-exhaustive. Calibration uses a separate selection set.
* SARIMAX estimates likelihood from library starting parameters, with 150 L-BFGS iterations and a 300-iteration Powell retry if required. Both require a solver convergence flag. Flat likelihoods can yield unstable parameter estimates.
* Reverse stress uses Brent's bracketed method on annual EL minus the target with unemployment shock in [0,20] percentage points, other macro shocks zero and absolute tolerance $10^{-8}$. Already breached returns zero, unbracketed returns null. Interpret the smallest crossing under nonnegative transmission coefficients.
