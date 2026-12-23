# Executive dashboard | Indian Banking Risk & Funding Analytics

Open [the interactive dashboard](https://shibalikdey075041.github.io/Indian-Banking-Credit-Risk-Analytics/) if GitHub Pages is enabled, or download `index.html` and open it locally in a browser. The dashboard is a self-contained static HTML application; no login, server or third-party front-end packages are needed.

## Business questions

| View | Decision question | Evidence |
|---|---|---|
| Asset quality | How has reported asset quality changed, and where are the concentrations? | Official RBI 91 bank-group/year observations, FY2005–FY2025; FY2025 movements and provisional closing ratios |
| Funding | How do term deposits, funding costs and spreads compare? | Official RBI 12 bank-group/year records for FY2024–25 |
| Credit model | What is the trade-off between observed default recall and review workload? | Historical UCI Taiwan benchmark; 6,000 untouched test accounts, aggregated performance and five score bands |
| Stress testing | How sensitive is illustrative ECL to assumed PD, LGD, EAD and funding shock? | Three hypothetical scenarios; editable inputs |
| Data & verification | Is there traceable lineage and a reconciled data pipeline? | 119 records, 6 supporting indexes and 7 queries independently reconciled in MongoDB Atlas on 24 December 2026 |

## Use and reproducibility

- Filter asset-quality history by bank group and financial-year range, and compare the selected end-year peer groups; the flow and write-off breakdown stay fixed to FY2025.
- Select a bank group and financial year in the funding view; the deposit mix shows both source years.
- Inspect held-out evaluation and validation model comparisons separately.
- Choose a stress preset or change any input. Calculations: ECL = EAD × PD × LGD; funding sensitivity = EAD × funding shock in basis points / 10,000. The latter uses the same exposure as a proxy, not a measured funding liability, and is not added to ECL.
- Export filtered aggregate NPA data, funding tables, held-out evaluation metrics or scenario calculations to CSV.

Regenerate the static page using the existing, verified source files:

```bash
python build_executive_dashboard.py
```

The builder validates the seed hash against the [live Atlas execution evidence](mongo_live_verification.json), collection counts, index status and seven query reconciliations before embedding the snapshot in `index.html`. The dashboard is not connected to a live database; refreshing the data requires a fresh verified snapshot and rebuilding. No database credentials or personal borrower records are distributed. The original group project and existing dashboard are retained unchanged.

## Important interpretation limits

RBI series are bank-group aggregates, not borrower-level records. FY2025 NPA ratios are provisional. Coverage differs by source and over time; the SCB aggregate cannot be added to peers. Term deposits encompass more than individual fixed deposits. The model uses historical Taiwanese accounts—not Indian borrowers—and is educational, not intended for lending decisions. Illustrative ECL is not an IFRS 9 or regulatory loss calculation or a forecast. See [historical NPA methodology](npa_history_report.md), [model evaluation](default_model_report.md) and [MongoDB integration](mongo_integration.md).
