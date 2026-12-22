# Observed next-month credit-card default | Model extension

This module extends Shibalik Dey's AI-assisted Indian Banking Credit Risk & Funding Analytics portfolio. It is a **separate international research benchmark**, not an Indian borrower dataset, a live underwriting system, or a regulatory PD model. The previous German credit-risk benchmark remains intact for comparison of methodology (metrics across different datasets are not directly comparable).

## Data and validation

- Source: Yeh, I. (2009). [Default of Credit Card Clients](https://doi.org/10.24432/C55S3H), UCI Machine Learning Repository; [data dictionary and licence](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), CC BY 4.0. Taiwan credit-card observations, April–September 2005, with a binary outcome for the subsequent month. Amounts are in New Taiwan dollars, not INR.
- 30,000 accounts, 6,636 next-month defaults (22.12%); no missing financial input fields, unique source IDs.
- Uses 19 pre-outcome financial features: credit limit, six repayment statuses, six bill amounts, six payment amounts. Excludes ID, sex, age, marital status and education. Retains negative statement balances and source-coded repayment status values rather than inventing semantics for undocumented codes. No borrower-level records or trained model are redistributed.
- There are 817 additional rows with matching 19-variable financial profiles. All exact matches remain in the same fold, with original labels retained. Group-aware stratification avoids sharing identical input vectors between sets. It is a same-cohort split, not a temporal validation.

| Split | Accounts | Defaults |
|---|---:|---:|
| Training | 17,998 | 3,981 |
| Validation | 6,002 | 1,328 |
| Test | 6,000 | 1,327 |

## Model selection

A logistic regression pipeline (training-only scaling) and constrained histogram gradient boosting were fitted on training data. The threshold and model were chosen solely on validation data by minimising illustrative cost = 5 × missed defaults + 1 × false alarms; this assumes a missed case costs five times a false alarm, not an observed bank loss or monetary estimate. Thresholds were searched from 0 to 1 in steps of 0.005.

| Model | Validation AUC | Threshold | Validation recall | Illustrative cost |
|---|---:|---:|---:|---:|
| Logistic regression | 0.712 | 0.230 | 59.5% | 3,782 |
| Histogram gradient boosting | 0.775 | 0.140 | 81.3% | 3,373 |

## Independent held-out test results

| Metric | Selected gradient boosting |
|---|---:|
| ROC-AUC (ranking discrimination) | 0.782 |
| Average precision | 0.551 |
| Recall | 80.8% |
| Precision | 33.5% |
| Specificity | 54.5% |
| Brier score (lower better) | 0.134 |
| Constant training-rate baseline Brier | 0.172 |
| Accounts flagged for hypothetical review | 3,196 / 6,000 (53.3%) |
| Illustrative cost | 3,399 |
| All unflagged cost | 6,635 |
| All flagged cost | 4,673 |

| Actual / model flag | Flagged | Not flagged |
|---|---:|---:|
| Default | 1,072 | 255 |
| No default | 2,124 | 2,549 |

The chosen threshold identifies 1,072 of 1,327 observed defaults. Its review volume is high: 2,124 of 3,196 flagged accounts did not default. The threshold is an educational sensitivity example, not an operational recommendation.

![Held-out evaluation and risk bands](default_model_results.png)

## Risk segmentation

Score-band boundaries are the validation-set quintiles, applied unchanged to test records.

| Band | Test accounts | Defaults | Observed rate |
|---|---:|---:|---:|
| Lowest | 1,151 | 65 | 5.65% |
| Low | 1,217 | 119 | 9.78% |
| Middle | 1,293 | 196 | 15.16% |
| High | 1,216 | 294 | 24.18% |
| Highest | 1,123 | 653 | 58.15% |

This tenfold separation between the lowest and highest bands illustrates useful ranking, but it does not establish future or Indian portfolio performance.

## Reproduce

Python 3.12; tested with pandas 2.2.3, NumPy 2.3.5, scikit-learn 1.8.0. Install the required libraries:

```bash
python -m pip install pandas numpy scikit-learn matplotlib xlrd
python default_model.py
```

The script downloads the official ZIP, checks its SHA-256, and writes aggregate outputs into `default_model_outputs/`. For offline execution use `python default_model.py --archive /path/to/original.zip`. Seed: 75041.

Outputs: [validation metrics](default_validation_metrics.csv), [test metrics](default_test_metrics.csv), [risk bands](default_risk_bands.csv), [run summary](default_summary.json).

## Limitations and interview takeaway

- Historical Taiwan credit-card customers are not representative of contemporary Indian borrowers; the outcome is next-month payment default, not 90-day NPA status or 12-month PD.
- Models and thresholds require independent time-based validation, fairness review (potential proxy bias remains), calibration, and operational capacity review before any practical use. No score is applied to actual credit decisions.
- The bank-group RBI results are separate; fictional ECL assumptions are not calibrated from this model.
- No direct improvement claim over the German benchmark can be made because outcome definitions and samples differ.
- Code and analysis were AI-assisted. Reproduce the analysis and be able to explain model choice, outcome definitions, threshold trade-offs, Brier score, group-aware splits and the confusion matrix in an interview.

