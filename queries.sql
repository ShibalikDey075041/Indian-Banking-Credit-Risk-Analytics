-- SQLite analytics — run against outputs/banking_analytics.sqlite.
-- Bank-group data are distinct from borrower-level benchmark. SCBs are a benchmark, not a peer.
SELECT dataset.bank_group, dataset.year,
       ROUND(term_share_pct,2) AS term_deposit_share_pct,
       ROUND(Cost_of_Deposits_Percent,2) AS deposit_cost_pct,
       ROUND(Spread_Percent,2) AS funding_spread_pct
FROM bank_group_metrics AS dataset
WHERE year='2024-25' ORDER BY term_share_pct DESC;

SELECT a.bank_group,
       ROUND(b.term_share_pct-a.term_share_pct,2) AS term_share_change_pp,
       ROUND(b.Spread_Percent-a.Spread_Percent,2) AS spread_change_pp,
       ROUND(b.Gross_NPA_Ratio-a.Gross_NPA_Ratio,2) AS gnpa_change_pp
FROM bank_group_metrics a JOIN bank_group_metrics b ON a.bank_group=b.bank_group
WHERE a.year='2023-24' AND b.year='2024-25';

SELECT checking_status, COUNT(*) AS applicants, ROUND(AVG(bad_risk)*100,2) AS bad_credit_label_pct
FROM credit_benchmark GROUP BY checking_status ORDER BY bad_credit_label_pct DESC;

SELECT risk_band, COUNT(*) AS records, ROUND(AVG(actual_bad_risk)*100,2) AS actual_bad_risk_pct,
       ROUND(AVG(risk_score)*100,2) AS mean_score_pct
FROM holdout_scores GROUP BY risk_band ORDER BY MIN(risk_score);

SELECT Bank_Group, Year, Gross_NPA_Ratio, Net_NPA_Ratio
FROM npa_ratios ORDER BY Bank_Group, Year;

SELECT scenario, ead_cr, assumed_pd_pct, assumed_lgd_pct,
       ROUND(ead_cr*assumed_pd_pct*assumed_lgd_pct/10000,2) AS simplified_expected_loss_cr,
       incremental_funding_cost_cr
FROM stress_scenarios ORDER BY assumed_pd_pct;
