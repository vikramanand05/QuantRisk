# Mathematical foundations and implementation checks

Three experiments have different statistical units. The [Taiwan score](../src/quantrisk/credit/model.py) estimates next-month default. The [annual simulation](../src/quantrisk/simulation/engine.py) consumes synthetic, fixed PDs. The [US forecasts](../src/quantrisk/econometrics/study.py) predict an aggregate delinquency rate. None supplies labels to either of the others.

## Borrower probability

For standardised design rows $x_i$, logistic regression models $p_i=(1+\exp(-x_i^\top\beta))^{-1}$. The unpenalised fit minimises

$$
\ell(\beta)=\sum_i\log\left(1+\exp\left((1-2y_i)x_i^\top\beta\right)\right).
$$

The implementation uses logaddexp and compares an independent Newton solve with L-BFGS-B. For predictive scoring, penalised logistic regression and boosted trees are fitted separately. A tree ensemble sums leaf scores before applying the logistic link. Tuning uses validation AUC, calibration maps raw scores to probabilities and the selection set determines the retained model using Brier loss $n^{-1}\sum_i(p_i-y_i)^2$. Check discrimination, calibration, held-out Brier scores and confidence intervals in the [reference results](../reports/reference/credit.md). The random, stratified split is cross-sectional. It cannot measure future temporal drift.

## Annual exposure, severity and loss

With drawn balance $B_i$, credit limit $C_i$, conversion fraction $u_i$, annual default probability $p_i$, loss given default $g_i$ and default indicator $D_i$,

$$
EAD_i=B_i+u_i(C_i-B_i)_+,\quad c_i=g_i EAD_i,\quad L=\sum_i c_iD_i,\quad EL=\sum_i c_ip_i.
$$

PD, LGD and CCF lie in $[0,1]$. Amounts are non-negative USD. LGDs are borrower-specific draws fixed across scenarios. Over-limit balances enter at the full amount. The [generator](../src/quantrisk/portfolio/book.py) uses lognormal limits, beta utilisation, beta LGD and shifted logit PD. The segment PD parameters precede these shifts. Unexpected loss in the simulation reports is $\sqrt{\operatorname{Var}(L)}$. Capital below uses quantile excess over EL. Neither quantity captures uncertain recoveries or wrong-way drawdowns.

## Default dependence

With independent standard normal shocks, market fraction $h$ and independent sector factors $S_{s(i)}$,

$$
X_i=\sqrt{h\rho_i}M+\sqrt{(1-h)\rho_i}S_{s(i)}+\sqrt{1-\rho_i}\epsilon_i,\qquad D_i=\mathbf{1}\{X_i<\Phi^{-1}(p_i)\}.
$$

At $h=1$ this is the original one-factor Gaussian model. At $\rho_i=0$ all Gaussian defaults are independent. The shared covariance of two distinct names is $\sqrt{\rho_i\rho_j}(h+(1-h)\mathbf{1}_{s(i)=s(j)})$. The covariance matrix equals $BB^\top+\operatorname{diag}(1-\rho_i)$ for the systematic loading matrix $B$. It is positive semidefinite by construction. The engine samples factors directly. It uses no dense Cholesky decomposition and accepts no arbitrary borrower correlation matrix.

For the [Student-t extension](../src/quantrisk/research/dependence.py), draw one independent $W\sim\chi^2_\nu$ per scenario and compare $X_i$ to $t_\nu^{-1}(p_i)\sqrt{W/\nu}$. The code requires $\nu>2$. The common scale preserves marginal probabilities and can create dependence even with zero Gaussian loadings. Tests integrate a two-name joint probability and check the Gaussian path limit at unit market share. The choice of five degrees of freedom and sector share is a sensitivity assumption.

## Granular capital and verification

In the one-factor Gaussian case, conditioning on $M=m$ gives

$$
q_i(m)=\Phi\left(\frac{\Phi^{-1}(p_i)-\sqrt{\rho_i}m}{\sqrt{1-\rho_i}}\right),\qquad A(m)=\sum_i c_iq_i(m).
$$

For a granular book with negligible conditional variance per unit exposure and $\rho_i<1$, monotonicity gives the asymptotic single risk factor approximation

$$
V_\alpha=A(-\Phi^{-1}(\alpha)),\quad K_\alpha=V_\alpha-EL,\quad ES_\alpha=\frac{\int_{-\infty}^{-\Phi^{-1}(\alpha)}A(m)\phi(m)\,dm}{1-\alpha}.
$$

The [Basel II illustration](https://www.bis.org/publ/bcbs107.pdf) follows paragraph 329 for non-defaulted qualifying revolving retail exposures with 4% correlation and $\alpha=0.999$. It assumes eligibility solely for the experiment. Floors, supervisory adjustments and regulatory reporting are outside scope. Compare with finite Monte Carlo losses at the same correlation. Separately, [80-node quadrature](../scripts/audit.py) integrates $A(m)^2+\sum_i c_i^2q_i(m)(1-q_i(m))$ for the finite-book second moment.

## Tail statistics and convergence

For $N$ ordered losses define

$$
v=L_{(\lceil N\alpha\rceil)},\qquad \widehat{ES}_\alpha=v+\frac{\sum_j(L_j-v)_+}{N(1-\alpha)}.
$$

This includes the required fraction of mass at the quantile. For IID draws the mean standard error is $s_L/\sqrt{N}$. The convergence plot uses nested prefixes, so consecutive estimates are dependent. A binomial count interval $[l,h]$ gives VaR ranks $l$ and $h+1$ where available. The ES percentile interval resamples entire IID losses. The coefficient bootstrap separately resamples paired training rows and refits the likelihood. Neither interval covers model misspecification. In 200 exponential-loss trials, the nominal 95% bootstrap ES interval covered 92% of known targets.

![Nested convergence](../results/figures/convergence.png)

## Rare-event benchmark

For homogeneous names with identical severity, $K\mid M\sim\operatorname{Bin}(n,q(M))$. Integrate $P(K\ge k\mid M)$ over $M$ and independently integrate the equivalent threshold over the $k$th uniform order statistic, distributed as $\operatorname{Beta}(k,n+1-k)$. [Estimators](../src/quantrisk/research/rare.py) use an event indicator, its conditional expectation, antithetic pairs, scrambled Sobol nets, Gaussian importance sampling or combinations. Under $Z\sim N(\mu,1)$ the likelihood ratio is $\exp(-\mu Z+\mu^2/2)$. Repeated independent seeds or scrambles give empirical RMSE. This benchmark uses 1,000 names, 1% PD, 15% correlation, $k=100$ and $\mu=-3$. Efficiency gains depend on dimension, threshold and proposal.

## Migration and cash flows

For row-stochastic transition matrix $P_s$ with absorbing default $D$, grade $i$ and scenario $s$,

$$
\pi_{s,t}=e_i^\top P_s^t,\quad f_{s,t}=\pi_{s,t,D}-\pi_{s,t-1,D},\qquad ECL_H=\sum_s w_s\sum_{t=1}^H\frac{f_{s,t}EAD_t LGD_t}{(1+r)^t}.
$$

Annual end-of-period losses are recognised once on first default. The [reference framework](../src/quantrisk/research/migration.py) compares $H=1$ with lifetime defaults, and values impaired accounts separately by subtracting discounted expected receipts from carrying value, floored at zero. Tests check matrix powers, multinomial simulation and direct performing-state recursion. Scenario probabilities sum to one. The illustrative matrices omit prepayment, cures and dynamic stage classification. This is an IFRS 9-inspired exercise.

## Econometric forecasting

Let $y_t$ denote the US delinquency percentage, $x_t=(u_t,r_t)$ the unemployment and bill rates and $\Delta$ first differences. At each target $t$, fit through $t-1$ only. The expanding sample starts at 1991 Q1. The rolling variant retains 40 quarters.

| Method | Conditional point forecast and assumptions |
|---|---|
| Persistence, mean, MA4 | Latest observation, full historical mean or mean of the last four values |
| OLS and multiple regression | Intercept plus lagged unemployment alone, or lagged delinquency, unemployment, bill rate and unemployment change |
| AR(2) | Intercept and two lags of the level |
| ARIMA(1,1,0) | $\Delta y_t=\phi\Delta y_{t-1}+\epsilon_t$ without drift |
| ARIMAX | $y_t=\beta^\top x_{t-1}+a_t$ with $\Delta a_t=\phi\Delta a_{t-1}+\epsilon_t$. Fit by state-space likelihood with lagged inputs |
| VAR(1) | $\Delta z_t=b+A\Delta z_{t-1}+\epsilon_t$ for $z_t=(y_t,u_t,r_t)^\top$. Add the forecast change to the latest level |

For errors $e_t=\hat y_t-y_t$ in percentage points, $\mathrm{MAE}_{bp}=100\,\mathrm{mean}(|e_t|)$, $\mathrm{RMSE}_{bp}=100\sqrt{\mathrm{mean}(e_t^2)}$ and the relative reduction is $1-\mathrm{MAE}_{model}/\mathrm{MAE}_{persistence}$. Stored RMSE is in percentage points. Residual checks and solver convergence do not guarantee stability across regimes.

The 72-quarter revised sample covers 2008 Q1 to 2025 Q4. The [ALFRED comparison](../scripts/study_vintages.py) re-estimates with each quarter-end vintage, excludes all current-quarter regressors and scores against a common revised outcome. This is a quarter-end nowcast with one-quarter lagged inputs. Validation checks vintage headers, hashes, dates, monthly completeness and the exact lag window. Thirteen earlier delinquency snapshots were unavailable. Revisions of the target, autocorrelation and multiple comparisons limit interpretation.

See [stress transmission](STRESS_TESTING.md), [optimisation and numerical conventions](MATHEMATICAL_MODELS.md), [validation findings](../reports/v2/MODEL_VALIDATION_REPORT.md) and the [research paper](../reports/v2/RESEARCH_PAPER.pdf).
