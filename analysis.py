"""Reproduce the individual portfolio extension, offline from included source data."""
from pathlib import Path
import sqlite3, json, hashlib, warnings, zipfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, confusion_matrix, roc_curve, precision_recall_curve, accuracy_score
from sklearn.inspection import permutation_importance

ROOT=Path(__file__).resolve().parent
SRC=ROOT/'data/source'; DER=ROOT/'data/derived'; OUT=ROOT/'outputs'
DER.mkdir(parents=True,exist_ok=True); OUT.mkdir(exist_ok=True); SRC.mkdir(parents=True,exist_ok=True)
# Restore the public dataset snapshot (only known files, no secrets).
with zipfile.ZipFile(ROOT/'data_snapshot.zip') as archive:
 for name in ['Capital_Adequacy.csv','Credit_Data.csv','NPA_Data.csv','Profitability_Data.csv','bsr2_deposit_context.csv','uci_credit_benchmark.csv']:
  (SRC/name).write_bytes(archive.read(name))
SEED=75041
CHAPTER='https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23639'
APPENDIX='https://rbi.org.in/ScriptS/PublicationsView.aspx?id=23642'
UCI='https://doi.org/10.24432/C5NC77'
GROUPS=['PSBs','PVBs','FBs','SFBs','PBs','SCBs']
YEARS=['2023-24','2024-25']
credit=pd.read_csv(SRC/'Credit_Data.csv')
npa=pd.read_csv(SRC/'NPA_Data.csv')
profit=pd.read_csv(SRC/'Profitability_Data.csv')
capital=pd.read_csv(SRC/'Capital_Adequacy.csv')
# Independent reference transcription from RBI published tables, arranged by source order.
credit_ref=[
('Gross Bank Credit',16432164,18243972,20.2,11.0),
('Agriculture and Allied Activities',2071251,2287060,20.0,10.4),
('Industry',3682393,3985660,9.4,8.2),
('Services',4547237,5093565,22.3,12.0),
('Personal Loans',5346691,5971696,27.8,11.7)]
ref_credit=pd.DataFrame([(s,y,v,g) for s,a,b,c,d in credit_ref for y,v,g in [(YEARS[0],a,c),(YEARS[1],b,d)]],columns=credit.columns[:-1])
ref_profit=pd.DataFrame([
[4.8,7.3,5.0,8.5,6.7,8.0,3.0],[5.0,7.3,5.2,8.5,6.8,8.0,2.8],
[4.8,9.2,5.4,10.4,6.8,9.5,4.1],[5.1,8.2,5.5,10.0,6.8,9.2,3.7],
[3.8,5.6,4.1,8.7,6.8,7.6,3.5],[4.0,5.1,4.2,8.5,6.7,7.4,3.2],
[6.8,8.2,7.0,17.0,6.8,14.5,7.5],[7.1,8.1,7.2,16.2,6.8,13.9,6.7],
[2.0,11.2,2.4,10.0,7.6,7.6,5.2],[1.9,11.7,2.4,9.1,6.7,6.7,4.3],
[4.8,8.1,5.1,9.4,6.7,8.6,3.5],[5.0,7.5,5.3,9.2,6.8,8.5,3.2]],columns=profit.columns[2:-1])
ref_profit.insert(0,'Year',YEARS*6);ref_profit.insert(0,'Bank_Group',np.repeat(GROUPS,2))
cg=['PSBs','PVBs','FBs','SFBs','SCBs']
ref_cap=pd.DataFrame(np.array([
[1174245,1355864,1283455,1464071,270646,311060,41603,47390,2769949,3178386],
[994510,1166550,1155051,1342472,243842,282833,37330,41475,2430733,2833330],
[179735,189314,128404,121599,26804,28227,4273,5915,339216,345056],
[7559396,8423011,7214513,8003960,1418639,1657665,192331,220390,16384879,18305026],
[15.5,16.1,17.8,18.3,19.1,18.8,21.6,21.5,16.9,17.4],
[13.2,13.8,16.0,16.8,17.2,17.1,19.4,18.8,14.8,15.5],
[2.4,2.2,1.8,1.5,1.9,1.7,2.2,2.7,2.1,1.9]]).T,columns=capital.columns[2:-1])
ref_cap.insert(0,'Year',YEARS*5);ref_cap.insert(0,'Bank_Group',np.repeat(cg,2))
# Correct tier-2 series (10 values) from Table IV.5.
ref_npa=pd.DataFrame([(g,y,a,b) for g,vals in zip(cg,[(3.5,.8,2.6,.5),(1.9,.5,1.8,.5),(1.2,.1,.9,.1),(2.4,.8,3.6,1.4),(2.7,.6,2.2,.5)]) for y,a,b in [(YEARS[0],*vals[:2]),(YEARS[1],*vals[2:])]],columns=npa.columns[:-1])
audit=[]
for name,d,ref,table,url in [('credit',credit,ref_credit,'Appendix IV.1',APPENDIX),('npa',npa,ref_npa,'IV.9',CHAPTER),('profitability',profit,ref_profit,'IV.4',CHAPTER),('capital',capital,ref_cap,'IV.5',CHAPTER)]:
 keys=list(d.columns[:2]); numeric=list(d.columns[2:-1])
 a=d.set_index(keys).sort_index();b=ref.set_index(keys).sort_index()
 assert a.index.equals(b.index)
 bad=int((~np.isclose(a[numeric].to_numpy(float),b[numeric].to_numpy(float),rtol=0,atol=1e-8)).sum())
 audit.append(dict(dataset=name,rows=len(d),null_cells=int(d.isna().sum().sum()),duplicate_keys=int(d.duplicated(keys).sum()),numeric_cells_checked=len(d)*len(numeric),source_mismatches=bad,source_table=table,source_url=url))
 assert bad==0 and not d.isna().any().any() and not d.duplicated(keys).any()
 ref.to_csv(DER/f'reference_{name}.csv',index=False)
pd.DataFrame(audit).to_csv(OUT/'source_audit.csv',index=False)
assert (credit.Outstanding_Credit_INR_Crore>0).all()
assert (capital[['Capital_Funds_INR_Crore','Risk_Weighted_Assets_INR_Crore']]>0).all().all()
assert (npa[['Gross_NPA_Ratio','Net_NPA_Ratio']].ge(0)&npa[['Gross_NPA_Ratio','Net_NPA_Ratio']].le(100)).all().all()
assert (npa.Gross_NPA_Ratio>=npa.Net_NPA_Ratio).all()
assert np.allclose(profit.Return_on_Funds_Percent-profit.Cost_of_Funds_Percent,profit.Spread_Percent,atol=.11)
assert np.allclose(capital.Capital_Funds_INR_Crore/capital.Risk_Weighted_Assets_INR_Crore*100,capital.CRAR_Percent,atol=.05)
# Balance sheet deposit data from Chapter IV, Table IV.1; group amounts in INR crore.
deposit=pd.DataFrame(np.array([
[12904944,14196270,7561434,8502193,1008119,1108188,250896,315401,16184,25131,21741578,24147183],
[800415,952585,988296,1065197,346863,383121,10895,13685,76,89,2146546,2414678],
[4183455,4318072,2023907,2141306,57827,63020,59691,68666,16108,25042,6340988,6616106],
[7921074,8925613,4549230,5295690,603430,662046,180310,233050,0,0,13254044,15116400],
[9506329,10750234,6861388,7476925,548443,619967,226148,272481,0,0,17142309,19119608]]).T,
columns=['total_deposits_cr','demand_deposits_cr','savings_deposits_cr','term_deposits_cr','loans_advances_cr'])
deposit.insert(0,'year',YEARS*6);deposit.insert(0,'bank_group',np.repeat(GROUPS,2))
deposit['component_difference_cr']=deposit[['demand_deposits_cr','savings_deposits_cr','term_deposits_cr']].sum(axis=1)-deposit.total_deposits_cr
assert deposit.component_difference_cr.abs().max()<=1
deposit['term_share_pct']=100*deposit.term_deposits_cr/deposit.total_deposits_cr
deposit['demand_savings_share_pct']=100*(deposit.demand_deposits_cr+deposit.savings_deposits_cr)/deposit.total_deposits_cr
deposit['advances_deposits_pct']=100*deposit.loans_advances_cr/deposit.total_deposits_cr
deposit['deposit_growth_pct']=deposit.groupby('bank_group',sort=False).total_deposits_cr.pct_change()*100
deposit['term_growth_pct']=deposit.groupby('bank_group',sort=False).term_deposits_cr.pct_change()*100
deposit['term_growth_pct']=deposit.term_growth_pct.replace([float('inf'),-float('inf')],np.nan)
deposit['source_url']=CHAPTER
deposit.to_csv(DER/'deposit_analysis.csv',index=False)
integrated=deposit.merge(profit,left_on=['bank_group','year'],right_on=['Bank_Group','Year'],validate='one_to_one').drop(columns=['Bank_Group','Year','Source'])
integrated=integrated.merge(npa.drop(columns='Source'),left_on=['bank_group','year'],right_on=['Bank_Group','Year'],how='left',validate='one_to_one').drop(columns=['Bank_Group','Year'])
integrated=integrated.merge(capital[['Bank_Group','Year','CRAR_Percent']],left_on=['bank_group','year'],right_on=['Bank_Group','Year'],how='left',validate='one_to_one').drop(columns=['Bank_Group','Year'])
integrated.to_csv(DER/'integrated_bank_groups.csv',index=False)
# UCI licensed benchmark. Target is historical bad-credit label, not an observed, timed default.
# Restricted-feature adaptation of the UCI German credit benchmark.
raw=pd.read_csv(SRC/'uci_credit_benchmark.csv')
num=['duration_months','credit_amount_dm','installment_rate','existing_credits']
cat=['checking_status','credit_history','purpose','savings_status','employment_since','other_debtors','other_installment_plans']
features=num+cat
assert len(raw)==1000 and raw.bad_risk.value_counts().to_dict()=={0:700,1:300}
assert not raw.isna().any().any() and not raw[features].duplicated().any()
assert raw.record_id.is_unique
raw[['record_id']+features+['bad_risk']].to_csv(DER/'retail_credit_benchmark.csv',index=False)
X=raw[features];y=raw.bad_risk
train,tmp=train_test_split(np.arange(len(raw)),test_size=.4,stratify=y,random_state=SEED)
val,test=train_test_split(tmp,test_size=.5,stratify=y.iloc[tmp],random_state=SEED)
assert not (set(train)&set(val) or set(train)&set(test) or set(val)&set(test))
split=pd.DataFrame({'record_id':raw.record_id,'split':''})
for label,idx in [('train',train),('validation',val),('test',test)]:split.loc[idx,'split']=label
split.to_csv(OUT/'split_assignments.csv',index=False)
def pipe(est):
 return Pipeline([('prep',ColumnTransformer([('numeric',StandardScaler(),num),('categorical',OneHotEncoder(handle_unknown='ignore'),cat)])),('model',est)])
models={'Logistic regression':pipe(LogisticRegression(max_iter=2000,random_state=SEED)),'Random forest':pipe(RandomForestClassifier(n_estimators=350,max_depth=6,min_samples_leaf=8,random_state=SEED,n_jobs=-1))}
def threshold(y,p):
 candidates=np.linspace(.05,.95,181)
 return float(min(candidates,key=lambda t: (5*((y==1)&(p<t)).sum()+((y==0)&(p>=t)).sum(),-t)))
def metrics(y,p,t):
 pred=(p>=t).astype(int);tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
 return dict(roc_auc=roc_auc_score(y,p),pr_auc=average_precision_score(y,p),brier=brier_score_loss(y,p),accuracy=accuracy_score(y,pred),threshold=t,recall=tp/(tp+fn),precision=tp/max(tp+fp,1),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp),cost=int(5*fn+fp))
validation=[];testrows=[];scored=pd.DataFrame({'record_id':raw.record_id.iloc[test].to_numpy(),'actual_bad_risk':y.iloc[test].to_numpy()})
for name,m in models.items():
 m.fit(X.iloc[train],y.iloc[train]);p=m.predict_proba(X.iloc[val])[:,1];t=threshold(y.iloc[val].to_numpy(),p)
 validation.append({'model':name,**metrics(y.iloc[val],p,t)})
 pt=m.predict_proba(X.iloc[test])[:,1];testrows.append({'model':name,**metrics(y.iloc[test],pt,t)})
 scored[name]=pt
winner=min(validation,key=lambda m:(m['cost'],-m['roc_auc']))['model']
winner_t=next(m['threshold'] for m in validation if m['model']==winner)
scored['risk_score']=scored[winner];scored['predicted_bad_risk']=(scored.risk_score>=winner_t).astype(int)
scored['risk_band']=pd.cut(scored.risk_score,bins=[-0.01,.2,.4,.6,1],labels=['0–20%','20–40%','40–60%','60–100%'],include_lowest=True)
scored.to_csv(OUT/'holdout_predictions.csv',index=False)
pd.DataFrame(validation).to_csv(OUT/'validation_metrics.csv',index=False)
pd.DataFrame(testrows).to_csv(OUT/'test_metrics.csv',index=False)
bands=scored.groupby('risk_band',observed=False).agg(records=('record_id','count'),observed_bad_rate=('actual_bad_risk','mean'),mean_risk_score=('risk_score','mean')).reset_index()
bands.to_csv(OUT/'risk_bands.csv',index=False)
perm=permutation_importance(models[winner],X.iloc[test],y.iloc[test],scoring='roc_auc',n_repeats=15,random_state=SEED,n_jobs=1)
imp=pd.DataFrame({'feature':features,'mean_auc_drop':perm.importances_mean,'std':perm.importances_std}).sort_values('mean_auc_drop',ascending=False);imp.to_csv(OUT/'feature_importance.csv',index=False)
# ECL illustration: hypothetical Indian portfolio, not estimated from German credit scores.
stress=pd.DataFrame([('Base',100,2,40,0),('Adverse',100,3,45,25),('Severe',100,5,55,50)],columns=['scenario','ead_cr','assumed_pd_pct','assumed_lgd_pct','funding_shock_bps'])
stress['illustrative_ecl_cr']=stress.ead_cr*stress.assumed_pd_pct*stress.assumed_lgd_pct/10000
stress['incremental_funding_cost_cr']=100*stress.funding_shock_bps/10000 # assumed INR 100 cr funding balance
stress.to_csv(OUT/'stress_scenarios.csv',index=False)
with sqlite3.connect(OUT/'banking_analytics.sqlite') as db:
 for table,df in [('credit',credit),('deposits',deposit),('bank_group_metrics',integrated),('npa_ratios',npa),('credit_benchmark',raw[['record_id']+features+['bad_risk']]),('holdout_scores',scored.assign(risk_band=scored.risk_band.astype(str))),('stress_scenarios',stress)]:
  df.to_sql(table,db,if_exists='replace',index=False)
# Charts (dashboard assets).
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','figure.facecolor':'white','axes.facecolor':'white'})
colors=['#155e75','#d97706']
def save(fig,n):fig.tight_layout();fig.savefig(OUT/n,dpi=145,bbox_inches='tight');plt.close(fig)
d25=deposit[deposit.year==YEARS[1]].set_index('bank_group')
fig,ax=plt.subplots(figsize=(8,3.3))
p=deposit.pivot(index='bank_group',columns='year',values='term_share_pct').reindex(GROUPS)
p.plot.bar(ax=ax,color=colors,rot=0);ax.set_ylabel('% of bank-group deposits');ax.set_title('Term deposit reliance rose for most bank groups');ax.legend(title='Financial year',frameon=False);ax.set_ylim(0,85)
save(fig,'deposit_mix.png')
fig,ax=plt.subplots(figsize=(8,3.3))
npa_chart=npa.pivot(index='Bank_Group',columns='Year',values='Gross_NPA_Ratio').reindex(cg)
npa_chart.plot.bar(ax=ax,color=colors,rot=0)
ax.set_ylabel('Gross NPA ratio (%)');ax.set_xlabel('Bank group');ax.set_title('Asset quality improved overall; SFB ratio increased');ax.legend(title='Financial year',frameon=False)
save(fig,'npa_comparison.png')
fig,ax=plt.subplots(figsize=(6,3.6))
for r in testrows:
 fpr,tpr,_=roc_curve(y.iloc[test],scored[r['model']]);ax.plot(fpr,tpr,label=f"{r['model']} (AUC {r['roc_auc']:.3f})")
ax.plot([0,1],[0,1],'--',color='#94a3b8');ax.set(xlabel='False positive rate',ylabel='True positive rate',title='Untouched test set • 200 records');ax.legend(frameon=False,fontsize=8);save(fig,'roc.png')
fig,ax=plt.subplots(figsize=(7,3.4));ii=imp.head(7).iloc[::-1];ax.barh(ii.feature.str.replace('_',' '),ii.mean_auc_drop,xerr=ii['std'],color='#155e75',alpha=.9);ax.axvline(0,color='black',lw=.7);ax.set(xlabel='Average held-out AUC drop after shuffling',title='Predictive importance, not causal drivers');save(fig,'importance.png')
fig,ax=plt.subplots(figsize=(6,3.3));ax.bar(stress.scenario,stress.illustrative_ecl_cr,color=['#155e75','#d97706','#b91c1c'])
for i,v in enumerate(stress.illustrative_ecl_cr):ax.text(i,v+.05,f'₹{v:.2f} cr',ha='center')
ax.set(ylabel='Illustrative expected loss (₹ crore)',title='Loss sensitivity under assumed PD/LGD');ax.set_ylim(0,max(stress.illustrative_ecl_cr)*1.2);save(fig,'stress.png')
summary={'seed':SEED,'audit':audit,'benchmark_rows':len(raw),'exact_duplicate_benchmark_feature_rows':int(raw[features+['bad_risk']].duplicated().sum()),'train_n':len(train),'validation_n':len(val),'test_n':len(test),'winner':winner,'validation':validation,'test':testrows,'top_features':imp.head(4).to_dict('records'),'data_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in SRC.iterdir() if p.is_file()}}
(OUT/'summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
