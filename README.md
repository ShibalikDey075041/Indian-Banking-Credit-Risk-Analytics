# Indian Banking Credit Risk & Funding Analytics

## Native MongoDB Charts — executive dashboard (completed)

[**Open the native MongoDB Atlas Charts dashboard**](https://charts.mongodb.com/charts-project-0-gsnampc/dashboards/aa833c69-c107-4813-b7f3-bbd061e6ace0) (requires authorised Atlas access). For an unrestricted recruiter-facing view, use the public executive dashboard in the next section.

Seven native charts were saved and verified on 26 December 2026. They connect to the dedicated portfolio database and use all six aggregate collections (119 records), rather than exposing individual borrower records.

| Visualisation | Atlas collection | Scope |
| --- | --- | --- |
| Gross NPA ratio history | `npa_history` | FY2005–FY2025 bank-group trends |
| FY2025 gross NPA peer comparison | `npa_history` | Comparable peer groups; SCB aggregate excluded |
| NPA recoveries, upgrades and write-offs | `npa_movement` | FY2025, separate amounts in ₹ crore |
| Term-deposit funding share | `bank_funding` | FY2024 vs FY2025, four lending-bank groups |
| Observed default rate by risk band | `default_risk_bands` | Held-out Taiwanese benchmark, five risk bands |
| Illustrative ECL and funding stress | `stress_scenarios` | Base, adverse and severe scenarios; ₹ crore |
| Default-model test performance | `default_model_metrics` | Held-out ROC-AUC, recall and precision |

**Interpretation:** FY2025 RBI ratios are provisional; term deposits are broader than individual fixed deposits. The Taiwanese default model is an international educational benchmark, not a calibrated Indian lending model. ECL uses assumed PD, LGD and EAD on a hypothetical ₹100 crore exposure, not actual bank losses or an IFRS 9 provision. Funding shock costs are shown separately. The original RBI group repository and its dashboards remain unchanged.


## Interactive executive dashboard

[**Open the executive dashboard**](https://shibalikdey075041.github.io/Indian-Banking-Credit-Risk-Analytics/) · [Standalone HTML](index.html) · [Dashboard documentation](executive_dashboard_report.md)

Five interactive views: historical asset quality, bank funding, observed-default model evaluation, illustrative ECL stress scenarios, and data verification. Includes bank-group and year filters, CSV exports and a scenario calculator. The dashboard embeds the 119-record Atlas-verified aggregate snapshot; it is not a live database connection.



## MongoDB Atlas integration — live verified

The dedicated portfolio database contains **119 aggregate records across six collections**. All records reconcile to the reproducible seed, all six supporting indexes were verified, and all seven live analytical pipelines match independent offline calculations. No group repository, academic database or borrower-level records were modified.

- [Integration guide and reproducible commands](mongo_integration.md)
- [Live Atlas verification evidence](mongo_live_verification.json)



## Historical NPA analysis and verification

[**21-year RBI NPA analysis (FY2005–FY2025)**](npa_history_report.md) — 91 official bank-group/year observations, 30/30 FY2025 movement and closing-balance fields reconciled within ₹0.5 crore, and 160/182 historical closing balances reconciled within ₹1 crore. SCB gross NPA ratio declined from 11.2% in FY2018 to 2.2% in FY2025. See the [reproducible analysis](npa_history.py), [official source snapshot](npa_rbi_history.csv), and [charts](npa_history_results.png). Historical discrepancies are explicitly flagged; original workbook and detailed private audit excluded.



## New: Observed next-month credit-card default

[**Model extension and evaluation report**](default_model_report.md) — 30,000 documented historical Taiwanese credit-card accounts; 6,000 held-out records. Histogram gradient boosting selected on validation: test ROC-AUC 0.782, recall 80.8%, precision 33.5%, and hypothetical review rate 53.3%. See the [Python pipeline](default_model.py) and [evaluation chart](default_model_results.png). No raw borrower-level data are redistributed. This is a separate international benchmark; the original German risk-label analysis below is preserved and is not directly comparable.


An AI-assisted portfolio case study combining official Indian banking statistics, credit-risk modelling, SQL analytics and financial stress testing. Prepared for Shibalik Dey (PGDM Business Data Analytics, FORE School of Management).

> **Research question:** How can a bank balance credit expansion, asset quality and funding cost?
>
> RBI aggregate banking data and historical German borrower risk labels are analysed separately. The benchmark is **not** a sample of Indian borrowers or a deployed bank credit model.

## Results at a glance

| Evidence | Result |
|---|---:|
| RBI observations (FY24–FY25) | 42 across 4 source tables |
| Numerical fields in those observations | 194 |
| Retail credit benchmark | 1,000 records |
| Held-out test sample | 200 |
| Selected model | Logistic regression |
| Test ROC-AUC / recall / precision | 0.764 / 75% / 43.7% |
| False negatives / false positives | 15 / 58 |

### Banking management insights
- Scheduled commercial bank (SCB) term deposits rose from ₹132.54 lakh crore to ₹151.16 lakh crore (+14.05%). Term-deposit share rose to 62.60%, while the reported funding spread narrowed from 3.5% to 3.2%.
- Gross NPA ratio declined from 2.7% to 2.2% for the reported SCB aggregate, but increased from 2.4% to 3.6% among small finance banks.
- A simplified, hypothetical ₹100 crore exposure produces expected loss of ₹0.80 crore (PD 2%, LGD 40%). A severe 5% PD / 55% LGD scenario gives ₹2.75 crore.

![Deposit composition](deposit_mix.png)
![Model discrimination](roc.png)

## Run the analysis

```bash
python -m pip install -r requirements.txt
python analysis.py
python run_sql.py
python make_dashboard.py
python verify.py
```

Download or open `dashboard.html` locally (or regenerate `outputs/dashboard.html`) to explore bank-group/year filters and a scenario calculator. The SQLite database and derived tables are generated by the pipeline. The six business queries are in `queries.sql`. `data_snapshot.zip` contains the six public-source CSVs; the Python pipeline restores them automatically, then generates all derived tables and charts in `outputs/`. No login or network access is needed after installing the dependencies.

## Methodology

- Source-table data profiling: check unique keys, nulls, positive balances, NPA ordering, funding-spread and CRAR calculations.
- Bank-group integration: join on bank group and year; keep the SCB aggregate separate from peer sums.
- Credit-risk modelling: stratified 60/20/20 train/validation/test split, random seed 75041, train-only preprocessing. Compare logistic regression and constrained random forest on validation cost (5× false negatives + false positives); evaluate on an untouched test set. The selected threshold is 0.215.
- Hold-out permutation importance measures average AUC loss after shuffling a feature; it does not establish causal effects.
- ECL illustration: assumed PD × LGD × EAD, with a separate funding cost shock. Not IFRS 9, a regulatory calculation or a bank forecast.

## Sources and scope

1. Reserve Bank of India, *Report on Trend and Progress of Banking in India 2024–25*: [Commercial Banks chapter](https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23639), Tables IV.1, IV.4, IV.5, IV.9; [Appendix IV.1](https://rbi.org.in/ScriptS/PublicationsView.aspx?id=23642). FY25 appendix figures provisional. SCB balance-sheet and funding aggregates exclude RRBs; NPA/capital aggregates exclude RRBs and payments banks. Sector credit coverage differs from aggregate credit coverage. Funding spread is not net interest margin. Term deposits are broader than individual fixed deposits.
2. [RBI Annual BSR-2 March 2025](https://www.rbi.org.in/scripts/PublicationsView.aspx?Id=23153). Includes RRBs, unlike the balance sheet source; provided separately, not joined.
3. Hofmann, H. (1994), *Statlog (German Credit Data)*, UCI Machine Learning Repository, [DOI](https://doi.org/10.24432/C5NC77), [source file](https://archive.ics.uci.edu/ml/machine-learning-databases/statlog/german/german.data), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adapted to 11 selected features, binary bad-risk label and generated sequential ID. Excludes personal sex/status, age, foreign-worker, housing, job, property, residence, dependents and telephone fields. Historical DM credit amount, not INR. Potential proxy bias remains.
4. The earlier FORE team project on banking-sector performance provided the starting context; Shibalik's contribution was sector credit growth. This separate portfolio uses independently transcribed public RBI tables and the UCI adaptation. It does not redistribute the team's original files or supplied historical NPA workbook. The 194-field comparison against the original team CSVs was performed privately; the public pipeline checks its independent source snapshot against embedded reference values.

## Limitations and responsible interpretation

This educational benchmark uses good/bad credit labels rather than observed timed defaults. Its scores are not calibrated 12-month PDs or appropriate for individual lending decisions; model quality and fairness would require independent, representative, lawful local data and validation. Thresholds are illustrative and depend on real review capacity and error costs. ECL uses independent hypothetical PDs, not German model outputs. The original MongoDB instance was not accessed or modified. Code and analysis are AI-assisted; reproduce and explain the results personally before representing the project in interviews.
