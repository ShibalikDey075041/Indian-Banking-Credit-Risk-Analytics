"""Educational next-month credit-card-default modelling, not a lending tool."""
from pathlib import Path
import argparse, hashlib, io, json, zipfile
from urllib.request import urlopen
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (
    roc_auc_score, average_precision_score, brier_score_loss, log_loss,
    confusion_matrix, roc_curve, precision_recall_curve,
)
from sklearn.calibration import calibration_curve

URL = 'https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip'
SHA256 = '56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602'
SEED = 75041
TARGET = 'default payment next month'
FEATURES = ['LIMIT_BAL','PAY_0','PAY_2','PAY_3','PAY_4','PAY_5','PAY_6'] + [
    f'{prefix}{i}' for prefix in ['BILL_AMT','PAY_AMT'] for i in range(1,7)]
FN_COST, FP_COST = 5, 1  # illustrative review costs, not currency
OUT = Path(__file__).resolve().parent / 'default_model_outputs'

def read_data(archive):
    if archive:
        raw = Path(archive).read_bytes()
    else:
        with urlopen(URL, timeout=120) as f:
            raw = f.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != SHA256:
        raise ValueError(f'Source archive checksum changed ({digest}); verify provenance before running.')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        d = pd.read_excel(io.BytesIO(z.read('default of credit card clients.xls')), header=1)
    assert len(d)==30000 and d.ID.is_unique
    assert d[FEATURES+[TARGET]].notna().all().all()
    assert set(d[TARGET]) == {0,1}
    assert (d.LIMIT_BAL > 0).all()
    assert (d[[c for c in FEATURES if c.startswith('PAY_AMT')]] >= 0).all().all()
    return d, digest

def metrics(y,p,t):
    predicted = p >= t
    tn, fp, fn, tp = confusion_matrix(y,predicted,labels=[0,1]).ravel()
    return dict(n=len(y),defaults=int(y.sum()),threshold=float(t),roc_auc=float(roc_auc_score(y,p)),
        average_precision=float(average_precision_score(y,p)),brier=float(brier_score_loss(y,p)),
        log_loss=float(log_loss(y,p,labels=[0,1])),precision=float(tp/max(tp+fp,1)),
        recall=float(tp/max(tp+fn,1)),specificity=float(tn/max(tn+fp,1)),
        review_rate=float((tp+fp)/len(y)),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp),
        illustrative_cost=int(FN_COST*fn+FP_COST*fp))

def main(archive=None):
    OUT.mkdir(exist_ok=True)
    d,digest=read_data(archive)
    x=d[FEATURES].copy()
    y=d[TARGET].astype(int).to_numpy()
    groups=pd.util.hash_pandas_object(x,index=False).to_numpy()
    # All matching financial profiles enter one fold, including conflicting labels.
    folds=np.full(len(d),-1)
    for k,(_,ix) in enumerate(StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=SEED).split(x,y,groups)):
        folds[ix]=k
    tr,va,te=np.flatnonzero(folds<3),np.flatnonzero(folds==3),np.flatnonzero(folds==4)
    assert (folds>=0).all()
    sets=[set(groups[ix]) for ix in (tr,va,te)]
    assert all(not sets[i]&sets[j] for i,j in ((0,1),(0,2),(1,2)))
    # Input variables recorded before the labelled next-month outcome.
    # No ID, age, gender, marital status or education used.
    models={
        'Logistic regression':make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000,random_state=SEED)),
        'Histogram gradient boosting':HistGradientBoostingClassifier(max_iter=180,max_leaf_nodes=15,
            min_samples_leaf=50,l2_regularization=2.0,learning_rate=.08,random_state=SEED),
    }
    rows=[]
    for name,model in models.items():
        model.fit(x.iloc[tr],y[tr])
        p=model.predict_proba(x.iloc[va])[:,1]
        candidates=[metrics(y[va],p,t) for t in np.linspace(0,1,201)]
        best=min(candidates,key=lambda m:(m['illustrative_cost'],-m['precision'],-m['threshold']))
        rows.append({'model':name,**best})
    val=pd.DataFrame(rows).sort_values(['illustrative_cost','roc_auc'],ascending=[True,False])
    val.to_csv(OUT/'default_validation_metrics.csv',index=False)
    selected=str(val.iloc[0]['model'])
    threshold=float(val.iloc[0]['threshold'])
    model=models[selected]
    # Test opened only after model/threshold selection on validation.
    p=model.predict_proba(x.iloc[te])[:,1]
    m=metrics(y[te],p,threshold)
    pd.DataFrame([{'model':selected,**m}]).to_csv(OUT/'default_test_metrics.csv',index=False)
    # Define risk bins using validation predictions, apply fixed cutoffs to test.
    pval=model.predict_proba(x.iloc[va])[:,1]
    cutoffs=np.unique(np.quantile(pval,[.2,.4,.6,.8]))
    bands=pd.cut(p,[-np.inf,*cutoffs,np.inf],labels=False)
    risk=(pd.DataFrame({'band':bands+1,'outcome':y[te],'score':p})
          .groupby('band',as_index=False).agg(accounts=('outcome','size'),
                 defaults=('outcome','sum'),observed_default_rate=('outcome','mean'),
                 mean_score=('score','mean')))
    risk.to_csv(OUT/'default_risk_bands.csv',index=False)
    splits={name:{'records':len(ix),'defaults':int(y[ix].sum()),'rate':float(y[ix].mean())}
            for name,ix in [('train',tr),('validation',va),('test',te)]}
    base={'all_non_default':int(FN_COST*y[te].sum()),'all_flagged':int(FP_COST*(len(te)-y[te].sum())),
          'constant_train_rate_brier':float(brier_score_loss(y[te],np.full(len(te),y[tr].mean())))}
    summary={'source':URL,'source_archive_sha256':digest,'records':len(d),'defaults':int(y.sum()),
        'default_rate':float(y.mean()),'missing_financial_cells':int(x.isna().sum().sum()),
        'extra_matching_financial_profiles':int(x.duplicated().sum()),'features':FEATURES,
        'seed':SEED,'splits':splits,'validation':val.to_dict('records'),'test':{'model':selected,**m},
        'quintile_cutoffs_from_validation':cutoffs.tolist(),'base_cost':base,
        'risk_bands':risk.to_dict('records'),'software':{'pandas':pd.__version__,
            'numpy':np.__version__,'sklearn':__import__('sklearn').__version__}}
    (OUT/'default_summary.json').write_text(json.dumps(summary,indent=2))
    # Aggregate figure, no individual records published.
    fig,axs=plt.subplots(2,2,figsize=(11.5,8),layout='constrained')
    fig.suptitle('Retail credit risk | Observed next-month default',fontsize=17,fontweight='bold')
    c='#156b77'; secondary='#bc633c'
    fpr,tpr,_=roc_curve(y[te],p)
    axs[0,0].plot(fpr,tpr,c=c,lw=2,label=f'AUC {m["roc_auc"]:.3f}')
    axs[0,0].plot([0,1],[0,1],'--',c='0.6')
    axs[0,0].set(xlabel='False positive rate',ylabel='True positive rate',title='Held-out ROC curve');axs[0,0].legend()
    pr,re,_=precision_recall_curve(y[te],p)
    axs[0,1].plot(re,pr,c=c,lw=2,label=f'AP {m["average_precision"]:.3f}')
    axs[0,1].axhline(y[te].mean(),ls='--',c='0.6',label='Test prevalence')
    axs[0,1].set(xlabel='Recall',ylabel='Precision',title='Precision–recall trade-off');axs[0,1].legend()
    obs,avg=calibration_curve(y[te],p,n_bins=10,strategy='quantile')
    axs[1,0].plot(avg,obs,'o-',c=c,label=f'Brier {m["brier"]:.3f}')
    axs[1,0].plot([0,1],[0,1],'--',c='0.6',label='Perfect calibration')
    axs[1,0].set(xlabel='Mean model score',ylabel='Observed rate',title='Reliability diagnostic',xlim=(0,1),ylim=(0,1));axs[1,0].legend()
    axs[1,1].bar(risk.band,risk.observed_default_rate*100,color=c,label='Observed')
    axs[1,1].plot(risk.band,risk.mean_score*100,'o-',c=secondary,label='Mean score')
    axs[1,1].set(xlabel='Validation-defined risk band (low → high)',ylabel='Default rate (%)',title='Risk segmentation',xticks=risk.band);axs[1,1].legend()
    for ax in axs.flat:
        ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.17)
    fig.savefig(OUT/'default_model_results.png',dpi=160)
    plt.close(fig)
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',help='Path to original UCI ZIP (otherwise download from source)')
    main(parser.parse_args().archive)
