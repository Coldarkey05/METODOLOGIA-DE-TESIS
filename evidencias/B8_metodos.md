# B8 · Métodos (versión de manuscrito)

**Data.** Monthly retail prices for 83 months (January 2020 – November 2026) were extracted from the 83 Monthly Price Reports (PDF) published by Osinergmin, Peru's energy regulator, using position-based table parsing (pdfplumber 0.11). LPG prices reported per liter were converted to per gallon (× 3.785411784). The national series for diesel B5 S-50, regular gasohol, premium gasohol and automotive LPG is the median of departmental prices; no values were imputed. Exogenous series were the BCRP interbank exchange rate (PN01207PM), the EIA Brent spot price (RBRTE), the Caldara–Iacoviello geopolitical risk index, and policy dummies dated from the legal norms. Every raw file is stored with its SHA-256 hash.

**Models.** We compared naive, seasonal naive, ARIMA (orders selected by AIC; no seasonality was detected), SARIMAX with regressors lagged h months, XGBoost and LightGBM (direct strategy on price changes, one model per horizon), and a hybrid in which XGBoost learns ARIMA's out-of-sample errors at each horizon. Hyperparameters were chosen by random search (24 combinations; 12 for the hybrid) on a validation block. All models used seed 42.

**Evaluation.** The data were split chronologically into training (59 months), validation (12) and test (12, December 2025 – November 2026). Forecasts at h = 1, 2, 3 were produced by expanding-window walk-forward re-estimation, giving 12 test forecasts per fuel, model and horizon. Accuracy was measured with MASE (scaled by in-sample naive error), MAE, RMSE and MAPE. Differences were tested with the one-sided Diebold–Mariano test with Harvey–Leybourne–Newbold correction and Holm adjustment. We report the 95% CIs of the MAE ratio by moving-block bootstrap (5,000 replicates). Sensitivity analyses used a mean-based series, an outlier-screened median and a squared-error loss.

**Reproducibility.** Code, data and outputs: https://github.com/Coldarkey05/metodologia-de-tesis (commit d612025).

*Extensión: 278 palabras. Va en inglés porque la revista objetivo publica en ese idioma; la versión en español está en el capítulo III del borrador.*
