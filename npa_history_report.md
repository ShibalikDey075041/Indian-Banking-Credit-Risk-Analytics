# Indian banking asset quality | Historical NPA verification

AI-assisted portfolio extension for Shibalik Dey (PGDM Business Data Analytics, FORE School of Management). This is public aggregate banking research, not a forecast or an individual credit decision. The original group repository remains unchanged.

## Objective and scope

Analyse historical NPA stock and ratios over 21 financial years ending March 2005–2025. Compare the supplied NPA movement workbook privately against independently published RBI figures; use the official handbook values for the public trend instead of silently substituting or averaging inconsistent readings.

## Official source and harmonisation

| Years ending March | Reference | Treatment |
|---|---|---|
| 2005–2012 | [RBI Handbook 2016, Table 65](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=17198) | ₹ billion converted to ₹ crore (×100); old and new private bank amounts combined; their ratios recomputed |
| 2013 | [RBI Handbook 2025, Table 53](https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23227) | ₹ crore; combine the two private-sector categories |
| 2014–2025 | [RBI Handbook 2026, Table 50](https://www.rbi.org.in/scripts/PublicationsView.aspx?id=23875) | ₹ crore; published group ratios retained |
| FY2025 movement | [RBI Report on Trend and Progress of Banking in India 2024–25, Table IV.9](https://rbi.org.in/scripts/PublicationsView.aspx?id=23639) | Opening, additions, recoveries, upgrades, write-offs, closing and net NPA |

The public snapshot has **91 bank-group/year observations**: 21 each for scheduled commercial banks (SCBs), public-sector banks (PSBs), private-sector banks (PVBs) and foreign banks (FBs), plus seven years for small finance banks (SFBs), FY2019–25. FY2025 is provisional in Table 50. The SCB published aggregate is not summed again with peer banks. Earlier sources use different vintages and classifications; the combined private-bank ratios are calculations rather than direct published observations. The RBI reports a non-bank merger in July 2023; group composition changes mean the series is descriptive rather than a like-for-like fixed panel. The SFB series begins in FY2019 in the selected handbook, so earlier SFB years are not imputed.

## Workbook audit results

The workbook contains bank-level records and group subtotals. We selected only relevant group subtotals, reconstructed 13 PSB group-years (FY2005–17) by adding the State Bank of India and associates subtotal to the nationalised bank subtotal, used later reported PSB totals, and built a comparable SCB subtotal from disjoint banking groups excluding payments banks. Blank/dash values remain missing, not zero.

| Check | Result |
|---|---:|
| Reconstructed workbook rows (including calculated SCB subtotals) | 93 |
| Missing numeric cells after reconstruction | 6 |
| Gross closing balance within ₹1 crore of official reference | 82 / 91 comparable |
| Net closing balance within ₹1 crore of official reference | 78 / 91 comparable |
| Total closing balances within ₹1 crore | 160 / 182 (87.9%) |
| FY2014–25 closings within ₹1 crore | 106 / 110 comparable |
| FY2017 and FY2018 SFB balance rows not covered by selected handbook | 2 |
| Complete gross movement identities within ₹1 crore | 85 / 87 |
| FY2025 flow and closing values within ₹0.5 crore | 30 / 30 |

There are 22 unmatched comparable closing-balance values, concentrated in earlier vintages. The largest gross difference is approximately ₹1,019 crore for the FY2014 reconstructed SCB total; PSBs account for most of that gap. FY2017 PSB and derived SCB gross-flow residuals are about ₹47 crore. Six missing flow cells arise from unreported write-off inputs for legacy PSBs and the corresponding derived aggregate. These are flagged rather than filled or forced to balance. Differences may reflect data revisions or composition, but the original reason was not independently established for every value. The optional audit script writes detailed comparison files locally to a private folder; no raw workbook rows or private detailed audit outputs are published.

FY2025 movement compares six metrics for each of the five groups: opening GNPA, additions, reductions excluding write-offs (RBI recoveries + upgrades), write-offs, closing GNPA and closing net NPA. All 30 agree within ₹0.5 crore, as expected for whole-crore official rounding. RBI's Table IV.9 explains the SFB opening-versus-prior-closing mismatch through an April 2024 SFB merger (₹199.54 crore transferred into additions).

## Findings

- SCB gross NPA ratio peaked at **11.2% in FY2018**, then reached **2.2% in FY2025**, an improvement of **9.0 percentage points**. Gross NPA stock fell from ₹10.397 lakh crore to ₹4.316 lakh crore (58.5% below peak). Net NPA ratio fell from 6.0% to 0.5%.
- PSBs' gross NPA ratio moved from 14.6% at the FY2018 peak to 2.6% in FY2025.
- SFB gross NPAs increased from ₹5,590 crore in FY2024 to ₹9,989 crore in FY2025 (+78.7%); the gross NPA ratio increased from 2.4% to 3.6%. This diverged from the aggregate banking trend.
- In FY2025 SCBs recorded ₹2,26,359 crore in gross NPA additions and ₹2,75,344 crore in total reductions. Rounded components consisted of ₹67,693 crore of recoveries, ₹50,087 crore of upgrades and ₹1,57,563 crore of write-offs. Write-offs are balance-sheet accounting adjustments and should not be equated with cash recovery or automatically with fresh economic loss.

![RBI historical NPA charts](npa_history_results.png)

## Reproduce

```bash
python -m pip install pandas numpy matplotlib openpyxl
python npa_history.py
# Optional private audit:
python npa_history.py --workbook "/path/to/your/original.xlsx"
```

The [numeric source transcription script](build_reference.py) reconstructs both source CSVs, while [npa_history.py](npa_history.py) validates and plots them. Key files: [official annual snapshot](npa_rbi_history.csv), [FY2025 flow snapshot](npa_rbi_flow_2025.csv), [derived trend metrics](npa_trend_metrics.csv), [flow metrics](npa_flow_metrics.csv), [audit summary](npa_audit_summary.json). Running without the original workbook reproduces public trend results and produces a summary without the private audit counts.

The aggregate dataset and borrower-default research dataset are distinct and must not be joined as if they describe the same loan population. Historical NPA stock cannot be interpreted as a borrower-level probability of default. No live MongoDB integration or dashboard deployment is claimed in this module.
