# MongoDB integration | Indian Banking Credit Risk & Funding Analytics

## Status and scope

**Live Atlas integration verified on 24 December 2026.** All 119 records across six collections were loaded into the dedicated database and verified against the seed; seven analytical pipelines matched independent expectations, and six supporting query indexes were confirmed. Only a dedicated database named `indian_banking_credit_risk_portfolio` is in scope; the original group RBI database and academic assignment database(s) are not to be changed.

### Architecture

| Collection | Documents | Business query key | Source and interpretation |
|---|---:|---|---|
| npa_history | 91 | bank_group, year | RBI aggregate history FY2005–FY2025; FY2025 provisional |
| npa_movement | 5 | bank_group, year | RBI FY2025 movement, Table IV.9 |
| bank_funding | 12 | bank_group, year | RBI FY2024–FY2025 deposit/funding analysis; missing data remain null |
| default_model_metrics | 3 | split, model | UCI Taiwan model validation/test aggregates |
| default_risk_bands | 5 | split, band | UCI Taiwan held-out aggregated bands |
| stress_scenarios | 3 | scenario | Assumed EAD, PD, LGD and funding shocks; not forecasts |
| **Total** | **119** | | |

Every document has a deterministic `_id` and a dataset tag. Financial amounts in RBI data use crore INR; UCI evaluation scores and rates are dimensionless. UCI records are aggregate model metrics only, not Indian borrower data. The SCB aggregate is not added to group totals. Payments banks (PBs) are present only in the funding source; missing funding rates are not fabricated. No raw borrower or original team-workbook records are in the seed.

The data are sourced from the [historical NPA report](npa_history_report.md), [observed-default model report](default_model_report.md) and original public-source funding/stress analysis. The seed builder regenerates these inputs from those CSV snapshots and the original pipeline outputs. The repository's analysis pipeline must be run first to regenerate the funding and stress CSVs.

## Reproduce

Offline check (only standard Python, no credentials):
```bash
python mongo_portfolio.py
```

For an authorised Atlas connection:
```bash
python -m pip install pymongo
python mongo_portfolio.py --apply
python mongo_portfolio.py --verify
```

The script uses the privately prompted MongoDB connection URI or an environment variable named `MONGODB_URI`; never place URIs or passwords in the repository. Use a database user authorised for the dedicated database, and follow Atlas's access controls. Do not expose the cluster to all IP addresses or modify existing security settings. See the [official PyMongo connection guide](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/connect/connection-targets/).

The explicit apply mode preflights existing collections and refuses unrelated records, performs deterministic upserts, creates one classic supporting query index per collection (deterministic IDs retain the standard unique _id constraint), reads back every document, and checks live counts, index names and seven aggregation outputs against independent expectations. The verify mode is read-only. Unexpected collections/records cause a failure, and nothing is dropped or deleted.

## Seven business questions

1. In which financial year did the SCB gross NPA ratio peak, and what is the latest ratio?
2. Which bank groups had the highest and lowest FY2025 gross NPA ratio?
3. Does FY2025 SCB gross NPA movement reconcile within reporting precision?
4. How do the peer bank groups compare on term-deposit share and funding spread?
5. What did the untouched UCI test set show about model discrimination and review burden?
6. How does observed default rate vary by risk band?
7. How does illustrative ECL change across the three hypothetical scenarios?

The [expected results](mongo_expected_results.json) are independently computed offline; the [live verification results](mongo_live_verification.json) record the corresponding successful Atlas connector execution. The Python loader was tested offline; the live run used the authorised Atlas connector, not PyMongo. The connector created and verified six non-unique classic query indexes, alongside the built-in unique _id indexes. The source seed uses stable unique business IDs. This module is educational and does not deploy individual lending decisions, create a paid cluster, or estimate actual bank losses.
