> [Open the version 2.0 model validation report](reports/v2/MODEL_VALIDATION_REPORT.md). The original version 1.0.0 record follows.

# Taiwan model validation

The UCI next-month study uses 15,000 fit rows, 3,000 for tuning, 3,000 for calibration, 3,000 for selection and 6,000 for the final test. Champion **XGBoost** was frozen by calibrated selection Brier before final evaluation. Performance describes the 2005 cohort.

|Score|Calibration|Selection Brier|Train AUC|5-fold AUC|Holdout AUC (95% CI)|PR AUC|KS|Raw Brier|Brier (95% CI)|Log loss|
|---|---|---:|---:|---:|---|---:|---:|---:|---|---:|
|Logistic|platt|0.13598|0.7531|0.7522|0.7728 (0.7572–0.7862)|0.5413|0.4199|0.13691|0.13687 (0.13312–0.14132)|0.43694|
|XGBoost|platt|0.13041|0.8058|0.7699|0.7923 (0.7786–0.8051)|0.5546|0.4350|0.18106|0.13419 (0.13037–0.13896)|0.42531|

## Calibration and classification

**Logistic** predicted 22.133% on average against 22.117% observed. Score PSI 0.00278. With a 0.5 threshold precision was 0.674, recall 0.351 and F1 0.462. Confusion matrix by actual class [[4448, 225], [861, 466]]. The AUC on nonmatching holdout features was 0.7754.

**XGBoost** predicted 22.170% on average against 22.117% observed. Score PSI 0.00123. With a 0.5 threshold precision was 0.663, recall 0.359 and F1 0.466. Confusion matrix by actual class [[4431, 242], [851, 476]]. The AUC on nonmatching holdout features was 0.7921.

## Interpretation

A positive in-sample minus cross-validation gap is an optimism signal. The comparison on one holdout does not establish future superiority. The weighted tree's raw probability scale should not be used without calibration. Calibration-bin coordinates, SHAP summaries, coefficients, both candidate calibrator scores, sensitivity and drift are in credit.json. PSI on a random split cannot test temporal drift.

The experiment assumes exchangeability and a stable binary outcome definition. The bootstrap conditions on model parameters and class counts. Across test and fit, 169 test records had matching features. Distinct IDs do not resolve latent dependence. No recovery model, annualization or US economic calibration follows from these data.

The mean-likelihood gradient discrepancy was 1.98e-08. Maximum absolute Newton versus SciPy coefficient difference was 3.39e-07.
