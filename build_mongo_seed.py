"""Create a public aggregate-only MongoDB seed; no individual borrower data."""
from pathlib import Path
import argparse, json, math, hashlib
import pandas as pd

BASE=Path(__file__).resolve().parent
DATASET='rbi-credit-risk-portfolio-v1'
SOURCES={
    'RBI 2016 Handbook Table 65':'https://www.rbi.org.in/scripts/PublicationsView.aspx?id=17198',
    'RBI 2025 Handbook Table 53':'https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23227',
    'RBI 2026 Handbook Table 50':'https://www.rbi.org.in/scripts/PublicationsView.aspx?id=23875',
    'RBI Trend and Progress 2024-25 Table IV.9':'https://rbi.org.in/scripts/PublicationsView.aspx?id=23639'
}
UCI='https://doi.org/10.24432/C55S3H'

def read_csv(p):
    return json.loads(pd.read_csv(p).to_json(orient='records',double_precision=15))

def export(npa, funding, default, stress):
    seed={k:[] for k in ['npa_history','npa_movement','bank_funding','default_model_metrics','default_risk_bands','stress_scenarios']}
    for r in read_csv(npa/'npa_rbi_history.csv'):
        r.update(_id=f"{r['bank_group']}_{r['year']}",dataset_id=DATASET,
                 source_url=SOURCES[r['source']],entity_level='bank_group',geography='India')
        seed['npa_history'].append(r)
    for r in read_csv(npa/'npa_rbi_flow_2025.csv'):
        r.update(_id=f"{r['bank_group']}_{r['year']}",dataset_id=DATASET,
                 source_url=SOURCES[r['source']],entity_level='bank_group',geography='India')
        seed['npa_movement'].append(r)
    for r in read_csv(funding):
        r['financial_year']=r.pop('year');r['year']=2000+int(r['financial_year'].split('-')[1])
        # Keep funding inputs separate from NPA/CRAR: coverage differs.
        for k in ['Gross_NPA_Ratio','Net_NPA_Ratio','CRAR_Percent']: r.pop(k,None)
        rename={'Cost_of_Deposits_Percent':'cost_of_deposits_pct','Cost_of_Borrowings_Percent':'cost_of_borrowings_pct',
                'Cost_of_Funds_Percent':'cost_of_funds_pct','Return_on_Advances_Percent':'return_on_advances_pct',
                'Return_on_Investments_Percent':'return_on_investments_pct','Return_on_Funds_Percent':'return_on_funds_pct','Spread_Percent':'funding_spread_pct'}
        for a,b in rename.items():r[b]=r.pop(a,None)
        r.update(_id=f"{r['bank_group']}_{r['year']}",dataset_id=DATASET,entity_level='bank_group',
                 geography='India',scope='RBI published group; SCB funding excludes RRBs, includes PBs as reported')
        seed['bank_funding'].append(r)
    for split,filename in [('validation','default_validation_metrics.csv'),('test','default_test_metrics.csv')]:
        for r in read_csv(default/filename):
            r.update(_id=f"{split}_{r['model'].lower().replace(' ','_')}",dataset_id=DATASET,split=split,
                     benchmark='UCI Taiwan 2005 credit-card next-month default',geography='Taiwan',
                     entity_level='aggregate evaluation',source_url=UCI,decision_use='educational only')
            seed['default_model_metrics'].append(r)
    for r in read_csv(default/'default_risk_bands.csv'):
        r.update(_id=f"test_band_{r['band']}",dataset_id=DATASET,split='test',
                 benchmark='UCI Taiwan 2005 credit-card next-month default',geography='Taiwan',
                 entity_level='aggregate evaluation',source_url=UCI)
        seed['default_risk_bands'].append(r)
    for r in read_csv(stress):
        r.update(_id=r['scenario'].lower(),dataset_id=DATASET,entity_level='hypothetical scenario',
                 geography='illustrative only',source='Assumed PD, LGD, EAD and funding shock; not estimated from benchmark')
        seed['stress_scenarios'].append(r)
    return seed

def validate(seed):
    expected={'npa_history':91,'npa_movement':5,'bank_funding':12,'default_model_metrics':3,'default_risk_bands':5,'stress_scenarios':3}
    assert set(seed)==set(expected)
    for col,n in expected.items():
        docs=seed[col]
        assert len(docs)==n and len({r['_id'] for r in docs})==n
        assert all(r['dataset_id']==DATASET for r in docs)
    for d in seed['npa_history']:
        assert 0<=d['net_npa_cr']<=d['gross_npa_cr']<=d['gross_advances_cr']
    for d in seed['npa_movement']:
        assert abs(d['gross_open_cr']+d['additions_cr']-d['total_reductions_cr']-d['gross_close_cr'])<=1
        assert abs(d['recovered_cr']+d['upgraded_cr']+d['writeoffs_cr']-d['total_reductions_cr'])<=1
    for d in seed['bank_funding']:
        assert abs(d['demand_deposits_cr']+d['savings_deposits_cr']+d['term_deposits_cr']-d['total_deposits_cr'])<=2
    assert sum(d['accounts'] for d in seed['default_risk_bands'])==6000
    assert sum(d['defaults'] for d in seed['default_risk_bands'])==1327
    for d in seed['default_model_metrics']:
        assert d['tp']+d['fn']==d['defaults'] and d['tp']+d['tn']+d['fp']+d['fn']==d['n']
    for d in seed['stress_scenarios']:
        assert abs(d['ead_cr']*d['assumed_pd_pct']/100*d['assumed_lgd_pct']/100-d['illustrative_ecl_cr'])<1e-8
    return expected
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--npa-dir',type=Path,default=BASE)
    ap.add_argument('--funding',type=Path,default=BASE/'data/derived/integrated_bank_groups.csv')
    ap.add_argument('--default-dir',type=Path,default=BASE)
    ap.add_argument('--stress',type=Path,default=BASE/'outputs/stress_scenarios.csv')
    a=ap.parse_args()
    seed=export(a.npa_dir,a.funding,a.default_dir,a.stress)
    counts=validate(seed)
    path=BASE/'mongo_seed.json';path.write_text(json.dumps(seed,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'counts':counts,'total':sum(counts.values()),'seed_sha256':hashlib.sha256(path.read_bytes()).hexdigest()},indent=2))
