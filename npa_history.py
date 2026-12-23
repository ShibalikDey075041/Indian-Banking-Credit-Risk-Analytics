"""Official RBI historical NPA analytics and an optional private workbook audit."""
from pathlib import Path
import argparse,json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
BASE=Path(__file__).resolve().parent
FIELDS=['gross_open_cr','additions_cr','reductions_ex_writeoff_cr','writeoffs_cr','gross_close_cr','net_open_cr','net_close_cr']
GROUPS={'PUBLIC SECTOR BANKS':'PSBs','PRIVATE SECTOR BANKS':'PVBs','FOREIGN BANKS':'FBs','SMALL FINANCE BANKS':'SFBs'}
LEGACY=['STATE BANK OF INDIA AND ITS ASSOCIATES','NATIONALISED BANKS']

def workbook_groups(path):
    d=pd.read_excel(path,sheet_name='Report 1',header=None)
    # Only the named group subtotal rows, not underlying bank rows.
    d=d.iloc[:,[1,2,3,4,5,6,7,8,9]].copy()
    d.columns=['year','label',*FIELDS]
    d.year=pd.to_numeric(d.year,errors='coerce').ffill()
    d.label=d.label.astype(str).str.strip().str.upper()
    d=d[d.label.isin([*GROUPS,*LEGACY]) & d.year.between(2005,2025)].copy()
    d.year=d.year.astype(int)
    for c in FIELDS: d[c]=pd.to_numeric(d[c],errors='coerce')
    assert not d.duplicated(['year','label']).any()
    out=[]
    for year,rows in d.groupby('year'):
        for label,g in GROUPS.items():
            q=rows[rows.label==label]
            if g=='PSBs' and (q.empty or q[FIELDS].isna().all(axis=None)):
                q=rows[rows.label.isin(LEGACY)]
                if len(q)==2:
                    vals=q[FIELDS].sum(min_count=2); method='SBI & associates + nationalised banks'
                else: continue
            elif len(q)==1:
                vals=q[FIELDS].iloc[0];method='reported subtotal'
            else: continue
            out.append({'year':year,'bank_group':g,'method':method,**vals.to_dict()})
    d=pd.DataFrame(out)
    for yr,rows in d.groupby('year'):
        expected={'PSBs','PVBs','FBs'}|({'SFBs'} if yr>=2017 else set())
        assert set(rows.bank_group)==expected
        # Derive a comparable SCB subtotal from disjoint groups; payments banks excluded.
        vals=rows[FIELDS].sum(min_count=len(expected))
        out.append({'year':yr,'bank_group':'SCBs','method':'sum of nonoverlapping peer groups',**vals.to_dict()})
    d=pd.DataFrame(out).sort_values(['bank_group','year'])
    d['flow_residual_cr']=d.gross_open_cr+d.additions_cr-d.reductions_ex_writeoff_cr-d.writeoffs_cr-d.gross_close_cr
    return d

def run(workbook=None):
    ref=pd.read_csv(BASE/'npa_rbi_history.csv');flow=pd.read_csv(BASE/'npa_rbi_flow_2025.csv')
    assert len(ref)==91 and not ref.duplicated(['bank_group','year']).any()
    assert ref[['year','gross_advances_cr','net_advances_cr','gross_npa_cr','gross_npa_pct','net_npa_cr','net_npa_pct']].notna().all().all()
    assert (ref.net_npa_cr<=ref.gross_npa_cr).all() and (ref.gross_npa_cr>=0).all()
    scb=ref[ref.bank_group=='SCBs'].sort_values('year')
    assert scb.year.tolist()==list(range(2005,2026))
    assert set(ref[ref.year==2025].bank_group)=={'SCBs','PSBs','PVBs','FBs','SFBs'}
    # Keep RBI-published ratios rather than rewriting old figures from advances.
    # Earlier tables contain measurement/revision inconsistencies.
    ref['calc_gross_pct']=100*ref.gross_npa_cr/ref.gross_advances_cr
    ref['calc_net_pct']=100*ref.net_npa_cr/ref.net_advances_cr
    ref['gross_ratio_delta_pp']=ref.calc_gross_pct-ref.gross_npa_pct
    ref['net_ratio_delta_pp']=ref.calc_net_pct-ref.net_npa_pct
    ref['gross_yoy_pct']=ref.groupby('bank_group').gross_npa_cr.pct_change()*100
    ref['gross_ratio_yoy_pp']=ref.groupby('bank_group').gross_npa_pct.diff()
    ref['net_ratio_yoy_pp']=ref.groupby('bank_group').net_npa_pct.diff()
    ref.to_csv(BASE/'npa_trend_metrics.csv',index=False,float_format='%.6f')
    flow['official_flow_rounding_residual_cr']=flow.gross_open_cr+flow.additions_cr-flow.total_reductions_cr-flow.gross_close_cr
    flow['official_break_cr']=flow.gross_open_cr-flow.prior_close_cr
    flow['reduction_components_residual_cr']=flow.recovered_cr+flow.upgraded_cr+flow.writeoffs_cr-flow.total_reductions_cr
    assert flow.official_flow_rounding_residual_cr.abs().max()<=1
    assert flow.reduction_components_residual_cr.abs().max()<=1
    flow.to_csv(BASE/'npa_flow_metrics.csv',index=False)
    latest=ref[ref.year==2025].set_index('bank_group')
    peak=scb.loc[scb.gross_npa_pct.idxmax()]
    latest_scb=latest.loc['SCBs']
    summary={'official_records':len(ref),'years':len(scb),'period':'FY2005–FY2025','latest_provisional':True,
             'peak_scb_year':int(peak.year),'peak_scb_gross_ratio_pct':float(peak.gross_npa_pct),
             'latest_scb_gross_ratio_pct':float(latest_scb.gross_npa_pct),
             'latest_scb_net_ratio_pct':float(latest_scb.net_npa_pct),
             'scb_gross_npa_decline_since_peak_pct':100*(1-latest_scb.gross_npa_cr/peak.gross_npa_cr),
             'latest_sfb_gross_yoy_pct':float(latest.loc['SFBs','gross_yoy_pct']),
             'gross_reported_ratio_deviation_gt_0_15pp':int((ref.gross_ratio_delta_pp.abs()>.15).sum()),
             'net_reported_ratio_deviation_gt_0_15pp':int((ref.net_ratio_delta_pp.abs()>.15).sum())}
    if workbook:
        wb=workbook_groups(workbook)
        audit=wb.merge(ref[['year','bank_group','gross_npa_cr','net_npa_cr','source']],on=['year','bank_group'],how='left',validate='one_to_one')
        # One crore tolerance accommodates reported whole-crore rounding and sums of rounded legacy components.
        for t,w in [('gross','gross_close_cr'),('net','net_close_cr')]:
            audit[f'{t}_difference_cr']=audit[w]-audit[f'{t}_npa_cr']
            audit[f'{t}_status']=np.select([audit[f'{t}_npa_cr'].isna(),audit[w].isna(),audit[f'{t}_difference_cr'].abs()<=1],['not_covered','missing_workbook','within_1cr'],default='difference_gt_1cr')
        # Private detail: not copied to the public repository.
        private=BASE/'private_audit';private.mkdir(exist_ok=True)
        audit.to_csv(private/'workbook_balance_audit.csv',index=False)
        comp=wb[wb.year==2025].merge(flow,on=['year','bank_group'],suffixes=('_workbook','_rbi'),validate='one_to_one')
        comp=comp.rename(columns={'reductions_ex_writeoff_cr':'reductions_ex_writeoff_cr_workbook'})
        comp['reductions_ex_writeoff_cr_rbi']=comp.recovered_cr+comp.upgraded_cr
        fcols=['gross_open_cr','additions_cr','reductions_ex_writeoff_cr','writeoffs_cr','gross_close_cr','net_close_cr']
        for c in fcols: comp[c+'_difference_cr']=comp[c+'_workbook']-comp[c+'_rbi']
        comp.to_csv(private/'workbook_fy25_flow_audit.csv',index=False)
        diffcols=[c+'_difference_cr' for c in fcols]
        summary['private_workbook_audit']={'reconstructed_rows':len(wb),'legacy_psb_rows_recovered':int(wb.method.str.startswith('SBI').sum()),
                'numeric_missing_cells':int(wb[FIELDS].isna().sum().sum()),
                'gross_closing_status':audit.gross_status.value_counts().to_dict(),
                'net_closing_status':audit.net_status.value_counts().to_dict(),
                'latest_2014_25_gross_status':audit[audit.year>=2014].gross_status.value_counts().to_dict(),
                'latest_2014_25_net_status':audit[audit.year>=2014].net_status.value_counts().to_dict(),
                'flow_complete_rows':int(wb.flow_residual_cr.notna().sum()),
                'flow_residual_within_1cr':int((wb.flow_residual_cr.abs()<=1).sum()),
                'fy25_flow_fields_compared':int(comp[diffcols].notna().sum().sum()),
                'fy25_flow_fields_within_half_cr':int((comp[diffcols].abs()<=.5).sum().sum())}
        print(audit[(audit.gross_status=='difference_gt_1cr')|(audit.net_status=='difference_gt_1cr')][['year','bank_group','gross_difference_cr','net_difference_cr']].to_string(index=False))
        print('FY25 flow deltas:');print(comp[['bank_group',*diffcols]].to_string(index=False))
    (BASE/'npa_audit_summary.json').write_text(json.dumps(summary,indent=2))
    # Chart is based exclusively on independently sourced RBI data.
    fig,ax=plt.subplots(2,2,figsize=(12.2,8.4),layout='constrained')
    fig.suptitle('Indian banking asset quality | FY2005–FY2025',fontsize=18,fontweight='bold')
    palette={'SCBs':'#16354b','PSBs':'#157c88','PVBs':'#ba6839','FBs':'#727d8c','SFBs':'#8c4b7e'}
    for g,df in ref.groupby('bank_group'):
        df=df.sort_values('year'); ax[0,0].plot(df.year,df.gross_npa_pct,'o-',label=g,color=palette[g],ms=3,lw=2 if g=='SCBs' else 1.4)
    ax[0,0].set(title='Gross NPA ratio by bank group',ylabel='% of gross advances',xlabel='Financial year ending March')
    ax[0,0].legend(ncol=3,fontsize=8)
    ax[0,1].plot(scb.year,scb.gross_npa_cr/100000,'o-',color=palette['SCBs'],label='Gross NPA',ms=3)
    ax[0,1].plot(scb.year,scb.net_npa_cr/100000,'o-',color=palette['PVBs'],label='Net NPA',ms=3)
    ax[0,1].set(title='SCB NPA stock',ylabel='₹ lakh crore',xlabel='Financial year ending March');ax[0,1].legend()
    g=['PSBs','PVBs','FBs','SFBs'];b=ref[ref.year==2024].set_index('bank_group').loc[g];a=latest.loc[g]
    pos=np.arange(4)
    ax[1,0].bar(pos-.18,b.gross_npa_pct,.36,color='#b9cbd1',label='FY24')
    ax[1,0].bar(pos+.18,a.gross_npa_pct,.36,color='#157c88',label='FY25')
    ax[1,0].set(title='Latest asset-quality change',ylabel='Gross NPA ratio (%)',xticks=pos,xticklabels=g);ax[1,0].legend()
    f=flow.set_index('bank_group').loc['SCBs']
    labels=['Opening','Additions','Recoveries','Upgrades','Write-offs','Closing']
    vals=[f.gross_open_cr,f.additions_cr,-f.recovered_cr,-f.upgraded_cr,-f.writeoffs_cr,f.gross_close_cr]
    bottoms=[0];running=vals[0]
    for v in vals[1:-1]: bottoms.append(min(running,running+v));running+=v
    bottoms.append(0)
    ax[1,1].bar(range(6),np.abs(vals)/100000,bottom=np.array(bottoms)/100000,color=['#16354b','#bc633c','#157c88','#157c88','#8595a3','#16354b'])
    ax[1,1].set(title='FY25 SCB NPA movement',ylabel='₹ lakh crore',xticks=range(6),xticklabels=labels)
    ax[1,1].tick_params(axis='x',rotation=20)
    for a in ax.flat:
        a.spines[['top','right']].set_visible(False);a.grid(axis='y',alpha=.2);a.set_axisbelow(True)
    for a in ax[0,:]:a.set_xticks([2005,2010,2015,2020,2025])
    fig.savefig(BASE/'npa_history_results.png',dpi=160);plt.close(fig)
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workbook',help='Optional private original XLSX; raw/audit details are not public.')
    run(ap.parse_args().workbook)
