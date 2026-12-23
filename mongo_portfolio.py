"""Seed and verify the dedicated educational banking portfolio database.

Dry run (default) never connects. Live apply requires an explicit --apply,
an existing Atlas database user's connection URI (prompted privately or set
in environment), and permission to create only the dedicated database.
"""
import argparse, json, math, os, sys, hashlib
from pathlib import Path
from getpass import getpass
from collections import Counter

BASE=Path(__file__).resolve().parent
DB_NAME='indian_banking_credit_risk_portfolio'
TAG='rbi-credit-risk-portfolio-v1'
EXPECTED={'npa_history':91,'npa_movement':5,'bank_funding':12,'default_model_metrics':3,'default_risk_bands':5,'stress_scenarios':3}
INDEXES={'npa_history':[('bank_group',1),('year',1)],
         'npa_movement':[('bank_group',1),('year',1)],
         'bank_funding':[('bank_group',1),('year',1)],
         'default_model_metrics':[('split',1),('model',1)],
         'default_risk_bands':[('split',1),('band',1)],
         'stress_scenarios':[('scenario',1)]}

# Never join bank-level RBI statistics to foreign borrower-level data.
QUERIES={
    'scb_peak_and_latest':('npa_history',[
        {'$match':{'bank_group':'SCBs'}},
        {'$facet':{
            'peak':[{'$sort':{'gross_npa_pct':-1,'year':1}},{'$limit':1},{'$project':{'_id':0,'year':1,'gross_npa_pct':1}}],
            'latest':[{'$sort':{'year':-1}},{'$limit':1},{'$project':{'_id':0,'year':1,'gross_npa_pct':1,'net_npa_pct':1}}]}}]),
    'fy25_asset_quality':('npa_history',[
        {'$match':{'year':2025,'bank_group':{'$ne':'SCBs'}}},
        {'$sort':{'gross_npa_pct':-1,'bank_group':1}},
        {'$project':{'_id':0,'bank_group':1,'gross_npa_pct':1,'gross_npa_cr':1,'net_npa_pct':1}}]),
    'fy25_movement_reconcile':('npa_movement',[
        {'$match':{'bank_group':'SCBs','year':2025}},
        {'$project':{'_id':0,'gross_open_cr':1,'additions_cr':1,'total_reductions_cr':1,'writeoffs_cr':1,'gross_close_cr':1,
                     'rounding_residual_cr':{'$subtract':[{'$subtract':[{'$add':['$gross_open_cr','$additions_cr']},'$total_reductions_cr']},'$gross_close_cr']}}}]),
    'fy25_funding_comparison':('bank_funding',[
        {'$match':{'year':2025,'bank_group':{'$nin':['SCBs','PBs']}}},
        {'$sort':{'term_share_pct':-1,'bank_group':1}},
        {'$project':{'_id':0,'bank_group':1,'term_share_pct':1,'funding_spread_pct':1}}]),
    'test_default_evaluation':('default_model_metrics',[
        {'$match':{'split':'test'}},
        {'$project':{'_id':0,'model':1,'n':1,'defaults':1,'roc_auc':1,'recall':1,'precision':1,'review_rate':1}}]),
    'risk_segmentation':('default_risk_bands',[
        {'$match':{'split':'test'}},{'$sort':{'band':1}},
        {'$project':{'_id':0,'band':1,'accounts':1,'defaults':1,'observed_default_rate':1}}]),
    'ecl_stress':('stress_scenarios',[
        {'$sort':{'illustrative_ecl_cr':1}},
        {'$project':{'_id':0,'scenario':1,'illustrative_ecl_cr':1,'incremental_funding_cost_cr':1}}])
}
def load_seed():
    path=BASE/'mongo_seed.json'
    data=json.loads(path.read_text(),parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
    if set(data)!=set(EXPECTED):
        raise ValueError('Unexpected seed collections')
    for col,n in EXPECTED.items():
        docs=data[col]
        if len(docs)!=n or len({r['_id'] for r in docs})!=n or any(d['dataset_id']!=TAG for d in docs):
            raise ValueError(f'Invalid seed in {col}')
    assert sum(x['accounts'] for x in data['default_risk_bands'])==6000
    assert sum(x['defaults'] for x in data['default_risk_bands'])==1327
    for d in data['npa_movement']:
        assert abs(d['gross_open_cr']+d['additions_cr']-d['total_reductions_cr']-d['gross_close_cr'])<=1
    return data,hashlib.sha256(path.read_bytes()).hexdigest()

def local_expected(data):
    """Calculate expectations independently from MongoDB aggregation syntax."""
    def project(rows,fields):
        return [{k:d.get(k) for k in fields} for d in rows]
    scb=[d for d in data['npa_history'] if d['bank_group']=='SCBs']
    peak=max(scb,key=lambda d:(d['gross_npa_pct'],-d['year']))
    latest=max(scb,key=lambda d:d['year'])
    r=[d for d in data['npa_history'] if d['year']==2025 and d['bank_group']!='SCBs']
    m=next(d for d in data['npa_movement'] if d['bank_group']=='SCBs' and d['year']==2025)
    f=[d for d in data['bank_funding'] if d['year']==2025 and d['bank_group'] not in ['SCBs','PBs']]
    return {
        'scb_peak_and_latest':[{'peak':project([peak],['year','gross_npa_pct']),
                                'latest':project([latest],['year','gross_npa_pct','net_npa_pct'])}],
        'fy25_asset_quality':project(sorted(r,key=lambda d:(-d['gross_npa_pct'],d['bank_group'])),['bank_group','gross_npa_pct','gross_npa_cr','net_npa_pct']),
        'fy25_movement_reconcile':[{**project([m],['gross_open_cr','additions_cr','total_reductions_cr','writeoffs_cr','gross_close_cr'])[0],
                                    'rounding_residual_cr':m['gross_open_cr']+m['additions_cr']-m['total_reductions_cr']-m['gross_close_cr']}],
        'fy25_funding_comparison':project(sorted(f,key=lambda d:(-d['term_share_pct'],d['bank_group'])),['bank_group','term_share_pct','funding_spread_pct']),
        'test_default_evaluation':project([d for d in data['default_model_metrics'] if d['split']=='test'],['model','n','defaults','roc_auc','recall','precision','review_rate']),
        'risk_segmentation':project(sorted(data['default_risk_bands'],key=lambda d:d['band']),['band','accounts','defaults','observed_default_rate']),
        'ecl_stress':project(sorted(data['stress_scenarios'],key=lambda d:d['illustrative_ecl_cr']),['scenario','illustrative_ecl_cr','incremental_funding_cost_cr'])
    }

def equivalent(a,b):
    if isinstance(a,dict) and isinstance(b,dict):
        return a.keys()==b.keys() and all(equivalent(a[k],b[k]) for k in a)
    if isinstance(a,list) and isinstance(b,list):
        return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):
        return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)
    return a==b

def live(data,digest,mode):
    from pymongo import MongoClient, ReplaceOne
    from pymongo.server_api import ServerApi
    uri=os.environ.get('MONGODB_URI') or getpass('MongoDB URI (hidden): ')
    if not uri.startswith(('mongodb+srv://','mongodb://')):
        raise ValueError('Connection URI must be a MongoDB URI')
    with MongoClient(uri,server_api=ServerApi('1')) as client:
        client.admin.command('ping')
        db=client[DB_NAME]
        existing=set(db.list_collection_names())
        unknown=existing-set(EXPECTED)
        if unknown: raise RuntimeError('Refusing to modify database with unexpected collections')
        for name in existing:
            ids={d['_id'] for d in data[name]}
            docs=list(db[name].find({}, {'_id':1,'dataset_id':1}))
            if any(d.get('dataset_id')!=TAG or d['_id'] not in ids for d in docs):
                raise RuntimeError(f'Refusing to modify unrelated records in {name}')
        if mode=='apply':
            for name,docs in data.items():
                # A deterministic ID makes repeated runs safe and prevents duplicate documents.
                db[name].bulk_write([ReplaceOne({'_id':d['_id'],'dataset_id':TAG},d,upsert=True) for d in docs],ordered=True)
                db[name].create_index(INDEXES[name],name='portfolio_query_key')
        actual={name:db[name].count_documents({}) for name in EXPECTED}
        if actual!=EXPECTED: raise RuntimeError(f'Live counts differ: {actual}')
        for name,expected_docs in data.items():
            got=sorted(db[name].find({}),key=lambda d:d['_id'])
            want=sorted(expected_docs,key=lambda d:d['_id'])
            if not equivalent(got,want): raise RuntimeError(f'Live record verification failed in {name}')
        results={key:list(db[col].aggregate(pipe)) for key,(col,pipe) in QUERIES.items()}
        if not equivalent(results,local_expected(data)): raise RuntimeError('Live aggregation results differ from independent expectations')
        indexes={name:[{'name':x['name'],'key':dict(x['key'])} for x in db[name].list_indexes()] for name in EXPECTED}
        for name, indexes_for_collection in indexes.items():
            if not any(x['name']=='portfolio_query_key' and list(x['key'].items())==INDEXES[name] for x in indexes_for_collection):
                raise RuntimeError(f'Query index missing in {name}')
        return {'status':'live_verified','database':DB_NAME,'counts':actual,'total':sum(actual.values()),
                'seed_sha256':digest,'indexes':indexes,'queries':results}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--apply',action='store_true',help='Upsert only into the named portfolio DB and verify')
    group.add_argument('--verify',action='store_true',help='Read-only live verification')
    a=p.parse_args(); data,digest=load_seed()
    if a.apply or a.verify:
        try: result=live(data,digest,'apply' if a.apply else 'verify')
        except Exception as e:
            print('Live verification failed. Error class:',type(e).__name__,file=sys.stderr)
            sys.exit(1)
    else:
        result={'status':'offline_validated_not_connected','database':DB_NAME,'counts':EXPECTED,'total':sum(EXPECTED.values()),
                'seed_sha256':digest,'expected_queries':local_expected(data)}
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=='__main__': main()
